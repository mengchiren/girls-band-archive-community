"""轻音、孤独摇滚与哭泣少女乐队人物深读的披露和视角回归。"""

from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from application.catalog.model import context, register


# 人物、前一话、所在话、前一场、披露场、本人的知情方式、所在话的精确库内出处
CASES = (
    ("KON-CHAR-0001", "kon2/19", "kon2/20", "KON-EVT-1120", "KON-EVT-1121", "seen", "SRC-120301"),
    ("KON-CHAR-0002", "kon2/6", "kon2/7", "KON-EVT-1074", "KON-EVT-1075", "stated", "SRC-120304"),
    ("KON-CHAR-0003", "kon/7", "kon/8", "KON-EVT-1026", "KON-EVT-1027", "stated", "SRC-120307"),
    ("KON-CHAR-0004", "kon2/16", "kon2/17", "KON-EVT-1108", "KON-EVT-1109", "seen", "SRC-120310"),
    ("KON-CHAR-0005", "kon2/16", "kon2/17", "KON-EVT-1108", "KON-EVT-1109", "seen", "SRC-120314"),
    ("BTR-CHAR-0001", "btr/2", "btr/3", "BTR-EVT-0009", "BTR-EVT-0011", "seen", "SRC-120318"),
    ("BTR-CHAR-0002", "btr/9", "btr/10", "BTR-EVT-0047", "BTR-EVT-0048", "stated", "SRC-120321"),
    ("BTR-CHAR-0003", "btr/2", "btr/3", "BTR-EVT-0014", "BTR-EVT-0015", "seen", "SRC-120325"),
    ("BTR-CHAR-0004", "btr/11", "btr/12", "BTR-EVT-0066", "BTR-EVT-0067", "stated", "SRC-120329"),
    ("GBC-CHAR-0001", "gbc/7", "gbc/8", "GBC-EVT-1802", "GBC-EVT-1804", "stated", "SRC-120332"),
    ("GBC-CHAR-0002", "gbc/12", "gbc/13", "GBC-EVT-2306", "GBC-EVT-2307", "stated", "SRC-120335"),
    ("GBC-CHAR-0003", "gbc/5", "gbc/6", "GBC-EVT-1603", "GBC-EVT-1604", "seen", "SRC-120338"),
    ("GBC-CHAR-0004", "gbc/8", "gbc/9", "GBC-EVT-1901", "GBC-EVT-1903", "stated", "SRC-120341"),
    ("GBC-CHAR-0005", "gbc/11", "gbc/12", "GBC-EVT-2201", "GBC-EVT-2203", "seen", "SRC-120344"),
)


class BandsCharacterStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        inputs = files.inputs()
        registry = register(files.registry(), files.scan(), declared=inputs[0]["documents"])
        cls.library = files.read(registry, inputs=inputs)["library"]
        cls.units = {unit["id"]: unit for unit in cls.library["units"]}
        cls.sources = {source["id"]: source for source in cls.library["sources"]}

    def query(self, person, unit, **filters):
        return {item["id"]: item for item in context(self.library, person, unit, **filters)["items"]}

    def test_each_character_has_scoped_fact_and_separate_interpretation(self):
        for person, earlier, current, previous_scene, scene, via, source in CASES:
            with self.subTest(person=person, scene=scene):
                world, _, number = person.split("-")
                fact = f"{world}-CLAIM-{12000 + int(number)}"
                interpretation = f"{world}-CLAIM-{12100 + int(number)}"
                additions = {fact, interpretation}

                for mode in ("perspective", "reader"):
                    self.assertTrue(additions.isdisjoint(self.query(person, earlier, mode=mode, kind="all")))
                    self.assertTrue(additions.isdisjoint(self.query(
                        person, current, mode=mode, kind="all", at=previous_scene,
                    )))

                perspective = self.query(person, current, at=scene, kind="all", evidence="internal")
                self.assertIn(fact, perspective)
                self.assertNotIn(interpretation, perspective)
                known = perspective[fact]
                self.assertEqual((known["kind"], known["via"], known["learned_at"], known["review"]),
                                 ("fact", via, scene, "text_checked"))

                reader = self.query(person, current, at=scene, mode="reader", kind="interpretation",
                                    evidence="internal")
                self.assertNotIn(fact, reader)
                self.assertEqual(reader[interpretation]["kind"], "interpretation")
                facts = self.query(person, current, at=scene, mode="reader", kind="fact", evidence="internal")
                self.assertIn(fact, facts)
                self.assertNotIn(interpretation, facts)

                pinpoint = self.sources[source]
                unit_source = self.sources[self.units[known["unit"]]["source"]]
                self.assertEqual((pinpoint["doc"], pinpoint["anchor"]), (unit_source["doc"], unit_source["anchor"]))
                self.assertTrue(pinpoint["link"].endswith(f"/{source}"))
                self.assertIn(pinpoint["link"], known["knowledge_links"])
                for item in (known, reader[interpretation]):
                    self.assertIn(source, {evidence["id"] for evidence in item["sources"]})
                    self.assertTrue(all(self.sources[evidence["id"]]["anchor"] != "character-study"
                                        for evidence in item["sources"]))

    def test_witnesses_do_not_inherit_the_rest_of_a_scene(self):
        # 喜多确实听见弹唱，一里的临时创作过程仍跟喜多所听见的事分别登记。
        kita = self.query("BTR-CHAR-0004", "btr/3", at="BTR-EVT-0011")
        self.assertEqual(kita["BTR-CLAIM-0016"]["via"], "heard")
        self.assertNotIn("BTR-CLAIM-12001", kita)

        hitori = self.query("BTR-CHAR-0001", "btr/12", at="BTR-EVT-0067")
        self.assertEqual(hitori["BTR-CLAIM-12004"]["via"], "heard")
        self.assertNotIn("BTR-CLAIM-0104", hitori)

        # 桃香听到昴的合奏建议，红生姜二人没有参加桃香家中的这次交谈。
        momoka = self.query("GBC-CHAR-0002", "gbc/6", at="GBC-EVT-1604")
        self.assertEqual(momoka["GBC-CLAIM-12003"]["via"], "heard")
        rupa = self.query("GBC-CHAR-0005", "gbc/6", at="GBC-EVT-1604")
        self.assertNotIn("GBC-CLAIM-12003", rupa)

        # 三浦听到婉拒结果，五人内部举手的票型没有据此写成她已听说的事。
        miura = self.query("GBC-CHAR-0014", "gbc/12", at="GBC-EVT-2203")
        self.assertNotIn("GBC-CLAIM-12005", miura)
        nina = self.query("GBC-CHAR-0001", "gbc/12", at="GBC-EVT-2203")
        self.assertEqual(nina["GBC-CLAIM-12005"]["via"], "seen")

    def test_source_filters_and_adaptations_keep_their_scopes(self):
        nijika = "BTR-CHAR-0002"
        previous = self.query(nijika, "btr/9", mode="reader", evidence="secondary")
        current = self.query(nijika, "btr/10", mode="reader", evidence="secondary")
        self.assertNotIn("BTR-CLAIM-12002", previous)
        self.assertEqual([source["id"] for source in current["BTR-CLAIM-12002"]["sources"]], ["SRC-120323"])
        ryo = self.query("BTR-CHAR-0003", "btr/3", mode="reader", evidence="secondary")
        self.assertNotIn("BTR-CLAIM-12003", ryo)
        self.assertNotIn("visible_from", self.sources["SRC-120327"])

        for person, alternate in (
            ("KON-CHAR-0001", "kon-film/9"),
            ("BTR-CHAR-0001", "btr-manga/v1"),
            ("BTR-CHAR-0001", "btr-rere/2"),
            ("GBC-CHAR-0001", "gbc-recap-back"),
        ):
            with self.subTest(person=person, alternate=alternate):
                world = person.split("-")[0]
                items = self.query(person, alternate, mode="reader", kind="all")
                self.assertTrue({f"{world}-CLAIM-12001", f"{world}-CLAIM-12101"}.isdisjoint(items))


if __name__ == "__main__":
    unittest.main()
