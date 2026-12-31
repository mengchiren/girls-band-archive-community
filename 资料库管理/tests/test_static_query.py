"""静态查询层 staticQuery.js 与本机 SQLite / Python context 的等价验证。"""
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app"), str(BASE / "tests")]
from adapters.files.media import DIRECTORY, MediaFiles
from adapters.stores.sqlite import SQLiteIndex
from application.catalog.use_case import Catalog
from application.catalog.model import context
from context_cases import P7_CONTEXT_CASES
from test_evidence_scope import EVIDENCE_CASES, PERSON, evidence_fixture


def build_bundle_and_queries():
    index = SQLiteIndex(BASE / "var/index.sqlite3")
    catalog = Catalog(source=None, index=index)
    with closing(index.connect()) as con:
        lib = json.loads(con.execute("SELECT val FROM meta WHERE key='library'").fetchone()[0])
        headings = {r[0]: r[1] for r in con.execute("SELECT id, heading FROM documents")}
        grouped = defaultdict(list)
        for doc, anchor, text in con.execute("SELECT doc, anchor, text FROM paragraphs ORDER BY rowid"):
            grouped[doc].append([anchor, text])
        pages = {}
        for doc_id, title, path, html in con.execute("SELECT id,title,path,html FROM documents"):
            back = con.execute(
                "SELECT DISTINCT d.id,d.title FROM documents d JOIN links l ON l.doc=d.id "
                "WHERE l.target=? AND l.doc!=? ORDER BY d.title", (doc_id, doc_id)).fetchall()
            pages[doc_id] = {
                "id": doc_id, "title": title, "path": path, "html": html,
                "backlinks": [{"id": b[0], "title": b[1]} for b in back],
            }
        refs = [{"doc": r[0], "title": r[1], "url": r[2], "link": r[3]}
                for r in con.execute("SELECT DISTINCT doc,title,url,link FROM refs")]

    media = MediaFiles(BASE.parent / DIRECTORY)
    bundle = {
        "library": lib,
        "pages": pages,
        "refs": refs,
        "search": {k: {"heading": headings[k], "blocks": grouped[k]} for k in pages},
        "portraits": media.portraits(),
        "music": media.music(),
    }

    cases = []
    py_checks = []

    search_cases = []
    queries = ["", " ", "春日影", "祥子 钢琴", "ふわふわ時間", "Oblivionis", "バンド", "星", "楽奈",
               "CRYCHIC MyGO", "不存在的关键词zzzzz", "　轻音　", "ß", "ς", "a b c"]
    folders = ["", "BanG Dream!", "01_轻音少女", "04_哭泣少女乐队_GBC", "05_孤独摇滚_BTR"]
    for q in queries:
        for folder in folders:
            search_cases.append(dict(q=q, folder=folder, category="", limit=30, offset=0))
    for folder in folders:
        for category in ["角色", "剧情详解", "世界观"]:
            search_cases.append(dict(q="乐", folder=folder, category=category, limit=24, offset=24))
            search_cases.append(dict(q="", folder=folder, category=category, limit=1, offset=0))
    for limit, offset in [(1, 0), (1, 5), (100, 0), (100, 500), (7, 99999), (30, 3)]:
        search_cases.append(dict(q="的", folder="", category="", limit=limit, offset=offset))
    for bad in [dict(q=" ".join(["词"] * 17)), dict(q="a" * 257), dict(q="", limit=0),
                dict(q="", limit=101), dict(q="", offset=-1)]:
        search_cases.append(bad)

    for params in search_cases:
        full = {"q": "", "folder": "", "category": "", "limit": 30, "offset": 0, **params}
        cases.append({"kind": "search", "params": full})
        try:
            py_checks.append({"ok": True, "value": catalog.search(**full)})
        except ValueError as exc:
            py_checks.append({"ok": False, "error": str(exc)})

    ctx_cases = []
    for name, unit, at, mode, _, _ in P7_CONTEXT_CASES:
        for extra in [{}, {"kind": "all"}, {"kind": "interpretation"}, {"kind": "hypothesis"},
                      {"mode": "reader", "kind": "all"}, {"review": "text_checked"},
                      {"review": "primary_checked"}, {"evidence": "official"},
                      {"evidence": "interview"}, {"evidence": "internal"},
                      {"at": at} if at else {}]:
            p = dict(person=name, unit=unit, mode=mode, kind="fact", medium="", review="", at="", evidence="")
            p.update(extra)
            if at and "at" not in extra and extra.get("mode") != "reader":
                pass
            ctx_cases.append(p)

    rng = random.Random(20261229)
    units = lib["units"]
    people = [e for e in lib["entities"] if "-CHAR-" in e["id"]]
    for _ in range(300):
        u = rng.choice(units)
        w_prefix = u["id"].split("-")[0]
        ps = [p for p in people if p["id"].startswith(w_prefix + "-")]
        person = rng.choice(ps)["name"] if rng.random() < 0.5 else rng.choice(ps)["id"]
        u_choice = u["id"] if rng.random() < 0.7 else f"{u['work']}"
        base_p = dict(person=person, unit=u_choice, mode=rng.choice(["perspective", "reader"]),
                      kind=rng.choice(["fact", "all", "interpretation", "hypothesis"]),
                      medium="", review=rng.choice(["", "", "primary_checked", "text_checked"]),
                      at="", evidence=rng.choice(["", "", "official", "interview", "internal"]))
        ctx_cases.append(dict(base_p))
        if rng.random() < 0.35:
            try:
                scenes = catalog.context(**base_p)["scene_ids"]
            except ValueError:
                scenes = []
            at_pick = rng.choice(scenes) if scenes and rng.random() < 0.8 else "BD-EVT-999999"
            ctx_cases.append({**base_p, "at": at_pick})
    for bad in [dict(person="不存在的名字", unit=units[0]["id"]),
                dict(person=people[0]["id"], unit="BAD/999"),
                dict(person=people[0]["id"], unit=units[0]["id"], mode="bad"),
                dict(person=people[0]["id"], unit=units[0]["id"], kind="bad"),
                dict(person=people[0]["id"], unit=units[0]["id"], review="bad"),
                dict(person=people[0]["id"], unit=units[0]["id"], evidence="bad")]:
        p = dict(person="", unit="", mode="perspective", kind="fact", medium="", review="", at="", evidence="")
        p.update(bad)
        ctx_cases.append(p)

    for full in ctx_cases:
        cases.append({"kind": "context", "params": full})
        try:
            py_checks.append({"ok": True, "value": catalog.context(**full)})
        except ValueError as exc:
            py_checks.append({"ok": False, "error": str(exc)})

    for doc_id in list(pages.keys())[::17]:
        cases.append({"kind": "doc", "id": doc_id})
        py_checks.append({"ok": True, "value": index.document(doc_id)})

    for path in ["library", "portraits", "music", "references"]:
        cases.append({"kind": "passthrough", "path": path})
        if path == "library":
            py_checks.append({"ok": True, "value": lib})
        elif path == "portraits":
            py_checks.append({"ok": True, "value": media.portraits()})
        elif path == "music":
            py_checks.append({"ok": True, "value": media.music()})
        else:
            py_checks.append({"ok": True, "value": refs})

    return bundle, cases, py_checks


