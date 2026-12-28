from pathlib import Path
import hashlib
import json
import os
from tempfile import NamedTemporaryFile
from tools import check_catalog as rules
from application.catalog.model import story_order
from .render import render, publish

LEGACY = {"BanG Dream!/00_总索引/邦多利世界资料库.html":"bandori",
          "BanG Dream!/03_人物档案/十人与两场雨.html":"duet",
          "BanG Dream!/05_游戏剧情补充/邦多利剧情检索.html":"game",
          "轻音少女全库调研记录.md":"kon-review","轻音少女逐篇证据.md":"kon-sources","README.md":"home"}

LAYERS = ("tv.json", "supplements.json", "btr_tv.json", "btr_manga.json", "btr_films.json")
PEOPLE = ("people.json", "btr_people.json")
TV_ISSUE_IDS = {f"ISS-01000{i}": f"ISS-01100{i}" for i in range(1, 5)}
COLLECTIONS = set(rules.schema["properties"]) - {"version"}


def dump(path, value):
    path.parent.mkdir(exist_ok=True,parents=True)
    with NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as out:
        temp = Path(out.name)
        json.dump(value,out,ensure_ascii=False,indent=2)
        out.write("\n")
    try:
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def assign(path):
    folder = path.split("/")[0]
    if folder.startswith("02_"):
        return ["BD-WORK-0001"]
    if folder.startswith("03_"):
        return ["BD-WORK-0002"]
    if folder.startswith("04_"):
        return ["GBC-WORK-0002" if "游戏" in path else "GBC-WORK-0001"]
    if folder.startswith("01_"):
        if "/04_剧情详解/04_电影" in path:
            return ["KON-WORK-0003"]
        if "/04_剧情详解/01_" in path:
            return ["KON-WORK-0001"]
        if "/04_剧情详解/02_" in path or "/04_剧情详解/03_" in path:
            return ["KON-WORK-0002"]
        return ["KON-WORK-0001","KON-WORK-0002"]
    if folder == "05_孤独摇滚_BTR":
        if "/04_剧情详解/" in path:
            return ["BTR-WORK-0001"]
        if "/07_漫画后续" in path or "/02_漫画与外传的人物关系.md" in path:
            return ["BTR-WORK-0002", "BTR-WORK-0003"]
        if "/01_世界观/" in path and "/00_世界观索引.md" not in path:
            return ["BTR-WORK-0001"]
    if "/05_游戏剧情补充/" in path:
        return ["BD-WORK-0003"]
    return []


def merge_layers(fragments, registered_people):
    data = {key: [] for key in rules.schema["required"] if key != "version"}
    data["version"] = "1.0"
    owners = {}
    for name, fragment in fragments:
        if not isinstance(fragment, dict) or fragment.get("version", "1.0") != "1.0":
            raise ValueError(f"不支持的登记文件或版本 {name}")
        for key, rows in fragment.items():
            if key == "version":
                continue
            if key not in COLLECTIONS or not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
                raise ValueError(f"登记集合无效 {name} / {key}")
            if name == "btr_tv.json" and key == "issues":
                rows = [{**row, "id": TV_ISSUE_IDS.get(row["id"], row["id"])} for row in rows]
            if key != "knowledge":
                for row in rows:
                    record = row["id"]
                    if not isinstance(record, str):
                        raise ValueError(f"编号格式无效 {name} / {key}")
                    if record in owners:
                        raise ValueError(f"重复编号 {record}（{owners[record]}、{name}）")
                    if key == "entities" and name.startswith("expansions/") and record in registered_people:
                        raise ValueError(f"重复编号 {record}（人物登记、{name}）")
                    owners[record] = name
            data[key].extend(rows)
    return data


def merge_people(inputs, data):
    existing = {i["id"]:i for i in data["entities"]}
    people, bindings = {}, {}
    for name, register in inputs:
        for person in register["people"]:
            key = person["id"]
            if key in people:
                raise ValueError(f"重复人物登记 {key}")
            if key in existing and existing[key]["name"].replace(" ","") != person["name"].replace(" ",""):
                raise ValueError(f"人物姓名不一致 {key} {existing[key]['name']} {person['name']}")
            row = existing.get(key,{"id":key,"name":person["name"]})
            aliases = sorted(set(person.get("aliases",[])+row.get("aliases",[]))-{row["name"],""})
            if aliases:
                row["aliases"] = aliases
            if key not in existing:
                data["entities"].append(row)
            people[key] = person
            for path in [person["main"],*person.get("seasons",[])]:
                if path in bindings:
                    raise ValueError(f"重复使用人物文档 {path}")
                bindings[path] = (key,"main" if path == person["main"] else "season")
        for i, issue in enumerate(register["issues"], 1):
            issue_id = issue.get("id")
            if not issue_id:
                if name == "people.json":
                    issue_id = f"ISS-{10000+i:06d}"
                else:
                    target = issue["target"]
                    if not target.startswith("BTR-CHAR-") or not 1 <= int(target[9:]) <= 99:
                        raise ValueError(f"BTR 人物新疑点须明确指定编号 {target}")
                    issue_id = f"ISS-{12000+int(target[9:]):06d}"
            data["issues"].append({**issue,"id":issue_id})
    return people, bindings


