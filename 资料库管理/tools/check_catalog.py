"""离线检查单份完整登记或当前资料库的合并输入。"""
import argparse
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    raise SystemExit("缺少 jsonschema 4.x，请在当前 Python 环境安装 tools/requirements.txt。")

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent
SAMPLE = BASE / "examples/bandori.json"
ROOTS = {"00_跨作品关联", "01_轻音少女", "02_MyGO!!!!!", "03_AveMujica",
         "04_哭泣少女乐队_GBC", "05_孤独摇滚_BTR", "BanG Dream!"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"JSON 重复字段 {k}")
        result[k] = v
    return result


def load_json(path):
    return parse_json(path.read_bytes())


def parse_json(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)


schema = load_json(BASE / "schema/catalog.schema.json")
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema, format_checker=FormatChecker())


def locate(src, text):
    """限于本库显式锚点与 ATX 标题。找不到时禁止退回整篇模糊匹配。"""
    lines = text.splitlines()
    if "anchor" in src:
        target = re.escape(src["anchor"])
        marker = re.compile(fr"""^\s*<a\s+id=["']{target}["']\s*></a>\s*$""")
    else:
        marker = re.compile(r"^(#{1,6})\s+" + re.escape(src["heading"]) + r"\s*$")
    starts = [n for n, line in enumerate(lines) if marker.fullmatch(line)]
    require(len(starts) == 1, f"{src['id']} 在 {src['doc']} 定位失败，共 {len(starts)} 处")
    start = starts[0] + 1
    end = len(lines)
    title = starts[0]
    if "anchor" in src:
        end = next((n for n in range(start, end) if re.match(r"^\s*<a\s+id=", lines[n])), end)
        title = next((n for n in range(start, end) if lines[n].strip()), end)
    if title < end and (heading := re.match(r"^(#{1,6})\s", lines[title])):
        stop = re.compile(r"^#{1," + str(len(heading[1])) + r"}\s")
        end = next((n for n in range(title + 1, end) if stop.match(lines[n])), end)
    count = "\n".join(lines[start:end]).count(src["cue"])
    require(count == 1, f"{src['id']} 定位短语应在目标段内恰好出现一次，实际 {count} 次")


