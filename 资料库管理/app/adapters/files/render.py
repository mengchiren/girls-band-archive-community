"""离线阅读页。只保留本库需要的 HTML 标签，所有路径都查登记表。"""
import posixpath
import unicodedata
import re
from urllib.parse import unquote, quote, urlsplit
from lxml import html
import nh3
from markdown_it import MarkdownIt

MD = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")
TAGS = set("h1 h2 h3 h4 h5 h6 p a br hr div ul ol li strong b em i del s blockquote pre code table thead tbody tr th td sup sub details summary".split())
BLOCKS = set("h1 h2 h3 h4 h5 h6 p li tr pre summary".split())


def link(doc, anchor=""):
    return "#/doc/" + doc + ("/" + quote(anchor, safe="") if anchor else "")


def clean(node):
    return " ".join(node.text_content().split())


def render(doc, markdown, paths, legacy):
    key, path = doc["id"], doc["path"]
    def local_link(match):
        rel=match[1]
        target=posixpath.normpath(posixpath.join(posixpath.dirname(path),rel))
        if " " in rel and target in paths:
            return "](<"+rel+">)"
        return match[0]
    markdown=re.sub(r"\]\(([^()<>\n]+\.md)\)",local_link,markdown)
    raw = nh3.clean(MD.render(markdown),tags=TAGS,attributes={"a":{"href","id"}},
                    url_schemes={"http","https"},link_rel=None)
    root = html.fragment_fromstring(raw,create_parent="article")
    blocks, refs, edges, flags, unresolved, anchors, titles = [], [], [], [], [], set(), {}
    current = ""
    positions, levels = {}, {}
    for n,node in enumerate(list(root.iterdescendants())):
        if node.tag == "a" and node.get("id"):
            current = node.get("id")
            anchors.add(current)
            positions[current] = len(blocks)
        if node.tag in BLOCKS:
            current = f"p{n}"
            node.set("id",current)
            anchors.add(current)
            text = clean(node)
            if node.tag.startswith("h"):
                titles[text] = current
                positions[current] = len(blocks)
                levels[len(blocks)] = int(node.tag[1])
                slug = "".join(ch.lower() for ch in text if ch in "_- " or
                               not unicodedata.category(ch).startswith(("P","S"))).replace(" ","-")
                if slug and slug not in anchors:
                    node.addprevious(html.Element("span",id=slug))
                    anchors.add(slug)
            if text:
                blocks.append((current,text))
                if "存疑" in text and not any(term in text for term in ("存疑标记","存疑」表示","无存疑","没有存疑")):
                    pos = text.index("存疑")
                    flags.append({"target":key,"note":text[max(0,pos-42):pos+145],"link":link(key,current),"status":"open"})
        href = node.get("href")
        if node.tag != "a" or not href:
            continue
        href = href.strip()
        if href.lower().startswith(("https://","http://")):
            node.set("target","_blank")
            node.set("rel","noopener noreferrer")
            refs.append(dict(doc=key,title=clean(node) or href,url=href,link=link(key,current)))
            continue
        node.attrib.pop("href",None)
        if href.startswith(("//","/")):
            continue
        rel, _, frag = href.partition("#")
        target = posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(rel))) if rel else path
        frag = unquote(frag)
        if target in paths:
            dest = paths[target]
            node.set("href",link(dest, frag))
            edges.append((dest, frag, current))
        elif target in legacy:
            node.set("href","/legacy/"+legacy[target]+("#"+quote(frag) if frag else ""))
            node.set("target","_blank")
            node.set("rel","noopener noreferrer")
        else:
            unresolved.append({"doc":key,"href":href,"link":link(key,current)})
    title = clean(root.find(".//h1")) if root.find(".//h1") is not None else posixpath.basename(path)[:-3]
    seen = {r["url"] for r in refs}
    for anchor,text in blocks:
        for url in re.findall(r'https?://[^\s<>"【】（），。；]+',text):
            url=url.rstrip("、.）】]。")
            if url not in seen and not any(ch in url for ch in ('"',"<",">")):
                refs.append(dict(doc=key,title=text[:96],url=url,link=link(key,anchor)))
                seen.add(url)
    folder, *rest = path.split("/")
    category = re.sub(r"^\d+_","",rest[0]) if len(rest)>1 else ("跨作品关联" if folder.startswith("00_") else "导读")
    category = {"人物档案":"角色","动画剧情详解":"剧情详解","统一世界观":"世界观"}.get(category,category)
    doc.update(folder=folder,category=category,title=title,chars=len(markdown),works=doc.get("works",[]),
               subjects=doc.get("subjects",[]))
    return dict(html=html.tostring(root,encoding="unicode",method="html"),blocks=blocks,
                refs=refs,edges=edges,flags=flags,broken=unresolved,anchors=anchors,titles=titles,
                positions=positions,levels=levels)


