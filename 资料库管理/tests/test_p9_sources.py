"""核查正文出处能否随所属观看进度进入创作检索。"""
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from application.catalog.model import context


FILM_CASES = (
    ("要乐奈", "mygo-film-first", "fact", "BD-CLAIM-1046", "SRC-093001"),
    ("丰川祥子", "ave-film", "fact", "BD-CLAIM-1048", "SRC-093002"),
    ("八幡海铃", "ave-film", "interpretation", "BD-CLAIM-1050", "SRC-093003"),
)


class P9SourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        assembled = files.read(files.registry())
        cls.library = assembled["library"]
        cls.film_page = assembled["pages"]["DOC-000011"]
        cls.sources = {row["id"]: row for row in cls.library["sources"]}

    def test_film_reader_finds_a_source_paragraph_in_the_right_section(self):
        events = {row["id"]: row for row in self.library["events"]}
        units = {row["id"]: row for row in self.library["units"]}
        paragraphs = dict(self.film_page["blocks"])
        for person, unit, kind, claim, source in FILM_CASES:
            with self.subTest(claim=claim):
                items = context(self.library, person, unit, mode="reader", kind=kind)["items"]
                item = next(row for row in items if row["id"] == claim)
                self.assertEqual([s["id"] for s in item["sources"]], [source])
                self.assertTrue(item["link"].startswith("#/doc/DOC-000011/"))
                self.assertIn(source, events[item["event"]]["sources"])
                entry = self.sources[source]
                self.assertIn(entry["cue"], paragraphs[entry["paragraph"]])
                section = self.sources[units[item["unit"]]["source"]]["section_link"]
                self.assertEqual(entry["section_link"], section)

    def test_film_sources_do_not_entitle_the_character_or_expose_interviews(self):
        for person, unit, _, claim, _ in FILM_CASES:
            with self.subTest(claim=claim):
                perspective = context(self.library, person, unit, kind="all")["items"]
                self.assertNotIn(claim, {row["id"] for row in perspective})
                interviews = context(self.library, person, unit, mode="reader",
                                     kind="all", evidence="interview")["items"]
                self.assertEqual(interviews, [])
        tv = context(self.library, "丰川祥子", "ave/13", mode="reader", kind="all")["items"]
        self.assertNotIn("BD-CLAIM-1048", {row["id"] for row in tv})

    def test_full_season_official_page_stays_out_of_limited_results(self):
        criteria = dict(mode="reader", kind="interpretation")
        items = context(self.library, "八幡海铃", "ave/8", **criteria)["items"]
        claim = next(row for row in items if row["id"] == "BD-CLAIM-1035")
        self.assertEqual([s["id"] for s in claim["sources"]], ["SRC-060041"])
        official = context(self.library, "八幡海铃", "ave/8", evidence="official", **criteria)["items"]
        self.assertNotIn("BD-CLAIM-1035", {row["id"] for row in official})


if __name__ == "__main__":
    unittest.main()
