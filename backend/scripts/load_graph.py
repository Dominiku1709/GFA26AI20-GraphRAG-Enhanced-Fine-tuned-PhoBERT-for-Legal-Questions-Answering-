"""Load `data/graph/nodes.csv` + `edges.csv` into Neo4j (PRD S1 1.5, 9.2), ported from the frozen `load_neo4j.py`.

Same Cypher, labels/types whitelist, constraints and batching as the original (vendored at
backend/app/engine/load_neo4j.py). Changes: paths and credentials come from Settings instead of `.env` via dotenv,
and after loading the node count per label and the edge count per type are checked against the CSV files.

Usage (in backend/; needs `docker compose up -d neo4j`):
  uv run python scripts/load_graph.py --dry-run   # print the statements and row counts, no connection
  uv run python scripts/load_graph.py --wipe      # delete every node, then load (idempotent without --wipe too)
"""

import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402

DONVI = {"Chuong", "Muc", "Dieu", "Khoan", "Diem"}
ALLOWED_LABELS = DONVI | {"VanBan", "CoQuan", "KhaiNiem", "ChuThe"}
ALLOWED_TYPES = {"THUOC", "KE_TIEP", "THAM_CHIEU", "THAM_CHIEU_VB", "UY_QUYEN", "BAN_HANH", "HUONG_DAN",
                 "THAY_THE", "DINH_NGHIA", "DE_CAP", "AP_DUNG_CHO", "QUY_DINH_CHI_TIET",
                 "CAN_CU"}  # fmt: skip
BATCH = 500

CONSTRAINTS = [
    "CREATE CONSTRAINT vanban_id IF NOT EXISTS FOR (n:VanBan) REQUIRE n.doc_id IS UNIQUE",
    "CREATE CONSTRAINT donvi_id IF NOT EXISTS FOR (n:DonVi) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT coquan_id IF NOT EXISTS FOR (n:CoQuan) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT khainiem_id IF NOT EXISTS FOR (n:KhaiNiem) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT chuthe_id IF NOT EXISTS FOR (n:ChuThe) REQUIRE n.id IS UNIQUE",
]

Step = tuple[str, list[dict[str, Any]] | None]


def key_of(label: str) -> tuple[str, str]:
    """(label used to MATCH/MERGE, key property): labels with a unique constraint, so Neo4j uses the index."""
    if label in DONVI:
        return "DonVi", "id"
    if label == "VanBan":
        return "VanBan", "doc_id"
    return label, "id"


def node_query(label: str) -> str:
    klabel, key = key_of(label)
    extra = f" SET n:{label}" if label in DONVI else ""
    return (f"UNWIND $rows AS r MERGE (n:{klabel} {{{key}: r.id}}){extra} "
            "SET n.id = r.id, n.nhan = r.nhan, n.ten = r.ten, n.doc_id = coalesce(r.doc_id, n.doc_id), "
            "n.number = r.number, n.status = r.status, n.layer = r.layer, n.ord = r.ord, n.text = r.text")  # fmt: skip


