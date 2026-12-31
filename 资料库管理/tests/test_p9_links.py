"""P9 场景曲目、双向互动与防剧透回归。"""
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.source import Files
from application.catalog.model import context


class PlotLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = Files(BASE)
        cls.library = files.read(files.registry())["library"]
        cls.entities = {row["id"]: row for row in cls.library["entities"]}
        cls.events = {row["id"]: row for row in cls.library["events"]}
        cls.claims = {row["id"]: row for row in cls.library["claims"]}

    def event_for_song(self, event_id, song, place):
        event = self.events[event_id]
        self.assertEqual(event["songs"], [song])
        self.assertEqual(event["place"], place)
        return event

    def roles(self, event_id):
        return {
            self.entities[row["person"]]["name"]: row["role"]
            for row in self.events[event_id]["participants"]
        }

    def items(self, person, cutoff, **options):
        return {row["id"]: row for row in context(self.library, person, cutoff, **options)["items"]}

    def test_every_plot_song_has_a_scene(self):
        songs = {key for key in self.entities if "-SONG-" in key}
        linked = {song for scene in self.events.values() for song in scene.get("songs", [])}
        self.assertEqual(songs - linked, set())

    def test_kon_instrumental_and_film_classroom(self):
        scene = self.event_for_song("KON-EVT-0831", "KON-SONG-0001", "KON-PLACE-0001")
        self.assertEqual(scene["unit"], "KON-UNIT-0831")
        self.assertEqual(self.roles(scene["id"]), {
            "平泽唯": "audience", "秋山澪": "performer", "田井中律": "performer", "琴吹紬": "performer",
        })
        opening = self.event_for_song("KON-EVT-9101", "KON-SONG-0012", "KON-PLACE-0002")
        closing = self.event_for_song("KON-EVT-1175", "KON-SONG-0007", "KON-PLACE-0002")
        self.assertEqual(set(self.roles(opening["id"]).values()), {"performer"})
        self.assertEqual(len(opening["participants"]), 5)
        self.assertEqual(self.roles(closing["id"])["堀込老师"], "audience")
        self.assertIn(opening["id"], closing["after"])
        self.assertIn("KON-CLAIM-9101", self.items("中野梓", opening["unit"], mode="reader"))

    def test_kon_yuis_solo_practice_has_its_own_song_link(self):
        practice = self.events["KON-EVT-1052"]
        self.assertEqual(practice["unit"], "KON-UNIT-1014")
        self.assertEqual(practice["songs"], ["KON-SONG-0003"])
        self.assertEqual([p for p, role in self.roles(practice["id"]).items() if role == "performer"], ["平泽唯"])

    def test_gbc_street_solo_and_duet(self):
        first = self.event_for_song("GBC-EVT-0841", "GBC-SONG-0001", "GBC-PLACE-0001")
        next_day = self.event_for_song("GBC-EVT-1106", "GBC-SONG-0001", "GBC-PLACE-0001")
        self.assertEqual(self.roles(first["id"]), {"井芹仁菜": "audience", "河原木桃香": "performer"})
        self.assertEqual(self.roles(next_day["id"]), {
            "井芹仁菜": "performer", "河原木桃香": "performer", "京子": "performer",
        })
        self.assertLess(first["story_order"], next_day["story_order"])
        before_duet = self.items("井芹仁菜", first["unit"], at=first["id"])
        self.assertIn("GBC-CLAIM-0841", before_duet)
        self.assertNotIn("GBC-CLAIM-9102", before_duet)
        self.assertIn("GBC-CLAIM-9102", self.items("京子", next_day["unit"]))
        self.assertNotIn("GBC-CLAIM-9102", self.items("乐队男", next_day["unit"]))

    def test_bandori_finalists_have_separate_performances(self):
        expected = [
            ("BD-EVT-9101", "BD-SONG-2011", "BD-BAND-0011", "户山香澄"),
            ("BD-EVT-9102", "BD-SONG-2012", "BD-BAND-0012", "凑友希那"),
            ("BD-EVT-9103", "BD-SONG-2010", "BD-BAND-0013", "朝日六花"),
        ]
        for event_id, song, band, performer in expected:
            with self.subTest(event=event_id):
                scene = self.event_for_song(event_id, song, "BD-PLACE-2005")
                self.assertEqual(scene["bands"], [band])
                self.assertEqual(len(scene["participants"]), 5)
                self.assertEqual(self.roles(event_id)[performer], "performer")
                self.assertIn(event_id, self.events["BD-EVT-2106"]["after"])
                claim_id = event_id.replace("-EVT-", "-CLAIM-")
                self.assertIn(claim_id, self.items(performer, "bd3/13", mode="reader"))
                self.assertNotIn(claim_id, self.items(performer, "bd3/12", mode="reader"))
        workshop = self.event_for_song("BD-EVT-2101", "BD-SONG-2010", "BD-PLACE-2009")
        self.assertNotEqual(workshop["unit"], self.events["BD-EVT-9103"]["unit"])
        self.assertEqual(self.roles(workshop["id"])["珠手知由"], "audience")
        self.assertEqual(self.roles("BD-EVT-9103")["珠手知由"], "performer")

    def test_solo_fragments_remain_distinct_from_band_performances(self):
        for event, song in (("BD-EVT-0113", "BD-SONG-0001"), ("BD-EVT-0226", "BD-SONG-0005")):
            with self.subTest(event=event):
                scene = self.event_for_song(event, song, "BD-PLACE-0001")
                self.assertIn("片段", scene["name"])
                self.assertEqual([p for p, role in self.roles(event).items() if role == "performer"], ["要乐奈"])

    def test_kon_separates_uis_disclosure_from_azusas_offer(self):
        yui = self.items("平泽唯", "kon2/9", at="KON-EVT-1081")
        azusa = self.items("中野梓", "kon2/9", at="KON-EVT-1081")
        self.assertEqual(yui["KON-CLAIM-1081"]["via"], "heard")
        self.assertEqual(azusa["KON-CLAIM-1081"]["via"], "stated")
        self.assertEqual(azusa["KON-CLAIM-9102"]["via"], "told")
        self.assertNotIn("KON-CLAIM-9102", yui)
        self.assertNotIn("KON-CLAIM-9102", self.items("平泽唯", "kon2/9", mode="reader"))
        self.assertNotIn("KON-CLAIM-1081", self.items("中野梓", "kon2/8"))

    def test_relationship_milestones_are_queryable(self):
        for person, cutoff, claim_id, target, mode in (
            ("平泽唯", "kon/10", "KON-CLAIM-1035", "KON-CHAR-0001", "reader"),
            ("中野梓", "kon2/24", "KON-CLAIM-9106", "KON-CHAR-0005", "perspective"),
            ("井芹仁菜", "gbc/2", "GBC-CLAIM-9106", "GBC-CHAR-0001", "perspective"),
            ("井芹仁菜", "gbc/3", "GBC-CLAIM-9103", "GBC-CHAR-0001", "perspective"),
            ("河原木桃香", "gbc/8", "GBC-CLAIM-1062", "GBC-CHAR-0002", "reader"),
            ("井芹仁菜", "gbc/12", "GBC-CLAIM-9104", "GBC-CHAR-0001", "perspective"),
            ("河原木桃香", "gbc/13", "GBC-CLAIM-9105", "GBC-CHAR-0002", "perspective"),
        ):
            with self.subTest(claim=claim_id):
                self.assertEqual(self.items(person, cutoff, mode=mode)[claim_id]["relation"]["target"], target)


if __name__ == "__main__":
    unittest.main()