def validate(data, root=ROOT):
    error = next(validator.iter_errors(data), None)
    if error:
        raise ValueError(f"格式 {error.json_path} {error.message[:200]}")

    records, used = {}, set()

    def unique(key, label):
        require(key not in used, f"{label}重复 {key}")
        used.add(key)

    def prefix(key):
        return key.partition("-")[0]

    def get(key, owner=None):
        require(key in records, f"{owner or '登记表'} 引用未登记编号 {key}")
        if owner:
            require(prefix(key) == prefix(owner), f"跨世界关联 {owner} → {key}")
        return records[key]

    for group in ("worlds", "works", "entities", "documents", "sources", "units", "events", "claims", "issues"):
        for item in data[group]:
            key = item["id"]
            require(key not in records, f"重复编号 {key}")
            records[key] = item
            if group in ("works", "entities", "units", "events", "claims"):
                get(prefix(key))

    for w in data["works"]:
        require(prefix(w["track"]) == prefix(w["id"]), f"{w['id']} 跨世界轨道")
        unique(("work", w["track"], w["track_order"]), "观看顺序")

    texts = {}
    for doc in data["documents"]:
        path = doc["path"]
        parts = path.split("/")
        require(parts[0] in ROOTS and ":" not in path and all(p not in ("", ".", "..") for p in parts),
                f"路径不在资料范围 {path}")
        file = (root / path).resolve()
        require(file.is_relative_to(root / parts[0]) and file.is_file(), f"无效路径 {path}")
        unique(("path", str(file).casefold()), "文档路径")
        texts[doc["id"]] = file.read_text("utf-8-sig")
        for key in doc.get("subjects", []) + doc.get("works", []):
            get(key)
        if doc["role"] in ("main", "season"):
            subject = doc["subjects"][0]
            for work in doc.get("works", []):
                get(work, subject)
            if doc["role"] == "main":
                unique(("main", subject), "主档")
            else:
                unique(("season", subject, doc["works"][0]), "分季档")

    for src in data["sources"]:
        if src["kind"] == "internal":
            get(src["doc"])
            locate(src, texts[src["doc"]])

    tracks, order = {}, {}
    source_units = set()
    for unit in data["units"]:
        key = unit["id"]
        work = get(unit["work"], key)
        unique(("seq", work["id"], unit["seq"]), "分集顺序")
        tracks[key] = work["track"]
        order[key] = work["track_order"], unit["seq"]
        src = get(unit["source"])
        source_units.add((src["id"], key))
        if "doc" in src:
            doc = get(src["doc"])
            require(work["id"] in doc.get("works", []), f"{key} 来源作品不匹配")
            expected = re.fullmatch(r"第\s*(\d+)\s*话", unit["label"])
            actual = re.fullmatch(r"ep(\d+)", src.get("anchor", ""))
            if doc["role"] == "episode" and expected and actual:
                require(int(expected[1]) == int(actual[1]), f"{key} 来源话号不匹配")

    def episode_ref(source):
        src = get(source)
        if "doc" in src and get(src["doc"])["role"] == "episode":
            return src["doc"], src.get("anchor", src.get("heading"))
        return None

    def evidence(row, *unit_ids):
        refs = [get(k) for k in row["sources"]]
        source_units.update((s["id"], unit_id) for s in refs for unit_id in unit_ids)
        if row["review"] == "primary_checked":
            require(any(s["kind"] in {"original", "official", "interview"} and s.get("checked_on")
                        for s in refs), f"{row.get('id', row.get('person'))} 缺已查阅的一手来源")

    def track_of(unit_id, owner):
        get(unit_id, owner)
        return tracks[unit_id]

    graph = {}
    event_tracks = {}
    for e in data["events"]:
        key = e["id"]
        evidence(e, e["unit"], *e.get("also_in", []))
        track = event_tracks[key] = track_of(e["unit"], key)
        graph[key] = set(e.get("after", []))
        for other in e.get("also_in", []):
            require(track_of(other, key) == track and order[other] > order[e["unit"]],
                    f"{key} 回看应在同版本首次呈现之后")
        refs = {episode_ref(s) for s in e["sources"]} - {None}
        first = episode_ref(get(e["unit"])["source"])
        if refs and first:
            require(first in refs, f"{key} 分集出处与单元不对应")
        for p in e["participants"]:
            get(p["person"], key)
            unique(("participant", key, p["person"]), "同一场景人物")
        if "place" in e:
            get(e["place"], key)
        for target in e.get("songs", []) + e.get("bands", []):
            get(target, key)
        for prior in graph[key]:
            prev = get(prior, key)
            require(track_of(prev["unit"], prior) == track, f"{key} 跨版本排序")
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as err:
        raise ValueError(f"故事先后成环 {err.args[1]}") from err

    def precedes(before, after):
        todo, seen = [after], set()
        while todo:
            key = todo.pop()
            if key == before:
                return True
            if key not in seen:
                todo.extend(graph[key])
                seen.add(key)
        return False

    for claim in data["claims"]:
        key = claim["id"]
        get(claim["subject"], key)
        get(claim["event"], key)
        evidence(claim, claim["revealed_in"])
        require(track_of(claim["revealed_in"], key) == event_tracks[claim["event"]], f"{key} 跨版本披露")
        if "relation" in claim:
            rel = claim["relation"]
            get(rel["target"], key)
            if "until_event" in rel:
                end = rel["until_event"]
                get(end, key)
                require(end != claim["event"] and precedes(claim["event"], end), f"{key} 关系终点不在起点后")

    for k in data["knowledge"]:
        person, at = k["person"], k["at"]
        get(person)
        claim = get(k["claim"], person)
        get(at, person)
        evidence(k, k["revealed_in"])
        unique(("knowledge", person, k["claim"], at), "知情记录")
        require(event_tracks[claim["event"]] == event_tracks[at] == track_of(k["revealed_in"], person),
                f"{person} 跨版本知情")
        if k["state"] == "knows":
            require(claim["kind"] == "fact" and claim["review"] not in ("pending", "disputed"),
                    f"{person} 只能确认有依据的事实")
            require(precedes(claim["event"], at), f"{person} 已知时点缺少先后依据")
            require(order[k["revealed_in"]] >= order[claim["revealed_in"]],
                    f"{person} 知情披露早于相关事实")
        if k["via"] == "seen":
            require(any(p["person"] == person and p["role"] in {"performer", "audience", "present"}
                        for p in get(claim["event"])["participants"]),
                    f"{person} 目击缺少对应场景的在场记录")
        if k["via"] == "stated":
            require(k["state"] == "knows" and claim["subject"] == person and at == claim["event"]
                    and any(p["person"] == person for p in get(at)["participants"]),
                    f"{person} 本人明说要求在发言场景本人明确陈述自己的事实")

    for src in data["sources"]:
        if uid := src.get("visible_from"):
            require(uid in tracks, f"{src['id']} visible_from 引用未登记单元 {uid}")
            require((src["id"], uid) in source_units,
                    f"{src['id']} visible_from {uid} 与来源的单元、事件或披露记录不关联")

    for issue in data["issues"]:
        get(issue["target"])
        require(not issue["target"].startswith("ISS-"), f"{issue['id']} 疑点应指向具体资料")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=SAMPLE)
    parser.add_argument("--merged", action="store_true", help="离线核对正式输入、编号和来源，不写索引")
    args = parser.parse_args()
    try:
        if args.merged:
            import sys
            sys.path[:0] = [str(BASE), str(BASE / "app")]
            from adapters.files.source import Files
            from application.catalog.model import register

            source = Files(BASE)
            inputs = source.inputs()
            registry = register(source.registry(), source.scan(), declared=inputs[0]["documents"])
            data = source.read(registry, inputs=inputs)["library"]
        else:
            data = load_json(args.file)
            validate(data)
    except (ValueError, OSError, KeyError) as err:
        parser.exit(1, f"校验失败　{err}\n")
    print("校验通过　" + "  ".join(f"{k}={len(v)}" for k, v in data.items() if isinstance(v, list)))
