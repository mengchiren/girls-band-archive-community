"""数据登记与可见性规则。独立于框架、存储及文件系统。"""
from graphlib import TopologicalSorter
import re
import unicodedata


WORK_SHORTCUTS = {
    "BD-WORK-0001": "mygo", "BD-WORK-0002": "ave", "BD-WORK-0003": "game",
    "BD-WORK-0004": "mygo-film-first", "BD-WORK-0005": "mygo-film-second",
    "BD-WORK-0006": "ave-film",
    "BD-WORK-0011": "bd1", "BD-WORK-0012": "bd2", "BD-WORK-0013": "bd3",
    "BD-WORK-0014": "roselia1", "BD-WORK-0015": "roselia2", "BD-WORK-0016": "poppin-dream",
    "BD-WORK-0017": "film-live", "BD-WORK-0018": "film-live2",
    "BD-WORK-0021": "morfonication", "BD-WORK-0031": "yumemita", "BD-WORK-0041": "notes",
    "KON-WORK-0001": "kon", "KON-WORK-0002": "kon2", "KON-WORK-0003": "kon-film",
    "KON-WORK-0004": "kon-manga", "KON-WORK-0005": "kon-college",
    "KON-WORK-0006": "kon-highschool", "KON-WORK-0007": "kon-shuffle",
    "GBC-WORK-0001": "gbc", "GBC-WORK-0002": "gbc-game",
    "GBC-WORK-0003": "gbc-recap-front", "GBC-WORK-0004": "gbc-recap-back",
    "GBC-WORK-0005": "gbc-movie",
    "BTR-WORK-0001": "btr", "BTR-WORK-0002": "btr-manga", "BTR-WORK-0003": "btr-spin",
    "BTR-WORK-0004": "btr-re", "BTR-WORK-0005": "btr-rere",
    "BTR-WORK-0006": "btr-prequel", "BTR-WORK-0007": "btr2",
}

# 别名、原登记顺序、对外编号起点及各分线。活动归属按登记逐项声明。
NOTES_WORK = "BD-WORK-0041"
NOTES_ROUTES = {
    "notes-millsage": (range(101, 121), 1, "millsage", "main"),
    "notes-millsage-another": (range(121, 126), 1, "millsage", "another"),
    "notes-family": (range(201, 221), 1, "family", "main"),
    "notes-family-another": (range(221, 226), 1, "family", "another"),
    "notes-mygo": (range(301, 304), 21, "mygo", "extra"),
    "notes-ave": (range(311, 314), 21, "ave", "extra"),
    "notes-yume": (range(321, 324), 21, "yume", "extra"),
    "notes-event": (range(401, 415), 1, "", "event"),
}
NOTES_EVENT_BANDS = {
    401: "yume", 402: "millsage", 403: "family", 404: "family", 405: "family",
    406: "ave", 407: "ave", 408: "yume", 409: "millsage", 410: "millsage",
    411: "mygo", 412: "family", 413: "family", 414: "family",
}
NOTES_PRIOR_PHASES = {"main": {"main"}, "another": {"main", "another"},
                      "extra": {"extra"}, "event": {"main", "event"}}


def norm(text):
    return ''.join(unicodedata.normalize("NFKC", text).casefold().split())


def changes(registry, files):
    before = {v["path"]: v["sha256"] for v in registry["documents"]}
    added, removed = sorted(files.keys()-before.keys()), sorted(before.keys()-files.keys())
    return dict(added=added, removed=removed,
                edited=sorted(p for p in before.keys() & files.keys() if before[p] != files[p]),
                candidates=[{"old":o, "new":n} for o in removed for n in added if before[o] == files[n]])


def reserved_doc(number):
    return (10001 <= number <= 10012 or 11001 <= number <= 11099
            or 12001 <= number <= 12099 or number >= 20001)


