# -*- coding: utf-8 -*-
"""
graph_api.py - Giao dien truy van do thi DUNG CHUNG cho cac chuong sau (Ch.18 truy hoi lai, Ch.19 kiem tra trich dan).
Hai "backend" cung mot bo ham:
  NxGraph    : doc nodes.csv/edges.csv vao NetworkX (khong can Neo4j; dung cho test va thu nghiem nhanh)
  Neo4jGraph : truy van Neo4j bang Cypher (dung khi chay that, Chuong 12)
Moi ham tra ve kieu du lieu Python don gian (list/dict) de hai backend so sanh duoc voi nhau.
"""
import csv
from pathlib import Path

from app.core.config import get_settings

DONVI = {"Chuong", "Muc", "Dieu", "Khoan", "Diem"}


class NxGraph:
    def __init__(self, graph_dir=None):
        graph_dir = graph_dir or get_settings().data_dir / "graph"   # Pha A: path from Settings
        import networkx as nx
        self.G = nx.MultiDiGraph()
        for r in csv.DictReader(open(Path(graph_dir) / "nodes.csv", encoding="utf-8-sig")):
            self.G.add_node(r["id"], **r)
        for r in csv.DictReader(open(Path(graph_dir) / "edges.csv", encoding="utf-8-sig")):
            self.G.add_edge(r["nguon"], r["dich"], loai=r["loai"], cum_goc=r["cum_goc"])

    def _out(self, n, loai):
        return [v for _, v, e in self.G.out_edges(n, data=True) if e["loai"] == loai]

    def _in(self, n, loai):
        return [u for u, _, e in self.G.in_edges(n, data=True) if e["loai"] == loai]

    def get_unit(self, uid):
        a = self.G.nodes.get(uid)
        return None if a is None else {"id": uid, "nhan": a["nhan"], "ten": a["ten"], "text": a["text"]}

    def containing_doc(self, uid):
        """(doc_id, status) cua van ban chua don vi; None neu ma khong ton tai."""
        n = uid
        while n in self.G and self.G.nodes[n]["nhan"] != "VanBan":
            parents = self._out(n, "THUOC")
            if not parents:
                return None
            n = parents[0]
        return (n, self.G.nodes[n]["status"]) if n in self.G else None

    def refs(self, uid, direction="out", loai=("THAM_CHIEU",)):
        """Cac don vi ma uid dan chieu toi (out) hoac dan chieu toi uid (in), ke ca qua don vi con."""
        res = set()
        targets = {uid} | ({d for d in self.G if d.startswith(uid + ".")} if direction == "in" else set())
        for t in targets:
            for L in loai:
                res.update(self._out(t, L) if direction == "out" else self._in(t, L))
        return sorted(res)

    def neighbors(self, ids, loai=("THAM_CHIEU",), hops=1):
        """Mo rong tap don vi theo cac loai canh (ca hai chieu), toi da `hops` buoc."""
        frontier, seen = set(ids), set(ids)
        for _ in range(hops):
            nxt = set()
            for n in frontier:
                for L in loai:
                    nxt.update(self._out(n, L))
                    nxt.update(self._in(n, L))
            nxt -= seen
            seen |= nxt
            frontier = nxt
        return sorted(seen - set(ids))

    def siblings(self, uid):
        """(truoc, sau) theo KE_TIEP."""
        prev = self._in(uid, "KE_TIEP")
        nxt = self._out(uid, "KE_TIEP")
        return (prev[0] if prev else None, nxt[0] if nxt else None)

    def delegation_docs(self, uid, only_valid=True):
        """'Buoc an': don vi -UY_QUYEN-> co quan -BAN_HANH-> van ban -HUONG_DAN-> van ban chua don vi."""
        home = self.containing_doc(uid)
        if not home:
            return []
        out = []
        for cq in self._out(uid, "UY_QUYEN"):
            for vb in self._out(cq, "BAN_HANH"):
                if home[0] in self._out(vb, "HUONG_DAN"):
                    st = self.G.nodes[vb]["status"]
                    if not only_valid or st != "het_hieu_luc":
                        out.append((vb, st))
        return sorted(out)

    def mentions(self, concept_id, loai="DE_CAP"):
        return sorted(self._in(concept_id, loai))

    def check_citation(self, uid):
        """Kiem tra mot ma trich dan: ton tai? thuoc van ban nao, trang thai gi?"""
        d = self.containing_doc(uid)
        return {"id": uid, "ton_tai": d is not None, "van_ban": d[0] if d else None, "status": d[1] if d else None}


