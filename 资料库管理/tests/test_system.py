"""端到端检查。增删、移动及故障注入全部在独立临时目录进行。"""
import json
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE),str(BASE/"app")]
from application.catalog.use_case import Catalog
from application.catalog.model import context,register
from adapters.files.source import Files, LEGACY
from adapters.stores.sqlite import SQLiteIndex
from adapters.api.web import create_api
from tools.check_catalog import ROOTS
from context_cases import P7_CONTEXT_CASES


def make(base):
    return Catalog(Files(base),SQLiteIndex(base/"var/index.sqlite3"))


class IndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        top = Path(cls.tmp.name)
        base = top/"资料库管理"
        for name in ROOTS:
            shutil.copytree(BASE.parent/name, top/name)
        shutil.copytree(BASE/"catalog",base/"catalog")
        cls.cat=make(base)
        cls.cat.build()
        cls.root=top
        cls.registry = cls.cat.source.registry()

    def test_rebuild(self):
        cat = self.cat
        stats=cat.build()
        self.assertEqual(self.registry,cat.source.registry())
        self.assertFalse(any(cat.diff().values()))
        with closing(sqlite3.connect(cat.index.path)) as con:
            actual=dict(con.execute("SELECT path,id FROM documents"))
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertFalse(con.execute("PRAGMA foreign_key_check").fetchall())
            self.assertEqual(set(actual),set(cat.source.scan()))
            self.assertEqual(actual,{r["path"]:r["id"] for r in self.registry["documents"]})
        self.assertEqual(len(actual),stats["documents"])

    def test_updates_and_failure(self):
        cat=self.cat
        src="00_跨作品关联/移动试验.md"
        dest="00_跨作品关联/已重命名.md"
        p=self.root/src
        p.write_text("# 测试\n\n独立增量XYZ","utf8")
        self.assertEqual(cat.diff()["added"],[src])
        cat.build()
        doc=cat.search("独立增量XYZ")["items"][0]
        p.write_text("# 测试\n\n改写完成XYZ","utf8")
        self.assertEqual(cat.diff()["edited"],[src])
        before=cat.index.path.read_bytes()
        registry=cat.source.manifest.read_bytes()
        with patch.object(cat.source,"commit",side_effect=OSError("写入失败")):
            with self.assertRaises(OSError):
                cat.build()
        self.assertEqual(before,cat.index.path.read_bytes())
        self.assertEqual(registry,cat.source.manifest.read_bytes())
        cat.build()
        self.assertEqual(cat.search("改写完成XYZ")["items"][0]["id"],doc["id"])
        self.assertFalse(cat.search("独立增量XYZ")["items"])
        p.rename(self.root/dest)
        self.assertEqual(cat.diff()["candidates"],[dict(old=src,new=dest)])
        with self.assertRaisesRegex(ValueError,"消失"):
            cat.build()
        cat.build(moves=[(src,dest)])
        self.assertEqual(cat.index.document(doc["id"])["path"],dest)
        (self.root/dest).unlink()
        self.assertEqual(cat.diff()["removed"],[dest])
        with self.assertRaisesRegex(ValueError,"消失"):
            cat.build()
        cat.build(retire=[doc["id"]])
        self.assertFalse(cat.search("改写完成XYZ")["items"])
        registry=cat.source.registry()
        self.assertEqual(registry["retired"][-1]["id"],doc["id"])
        p.write_text("# 测试\n\n新文档XYZ","utf8")
        with self.assertRaisesRegex(ValueError,"旧路径"):
            cat.build()
        p.unlink()
        self.assertFalse(any(cat.diff().values()))

    def test_expansion_import_and_rejection(self):
        with tempfile.TemporaryDirectory() as sandbox:
            top = Path(sandbox)
            for name in ROOTS:
                shutil.copytree(self.root/name, top/name)
            base = top/"资料库管理"
            shutil.copytree(self.cat.source.catalog, base/"catalog")
            cat = make(base)
            path = "01_轻音少女/P7_导入试验.md"
            (top/path).write_text("# 资料\n\n## 试读\n\n平泽唯参加入库试验。\n", "utf-8")
            new_main = "01_轻音少女/P7_人物档.md"
            (top/new_main).write_text("# 资料核验员\n", "utf-8")
            fragment = base/"catalog/expansions/test.json"
            fragment.parent.mkdir(exist_ok=True)
            doc = dict(id="DOC-029999", path=path, role="episode", stage="reviewed",
                       works=["KON-WORK-0999"], subjects=["KON-CHAR-0001"])
            main = dict(id="DOC-029998", path=new_main, role="main", stage="draft",
                        works=["KON-WORK-0999"], subjects=["KON-CHAR-0999"])
            data = {
                "works": [dict(id="KON-WORK-0999", title="导入试验", medium="manga", track="KON-TEST", track_order=10)],
                "entities": [dict(id="KON-CHAR-0999",name="资料核验员")],
                "documents": [doc, main],
                "sources": [dict(id="SRC-099999", kind="internal", doc=doc["id"], heading="试读", cue="参加入库试验")],
                "units": [dict(id="KON-UNIT-0999", work="KON-WORK-0999", seq=1, label="试读", source="SRC-099999")],
                "events": [dict(id="KON-EVT-0999", name="导入试验", unit="KON-UNIT-0999", review="text_checked",
                                participants=[dict(person="KON-CHAR-0001",role="present")], sources=["SRC-099999"])],
                "claims": [dict(id="KON-CLAIM-0999", subject="KON-CHAR-0001", kind="fact", text="平泽唯参加入库试验。",
                                event="KON-EVT-0999", revealed_in="KON-UNIT-0999", sources=["SRC-099999"], review="text_checked")],
                "knowledge": [dict(person="KON-CHAR-0001", claim="KON-CLAIM-0999", at="KON-EVT-0999", revealed_in="KON-UNIT-0999",
                                   state="knows", via="seen", sources=["SRC-099999"], review="text_checked")],
                "issues": [dict(id="ISS-099999", target="KON-EVT-0999", status="open", note="试验待核")],
            }

            def save(payload):
                fragment.write_text(json.dumps(payload, ensure_ascii=False), "utf-8")

            save(data)
            self.assertTrue(cat.diff()["metadata_changed"])
            cat.build()
            self.assertFalse(any(cat.diff().values()))
            self.assertEqual(cat.index.document(doc["id"])["path"], path)
            self.assertIn("expansions/test.json", cat.source.registry()["catalog"])
            rows = cat.index.library()
            result = context(rows, "平泽唯", "导入试验/1", medium="manga")
            self.assertEqual(result["unit"], "KON-UNIT-0999")
            self.assertEqual([r["id"] for r in result["items"]], ["KON-CLAIM-0999"])
            self.assertEqual(cat.index.document(main["id"])["title"], "资料核验员")
            self.assertNotIn("KON-CLAIM-0999", {r["id"] for r in context(rows,"平泽唯","kon/1")["items"]})
            before = cat.source.registry()
            published = cat.index.path.read_bytes()
            for bad, reason in [
                ({"documents":[doc, doc]}, "重复编号"),
                ({"documents":[dict(doc,id="DOC-009999")]}, "已登记路径"),
                ({"documents":[dict(doc,path="01_轻音少女/查无此文.md")]}, "路径"),
                ({"units":[dict(data["units"][0],work="KON-WORK-0998")]}, "未登记"),
                ({"entities":[dict(id="KON-CHAR-0001",name="重复人物")]}, "重复编号"),
                ({"sources":[dict(id="SRC-099999",kind="official",url="https://example.test/")]}, "locator"),
            ]:
                with self.subTest(bad=bad):
                    save({**data, **bad})
                    self.assertTrue(cat.diff()["metadata_changed"])
                    with self.assertRaisesRegex(ValueError, reason):
                        cat.build()
                    self.assertEqual(cat.source.registry(), before)
                    self.assertEqual(cat.index.path.read_bytes(), published)
            save(data)
            moved = "01_轻音少女/P7_试验改名.md"
            (top/path).rename(top/moved)
            cat.build(moves=[(path,moved)])
            self.assertEqual(cat.index.document(doc["id"])["path"], moved)
            registry = cat.source.registry()
            self.assertEqual(registry["moved"][path], doc["id"])
            cat.build(moves=[(path,moved)])
            self.assertEqual(cat.source.registry(), registry)
            fragment.unlink()
            self.assertTrue(cat.diff()["metadata_changed"])


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat=make(BASE)
        cls.lib=cls.cat.index.library()

    def test_library(self):
        data=self.lib
        self.assertEqual(len(data["documents"]),len(self.cat.source.scan()))
        self.assertFalse(self.cat.index.meta("broken"))
        self.assertFalse(any(self.cat.diff().values()))
        mains=[p["main"] for p in data["entities"] if "-CHAR-" in p["id"]]
        self.assertNotIn("",mains)
        self.assertEqual(len(set(mains)),len(mains))
        for w, episodes in (("BD-WORK-0001",13),("BD-WORK-0002",13),("BTR-WORK-0001",12)):
            units=[u for u in data["units"] if u["work"]==w]
            self.assertEqual(sorted(u["seq"] for u in units),list(range(1,episodes+1)))
            for u in units:
                for group,field in [("events","unit"),("claims","revealed_in"),("knowledge","revealed_in")]:
                    self.assertTrue(any(r[field]==u["id"] for r in data[group]),(u,group))

    def test_search(self):
        self.assertIn('href="#/doc/DOC-000013"',self.cat.index.document("DOC-000334")["html"])
        for q in ("丰川祥子","豊川 祥子","豊川祥子","Oblivionis","Ｏｂｌｉｖｉｏｎｉｓ"):
            self.assertEqual(self.cat.search(q,limit=1)["items"][0]["id"],"DOC-000001")
        self.assertTrue(self.cat.search("《春日影》 祥子","02_MyGO!!!!!","剧情详解")["total"])
        hit=self.cat.search("台上的爽世看清了祥子离开的样子")["items"][0]
        self.assertEqual(hit["id"],"DOC-000004")
        self.assertIn('id="'+hit["link"].split("/")[-1]+'"',self.cat.index.document(hit["id"])["html"])
        bocchi=next(p for p in self.lib["entities"] if p["id"]=="BTR-CHAR-0001")
        for alias in ("后藤一里","後藤 ひとり","ぼっちちゃん","guitarhero"):
            with self.subTest(alias=alias):
                hit=self.cat.search(alias,"05_孤独摇滚_BTR",limit=1)["items"][0]
                self.assertEqual(hit["id"],bocchi["main"])

    def test_btr_numbering_and_works(self):
        docs={d["id"]:d for d in self.lib["documents"]}
        for episode in range(1,13):
            doc=docs[f"DOC-{10000+episode:06d}"]
            self.assertTrue(doc["path"].endswith(f"/{episode:02d}_第{episode:02d}话.md"))
            self.assertEqual(doc["works"],["BTR-WORK-0001"])
        self.assertIn("广井菊里",docs["DOC-011004"]["path"])
        self.assertEqual(docs["DOC-012002"]["works"],["BTR-WORK-0004"])
        people = {p["id"]:p for p in self.lib["entities"] if p["id"].startswith("BTR-CHAR-")}
        self.assertEqual(len(people),43)
        self.assertNotIn("BTR-WORK-0001", docs[people["BTR-CHAR-0016"]["main"]]["works"])
        issues = {i["id"]:i for i in self.lib["issues"]}
        self.assertFalse(issues["ISS-010001"]["target"].startswith("BTR-"))
        self.assertEqual(issues["ISS-011001"]["target"],"BTR-EVT-0005")
        raw=json.loads((BASE/"catalog/btr_people.json").read_text("utf-8-sig"))
        self.assertEqual(len(raw["issues"]),19)
        for issue in raw["issues"]:
            issue_id=f"ISS-{12000+int(issue['target'].split('-')[-1]):06d}"
            self.assertEqual(issues[issue_id]["target"],issue["target"])
            self.assertEqual(issues[issue_id]["note"],issue["note"])
            self.assertEqual(issues[issue_id]["status"],issue["status"])
        self.assertTrue(all(name in self.cat.source.registry()["catalog"] for name in
                        ("btr_tv.json","btr_manga.json","btr_people.json","btr_films.json")))

    def test_btr_media_and_cutoff(self):
        def query(person, unit, **criteria):
            return context(self.lib, person, unit, **criteria)

        def facts(unit, person="后藤一里", **criteria):
            return {r["id"] for r in query(person,unit,**criteria)["items"]}

        self.assertNotIn("BTR-CLAIM-0065",facts("btr/7"))
        self.assertIn("BTR-CLAIM-0065",facts("孤独摇滚！电视动画第1季/8"))
        self.assertNotIn("BTR-CLAIM-0065",facts("btr/8","山田凉"))
        self.assertNotIn("BTR-CLAIM-0065",facts("btr/8",at="BTR-EVT-0041"))
        self.assertEqual(query("后藤一里","btr-manga/v1")["unit"],"BTR-UNIT-1001")
        self.assertEqual(query("后藤一里","btr-manga/seq10")["unit"],"BTR-UNIT-1001")
        self.assertNotIn("BTR-CLAIM-1003",facts("btr-manga/v1"))
        self.assertIn("BTR-CLAIM-1003",facts("btr-manga/v2"))
        self.assertIn("BTR-CLAIM-1104",facts("btr-spin/v5","广井菊理"))
        self.assertIn("BTR-CLAIM-2001",facts("btr-re/1"))
        self.assertNotIn("BTR-CLAIM-2004",facts("btr-rere/1"))
        self.assertIn("BTR-CLAIM-2004",facts("btr-rere/2"))
        self.assertNotIn("BTR-CLAIM-2004",facts("btr/12"))
        self.assertNotIn("BTR-CLAIM-1003",facts("btr/12"))
        self.assertNotIn("BTR-CLAIM-0065",facts("btr-re/2"))
        with self.assertRaisesRegex(ValueError,"媒介"):
            facts("btr/8",medium="manga")
        with self.assertRaisesRegex(ValueError,"故事时点"):
            facts("btr/12",at="BTR-EVT-2004")
        with self.assertRaisesRegex(ValueError,"截止单元"):
            facts("btr-manga")
        with self.assertRaisesRegex(ValueError,"主档"):
            facts("btr/1","ギターヒーロー")

    def test_visibility(self):
        def get(person, **criteria):
            return {r["id"] for r in context(self.lib,person,"BD-UNIT-0001",**criteria)["items"]}
        self.assertIn("BD-CLAIM-0001",get("BD-CHAR-0005",at="BD-EVT-0001"))
        self.assertNotIn("BD-CLAIM-0001",get("BD-CHAR-0008",at="BD-EVT-0001"))
        self.assertNotIn("BD-CLAIM-0003",get("BD-CHAR-0008",at="BD-EVT-0001"))
        self.assertIn("BD-CLAIM-0003",get("BD-CHAR-0008",at="BD-EVT-0002"))
        self.assertNotIn("BD-CLAIM-0002",get("BD-CHAR-0008",at="BD-EVT-0002"))
        self.assertNotIn("BD-CLAIM-0005",get("丰川祥子",mode="reader"))
        for future_alias in ("三角初音","Doloris","Oblivionis"):
            with self.assertRaises(ValueError):
                get(future_alias)
        self.assertNotIn("BD-CLAIM-0006",get("BD-CHAR-0005",mode="reader"))
        self.assertIn("BD-CLAIM-0006",get("BD-CHAR-0005",mode="reader",kind="interpretation"))
        self.assertFalse(get("BD-CHAR-0001",review="primary_checked"))
        self.assertFalse(get("BD-CHAR-0005",evidence="original"))
        with self.assertRaises(ValueError):
            get("BD-CHAR-0005",medium="game")
        with self.assertRaises(ValueError):
            get("BD-CHAR-0005",at="BD-EVT-0003")
        with self.assertRaises(ValueError):
            get("校长")
        self.assertIn("BD-CLAIM-0803",{r["id"] for r in context(self.lib,"BD-CHAR-0005","BD-UNIT-0803",
                                                              medium="game")["items"]})
        self.assertNotIn("BD-CLAIM-0803",get("BD-CHAR-0005"))

    def test_api(self):
        from fastapi.testclient import TestClient
        client=TestClient(create_api(self.cat, BASE/"web",{v:BASE.parent/k for k,v in LEGACY.items()}))
        self.assertEqual(client.get("/api/doc/DOC-000001").json()["title"],"丰川祥子")
        self.assertEqual(client.get("/api/doc/none").status_code,404)
        self.assertEqual(client.get("/api/context").status_code,422)
        self.assertEqual(client.get("/api/search?limit=0").status_code,422)
        self.assertEqual(client.post("/api/context").status_code,405)
        self.assertEqual(client.get("/api/library",headers={"host":"other.invalid"}).status_code,400)
        self.assertEqual(client.get("/catalog/people.json").status_code,404)
        self.assertEqual(client.get("/api/context",params=dict(person="丰川祥子",unit="BD-UNIT-0001")).status_code,200)
        notes=client.get("/api/context",params=dict(person="汐见萤",unit="notes-family/20")).json()
        self.assertIn("BD-EVT-5220",notes["scene_ids"])
        self.assertNotIn("BD-EVT-5103",notes["scene_ids"])
        early=client.get("/api/context",params=dict(person="伊地知虹夏",unit="btr/8",at="BTR-EVT-0040")).json()
        self.assertIn("BTR-EVT-0042",early["scene_ids"])
        self.assertNotIn("BTR-EVT-0043",early["scene_ids"])

    def test_expanded_writing_examples(self):
        evidence={s["id"]:s for s in self.lib["sources"]}
        external_links={s["link"] for s in evidence.values() if s.get("visible_from") and s.get("locator")}
        for person, unit, at, mode, included, excluded in P7_CONTEXT_CASES:
            with self.subTest(person=person,unit=unit,at=at,mode=mode):
                result=context(self.lib,person,unit,at=at,mode=mode)
                ids={r["id"] for r in result["items"]}
                self.assertTrue(included <= ids, included - ids)
                self.assertFalse(excluded & ids)
                for item in result["items"]:
                    for src in item["sources"]:
                        if src["kind"]!="internal":
                            self.assertTrue(evidence[src["id"]].get("visible_from"))
                            self.assertTrue(evidence[src["id"]].get("locator"))
                    self.assertTrue(all(url.startswith("#/doc/") or url in external_links
                                        for url in item["knowledge_links"]))
        for mode in ("perspective","reader"):
            with self.assertRaisesRegex(ValueError,"故事时点"):
                context(self.lib,"汐见萤","notes-family/20",at="BD-EVT-5103",mode=mode)
        external=context(self.lib,"丰川祥子","ave-film",mode="reader",evidence="interview")
        self.assertFalse(external["items"])

    def test_expanded_people_search(self):
        people={p["id"]:p for p in self.lib["entities"]}
        expanded_charts=[]
        for path in (BASE/"catalog/expansions").glob("*.json"):
            fragment=json.loads(path.read_text("utf-8-sig"))
            expanded_charts.extend(doc for doc in fragment.get("documents",[])
                                   if doc["role"]=="main" and "-CHAR-" in doc["subjects"][0])
        self.assertGreaterEqual(len(expanded_charts),15)
        for document in expanded_charts:
            person=people[document["subjects"][0]]
            self.assertEqual(person["main"],document["id"])
            self.assertEqual(self.cat.index.document(document["id"])["path"],document["path"])
            folder=document["path"].split("/")[0]
            for name in [person["name"],*person["aliases"][:1]]:
                with self.subTest(person=person["id"],name=name):
                    ids={row["id"] for row in self.cat.search(name,folder,limit=100)["items"]}
                    self.assertIn(document["id"],ids)

    def test_all_cutoffs(self):
        d=self.lib
        works={w["id"]:w for w in d["works"]}
        for world, amount, people, exercised in (
            ("BD",26,range(1,11),{"BD-WORK-0001","BD-WORK-0002"}),
            ("BTR",12,range(1,8),{"BTR-WORK-0001"}),
        ):
            sequence=sorted([u for u in d["units"] if works[u["work"]]["track"]==f"{world}-TV"],
                            key=lambda u:(works[u["work"]]["track_order"],u["seq"]))
            self.assertEqual(sum(u["work"] in exercised for u in sequence),amount)
            self.assert_all_cutoffs(d,sequence,world,people,exercised)

    def assert_all_cutoffs(self,d,sequence,world,people,exercised):
        evidence={s["id"]:s for s in d["sources"]}
        checked=0
        for i,unit in enumerate(sequence):
            if unit["work"] not in exercised:
                continue
            visible={u["id"] for u in sequence[:i+1]}
            allowed_sections={evidence[u["source"]]["section_link"] for u in sequence[:i+1]
                              if evidence[u["source"]]["kind"]=="internal"}
            allowed_sources={s["id"] for s in d["sources"] if (
                s.get("section_link") in allowed_sections if s["kind"]=="internal"
                else s.get("visible_from") in visible and bool(s.get("locator"))
            )}
            links={evidence[s]["link"] for s in allowed_sources}
            for n in people:
                who=f"{world}-CHAR-{n:04}"
                entitled={k["claim"] for k in d["knowledge"] if k["person"]==who
                          and k["revealed_in"] in visible and k["state"]=="knows"}
                for mode in ("reader","perspective"):
                    result=context(d,who,unit["id"],mode=mode)
                    for item in result["items"]:
                        self.assertEqual(item["kind"],"fact")
                        self.assertIn(item["unit"],visible)
                        self.assertIn(item["link"],links)
                        self.assertTrue(set(item["knowledge_links"])<=links)
                        self.assertTrue({s["id"] for s in item["sources"]}<=allowed_sources)
                        if any(s["kind"]=="internal" for s in item["sources"]):
                            self.assertEqual(item["sources"][0]["kind"],"internal")
                        if mode=="perspective":
                            self.assertIn(item["id"],entitled)
                        if world=="BD" and checked<22:
                            self.assertNotIn("初音",item["text"])
            checked+=1

    def test_island_and_retelling(self):
        def facts(unit,at="",mode="perspective"):
            data=context(self.lib,"丰川祥子",unit,mode=mode,at=at)
            return {i["id"]:i["text"] for i in data["items"]}
        self.assertNotIn("BD-CLAIM-0280",facts("BD-UNIT-0119"))
        self.assertIn("BD-CLAIM-0280",facts("BD-UNIT-0120","BD-EVT-0259"))
        self.assertNotIn("向睦",facts("BD-UNIT-0105","BD-EVT-0126")["BD-CLAIM-0137"])
        self.assertNotIn("乐奈",facts("BD-UNIT-0118","BD-EVT-0246")["BD-CLAIM-0264"])

    def test_moved_alias_cannot_redirect_another_document(self):
        base={"version":"1.0","highest":2,"retired":[],"documents":[
            dict(id="DOC-000001",path="a",sha256="1"),dict(id="DOC-000002",path="b",sha256="2")],"moved":{}}
        moved=register(base,{"c":"1","b":"2"},[("a","c")])
        with self.assertRaisesRegex(ValueError,"旧路径"):
            register(moved,{"c":"1","a":"2"},[("b","a")])
        back=register(moved,{"a":"1","b":"2"},[("c","a")])
        self.assertEqual(back["moved"],{"c":"DOC-000001"})
        with self.assertRaisesRegex(ValueError,"预留段"):
            register(base,{"a":"1","b":"2","d":"3"},declared=[dict(id="DOC-009999",path="d")])

    def test_evidence_points_to_text(self):
        from lxml import html
        pages={}
        for s in self.lib["sources"]:
            if s["kind"] != "internal":
                self.assertTrue(s["locator"].strip())
                self.assertEqual(s["link"],s["url"])
                continue
            doc=s["doc"]
            if doc not in pages:
                pages[doc]=html.fromstring(self.cat.index.document(doc)["html"])
            node=pages[doc].get_element_by_id(s["link"].split("/")[-1])
            while node.tag=="span":
                node=node.getnext()
            self.assertEqual(node.get("id"),s["paragraph"])
            self.assertIn(" ".join(s["cue"].split())," ".join(node.text_content().split()))


if __name__=="__main__":
    unittest.main(verbosity=2)