def pin_sources(sources,pages):
    """给每条出处插入稳定的编号，落在引用短语所属的段落。"""
    trees={}
    for src in sources:
        if "doc" not in src:
            src["link"] = src["url"]
            continue
        doc=src["doc"]
        page = pages[doc]
        anchor = src.get("anchor") or page["titles"].get(" ".join(src["heading"].split()))
        if anchor not in page["positions"]:
            raise ValueError(f"阅读页来源无法定位 {src['id']}")
        start=page["positions"][anchor]
        levels=page["levels"]
        limit=next((i for i in levels if i>start and levels[i]<=levels.get(start,6)),len(page["blocks"]))
        cue = " ".join(src["cue"].split())
        candidates=[key for key,text in page["blocks"][start:limit] if cue in text]
        if not candidates:
            raise ValueError(f"出处缺少可读段落 {src['id']}")
        dest=candidates[-1]  # 嵌套列表取内层段落
        src.update(section_link=link(doc,anchor),paragraph=dest)
        if doc not in trees:
            root=html.fromstring(page["html"])
            trees[doc]=(root,{n.get("id"):n for n in root.iterdescendants() if n.get("id")})
        target=trees[doc][1][dest]
        if target.tag in ("tr","li"):
            src["link"]=link(doc,dest)
        else:
            target.addprevious(html.Element("span",id=src["id"]))
            page["anchors"].add(src["id"])
            src["link"]=link(doc,src["id"])
    for doc,(tree,_) in trees.items():
        pages[doc]["html"]=html.tostring(tree,encoding="unicode",method="html")


def publish(data, pages, people):
    """补上阅读地址和反向关联，保留核对过的记录，派生标记不写回。"""
    index = {p["id"]:p for p in people}
    for obj in data["entities"]:
        if "-CHAR-" in obj["id"]:
            p = index.get(obj["id"],{})
            obj.update(group=p.get("group",""), note=p.get("note",""), aliases=obj.get("aliases",[]),
                       main="",seasons=[])
    entities = {e["id"]:e for e in data["entities"]}
    for doc in data["documents"]:
        if doc["role"] in ("main","season"):
            obj = entities[doc["subjects"][0]]
            if doc["role"] == "main":
                obj["main"] = doc["id"]
            else:
                obj.setdefault("seasons",[]).append(doc["id"])
    pin_sources(data["sources"],pages)
    links = {d["id"]:link(d["id"]) for d in data["documents"]}
    links.update({s["id"]:s["link"] for s in data["sources"]})
    links.update({k:link(o["main"]) for k,o in entities.items() if o.get("main")})
    for group in ("units","events","claims"):
        for row in data[group]:
            links[row["id"]] = links[row["source"] if group=="units" else row["sources"][0]]
    for issue in data["issues"]:
        issue["link"] = links.get(issue["target"],"")
    for doc_id,page in pages.items():
        for i,issue in enumerate(page["flags"],1):
            data["issues"].append(dict(issue,id=f"FLAG-{doc_id}-{i}",origin="marker"))
        for dest,frag,anchor in page["edges"]:
            if frag and frag not in pages[dest]["anchors"]:
                page["broken"].append(dict(doc=doc_id,href=link(dest,frag),link=link(doc_id,anchor)))
