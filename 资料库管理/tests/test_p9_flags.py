"""疑点小节预览与派生提示的定位回归。"""
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE), str(BASE / "app")]
from adapters.files.render import publish, render


class FlagTests(unittest.TestCase):
    def page(self, markdown):
        doc = {"id": "DOC-TEST", "path": "作品/档案.md"}
        return render(doc, markdown, {doc["path"]: doc["id"]}, {})

    def test_preview_includes_prose_and_list_and_stops_at_peer_heading(self):
        page = self.page("""
<a id="unverified"></a>

## 待考与存疑

日期有两种写法。

- 官网只列出月份。
- 访谈原话待核。
  - 译文有两版。

### 来源差异

纸本与网页的署名不同。

## 下一章

另一场活动不属于这个小节。
""")
        flag, = page["flags"]
        self.assertEqual(flag["link"], "#/doc/DOC-TEST/" + page["titles"]["待考与存疑"])
        self.assertIn("unverified", page["anchors"])
        for cue in ("日期有两种写法", "官网只列出月份", "访谈原话待核", "译文有两版", "纸本与网页"):
            self.assertIn(cue, flag["note"])
        self.assertEqual(flag["note"].count("译文有两版"), 1)
        self.assertNotIn("另一场活动", flag["note"])

    def test_preview_is_bounded_and_full_section_remains_in_reading_page(self):
        page = self.page("### 存疑\n\n- " + "一" * 420 + "\n- 最后一个待核项\n\n## 后续\n\n其他内容")
        flag, = page["flags"]
        self.assertLess(len(flag["note"]), 400)
        self.assertTrue(flag["note"].endswith("（其余见原文）"))
        self.assertIn("最后一个待核项", page["html"])
        self.assertIn(flag["link"].rsplit("/", 1)[-1], page["anchors"])

    def test_nested_repeat_suppressed_but_separate_positions_preserved(self):
        page = self.page("""
- 第一处作者署名说明。
  - 作者署名存疑。

- 作者署名存疑。

- 海报时间存疑。
  - 实际登台时间存疑。
""")
        flags = page["flags"]
        self.assertEqual([f["note"] for f in flags], [
            "作者署名存疑。", "作者署名存疑。", "海报时间存疑。", "实际登台时间存疑。",
        ])
        self.assertEqual([f["id"] for f in flags], [f"FLAG-DOC-TEST-{i}" for i in (2, 4, 6, 7)])
        self.assertEqual(len({f["link"] for f in flags}), 4)

    def test_empty_section_and_marker_guidance_do_not_create_issues(self):
        page = self.page("""
### 存疑

### 来源

这里是下一小节。

文中用「存疑」代表尚待核验。

正文中统一使用存疑标记。

```markdown
存疑：填写模板示例
```

实际开演日期仍存疑。
""")
        flag, = page["flags"]
        self.assertEqual(flag["note"], "实际开演日期仍存疑。")

    def test_publish_preserves_formal_issue_and_derived_number(self):
        page = self.page("## 存疑\n\n## 其他\n\n实际开演日期仍存疑。")
        formal = {"id": "ISSUE-1", "target": "DOC-TEST", "status": "deferred", "note": "人工记录"}
        data = {
            "documents": [{"id": "DOC-TEST", "role": "reference"}],
            "issues": [formal],
            "entities": [], "sources": [], "units": [], "events": [], "claims": [],
        }
        publish(data, {"DOC-TEST": page}, [])
        self.assertEqual(data["issues"][0], {
            "id": "ISSUE-1", "target": "DOC-TEST", "status": "deferred",
            "note": "人工记录", "link": "#/doc/DOC-TEST",
        })
        self.assertEqual(data["issues"][1]["id"], "FLAG-DOC-TEST-2")
        self.assertEqual(data["issues"][1]["origin"], "marker")

    def test_broken_fragment_is_reported_on_the_linking_document(self):
        origin = {"id": "DOC-ORIGIN", "path": "作品/来源.md", "role": "reference"}
        target = {"id": "DOC-TARGET", "path": "作品/目标.md", "role": "reference"}
        paths = {doc["path"]: doc["id"] for doc in (origin, target)}
        pages = {
            origin["id"]: render(origin, "## 出处\n\n[正文](目标.md#missing)", paths, {}),
            target["id"]: render(target, "## 目标", paths, {}),
        }
        data = {
            "documents": [origin, target],
            "issues": [], "entities": [], "sources": [], "units": [], "events": [], "claims": [],
        }
        publish(data, pages, [])
        source_page = pages[origin["id"]]
        self.assertEqual(source_page["broken"], [{
            "doc": "DOC-ORIGIN",
            "href": "#/doc/DOC-TARGET/missing",
            "link": "#/doc/DOC-ORIGIN/" + source_page["blocks"][-1][0],
        }])
        self.assertEqual(pages[target["id"]]["broken"], [])


if __name__ == "__main__":
    unittest.main()
