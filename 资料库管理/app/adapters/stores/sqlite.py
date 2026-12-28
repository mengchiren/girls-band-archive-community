"""可重建的本地索引。写入单独的文件，通过对账后发布。"""
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import os
import shutil
import sqlite3

from application.catalog.model import norm
from adapters.files.render import link


def encode(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":"))


SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE documents(id TEXT PRIMARY KEY,path TEXT NOT NULL UNIQUE COLLATE NOCASE,
 title TEXT,folder TEXT,category TEXT,role TEXT,html TEXT,body TEXT,heading TEXT);
CREATE TABLE paragraphs(doc TEXT REFERENCES documents, anchor TEXT, text TEXT, needle TEXT,
 PRIMARY KEY(doc,anchor));
CREATE TABLE links(doc TEXT REFERENCES documents, target TEXT REFERENCES documents, anchor TEXT);
CREATE INDEX inbound ON links(target);
CREATE TABLE refs(doc TEXT REFERENCES documents, title TEXT, url TEXT, link TEXT);
CREATE TABLE records(kind TEXT NOT NULL,id TEXT PRIMARY KEY,payload TEXT NOT NULL CHECK(json_valid(payload)));
CREATE TABLE aliases(entity TEXT REFERENCES records, name TEXT, needle TEXT, PRIMARY KEY(entity,name));
CREATE TABLE subject(doc TEXT REFERENCES documents, entity TEXT REFERENCES records,role TEXT,
 PRIMARY KEY(doc,entity));
CREATE UNIQUE INDEX one_main ON subject(entity) WHERE role='main';
CREATE TABLE document_work(doc TEXT REFERENCES documents, work TEXT REFERENCES records, PRIMARY KEY(doc,work));
CREATE TABLE participants(event TEXT REFERENCES records, person TEXT REFERENCES records, role TEXT,
 PRIMARY KEY(event,person));
CREATE TABLE evidence(owner TEXT REFERENCES records, source TEXT REFERENCES records,PRIMARY KEY(owner,source));
CREATE TABLE knowledge(person TEXT REFERENCES records, claim TEXT REFERENCES records, moment TEXT REFERENCES records,
 state TEXT, payload TEXT, PRIMARY KEY(person,claim,moment));
