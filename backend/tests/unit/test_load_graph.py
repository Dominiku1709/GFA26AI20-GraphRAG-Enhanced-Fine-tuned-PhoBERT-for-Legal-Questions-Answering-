"""Graph loading plan (PRD 9.2): statements, whitelist and expected counts, without Neo4j."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from load_graph import plan  # noqa: E402

NODE_FIELDS = ["id", "nhan", "ten", "doc_id", "number", "status", "layer", "order", "text"]


def write_graph(tmp_path: Path, nodes: list[dict], edges: list[dict]) -> Path:
    for name, fields, rows in [
        ("nodes.csv", NODE_FIELDS, nodes),
        ("edges.csv", ["nguon", "dich", "loai", "cum_goc"], edges),
    ]:
        with (tmp_path / name).open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows([{f: r.get(f, "") for f in fields} for r in rows])
    return tmp_path


def node(uid: str, nhan: str, order: str = "") -> dict:
    return {"id": uid, "nhan": nhan, "ten": uid, "status": "con_hieu_luc", "order": order}


def test_plan_counts_and_statements(tmp_path: Path) -> None:
    graph = write_graph(
        tmp_path,
        [node("L91_2025", "VanBan"), node("L91_2025.D1", "Dieu", "1"), node("L91_2025.D1.K1", "Khoan", "2")],
        [
            {"nguon": "L91_2025.D1", "dich": "L91_2025", "loai": "THUOC"},
            {"nguon": "L91_2025.D1.K1", "dich": "L91_2025.D1", "loai": "THUOC"},
        ],
    )
    steps, nodes, edges = plan(graph)
    assert nodes == {"VanBan": 1, "Dieu": 1, "Khoan": 1}
    assert edges == {"THUOC": 2}
    queries = [q for q, _ in steps]
    assert sum(q.startswith("CREATE CONSTRAINT") for q in queries) == 5
    assert any("MERGE (n:VanBan {doc_id: r.id})" in q for q in queries)
    assert any("MERGE (n:DonVi {id: r.id}) SET n:Dieu" in q for q in queries)
    dieu = next(rows for q, rows in steps if "SET n:Dieu" in q)
    assert dieu == [{"id": "L91_2025.D1", "nhan": "Dieu", "ten": "L91_2025.D1", "doc_id": None, "number": "",
                     "status": "con_hieu_luc", "layer": "", "ord": 1, "text": ""}]  # fmt: skip


@pytest.mark.parametrize(
    ("nodes", "edges", "message"),
    [
        ([node("x", "Dieu}) DETACH DELETE n //")], [], "nhãn không hợp lệ"),
        ([node("a", "Dieu"), node("b", "Dieu")], [{"nguon": "a", "dich": "b", "loai": "XOA"}], "loại cạnh"),
    ],
)
def test_plan_rejects_labels_outside_whitelist(tmp_path: Path, nodes: list, edges: list, message: str) -> None:
    with pytest.raises(ValueError, match=message):  # labels and types are put into Cypher strings
        plan(write_graph(tmp_path, nodes, edges))
