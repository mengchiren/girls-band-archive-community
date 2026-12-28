"""独立检查 P1 数据规则。所有反例只修改内存中的拷贝。"""
from copy import deepcopy
import unittest

from check_catalog import SAMPLE, load_json, locate, validate


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_json(SAMPLE)
        validate(cls.data)

    def test_one_sakiko(self):
        people = [p for p in self.data["entities"] if "Oblivionis" in p.get("aliases", [])]
        self.assertEqual([p["name"] for p in people], ["丰川祥子"])
        docs = [d for d in self.data["documents"] if people[0]["id"] in d.get("subjects", [])]
        self.assertCountEqual([d["role"] for d in docs], ["main", "season", "season"])

    def test_same_song_different_roles(self):
        shows = [e for e in self.data["events"] if "BD-SONG-0001" in e.get("songs", [])]
        self.assertEqual(len(shows), 3)
        units = {u["id"]: u for u in self.data["units"]}
        sevens = {units[e["unit"]]["work"]: e for e in shows if units[e["unit"]]["seq"] == 7}
        roles = {w: [p["role"] for p in e["participants"] if p["person"] == "BD-CHAR-0001"]
                 for w, e in sevens.items()}
        self.assertEqual(roles, {"BD-WORK-0001": ["audience"], "BD-WORK-0002": ["performer"]})

    def test_call_does_not_imply_witness(self):
        records = {k["claim"]: k["state"] for k in self.data["knowledge"]
                   if k["person"] == "BD-CHAR-0008"}
        self.assertEqual(records["BD-CLAIM-0002"], "unknown")
        self.assertEqual(records["BD-CLAIM-0003"], "knows")
        live = next(e for e in self.data["events"] if e["id"] == "BD-EVT-0001")
        self.assertNotIn("BD-CHAR-0008", [p["person"] for p in live["participants"]])

    def test_viewing_order_is_not_story_order(self):
        data = deepcopy(self.data)
        for group in ("works", "units", "events"):
            data[group].reverse()
        validate(data)
        works = {w["id"]: w for w in data["works"]}
        order = {u["id"]: (works[u["work"]]["track_order"], u["seq"]) for u in data["units"]}
        events = {e["id"]: e for e in data["events"]}
        exit_scene = events["BD-EVT-0005"]
        debut = events["BD-EVT-0004"]
        self.assertIn(debut["id"], exit_scene["after"])
        self.assertLess(order[exit_scene["unit"]], order[debut["unit"]])
        reason = next(c for c in data["claims"] if c["id"] == "BD-CLAIM-0005")
        self.assertGreater(order[reason["revealed_in"]], order["BD-UNIT-0001"])

    def test_episode_stops_before_ova(self):
        text = '<a id="ep13"></a>\n\n## 第13话\n\n正文\n\n## OVA\n\n海边'
        src = {"id": "SRC-000001", "doc": "DOC-000001", "anchor": "ep13", "cue": "正文"}
        locate(src, text)
        with self.assertRaisesRegex(ValueError, "定位短语"):
            locate(dict(src, cue="海边"), text)

    def test_external_source_needs_locator(self):
        data = deepcopy(self.data)
        data["sources"].append(dict(id="SRC-099999",kind="official",url="https://example.test/"))
        with self.assertRaisesRegex(ValueError, "locator"):
            validate(data)
        data["sources"][-1]["locator"] = "官网第 7 话概要"
        validate(data)

    def test_invalid_records(self):
        cases = [
            ("实体编号重复", "entities", 1, {"id": "BD-CHAR-0001"}, "重复编号"),
            ("两个主档", "documents", 2, {"role": "main"}, "主档"),
            ("越界路径", "documents", 0, {"path": "BanG Dream!/../README.md"}, "路径"),
            ("无此分集", "events", 0, {"unit": "BD-UNIT-9900"}, "未登记"),
            ("跨世界人物", "claims", 0, {"subject": "GBC-CHAR-0001"}, "跨世界"),
            ("错用另一集的锚点", "sources", 0, {"anchor": "ep6"}, "定位短语"),
            ("标题不存在", "sources", 3, {"heading": "缺失标题"}, "定位失败"),
            ("分季原文错配", "units", 0, {"source": "SRC-000002"}, "作品"),
            ("同季引用错集", "units", 0, {"source": "SRC-000005"}, "话号"),
            ("通话误记目击", "knowledge", 2, {"via": "seen"}, "目击"),
            ("回看早于首次", "events", 0, {"also_in": ["BD-UNIT-0005"]}, "回看"),
            ("知情披露过早", "knowledge", 0, {"revealed_in": "BD-UNIT-0003"}, "披露早于"),
            ("事件跨集错配", "events", 0, {"unit": "BD-UNIT-0002"}, "出处与单元"),
            ("同序号", "works", 0, {"track_order": 200}, "观看顺序"),
            ("成环", "events", 3, {"after": ["BD-EVT-0003"]}, "成环"),
            ("证据缺失", "claims", 0, {"sources": []}, "格式"),
            ("误标原作实核", "claims", 0, {"review": "primary_checked"}, "一手"),
            ("分析变已知", "knowledge", 0, {"claim": "BD-CLAIM-0006"}, "事实"),
            ("场外目击", "knowledge", 1, {"state": "knows", "via": "seen"}, "目击"),
            ("用未知冒充亲眼所见", "knowledge", 1, {"via": "seen"}, "格式"),
        ]
        for name, group, i, change, reason in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, reason):
                data = deepcopy(self.data)
                data[group][i].update(change)
                if name == "跨世界人物":
                    data["worlds"].append({"id": "GBC", "name": "哭泣少女乐队"})
                    data["entities"].append({"id": "GBC-CHAR-0001", "name": "人物示例"})
                validate(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