def register(registry, files, moves=(), retire=(), declared=()):
    """在副本上登记扫描结果与明确声明的编号，保留历史路径及退役号。"""
    from copy import deepcopy
    out = deepcopy(registry)
    docs = {d["path"]: d for d in out["documents"]}
    retired_ids = {d["id"] for d in out["retired"]}
    retired_paths = {d["path"] for d in out["retired"]}
    known = [d["id"] for d in out["documents"] + out["retired"]]
    if any(not re.fullmatch(r"DOC-[0-9]{6,}", key) for key in known):
        raise ValueError("编号表包含格式无效的 DOC 编号")
    numbers = [int(key[4:]) for key in known]
    auto = out.get("auto_highest", out["highest"])
    if (out["version"] != "1.0" or len(docs) != len(out["documents"]) or
            len(set(numbers)) != len(numbers) or max([0]+numbers) > out["highest"] or
            not max([0]+[n for n in numbers if not reserved_doc(n)]) <= auto <= out["highest"]):
        raise ValueError("编号表版本、路径、退役号或最高号异常")
    for old, new in moves:
        if (old not in files and new in files and new in docs
                and out["moved"].get(old) == docs[new]["id"]):
            continue
        if old not in docs or old in files or new not in files or new in docs:
            raise ValueError(f"无法确认移动 {old} → {new}")
        if new in retired_paths:
            raise ValueError(f"移动目标属于退役路径 {new}")
        if new in out["moved"]:
            if out["moved"][new] != docs[old]["id"]:
                raise ValueError(f"旧路径属于另一文档 {new}")
            del out["moved"][new]
        docs[new] = docs.pop(old)
        docs[new]["path"] = new
        out["moved"][old] = docs[new]["id"]
    for key in retire:
        if key in retired_ids:
            continue
        paths = [p for p, row in docs.items() if row["id"] == key and p not in files]
        if len(paths) != 1:
            raise ValueError(f"找不到可退役的缺失文档 {key}")
        out["retired"].append(docs.pop(paths[0]))
        retired_paths.add(paths[0])
        retired_ids.add(key)
    missing = sorted(docs.keys()-files.keys())
    if missing:
        raise ValueError(f"有 {len(missing)} 份原文消失，先用 changes 核对移动或退役。首项 {missing[0]}")
    active = {d["id"]: p for p, d in docs.items()}
    declared_ids, declared_paths = set(), set()
    for item in declared:
        path, key = item["path"], item["id"]
        if not re.fullmatch(r"DOC-[0-9]{6,}", key) or key != f"DOC-{int(key[4:]):06d}":
            raise ValueError(f"声明的 DOC 编号格式无效 {key}")
        if key in declared_ids or path.casefold() in declared_paths:
            raise ValueError(f"不同登记重复定义文档 {key} {path}")
        declared_ids.add(key)
        declared_paths.add(path.casefold())
        if key in retired_ids:
            raise ValueError(f"登记引用退役文档 {key}")
        if key in active:
            if path != active[key] and (path in files or out["moved"].get(path) != key):
                raise ValueError(f"声明的路径与已登记文档编号冲突 {key} {path}")
            continue
        if path in docs or path in out["moved"] or path in retired_paths:
            raise ValueError(f"声明的编号与已登记路径冲突 {key} {path}")
        if path not in files:
            raise ValueError(f"声明的文档路径无原文 {key} {path}")
        if not reserved_doc(int(key[4:])):
            raise ValueError(f"未登记的显式编号须在预留段 {key} {path}")
        docs[path] = {"id": key, "path": path}
        active[key] = path
    for path in sorted(files):
        if path not in docs:
            if path in out["moved"] or path in retired_paths:
                raise ValueError(f"旧路径或退役路径被重新占用 {path}")
            auto += 1
            while auto < 20001 and reserved_doc(auto):
                auto += 1
            if auto >= 20001:
                raise ValueError("自动编号段已用完，新资料需要预留显式编号")
            docs[path] = {"id": f"DOC-{auto:06}", "path": path}
        docs[path]["sha256"] = files[path]
    out["auto_highest"] = auto
    out["highest"] = max([out["highest"], auto, *[int(key[4:]) for key in declared_ids]])
    out["documents"] = sorted(docs.values(), key=lambda d: d["id"])
    return out


def story_order(events):
    """拓扑排序用于展示。可见性另用可证明的先后路径判定。"""
    graph = {e["id"]: e.get("after", []) for e in events}
    return {k:i for i,k in enumerate(TopologicalSorter(graph).static_order(), 1)}