class Neo4jGraph:
    """Cung giao dien voi NxGraph nhung truy van Neo4j. CHUA duoc chay thu trong tai lieu (khong co Neo4j)."""

    def __init__(self, uri, user, password, database="neo4j"):
        from neo4j import GraphDatabase
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.db = database

    def _q(self, cypher, **params):
        records, _, _ = self.driver.execute_query(cypher, params, database_=self.db)
        return [r.data() for r in records]

    def close(self):
        self.driver.close()

    def get_unit(self, uid):
        r = self._q("MATCH (u:DonVi {id:$id}) RETURN u.id AS id, u.nhan AS nhan, u.ten AS ten, u.text AS text", id=uid)
        return r[0] if r else None

    def containing_doc(self, uid):
        r = self._q("MATCH (u:DonVi {id:$id})-[:THUOC*1..6]->(vb:VanBan) RETURN vb.doc_id AS d, vb.status AS s", id=uid)
        return (r[0]["d"], r[0]["s"]) if r else None

    def refs(self, uid, direction="out", loai=("THAM_CHIEU",)):
        if direction == "out":
            cy = "MATCH (u:DonVi {id:$id})-[e]->(v) WHERE type(e) IN $loai RETURN DISTINCT coalesce(v.id, v.doc_id) AS x"
        else:
            cy = ("MATCH (t:DonVi) WHERE t.id = $id OR t.id STARTS WITH $id + '.' "
                  "MATCH (s)-[e]->(t) WHERE type(e) IN $loai RETURN DISTINCT s.id AS x")
        return sorted(r["x"] for r in self._q(cy, id=uid, loai=list(loai)))

    def neighbors(self, ids, loai=("THAM_CHIEU",), hops=1):
        cy = (f"MATCH (a:DonVi) WHERE a.id IN $ids MATCH (a)-[e*1..{int(hops)}]-(b:DonVi) "
              "WHERE all(r IN e WHERE type(r) IN $loai) AND NOT b.id IN $ids RETURN DISTINCT b.id AS x")
        return sorted(r["x"] for r in self._q(cy, ids=list(ids), loai=list(loai)))

    def siblings(self, uid):
        p = self._q("MATCH (a:DonVi)-[:KE_TIEP]->(u:DonVi {id:$id}) RETURN a.id AS x", id=uid)
        n = self._q("MATCH (u:DonVi {id:$id})-[:KE_TIEP]->(b:DonVi) RETURN b.id AS x", id=uid)
        return (p[0]["x"] if p else None, n[0]["x"] if n else None)

    def delegation_docs(self, uid, only_valid=True):
        cy = ("MATCH (u:DonVi {id:$id})-[:THUOC*1..6]->(home:VanBan) "
              "MATCH (u)-[:UY_QUYEN]->(:CoQuan)-[:BAN_HANH]->(vb:VanBan)-[:HUONG_DAN]->(home) "
              "WHERE NOT $only OR vb.status <> 'het_hieu_luc' "
              "RETURN DISTINCT vb.doc_id AS d, vb.status AS s")
        return sorted((r["d"], r["s"]) for r in self._q(cy, id=uid, only=only_valid))

    def mentions(self, concept_id, loai="DE_CAP"):
        cy = f"MATCH (u:DonVi)-[:{loai}]->(k {{id:$id}}) RETURN DISTINCT u.id AS x"
        return sorted(r["x"] for r in self._q(cy, id=concept_id))

    def check_citation(self, uid):
        d = self.containing_doc(uid)
        return {"id": uid, "ton_tai": d is not None, "van_ban": d[0] if d else None, "status": d[1] if d else None}
