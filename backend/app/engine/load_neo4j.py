# -*- coding: utf-8 -*-
"""
load_neo4j.py - Nap data/graph/nodes.csv, edges.csv vao Neo4j (Chuong 12).
  python src/load_neo4j.py --dry-run          # chi in cau lenh + so dong, KHONG ket noi (kiem tra truoc)
  python src/load_neo4j.py --wipe             # xoa sach roi nap lai (doc NEO4J_URI/USER/PASSWORD tu .env)
Nap theo lo (UNWIND ... MERGE), idempotent: chay lai khong tao trung.
Ban sao tu repo tai lieu; sua duy nhat: them CAN_CU vao ALLOWED_TYPES (ontology 1.1). Danh sach trang doi chieu voi ontology/ontology.yaml.
"""
import argparse
import csv
import os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data" / "graph"
DONVI = {"Chuong", "Muc", "Dieu", "Khoan", "Diem"}
ALLOWED_LABELS = DONVI | {"VanBan", "CoQuan", "KhaiNiem", "ChuThe"}
ALLOWED_TYPES = {"THUOC", "KE_TIEP", "THAM_CHIEU", "THAM_CHIEU_VB", "UY_QUYEN", "BAN_HANH", "HUONG_DAN",
                 "THAY_THE", "DINH_NGHIA", "DE_CAP", "AP_DUNG_CHO", "QUY_DINH_CHI_TIET",
                 "CAN_CU"}   # CAN_CU: ontology 1.1 (Chuong 9, 14/10/2026)
BATCH = 500

CONSTRAINTS = [
    "CREATE CONSTRAINT vanban_id IF NOT EXISTS FOR (n:VanBan) REQUIRE n.doc_id IS UNIQUE",
    "CREATE CONSTRAINT donvi_id IF NOT EXISTS FOR (n:DonVi) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT coquan_id IF NOT EXISTS FOR (n:CoQuan) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT khainiem_id IF NOT EXISTS FOR (n:KhaiNiem) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT chuthe_id IF NOT EXISTS FOR (n:ChuThe) REQUIRE n.id IS UNIQUE",
]


def key_of(label):
    """(nhan dung de MATCH/MERGE, thuoc tinh khoa) - dung nhan co rang buoc duy nhat de Neo4j dung chi muc."""
    if label in DONVI:
        return "DonVi", "id"
    if label == "VanBan":
        return "VanBan", "doc_id"
    return label, "id"


def node_query(label):
    klabel, key = key_of(label)
    extra = f" SET n:{label}" if label in DONVI else ""
    return (f"UNWIND $rows AS r MERGE (n:{klabel} {{{key}: r.id}}){extra} "
            "SET n.id = r.id, n.nhan = r.nhan, n.ten = r.ten, n.doc_id = coalesce(r.doc_id, n.doc_id), "
            "n.number = r.number, n.status = r.status, n.layer = r.layer, n.ord = r.ord, n.text = r.text")


def edge_query(etype, la, lb):
    (ka, pa), (kb, pb) = key_of(la), key_of(lb)
    return (f"UNWIND $rows AS r MATCH (a:{ka} {{{pa}: r.nguon}}) MATCH (b:{kb} {{{pb}: r.dich}}) "
            f"MERGE (a)-[e:{etype}]->(b) SET e.cum_goc = r.cum_goc")


def plan():
    nodes = list(csv.DictReader(open(GRAPH / "nodes.csv", encoding="utf-8-sig")))
    label_of = {}
    by_label = defaultdict(list)
    for r in nodes:
        assert r["nhan"] in ALLOWED_LABELS, r["nhan"]      # nhan dua vao chuoi Cypher -> phai nam trong danh sach trang
        label_of[r["id"]] = r["nhan"]
        by_label[r["nhan"]].append({"id": r["id"], "nhan": r["nhan"], "ten": r["ten"], "doc_id": r["doc_id"] or None,
                                    "number": r["number"], "status": r["status"], "layer": r["layer"],
                                    "ord": int(r["order"]) if r["order"] else None, "text": r["text"]})
    by_edge = defaultdict(list)
    for e in csv.DictReader(open(GRAPH / "edges.csv", encoding="utf-8-sig")):
        assert e["loai"] in ALLOWED_TYPES, e["loai"]
        by_edge[(e["loai"], label_of[e["nguon"]], label_of[e["dich"]])].append(
            {"nguon": e["nguon"], "dich": e["dich"], "cum_goc": e["cum_goc"]})
    steps = [(c, None) for c in CONSTRAINTS]
    steps += [(node_query(l), rows) for l, rows in by_label.items()]
    steps += [(edge_query(t, a, b), rows) for (t, a, b), rows in by_edge.items()]
    return steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--wipe", action="store_true")
    a = ap.parse_args()
    steps = plan()
    if a.dry_run:
        for q, rows in steps:
            print(f"[{len(rows) if rows else 0:4d} dong] {q[:150]}")
        print(f"Tong: {len(steps)} cau lenh")
        return
    from dotenv import load_dotenv
    from neo4j import GraphDatabase
    load_dotenv(ROOT / ".env")
    drv = GraphDatabase.driver(os.environ["NEO4J_URI"], auth=(os.environ["NEO4J_USER"], os.environ["NEO4J_PASSWORD"]))
    with drv.session() as s:
        if a.wipe:
            s.run("MATCH (n) DETACH DELETE n")
        for q, rows in steps:
            if rows is None:
                s.run(q)
                continue
            for i in range(0, len(rows), BATCH):
                s.run(q, rows=rows[i:i + BATCH])
        n = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
        m = s.run("MATCH ()-[e]->() RETURN count(e) AS c").single()["c"]
    drv.close()
    print(f"Da nap: {n} nut, {m} canh")


if __name__ == "__main__":
    main()
