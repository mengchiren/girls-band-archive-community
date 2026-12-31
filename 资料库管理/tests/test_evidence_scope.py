"""创作检索的外部出处准入和登记校验。"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from application.catalog.model import context
from tools.check_catalog import SAMPLE, load_json, validate


PERSON = "BD-CHAR-0001"
EARLY = "BD-UNIT-0001"
LATER = "BD-UNIT-0002"
MANGA = "BD-UNIT-0003"
RETELLING = "BD-UNIT-0004"
MILLSAGE = "BD-UNIT-5101"
FAMILY = "BD-UNIT-5201"
FAMILY_ANOTHER = "BD-UNIT-5221"


def evidence_fixture():
    def work(id, medium, track):
        return dict(id=id, title=id, medium=medium, track=track, track_order=1)

    def unit(id, work, seq, source):
        return dict(id=id, work=work, seq=seq, source=source)

    def event(id, unit, order, after=()):
        return dict(id=id, unit=unit, story_order=order, after=after, review="text_checked",
                    participants=[{"person": PERSON}])

    def claim(id, event, unit, sources):
        return dict(id=id, text=id, subject=PERSON, event=event, revealed_in=unit, sources=sources,
                    kind="fact", review="text_checked")

    def internal(id, anchor):
        return dict(id=id, kind="internal", doc="DOC-000001", anchor=anchor, link=f"#/doc/DOC-000001/{anchor}")

    def external(id, visible_from=None, locator="该单元介绍"):
        row = dict(id=id, kind="official", locator=locator, link=f"https://example.invalid/{id}")
        if visible_from:
            row["visible_from"] = visible_from
        return row

    tv, manga, retelling, notes = "BD-WORK-0001", "BD-WORK-0002", "BD-WORK-0003", "BD-WORK-0041"
    return dict(
        entities=[dict(id=PERSON, name="人物")],
        works=[work(tv, "tv", "BD-TV"), work(manga, "manga", "BD-TV"),
               work(retelling, "tv", "BD-OTHER"), work(notes, "game", "BD-NOTES")],
        units=[unit(EARLY, tv, 1, "unit-original"), unit(LATER, tv, 2, "unmarked"),
               unit(MANGA, manga, 1, "manga"), unit(RETELLING, retelling, 1, "retelling"),
               unit(MILLSAGE, notes, 101, "millsage"), unit(FAMILY, notes, 201, "family"),
               unit(FAMILY_ANOTHER, notes, 221, "another")],
        events=[event("first", EARLY, 1), event("next", EARLY, 2, ["first"]),
                event("branch", FAMILY, 3)],
        sources=[internal("unit-original", "ep1"), internal("passage", "ep1"),
                 external("early", EARLY), external("later", LATER), external("unmarked"),
                 external("retelling", RETELLING), external("manga", MANGA),
                 external("blank", EARLY, "  "), external("unknown-unit", "BD-UNIT-9999"),
                 external("millsage", MILLSAGE), external("family", FAMILY), external("another", FAMILY_ANOTHER)],
        claims=[claim("first-claim", "first", EARLY,
                      ["blank", "later", "early", "unmarked", "passage", "retelling", "manga", "unknown-unit"]),
                claim("next-claim", "next", EARLY, ["early"]),
                claim("branch-claim", "branch", FAMILY, ["millsage", "family", "another"])],
        knowledge=[dict(person=PERSON, claim="first-claim", at="first", revealed_in=EARLY,
                        state="knows", via="stated", review="text_checked", sources=["later", "passage"]),
                   dict(person=PERSON, claim="next-claim", at="next", revealed_in=EARLY,
                        state="knows", via="heard", review="text_checked", sources=["early"])],
    )


# 查询条件及所期望的各条判断证据，列表顺序也是主链接的优先顺序。
EVIDENCE_CASES = (
    (dict(unit=EARLY, at="first"), {"first-claim": ["passage", "early"]}),
    (dict(unit=EARLY, at="first", evidence="official"), {"first-claim": ["early"]}),
    (dict(unit=EARLY, evidence="official"), {"first-claim": ["early"], "next-claim": ["early"]}),
    (dict(unit=EARLY, evidence="interview"), {}),
    (dict(unit=LATER, at="first"), {"first-claim": ["passage", "later", "early"]}),
    (dict(unit=LATER, at="first", mode="reader"), {"first-claim": ["passage", "later", "early"]}),
    (dict(unit=MANGA, mode="reader"), {}),
    (dict(unit=RETELLING, mode="reader"), {}),
    (dict(unit=FAMILY, mode="reader"), {"branch-claim": ["family"]}),
    (dict(unit=FAMILY_ANOTHER, mode="reader"), {"branch-claim": ["family", "another"]}),
    (dict(unit=MILLSAGE, mode="reader"), {}),
)


class EvidenceScopeTests(unittest.TestCase):
    def test_scope_order_and_knowledge(self):
        data = evidence_fixture()
        for params, expected in EVIDENCE_CASES:
            with self.subTest(params=params):
                items = context(data, PERSON, **params)["items"]
                self.assertEqual({i["id"]: [s["id"] for s in i["sources"]] for i in items}, expected)
                for item in items:
                    self.assertEqual(item["link"], item["sources"][0]["link"])
        early = context(data, PERSON, EARLY, at="first")["items"][0]
        later = context(data, PERSON, LATER, at="first")["items"][0]
        self.assertEqual(early["knowledge_links"], ["#/doc/DOC-000001/ep1"])
        self.assertEqual(later["knowledge_links"], ["#/doc/DOC-000001/ep1", "https://example.invalid/later"])
        self.assertEqual(early["via"], "stated")

    def test_exact_registered_source_unit(self):
        source = dict(id="SRC-099999", kind="official", url="https://example.invalid/", locator="第 7 话")
        for group in ("events", "claims", "knowledge"):
            with self.subTest(group=group):
                data = load_json(SAMPLE)
                data[group][0]["sources"].append(source["id"])
                data["sources"].append(dict(source, visible_from=EARLY))
                validate(data)
                with self.assertRaisesRegex(ValueError, "不关联"):
                    data["sources"][-1]["visible_from"] = LATER
                    validate(data)
        data = load_json(SAMPLE)
        data["units"][0]["source"] = source["id"]
        data["sources"].append(dict(source, visible_from=EARLY))
        validate(data)
        data["sources"][-1]["visible_from"] = "BD-UNIT-9999"
        with self.assertRaisesRegex(ValueError, "未登记单元"):
            validate(data)

    def test_invalid_source_fields(self):
        for source in (
            dict(id="SRC-099999", kind="official", url="https://example.invalid/", locator="位置", visible_from=[EARLY]),
            dict(id="SRC-099999", kind="official", url="https://example.invalid/", locator=" ", visible_from=EARLY),
            dict(id="SRC-099999", kind="internal", doc="DOC-000001", anchor="ep7", cue="定位", visible_from=EARLY),
        ):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "格式"):
                data = load_json(SAMPLE)
                data["sources"].append(source)
                validate(data)

    def test_stated_requires_the_speaker_as_subject_and_confirmed_knowledge(self):
        data = load_json(SAMPLE)
        speaker = data["knowledge"][2]
        speaker["via"] = "stated"
        with self.assertRaisesRegex(ValueError, "本人明说"):
            validate(data)
        speaker["person"] = PERSON
        validate(data)
        alleged = deepcopy(data)
        alleged["knowledge"][2]["state"] = "believes"
        with self.assertRaisesRegex(ValueError, "本人明说"):
            validate(alleged)


if __name__ == "__main__":
    unittest.main()