class StaticQueryEquivalenceTests(unittest.TestCase):
    def run_static(self, bundle, cases):
        runner = BASE / "web/tests/static_query_runner.mjs"
        module = BASE / "web/src/staticQuery.js"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bp, cp, op = tmp / "bundle.json", tmp / "cases.json", tmp / "out.json"
            bp.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
            cp.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(
                ["node", str(runner), str(bp), str(cp), str(op), str(module)],
                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(op.read_text(encoding="utf-8"))

    def test_external_source_scope_matches_python(self):
        lib = evidence_fixture()
        cases = [{"kind": "context", "params": {"person": PERSON, **params}}
                 for params, _ in EVIDENCE_CASES]
        rows = self.run_static({"library": lib}, cases)
        self.assertEqual(len(rows), len(EVIDENCE_CASES))
        for row, (params, expected) in zip(rows, EVIDENCE_CASES):
            with self.subTest(params=params):
                self.assertEqual(row, {"ok": True, "value": context(lib, PERSON, **params)})
                self.assertEqual({i["id"]: [s["id"] for s in i["sources"]] for i in row["value"]["items"]},
                                 expected)

    def test_matches_python_backend(self):
        bundle, cases, py_checks = build_bundle_and_queries()
        js_results = self.run_static(bundle, cases)

        self.assertEqual(len(js_results), len(py_checks))
        mismatches = []
        for i, (js, py, case) in enumerate(zip(js_results, py_checks, cases)):
            if js != py:
                # Python tuples may serialize from different container types; compare JSON-normalized.
                if json.loads(json.dumps(py, ensure_ascii=False)) == js:
                    continue
                mismatches.append((i, case, py, js))
        if mismatches:
            i, case, py, js = mismatches[0]
            detail = f"total mismatches: {len(mismatches)}/{len(cases)}, first #{i}: {case}\n"
            detail += f"py ok={py.get('ok')} js ok={js.get('ok')}\n"
            if py.get("ok") and js.get("ok"):
                pv, jv = py["value"], js["value"]
                if isinstance(pv, dict) and isinstance(jv, dict):
                    for k in list(pv.keys()) + [k for k in jv if k not in pv]:
                        if pv.get(k) != jv.get(k):
                            detail += f"key {k}: py_len={len(pv[k]) if hasattr(pv.get(k),'__len__') else '-'} js_len={len(jv.get(k)) if hasattr(jv.get(k),'__len__') else '-'}\n"
                            if isinstance(pv[k], list) and isinstance(jv[k], list) and pv[k] and jv[k]:
                                for idx_a, (ea, eb) in enumerate(zip(pv[k], jv[k])):
                                    if ea != eb:
                                        detail += f"  first item diff at {idx_a}:\n   py={repr(ea)[:600]}\n   js={repr(eb)[:600]}\n"
                                        break
                            else:
                                detail += f"  py={repr(pv[k])[:300]}\n  js={repr(jv[k])[:300]}\n"
                            break
                else:
                    detail += f"py={repr(pv)[:500]} js={repr(jv)[:500]}\n"
            else:
                detail += f"py_err={py.get('error')} js_err={js.get('error')}\n"
            self.fail(detail)


if __name__ == "__main__":
    unittest.main()