def assemble(data, registry, people, bindings):
    db = {d["id"]:d for d in registry["documents"]}
    paths = {d["path"]:d["id"] for d in db.values()}
    for path,key in registry["moved"].items():
        if path in paths and paths[path] != key:
            raise ValueError(f"旧路径与活动文档冲突 {path}")
        if key in db:
            paths[path] = key
    for path in bindings:
        if path not in paths:
            raise ValueError(f"人物主档或分季档未登记 {path}")
    by_id = {paths[p]:v for p,v in bindings.items()}
    if len(by_id) != len(bindings):
        raise ValueError("不同人物档路径同时指向同一文档编号")
    pre = {d["id"]:d for d in data["documents"]}
    if len(pre)!=len(data["documents"]):
        raise ValueError("不同登记文件重复定义文档")
    if not pre.keys() <= db.keys():
        raise ValueError("正式资料不能退役已被场景引用的文档")
    for key,base in db.items():
        path = base["path"]
        if key in pre:
            doc = pre[key]
            if paths.get(doc["path"]) != key:
                raise ValueError(f"样例与正式编号冲突 {key}")
            doc["path"] = path
        else:
            role = "index" if "/00_" in path else "episode" if "剧情详解/" in path else "topic"
            doc = dict(id=key,path=path,role=role,stage="draft")
            works = assign(path)
            if works:
                doc["works"] = works
            data["documents"].append(doc)
        if key in by_id:
            who,role = by_id[key]
            person = people[who]
            group = person.get("group", "")
            if key in pre and (doc["role"] != role or doc.get("subjects") != [who]):
                raise ValueError(f"人物档角色或主体与文档声明冲突 {key} {path}")
            doc.update(subjects=[who],role=role)
            if key in pre:
                continue
            if role == "main" and "works" in person:
                doc["works"] = person["works"]
            if group.startswith("First Riff"):
                doc["works"]=["GBC-WORK-0002"]
            if group.startswith("漫画"):
                doc.pop("works",None)
            if role=="main" and who.startswith("BD-CHAR-") and int(who.split("-")[-1])<=10:
                doc["works"]=["BD-WORK-0001","BD-WORK-0002"]
            if path.startswith(("BanG Dream!/03_", "01_", "04_", "05_")) and doc["stage"] == "draft":
                doc["stage"]="expanded"
    return paths


class Files:
    def __init__(self,base):
        self.base,self.root = base,base.parent
        self.catalog = base/"catalog"
        self.manifest = self.catalog/"documents.json"

    def catalog_files(self):
        expansions = sorted((self.catalog/"expansions").glob("*.json"))
        return [*(self.catalog/p for p in (*LAYERS, *PEOPLE)), *expansions]

    def fingerprints(self):
        return {p.relative_to(self.catalog).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.catalog_files()}

    def inputs(self):
        files = {p.relative_to(self.catalog).as_posix(): p.read_bytes() for p in self.catalog_files()}
        people_inputs = [(name, rules.parse_json(files[name])) for name in PEOPLE]
        registered_people = {person["id"] for _, file in people_inputs for person in file["people"]}
        fragments = ((name, rules.parse_json(raw)) for name, raw in files.items() if name not in PEOPLE)
        data = merge_layers(fragments, registered_people)
        people, bindings = merge_people(people_inputs, data)
        fingerprints = {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}
        return data, people, bindings, fingerprints

    def scan(self):
        files = {}
        for folder in sorted(rules.ROOTS):
            top = self.root/folder
            if not top.is_dir() or top.resolve()!=top:
                raise ValueError(f"资料目录缺失或被重定向 {folder}")
            for file in sorted(top.rglob("*.md")):
                if not file.is_file() or not file.resolve().is_relative_to(top):
                    raise ValueError(f"原文路径无效 {file}")
                files[file.relative_to(self.root).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
        return files

    def registry(self):
        return rules.load_json(self.manifest)

    def commit(self,registry):
        if registry != self.registry():
            dump(self.manifest,registry)

    def read(self,registry,trial=False,inputs=None):
        if trial:
            data = rules.load_json(self.base/"examples/bandori.json")
            people = {}
            paths = {d["path"]:d["id"] for d in data["documents"]}
        else:
            data, people, bindings, _ = self.inputs() if inputs is None else inputs
            paths = assemble(data,registry,people,bindings)
        rules.validate(data,root=self.root)
        order = story_order(data["events"])
        for row in data["events"]:
            row["story_order"] = order[row["id"]]
        pages = {d["id"]:render(d, (self.root/d["path"]).read_text("utf-8-sig"),paths,LEGACY)
                 for d in data["documents"]}
        publish(data,pages,people.values())
        if not trial:
            missing = [e["name"] for e in data["entities"] if "-CHAR-" in e["id"] and not e.get("main")]
            if missing:
                raise ValueError(f"人物缺少主档 {missing}")
        return dict(library=data,pages=pages)