def unit_shortcut(work_id, seq):
    if work_id == NOTES_WORK:
        for shortcut, (numbers, start, _, _) in NOTES_ROUTES.items():
            if seq in numbers:
                return f"{shortcut}/{seq - numbers.start + start}"
    return f"{WORK_SHORTCUTS.get(work_id, work_id)}/{seq}"


def notes_scope(seq):
    for numbers, _, lane, phase in NOTES_ROUTES.values():
        if seq in numbers:
            return lane or NOTES_EVENT_BANDS.get(seq), phase
    return None, None


def resolve_unit(unit, works, units):
    if unit in units:
        return unit
    name, _, suffix = norm(unit).rpartition("/")
    cutoff = re.fullmatch(r"(seq|v)?([0-9]+)", suffix) if name else None
    if cutoff is None:
        name = norm(unit)
    if name in NOTES_ROUTES:
        numbers, start, _, _ = NOTES_ROUTES[name]
        if cutoff and cutoff[1] is None:
            seq = int(cutoff[2]) - start + numbers.start
            matches = [u["id"] for u in units.values() if u["work"] == NOTES_WORK and u["seq"] == seq]
            if seq in numbers and len(matches) == 1:
                return matches[0]
        raise ValueError(f"请指定截止单元，例如 {name}/{start}，或运行 units 查看")
    matches = [w for w in works.values() if name in
               {norm(w["id"]), norm(w["title"]), WORK_SHORTCUTS.get(w["id"])}]
    if len(matches) != 1:
        raise ValueError(f"未知或有歧义的截止单元 {unit}")
    work = matches[0]
    candidates = sorted((u for u in units.values() if u["work"] == work["id"]), key=lambda u: u["seq"])
    if cutoff is None and len(candidates) == 1:
        return candidates[0]["id"]
    if cutoff is None and candidates:
        raise ValueError(f"请指定截止单元，例如 {unit_shortcut(work['id'],candidates[0]['seq'])}，或运行 units 查看")
    if cutoff:
        field, number = cutoff[1], int(cutoff[2])
        if field != "v":
            for candidate in candidates:
                if candidate["seq"] == number:
                    return candidate["id"]
        if field != "seq" and work["medium"] == "manga":
            volumes = [u for u in candidates if re.search(fr"第\s*{number}\s*卷$", u["label"])]
            if len(volumes) == 1:
                return volumes[0]["id"]
    raise ValueError(f"作品没有所选截止单元 {unit}")


