"""P9 实际版本的外部证据披露和 Our Notes 分线回归。"""
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from application.catalog.model import context, register


class ExternalScopeDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        inputs = files.inputs()
        registry = register(files.registry(), files.scan(), declared=inputs[0]["documents"])
        cls.library = files.read(registry, inputs=inputs)["library"]
        cls.sources = {row["id"]: row for row in cls.library["sources"]}

    def evidence(self, person, cutoff, kind=""):
        result = context(self.library, person, cutoff, mode="reader", evidence=kind)
        return {row["id"]: {source["id"] for source in row["sources"]} for row in result["items"]}

    def test_individual_sources_visible_from_their_unit(self):
        for person, earlier, current, claim, source, kind in (
            ("平泽唯", "kon2/7", "kon2/8", "KON-CLAIM-1077", "SRC-040079", "official"),
            ("河原木桃香", "gbc/7", "gbc/8", "GBC-CLAIM-1051", "SRC-050030", "secondary"),
            ("花园多惠", "bd2/11", "bd2/12", "BD-CLAIM-2117", "SRC-070141", "secondary"),
            ("藤都子", "yumemita/8", "yumemita/9", "BD-CLAIM-4051", "SRC-090177", "secondary"),
            ("后藤一里", "btr-manga/v1", "btr-manga/v2", "BTR-CLAIM-1003", "SRC-020002", "official"),
            ("后藤一里", "btr-rere/1", "btr-rere/2", "BTR-CLAIM-2004", "SRC-030013", "official"),
            ("马桥心玖", "notes-family/19", "notes-family/20", "BD-CLAIM-5220", "SRC-100095", "secondary"),
        ):
            with self.subTest(cutoff=current):
                self.assertNotIn(claim, self.evidence(person, earlier, kind))
                self.assertIn(source, self.evidence(person, current, kind)[claim])

    def test_notes_main_another_extra_and_event_boundaries(self):
        main = self.evidence("和泉朋花", "notes-millsage/20", "secondary")
        another = self.evidence("和泉朋花", "notes-millsage-another/5", "secondary")
        self.assertNotIn("BD-CLAIM-5125", main)
        self.assertIn("SRC-100053", main["BD-CLAIM-5119"])
        self.assertIn("SRC-100053", another["BD-CLAIM-5119"])
        self.assertIn("SRC-100105", another["BD-CLAIM-5125"])

        extra = self.evidence("千石ユノ", "notes-yume/23", "secondary")
        event = self.evidence("千石ユノ", "notes-event/1", "secondary")
        self.assertIn("SRC-100133", extra["BD-CLAIM-5023"])
        self.assertNotIn("BD-CLAIM-5401", extra)
        self.assertIn("SRC-100135", event["BD-CLAIM-5401"])
        self.assertNotIn("BD-CLAIM-5023", event)

    def test_manga_and_film_sources_remain_in_their_versions(self):
        manga = self.evidence("后藤一里", "btr-manga/v2", "official")
        film = self.evidence("后藤一里", "btr-rere/2", "official")
        self.assertIn("SRC-020002", manga["BTR-CLAIM-1003"])
        self.assertNotIn("BTR-CLAIM-2004", manga)
        self.assertIn("SRC-030013", film["BTR-CLAIM-2004"])
        self.assertNotIn("BTR-CLAIM-1003", film)

    def test_multi_unit_sources_keep_their_ordinary_citations(self):
        for source in (
            "SRC-040156", "SRC-050029", "SRC-070140", "SRC-070247", "SRC-090017",
            "SRC-090164", "SRC-100012", "SRC-020011", "SRC-030011",
        ):
            with self.subTest(source=source):
                self.assertTrue(self.sources[source]["url"])
                self.assertNotIn("visible_from", self.sources[source])


if __name__ == "__main__":
    unittest.main()