def edge_query(etype: str, la: str, lb: str) -> str:
    (ka, pa), (kb, pb) = key_of(la), key_of(lb)
    return (f"UNWIND $rows AS r MATCH (a:{ka} {{{pa}: r.nguon}}) MATCH (b:{kb} {{{pb}: r.dich}}) "
            f"MERGE (a)-[e:{etype}]->(b) SET e.cum_goc = r.cum_goc")  # fmt: skip


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def plan(graph_dir: Path) -> tuple[list[Step], Counter[str], Counter[str]]:
    """Statements in load order + the expected node count per label and edge count per type."""
    nodes = read_csv(graph_dir / "nodes.csv")
    label_of = {}
    by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in nodes:
        if r["nhan"] not in ALLOWED_LABELS:  # the label goes into the Cypher string: whitelist only
            raise ValueError(f"nhãn không hợp lệ: {r['nhan']!r}")
        label_of[r["id"]] = r["nhan"]
        by_label[r["nhan"]].append({"id": r["id"], "nhan": r["nhan"], "ten": r["ten"], "doc_id": r["doc_id"] or None,
                                    "number": r["number"], "status": r["status"], "layer": r["layer"],
                                    "ord": int(r["order"]) if r["order"] else None, "text": r["text"]})  # fmt: skip
    by_edge: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for e in read_csv(graph_dir / "edges.csv"):
        if e["loai"] not in ALLOWED_TYPES:
            raise ValueError(f"loại cạnh không hợp lệ: {e['loai']!r}")
        by_edge[(e["loai"], label_of[e["nguon"]], label_of[e["dich"]])].append(
            {"nguon": e["nguon"], "dich": e["dich"], "cum_goc": e["cum_goc"]})  # fmt: skip
    steps: list[Step] = [(c, None) for c in CONSTRAINTS]
    steps += [(node_query(label), rows) for label, rows in by_label.items()]
    steps += [(edge_query(t, a, b), rows) for (t, a, b), rows in by_edge.items()]
    node_counts = Counter({label: len(rows) for label, rows in by_label.items()})
    edge_counts: Counter[str] = Counter()
    for (etype, _, _), rows in by_edge.items():
        edge_counts[etype] += len({(r["nguon"], r["dich"]) for r in rows})  # MERGE keeps one edge per pair
    return steps, node_counts, edge_counts


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    parser = argparse.ArgumentParser(description="Nạp đồ thị vào Neo4j (PRD 9.2).")
    parser.add_argument("--dry-run", action="store_true", help="chỉ in câu lệnh + số dòng, không kết nối")
    parser.add_argument("--wipe", action="store_true", help="xoá sạch Neo4j rồi nạp lại")
    args = parser.parse_args()
    settings = get_settings()
    steps, node_counts, edge_counts = plan(settings.data_dir / "graph")
    if args.dry_run:
        for query, rows in steps:
            print(f"[{len(rows) if rows else 0:4d} dòng] {query[:150]}")
        print(f"Tổng: {len(steps)} câu lệnh; {node_counts.total()} nút, {edge_counts.total()} cạnh")
        return 0

    auth = (settings.neo4j_user, settings.neo4j_password.get_secret_value())
    try:
        with (
            GraphDatabase.driver(settings.neo4j_uri, auth=auth) as driver,
            driver.session(database=settings.neo4j_database) as session,
        ):
            if args.wipe:
                session.run("MATCH (n) DETACH DELETE n").consume()
            for query, rows in steps:
                if rows is None:
                    session.run(query).consume()
                    continue
                for i in range(0, len(rows), BATCH):
                    session.run(query, rows=rows[i : i + BATCH]).consume()
            loaded_nodes = Counter(
                {label: session.run(f"MATCH (n:{label}) RETURN count(n) AS c").single()["c"] for label in node_counts}
            )
            loaded_edges = Counter(
                {r["t"]: r["c"] for r in session.run("MATCH ()-[e]->() RETURN type(e) AS t, count(e) AS c")}
            )
            total_nodes = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
    except ServiceUnavailable as exc:
        print(f"LỖI: không kết nối được Neo4j ({settings.neo4j_uri}). Bật Docker rồi chạy "
              f"`docker compose up -d neo4j`. ({exc})")  # fmt: skip
        return 1

    ok = loaded_nodes == node_counts and loaded_edges == edge_counts and total_nodes == node_counts.total()
    print(f"Đã nạp: {total_nodes} nút, {loaded_edges.total()} cạnh "
          f"(CSV: {node_counts.total()} nút, {edge_counts.total()} cạnh)")  # fmt: skip
    for name, want, got in [("nút", node_counts, loaded_nodes), ("cạnh", edge_counts, loaded_edges)]:
        for key in sorted(want.keys() | got.keys()):
            if want[key] != got[key]:
                print(f"  LỆCH {name} {key}: CSV {want[key]}, Neo4j {got[key]}")
    if total_nodes != node_counts.total():
        print("  LỆCH: Neo4j có nút không đến từ CSV (chạy lại với --wipe)")
    print("KẾT QUẢ:", "ĐẠT" if ok else "LỆCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