def context(library, person, unit, mode="perspective", kind="fact", medium="", review="", at="", evidence=""):
    people = [p for p in library["entities"] if "-CHAR-" in p["id"]]
    if person not in {p["id"] for p in people}:
        # 别名本身可能剧透真实身份。普通搜索支持全量别名，受限查询只接收主名或 ID。
        matches = [p for p in people if norm(person)==norm(p["name"])]
        if len(matches) != 1:
            raise ValueError("请使用无歧义的主档显示名或人物编号")
        person = matches[0]["id"]
    works = {w["id"]: w for w in library["works"]}
    units = {u["id"]:u for u in library["units"]}
    unit = resolve_unit(unit, works, units)
    events = {e["id"]:e for e in library["events"]}
    evidence_map = {s["id"]:s for s in library["sources"]}
    if unit not in units or person.split("-")[0] != unit.split("-")[0]:
        raise ValueError("必须提供同世界的有效截止单元编号")
    cutoff = works[units[unit]["work"]]
    cutoff_seq = units[unit]["seq"]
    cutoff_lane, cutoff_phase = notes_scope(cutoff_seq) if cutoff["id"] == NOTES_WORK else (None, None)
    if medium and cutoff["medium"] != medium:
        raise ValueError("媒介与截止单元不匹配")
    if mode not in ("perspective","reader") or kind not in ("all","fact","hypothesis","interpretation"):
        raise ValueError("视角或判断类型无效")
    if review not in ("","primary_checked","text_checked") or evidence not in (
        "", "internal","original","official","interview","secondary","recollection"
    ):
        raise ValueError("不支持的核验状态或证据类型")

    def visible(uid):
        u = units[uid]
        w = works[u["work"]]
        if w["track"] != cutoff["track"] or w["medium"] != cutoff["medium"]:
            return False
        if cutoff["id"] == NOTES_WORK and uid != unit:
            lane, phase = notes_scope(u["seq"])
            if (w["id"] != NOTES_WORK or not cutoff_lane or lane != cutoff_lane
                    or phase not in NOTES_PRIOR_PHASES[cutoff_phase]):
                return False
        return (w["track_order"],u["seq"]) <= (cutoff["track_order"],cutoff_seq)

    def history(key):
        todo, result = [key], set()
        while todo:
            current = todo.pop()
            if current not in result:
                result.add(current)
                todo.extend(events[current].get("after", []))
        return result

    scene_ids = [key for key, event in events.items() if visible(event["unit"])]
    visible_scenes = set(scene_ids)
    if at and at not in visible_scenes:
        raise ValueError("故事时点超出所选版本或观看进度")
    scope = history(at) & visible_scenes if at else visible_scenes
    trusted = {"text_checked","primary_checked"}
    def allowed(key):
        return key in scope and events[key]["review"] in trusted

    # 库内出处按单元原文定位筛选，外部出处按登记的披露单元筛选。
    def location(s):
        return s.get("doc"), s.get("anchor"), s.get("heading")

    visible_units = {uid for uid in units if visible(uid)}
    unit_sources = [evidence_map[units[uid]["source"]] for uid in visible_units]
    visible_refs = {location(s) for s in unit_sources if s["kind"] == "internal"}

    def permitted_source(s):
        if s["kind"] == "internal":
            return location(s) in visible_refs
        uid, locator = s.get("visible_from"), s.get("locator")
        return isinstance(uid, str) and uid in visible_units and isinstance(locator, str) and bool(locator.strip())

    def permitted(ids):
        sources = (evidence_map[i] for i in ids)
        return sorted((s for s in sources if permitted_source(s)), key=lambda s: s["kind"] != "internal")

    knowledge = {}
    for k in library["knowledge"]:
        if k["person"] == person and allowed(k["at"]) and visible(k["revealed_in"]):
            knowledge.setdefault(k["claim"], []).append(k)

    items = []
    for c in library["claims"]:
        if c["review"] not in trusted or (review and review != c["review"]):
            continue
        if kind != "all" and c["kind"] != kind:
            continue
        if not allowed(c["event"]) or not visible(c["revealed_in"]):
            continue
        e = events[c["event"]]
        rel = c.get("relation", {})
        via, when, know_sources = "", None, []
        if mode == "perspective":
            states = knowledge.get(c["id"], [])
            latest = [k for k in states if not any(k is not t and k["at"] in history(t["at"]) for t in states)]
            if (c["kind"] != "fact" or not latest or any(k["state"] != "knows" or
                    k["review"] not in trusted or k["via"] in {"unknown","inferred"} for k in latest)):
                continue
            k = latest[0]
            via, when = k["via"], k["at"]
            know_sources = permitted(k["sources"])
            if not know_sources:
                continue
        elif person not in {c["subject"],rel.get("target"),*(p["person"] for p in e["participants"])}:
            continue
        refs = [s for s in permitted(c["sources"]) if not evidence or s["kind"] == evidence]
        if not refs:
            continue
        # 只交付筛选后的独立陈述与定位，不拼接整段、未来终点或全人物档案。
        links = [s["link"] for s in refs]
        items.append(dict(id=c["id"], text=c["text"], kind=c["kind"], review=c["review"],
                          via=via, learned_at=when, event=e["id"], unit=c["revealed_in"], link=links[0],
                          sources=[{"id":s["id"],"kind":s["kind"],"link":s["link"]} for s in refs],
                          knowledge_links=[s["link"] for s in know_sources],
                          relation={k:v for k,v in rel.items() if k in ("type","target")} or None))
    items.sort(key=lambda i: events[i["event"]]["story_order"])
    return dict(person=person,unit=unit,mode=mode,at=at,medium=cutoff["medium"],scene_ids=scene_ids,items=items)
