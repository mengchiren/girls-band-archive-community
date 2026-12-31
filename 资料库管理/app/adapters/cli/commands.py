import argparse
import json
from application.catalog.model import unit_shortcut


def arguments():
    parser = argparse.ArgumentParser(description="少女乐队资料库 · 本地命令")
    sub=parser.add_subparsers(dest="cmd",required=True)
    for name in ("trial","changes","issues","check","units"):
        sub.add_parser(name)
    build=sub.add_parser("build")
    build.add_argument("--move",nargs=2,action="append",default=[],metavar=("原路径","现路径"))
    build.add_argument("--retire",action="append",default=[])
    search=sub.add_parser("search")
    search.add_argument("q",nargs="?",default="")
    search.add_argument("--folder",default="")
    search.add_argument("--category",default="")
    search.add_argument("--offset",type=int,default=0)
    search.add_argument("--limit",type=int,default=10)
    ctx=sub.add_parser("context")
    ctx.add_argument("--person",required=True)
    ctx.add_argument("--unit",required=True)
    ctx.add_argument("--mode",default="perspective")
    ctx.add_argument("--kind",default="fact")
    ctx.add_argument("--format",choices=["json","markdown"],default="json")
    for field in ("medium","review","at","evidence"):
        ctx.add_argument("--"+field,default="")
    server=sub.add_parser("serve")
    server.add_argument("--port",type=int,default=8765)
    server.add_argument("--open",action="store_true")
    return vars(parser.parse_args())


def shortcuts(data):
    works={w["id"]:w for w in data["works"]}
    result={}
    for unit in sorted(data["units"],key=lambda u:(u["work"],u["seq"])):
        work=works[unit["work"]]
        shortcut=unit_shortcut(unit["work"],unit["seq"])
        result[shortcut]={"id":unit["id"],"title":work["title"]+" · "+unit["label"],"medium":work["medium"]}
    return result


def writing_result(data,result):
    names={e["id"]:e["name"] for e in data["entities"]}
    captions={x["id"]:x["title"] for x in shortcuts(data).values()}
    kind={"fact":"剧情陈述","interpretation":"解读","hypothesis":"假设"}
    via={"seen":"目击","heard":"听见","told":"转述","stated":"本人明说","":"读者可见"}
    lines=[f'# {names[result["person"]]} · 截至 {captions[result["unit"]]}',
           "只列有知情依据的事实。" if result["mode"]=="perspective" else "读者可见的内容不能自动视为人物所知。",
           "未列出不表示一定不知情。原文页面含完整章节，可能剧透。"]
    if result["at"]:
        lines.append("故事截止事件 "+result["at"])
    if not result["items"]:
        lines.append("目前没有匹配的已登记资料。")

    def target(link):
        return "http://127.0.0.1:8765/"+link if link.startswith("#/doc/") else link

    for row in result["items"]:
        source="已核一手" if row["review"]=="primary_checked" else "已对照文字"
        tags=" · ".join([kind[row["kind"]],via[row["via"]],source,captions[row["unit"]]])
        link="[原文]("+target(row["link"])+")"
        if row["knowledge_links"] and row["knowledge_links"][0]!=row["link"]:
            link+=" · [知情依据]("+target(row["knowledge_links"][0])+")"
        lines.append(f'- {row["text"]}（{tags}）{link}')
    return "\n\n".join(lines)


def run(catalog,command,opts):
    if command=="trial":
        result=catalog.build(trial=True)
    elif command=="changes":
        result=catalog.diff()
    elif command=="build":
        result=catalog.build(moves=opts["move"],retire=opts["retire"])
    elif command=="issues":
        result=catalog.index.library()["issues"]
    elif command=="check":
        changed=catalog.diff()
        data=catalog.index.library()
        entries={d["path"]:d["id"] for d in data["documents"]}
        if (any(changed.values()) or catalog.index.meta("registry")!=catalog.source.registry()
                or entries!={r["path"]:r["id"] for r in catalog.source.registry()["documents"]}):
            raise ValueError("索引与登记、正文未同步，请查看 changes")
        result={"paths":len(entries),"broken":catalog.index.meta("broken")}
    elif command=="search":
        result=catalog.search(**opts)
    elif command=="units":
        result=shortcuts(catalog.index.library())
    elif command=="context":
        fmt=opts.pop("format")
        result=catalog.context(**opts)
        if fmt=="markdown":
            print(writing_result(catalog.index.library(),result))
            return
    print(json.dumps(result,ensure_ascii=False,indent=2))