CREATE TABLE meta(key TEXT PRIMARY KEY, val TEXT);
"""


def write_db(con, snapshot):
    data,pages = snapshot["library"],snapshot["pages"]
    con.executescript(SCHEMA)
    records = [(k,i["id"],encode(i)) for k,rows in data.items()
               if k not in ("version","knowledge") for i in rows]
    con.executemany("INSERT INTO records VALUES(?,?,?)",records)
    people = {e["id"]:e for e in data["entities"]}
    con.executemany("INSERT INTO aliases VALUES(?,?,?)",
                    ((k,s,norm(s)) for k,e in people.items()
                     for s in dict.fromkeys([e["name"],*e.get("aliases",[])])))
    for d in data["documents"]:
        key = d["id"]
        page = pages[key]
        body = "\n".join(norm(s) for _,s in page["blocks"])
        title = norm(d["title"])+" "+norm(Path(d["path"]).stem)
        for obj in d["subjects"]:
            title += " "+" ".join(norm(s) for s in [people[obj]["name"],*people[obj].get("aliases",[])])
        con.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?)",
                    (key,d["path"],d["title"],d["folder"],d["category"],d["role"],page["html"],body,title))
        con.executemany("INSERT INTO paragraphs VALUES(?,?,?,?)",
                        ((key,a,t,norm(t)) for a,t in page["blocks"]))
        con.executemany("INSERT INTO refs VALUES(:doc,:title,:url,:link)",page["refs"])
        con.executemany("INSERT INTO subject VALUES(?,?,?)",((key,o,d["role"]) for o in d["subjects"]))
        con.executemany("INSERT INTO document_work VALUES(?,?)",((key,w) for w in d["works"]))
    con.executemany("INSERT INTO links VALUES(?,?,?)",
                    ((key,dest,frag) for key,p in pages.items() for dest,frag,_ in p["edges"]))
    con.executemany("INSERT INTO participants VALUES(?,?,?)",
                    ((e["id"],p["person"],p["role"]) for e in data["events"] for p in e["participants"]))
    con.executemany("INSERT INTO evidence VALUES(?,?)",
                    ((e["id"],s) for e in data["events"]+data["claims"] for s in e["sources"]))
    con.executemany("INSERT INTO knowledge VALUES(?,?,?,?,?)",
                    ((k["person"],k["claim"],k["at"],k["state"],encode(k)) for k in data["knowledge"]))
    broken = [item for p in pages.values() for item in p["broken"]]
    for key,value in [("library",data),("broken",broken),("registry",snapshot.get("registry",{}))]:
        con.execute("INSERT INTO meta VALUES(?,?)",(key,encode(value)))
    con.commit()
    actual = dict(con.execute("SELECT id,path FROM documents"))
    if actual != {d["id"]:d["path"] for d in data["documents"]} or set(actual)!=set(pages):
        raise ValueError("文档路径或编号对账失败")
    if con.execute("PRAGMA foreign_key_check").fetchall() or con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite 完整性检查失败")
    return {**{table:con.execute("SELECT count(*) FROM "+table).fetchone()[0] for table in
            ("documents","paragraphs","links","refs","participants","knowledge")},
            "people":sum("-CHAR-" in key for key in people),"events":len(data["events"]),
            "issues":len(data["issues"]),"broken":len(broken)}


class SQLiteIndex:
    def __init__(self,path):
        self.path = path

    def connect(self):
        con=sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)
        con.row_factory=sqlite3.Row
        return con

    def replace(self,snapshot,commit):
        self.path.parent.mkdir(exist_ok=True,parents=True)
        with NamedTemporaryFile(dir=self.path.parent,suffix=".building",delete=False) as f:
            temp=Path(f.name)
        backup=self.path.with_suffix(".previous.sqlite3")
        try:
            with closing(sqlite3.connect(temp)) as con:
                result=write_db(con,snapshot)
            previous=self.path.exists()
            if previous:
                shutil.copyfile(self.path,backup)
            os.replace(temp,self.path)
            try:
                commit()
            except BaseException:
                if previous:
                    os.replace(backup,self.path)
                else:
                    self.path.unlink(missing_ok=True)
                raise
            return result
        finally:
            temp.unlink(missing_ok=True)

    def meta(self,key):
        with closing(self.connect()) as con:
            return json.loads(con.execute("SELECT val FROM meta WHERE key=?",(key,)).fetchone()[0])

    def library(self):
        return self.meta("library")

    def document(self,doc_id):
        with closing(self.connect()) as con:
            doc=con.execute("SELECT id,title,path,html FROM documents WHERE id=?",(doc_id,)).fetchone()
            if doc is None:
                raise KeyError("未找到文档")
            back=con.execute("""SELECT DISTINCT d.id,d.title FROM documents d
                 JOIN links l ON l.doc=d.id WHERE l.target=? AND l.doc!=? ORDER BY d.title""",(doc_id,doc_id))
            return {**dict(doc),"backlinks":[dict(row) for row in back]}

    def references(self):
        with closing(self.connect()) as con:
            return [dict(r) for r in con.execute("SELECT DISTINCT * FROM refs")]

    def search(self,q="",folder="",category="",limit=30,offset=0):
        words=list(dict.fromkeys(norm(term) for term in q.split() if norm(term)))
        if not 1<=limit<=100 or offset<0 or len(words)>16 or len(q)>256:
            raise ValueError("查询至多 16 项、256 字，每页 1 至 100 篇")
        where=["1"]; params=[]
        for field,value in (("folder",folder),("category",category)):
            if value:
                where.append(field+"=?")
                params.append(value)
        for word in words:
            where.append("(instr(heading,?)>0 OR instr(body,?)>0)")
            params.extend([word,word])
        rank = " + ".join(["(instr(heading,?)>0)*20"]*len(words)+["(role='main')*5","(role='season')*-1"])
        stmt = "SELECT id,title,folder,category FROM documents WHERE "+" AND ".join(where)+" ORDER BY "+rank+" DESC,path"
        items=[]
        with closing(self.connect()) as con:
            rows=con.execute(stmt,params+words).fetchall()
            for row in rows[offset:offset+limit]:
                paragraphs=con.execute("SELECT anchor,text,needle FROM paragraphs WHERE doc=? ORDER BY rowid",(row["id"],))
                best=None
                for p in paragraphs:
                    matches=[t for t in words if t in p["needle"]]
                    score=(len(matches),int(len(p["text"])>=20),int(p["text"]!=row["title"]))
                    if best is None or score>best[0]:
                        best=score,p,matches
                    if len(matches)==len(words) and len(p["text"])>25 and "离线全文" not in p["text"]:
                        best=score,p,matches
                        break
                if best:
                    _,p,matches=best
                    text=p["text"]
                    loc=min((p["needle"].index(t) for t in matches),default=0)
                    start=max(0,loc-50)
                    excerpt=("…" if start else "")+text[start:start+180]+("…" if len(text)>start+180 else "")
                    target=link(row["id"],p["anchor"] if matches else "")
                else:
                    excerpt,target=row["title"],link(row["id"])
                items.append({**dict(row),"excerpt":excerpt,"link":target})
        return dict(total=len(rows),items=items)
