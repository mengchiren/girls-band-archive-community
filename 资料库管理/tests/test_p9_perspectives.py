"""P9 人物视角和证据范围回归，直接读取合并后的登记，不写入正式索引。"""
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from application.catalog.model import context, register


class PerspectiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        inputs = files.inputs()
        registry = register(files.registry(), files.scan(), declared=inputs[0]["documents"])
        cls.library = files.read(registry, inputs=inputs)["library"]

    def query(self, person, unit, **filters):
        result = context(self.library, person=person, unit=unit, **filters)
        return {row["id"]: row for row in result["items"]}

    def test_btr_episode_eight_private_conversation(self):
        hitori = "BTR-CHAR-0001"
        nijika = "BTR-CHAR-0002"
        outside = "BTR-EVT-0042"
        expected = {
            "BTR-CLAIM-0064": ("heard", "heard"),
            "BTR-CLAIM-0065": ("told", "stated"),
            "BTR-CLAIM-0066": ("stated", "heard"),
            "BTR-CLAIM-0109": ("stated", "heard"),
            "BTR-CLAIM-0110": ("told", "stated"),
        }
        for index, person in enumerate((hitori, nijika)):
            with self.subTest(person=person):
                private = self.query(person, "btr/8", at=outside)
                self.assertEqual({key: private[key]["via"] for key in expected},
                                 {key: ways[index] for key, ways in expected.items()})
                self.assertTrue(all(private[key]["learned_at"] == outside for key in expected))
                self.assertTrue(expected.keys().isdisjoint(self.query(person, "btr/7")))
                self.assertTrue(expected.keys().isdisjoint(self.query(person, "btr/8", at="BTR-EVT-0040")))
        for person in ("BTR-CHAR-0003", "BTR-CHAR-0004", "BTR-CHAR-0005", "BTR-CHAR-0007"):
            with self.subTest(person=person):
                self.assertTrue(expected.keys().isdisjoint(self.query(person, "btr/8", at=outside)))
        self.assertNotIn("BTR-CLAIM-0001", self.query(nijika, "btr/8", at="BTR-EVT-0041"))
        self.assertEqual(self.query(nijika, "btr/8", at=outside)["BTR-CLAIM-0001"]["via"], "told")
        self.assertEqual(self.query(nijika, "btr/8", at="BTR-EVT-0038")["BTR-CLAIM-0059"]["via"], "seen")

    def test_morfonication_discussion_and_private_view(self):
        mashiro = "BD-CHAR-0151"
        touko = "BD-CHAR-0152"
        nanami = "BD-CHAR-0153"
        tsukushi = "BD-CHAR-0154"
        episode_two = "morfonication/2"
        discussion = "BD-EVT-3060"

        episode_one = self.query(mashiro, "morfonication/1", at="BD-EVT-3058")
        self.assertEqual(episode_one["BD-CLAIM-3071"]["via"], "heard")
        self.assertEqual(episode_one["BD-CLAIM-9201"]["via"], "seen")
        self.assertNotIn("BD-CLAIM-3074", episode_one)
        for person in (touko, nanami, tsukushi, "BD-CHAR-0155"):
            with self.subTest(person=person):
                known = self.query(person, episode_two, at=discussion)
                self.assertTrue({"BD-CLAIM-3071", "BD-CLAIM-9201"}.isdisjoint(known))
        visit = self.query(mashiro, episode_two, at="BD-EVT-9200")
        self.assertEqual(visit["BD-CLAIM-9204"]["via"], "told")
        self.assertNotIn("BD-CLAIM-3073", visit)
        self.assertNotIn("BD-CLAIM-3074", visit)

        for person, expected in {
            mashiro: {"BD-CLAIM-3074": "stated", "BD-CLAIM-9200": "stated",
                      "BD-CLAIM-9202": "heard", "BD-CLAIM-9203": "told"},
            nanami: {"BD-CLAIM-3074": "told", "BD-CLAIM-9202": "stated"},
            tsukushi: {"BD-CLAIM-9200": "heard", "BD-CLAIM-9203": "stated"},
        }.items():
            with self.subTest(person=person):
                known = self.query(person, episode_two, at=discussion)
                self.assertEqual({key: known[key]["via"] for key in expected}, expected)
        known = self.query(nanami, episode_two, at=discussion)
        self.assertIn("可能", known["BD-CLAIM-9202"]["text"])
        self.assertNotIn("BD-CLAIM-3075", known)
        self.assertEqual(self.query(touko, episode_two, at="BD-EVT-3061")["BD-CLAIM-3075"]["via"], "stated")
        self.assertIn("BD-CLAIM-3076", self.query(mashiro, episode_two, mode="reader"))

    def test_episode_and_game_evidence_filters(self):
        nijika = "BTR-CHAR-0002"
        official = self.query(nijika, "btr/8", at="BTR-EVT-0040", evidence="official")
        self.assertEqual({item["id"] for item in official["BTR-CLAIM-0062"]["sources"]}, {"SRC-010103"})
        episode = self.query(nijika, "btr/8", at="BTR-EVT-0042")
        sources = {item["id"] for row in episode.values() for item in row["sources"]}
        self.assertIn("SRC-010399", sources)
        self.assertTrue({"SRC-010004", "SRC-010104", "SRC-010106", "SRC-010107"}.isdisjoint(sources))
        self.assertNotIn("BTR-CLAIM-0062", self.query(nijika, "btr/7", evidence="official"))

        ran = "BD-CHAR-0126"
        previous = self.query(ran, "game/229", evidence="original")
        self.assertNotIn("BD-CLAIM-3014", previous)
        current = self.query(ran, "game/239", at="BD-EVT-3011", evidence="original")
        self.assertEqual({item["id"] for item in current["BD-CLAIM-3014"]["sources"]}, {"SRC-080025"})
        two_episodes = self.query("BD-CHAR-0151", "morfonication/2", mode="reader", evidence="secondary")
        self.assertNotIn("BD-CLAIM-3074", two_episodes)


if __name__ == "__main__":
    unittest.main()
