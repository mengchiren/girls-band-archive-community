"""从真实合并目录构建独立 SQLite，核对两季电视的 P10 人物查询。"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from adapters.stores.sqlite import write_db
from application.catalog.model import context, register


# 用正常入口查询各人新增的已知事实，以及读者才能看到的解读。
CASES = (
    ("丰川祥子", "ave/12", "11001", "stated", "ave/12", "11101"),
    ("高松灯", "ave/2", "11002", "stated", "mygo/4", "11102"),
    ("千早爱音", "mygo/13", "11003", "stated", "mygo/13", "11103"),
    ("要乐奈", "ave/6", "11004", "heard", "mygo/12", "11104"),
    ("长崎爽世", "mygo/10", "11005", "heard", "mygo/10", "11105"),
    ("椎名立希", "mygo/12", "11006", "heard", "mygo/12", "11106"),
    ("若叶睦", "ave/6", "11007", "heard", "ave/6", "11107"),
    ("BD-CHAR-0008", "ave/11", "11008", "heard", "ave/11", "11108"),
    ("八幡海铃", "ave/2", "11009", "stated", "ave/2", "11109"),
    ("祐天寺若麦", "ave/2", "11010", "stated", "ave/3", "11110"),
)


class P10BandoriTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        inputs = files.inputs()
        registry = register(files.registry(), files.scan(), declared=inputs[0]["documents"])
        snapshot = files.read(registry, inputs=inputs)
        with closing(sqlite3.connect(":memory:")) as connection:
            write_db(connection, snapshot)
            library_json = connection.execute(
                "SELECT val FROM meta WHERE key = ?", ("library",)
            ).fetchone()[0]
        cls.library = json.loads(library_json)
        cls.claims = {row["id"]: row for row in cls.library["claims"]}
        cls.sources = {row["id"]: row for row in cls.library["sources"]}
        cls.units = {row["id"]: row for row in cls.library["units"]}
        cls.pages = snapshot["pages"]

    def query(self, person, unit, **filters):
        result = context(self.library, person, unit, **filters)
        return {row["id"]: row for row in result["items"]}

    def test_ten_viewpoints_and_readings_have_episode_sources(self):
        for person, fact_unit, fact_number, via, reading_unit, reading_number in CASES:
            with self.subTest(person=person):
                fact_id = "BD-CLAIM-" + fact_number
                reading_id = "BD-CLAIM-" + reading_number
                fact = self.query(person, fact_unit, evidence="internal")[fact_id]
                self.assertEqual(fact["kind"], "fact")
                self.assertEqual(fact["via"], via)
                self.assertEqual(fact["learned_at"], fact["event"])
                self.assertTrue(fact["knowledge_links"])

                reading = self.query(person, reading_unit, mode="reader", kind="interpretation")[reading_id]
                self.assertNotIn(reading_id, self.query(person, reading_unit, kind="all"))
                self.assertNotIn(reading_id, self.query(person, reading_unit, mode="reader", kind="fact"))

                for item in (fact, reading):
                    episode_source = self.sources[self.units[item["unit"]]["source"]]
                    precise = self.sources[item["sources"][0]["id"]]
                    self.assertEqual(precise["section_link"], episode_source["section_link"])
                    paragraph = dict(self.pages[precise["doc"]]["blocks"])[precise["paragraph"]]
                    self.assertIn(precise["cue"], paragraph)
                    self.assertEqual(precise["link"], item["link"])

                main_sources = [
                    self.sources[key] for key in self.claims[reading_id]["sources"]
                    if self.sources[key].get("anchor") == "character-study"
                ]
                self.assertEqual(len(main_sources), 1)
                self.assertTrue(main_sources[0]["section_link"].endswith("/character-study"))
                self.assertNotIn(main_sources[0]["id"], {row["id"] for row in reading["sources"]})

    def test_rana_hears_the_names_after_the_first_encounter(self):
        rana = "要乐奈"
        names = "BD-CLAIM-11004"
        observation = "BD-CLAIM-11012"
        first = "BD-EVT-11004"
        later = "BD-EVT-11005"
        self.assertNotIn(observation, self.query(rana, "ave/5"))
        self.assertNotIn(names, self.query(rana, "ave/6", at="BD-EVT-0223"))
        seen = self.query(rana, "ave/6", at=first)
        self.assertEqual(seen[observation]["via"], "stated")
        self.assertNotIn(names, seen)
        self.assertNotRegex(seen[observation]["text"], r"(?i)mortis|莫提斯|睦")
        first_event = next(event for event in self.library["events"] if event["id"] == first)
        self.assertNotRegex(first_event["name"], r"(?i)mortis|莫提斯|睦")
        out = self.query(rana, "ave/6", at=later)
        self.assertEqual(out[observation]["learned_at"], first)
        self.assertEqual(out[names]["learned_at"], later)
        self.assertEqual(out[names]["via"], "heard")
        early_source = self.sources[seen[observation]["sources"][0]["id"]]
        name_source = self.sources[out[names]["sources"][0]["id"]]
        self.assertEqual(early_source["section_link"], name_source["section_link"])
        self.assertNotEqual(early_source["paragraph"], name_source["paragraph"])
        paragraphs = dict(self.pages[early_source["doc"]]["blocks"])
        self.assertNotRegex(paragraphs[early_source["paragraph"]], r"(?i)mortis|莫提斯|睦")
        self.assertIn("两人互报姓名", paragraphs[name_source["paragraph"]])
        self.assertNotIn(names, self.query("长崎爽世", "ave/6", at=later))
        self.assertNotIn(names, self.query("椎名立希", "ave/6", at=later))
        for moment in ("BD-EVT-1019", "BD-EVT-0226"):
            with self.subTest(moment=moment):
                self.assertEqual(self.query(rana, "ave/6", at=moment)[names]["learned_at"], later)
        self.assertNotIn("BD-CLAIM-11007", self.query(rana, "ave/6"))
        self.assertIn("BD-CLAIM-11007", self.query("若叶睦", "ave/6", at="BD-EVT-0226"))

    def test_backstage_work_response_and_success_claim(self):
        after_show = "BD-EVT-11006"
        schedule = "BD-CLAIM-11009"
        success = "BD-CLAIM-11010"
        for person in ("八幡海铃", "祐天寺若麦", "丰川祥子"):
            with self.subTest(person=person):
                self.assertTrue({schedule, success}.isdisjoint(self.query(person, "ave/1")))
                previous = self.query(person, "ave/2", at="BD-EVT-0205")
                self.assertTrue({schedule, success}.isdisjoint(previous))
        self.assertEqual(self.query("八幡海铃", "ave/2", at=after_show)[schedule]["via"], "stated")
        self.assertEqual(self.query("祐天寺若麦", "ave/2", at=after_show)[success]["via"], "stated")
        self.assertEqual(self.query("丰川祥子", "ave/2", at=after_show)[success]["via"], "heard")
        self.assertNotIn(success, self.query("千早爱音", "ave/2", at=after_show))
        self.assertNotIn(schedule, self.query("八幡海铃", "ave/2", at=after_show, evidence="secondary"))
        school = self.query("八幡海铃", "ave/2", at="BD-EVT-1016")
        self.assertEqual(school[schedule]["learned_at"], after_show)

        guitar = "BD-CLAIM-0217"
        self.assertNotIn(guitar, self.query("八幡海铃", "ave/3"))
        rehearsal = self.query("八幡海铃", "ave/4", at="BD-EVT-0217")
        self.assertEqual(rehearsal[guitar]["via"], "heard")

    def test_private_conversations_and_uikas_name(self):
        tea = "BD-CLAIM-11015"
        ambition = "BD-CLAIM-11005"
        home = "BD-EVT-0137"
        self.assertNotIn(ambition, self.query("长崎爽世", "mygo/9"))
        self.assertNotIn(ambition, self.query("长崎爽世", "mygo/10", at="BD-EVT-0136"))
        self.assertIn(ambition, self.query("长崎爽世", "mygo/10", at=home))
        self.assertEqual(self.query("千早爱音", "mygo/10", at=home)[tea]["via"], "seen")
        self.assertTrue({tea, ambition}.isdisjoint(self.query("高松灯", "mygo/10", at=home)))

        moonlight = "BD-CLAIM-11008"
        identity = "BD-CLAIM-0278"
        stars = "BD-EVT-0253"
        uika = "BD-CHAR-0008"
        sakiko = "丰川祥子"
        self.assertNotIn(moonlight, self.query(uika, "ave/10", mode="reader"))
        self.assertEqual(self.query(uika, "ave/11", at=stars)[moonlight]["via"], "heard")
        self.assertNotIn(identity, self.query(sakiko, "ave/11", at=stars))
        self.assertNotIn(moonlight, self.query(sakiko, "ave/11", at=stars))
        self.assertEqual(self.query(sakiko, "ave/12", at="BD-EVT-0259")[identity]["via"], "told")
        self.assertNotIn("BD-CLAIM-11001", self.query(sakiko, "ave/12", at="BD-EVT-0259"))

    def test_mygo_perspectives_continue_into_the_next_scene(self):
        question = "BD-CLAIM-11011"
        early = self.query("高松灯", "mygo/4", at="BD-EVT-0111")
        self.assertEqual(early[question]["via"], "stated")
        self.assertEqual(early[question]["learned_at"], "BD-EVT-11001")

        stage_words = "BD-CLAIM-11006"
        stage = self.query("高松灯", "mygo/12", at="BD-EVT-0144")
        self.assertEqual(stage[stage_words]["via"], "stated")

        promise = "BD-CLAIM-11003"
        before = self.query("千早爱音", "mygo/13", at="BD-EVT-0150")
        self.assertNotIn(promise, before)
        meeting = self.query("千早爱音", "mygo/13", at="BD-EVT-0151")
        self.assertEqual(meeting[promise]["learned_at"], "BD-EVT-11003")
        self.assertNotIn(promise, self.query("BD-CHAR-0008", "mygo/13", at="BD-EVT-0151"))

    def test_tv_material_does_not_enter_film_or_game_progress(self):
        for person, unit in (
            ("要乐奈", "mygo-film-first"),
            ("八幡海铃", "ave-film"),
            ("八幡海铃", "game/239"),
        ):
            with self.subTest(person=person, unit=unit):
                rows = self.query(person, unit, mode="reader", kind="all")
                self.assertFalse(any(key.startswith(("BD-CLAIM-110", "BD-CLAIM-111")) for key in rows))


if __name__ == "__main__":
    unittest.main()
