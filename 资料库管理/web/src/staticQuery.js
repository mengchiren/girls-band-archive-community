// 纯静态查询实现：与后端 sqlite.py 的 search、model.py 的 context 保持相同语义。
// 本模块不依赖 Vue、fetch 或 Node API，可直接在浏览器和 Node 测试中导入。

const WORK_SHORTCUTS = {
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

const NOTES_WORK = "BD-WORK-0041"
// [rangeStart, rangeEnd(exclusive), shortcutStart, lane, phase]
const NOTES_ROUTES = {
  "notes-millsage": [101, 121, 1, "millsage", "main"],
  "notes-millsage-another": [121, 126, 1, "millsage", "another"],
  "notes-family": [201, 221, 1, "family", "main"],
  "notes-family-another": [221, 226, 1, "family", "another"],
  "notes-mygo": [301, 304, 21, "mygo", "extra"],
  "notes-ave": [311, 314, 21, "ave", "extra"],
  "notes-yume": [321, 324, 21, "yume", "extra"],
  "notes-event": [401, 415, 1, "", "event"],
}
const NOTES_EVENT_BANDS = {
  401: "yume", 402: "millsage", 403: "family", 404: "family", 405: "family",
  406: "ave", 407: "ave", 408: "yume", 409: "millsage", 410: "millsage",
  411: "mygo", 412: "family", 413: "family", 414: "family",
}
const NOTES_PRIOR_PHASES = {
  main: ["main"], another: ["main", "another"],
  extra: ["extra"], event: ["main", "event"],
}

// 与 Python norm() 一致：NFKC -> casefold -> 去除所有 str.isspace() 字符（不含 U+FEFF）。
export function norm(text) {
  const s = String(text ?? "").normalize("NFKC").toLowerCase()
    .replace(/ß/g, "ss").replace(/ς/g, "σ")
  return s.replace(/[\x09-\x0d\x1c-\x1f \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/g, "")
}

function inRange(seq, lo, hi) {
  return seq >= lo && seq < hi
}

function notesScope(seq) {
  for (const [lo, hi, , lane, phase] of Object.values(NOTES_ROUTES)) {
    if (inRange(seq, lo, hi)) return [lane || NOTES_EVENT_BANDS[seq], phase]
  }
  return [null, null]
}

function unitShortcut(workId, seq) {
  if (workId === NOTES_WORK) {
    for (const [shortcut, [lo, hi, startNo]] of Object.entries(NOTES_ROUTES)) {
      if (inRange(seq, lo, hi)) return `${shortcut}/${seq - lo + startNo}`
    }
  }
  return `${WORK_SHORTCUTS[workId] || workId}/${seq}`
}

function resolveUnit(unit, works, units) {
  if (unit in units) return unit
  const nu = norm(unit)
  const slash = nu.lastIndexOf("/")
  let name = slash >= 0 ? nu.slice(0, slash) : ""
  const suffix = slash >= 0 ? nu.slice(slash + 1) : ""
  let cutoff = name ? /^(seq|v)?([0-9]+)$/.exec(suffix) : null
  if (!cutoff) name = nu
  if (name in NOTES_ROUTES) {
    const [lo, hi, startNo] = NOTES_ROUTES[name]
    if (cutoff && cutoff[1] === undefined) {
      const seq = Number(cutoff[2]) - startNo + lo
      const matches = Object.values(units).filter(u => u.work === NOTES_WORK && u.seq === seq).map(u => u.id)
      if (inRange(seq, lo, hi) && matches.length === 1) return matches[0]
    }
    throw new Error(`请指定截止单元，例如 ${name}/${startNo}，或运行 units 查看`)
  }
  const matches = Object.values(works).filter(w => {
    const short = WORK_SHORTCUTS[w.id]
    return name === norm(w.id) || name === norm(w.title) || (short !== undefined && norm(short) === name)
  })
  if (matches.length !== 1) throw new Error(`未知或有歧义的截止单元 ${unit}`)
  const work = matches[0]
  const candidates = Object.values(units).filter(u => u.work === work.id).sort((a, b) => a.seq - b.seq)
  if (!cutoff && candidates.length === 1) return candidates[0].id
  if (!cutoff && candidates.length) {
    throw new Error(`请指定截止单元，例如 ${unitShortcut(work.id, candidates[0].seq)}，或运行 units 查看`)
  }
  if (cutoff) {
    const field = cutoff[1], number = Number(cutoff[2])
    if (field !== "v") {
      for (const c of candidates) if (c.seq === number) return c.id
    }
    if (field !== "seq" && work.medium === "manga") {
      const re = new RegExp(`第\\s*${number}\\s*卷$`)
      const volumes = candidates.filter(u => re.test(u.label))
      if (volumes.length === 1) return volumes[0].id
    }
  }
  throw new Error(`作品没有所选截止单元 ${unit}`)
}

export function contextQuery(library, options) {
  const personOpt = options.person ?? ""
  const unitOpt = options.unit ?? ""
  const mode = options.mode || "perspective"
  const kind = options.kind || "fact"
  const medium = options.medium || ""
  const review = options.review || ""
  const at = options.at || ""
  const evidence = options.evidence || ""

  const people = library.entities.filter(p => p.id.includes("-CHAR-"))
  let person = personOpt
  if (!people.some(p => p.id === person)) {
    const matches = people.filter(p => norm(p.name) === norm(personOpt))
    if (matches.length !== 1) throw new Error("请使用无歧义的主档显示名或人物编号")
    person = matches[0].id
  }
  const works = {}, units = {}, events = {}, evidenceMap = {}
  for (const w of library.works) works[w.id] = w
  for (const u of library.units) units[u.id] = u
  for (const e of library.events) events[e.id] = e
  for (const s of library.sources) evidenceMap[s.id] = s

  const unit = resolveUnit(unitOpt, works, units)
  if (!(unit in units) || person.split("-")[0] !== unit.split("-")[0]) {
    throw new Error("必须提供同世界的有效截止单元编号")
  }
  const cutoff = works[units[unit].work]
  const cutoffSeq = units[unit].seq
  const [cutoffLane, cutoffPhase] = cutoff.id === NOTES_WORK ? notesScope(cutoffSeq) : [null, null]
  if (medium && cutoff.medium !== medium) throw new Error("媒介与截止单元不匹配")
  if (!["perspective", "reader"].includes(mode) || !["all", "fact", "hypothesis", "interpretation"].includes(kind)) {
    throw new Error("视角或判断类型无效")
  }
  if (!["", "primary_checked", "text_checked"].includes(review)
      || !["", "internal", "original", "official", "interview", "secondary", "recollection"].includes(evidence)) {
    throw new Error("不支持的核验状态或证据类型")
  }

  function visible(uid) {
    const u = units[uid]
    const w = works[u.work]
    if (w.track !== cutoff.track || w.medium !== cutoff.medium) return false
    if (cutoff.id === NOTES_WORK && uid !== unit) {
      const [lane, phase] = notesScope(u.seq)
      if (w.id !== NOTES_WORK || !cutoffLane || lane !== cutoffLane
          || !NOTES_PRIOR_PHASES[cutoffPhase].includes(phase)) return false
    }
    return (w.track_order < cutoff.track_order)
      || (w.track_order === cutoff.track_order && u.seq <= cutoffSeq)
  }

  const historyCache = new Map()
  function history(key) {
    if (historyCache.has(key)) return historyCache.get(key)
    const result = new Set()
    const todo = [key]
    while (todo.length) {
      const cur = todo.pop()
      if (!result.has(cur)) {
        result.add(cur)
        const after = (events[cur] && events[cur].after) || []
        for (const n of after) todo.push(n)
      }
    }
    historyCache.set(key, result)
    return result
  }

  const sceneIds = library.events.filter(e => visible(e.unit)).map(e => e.id)
  const visibleScenes = new Set(sceneIds)
  if (at && !visibleScenes.has(at)) throw new Error("故事时点超出所选版本或观看进度")
  let scope
  if (at) {
    const h = history(at)
    scope = new Set([...visibleScenes].filter(x => h.has(x)))
  } else {
    scope = visibleScenes
  }
  const trusted = new Set(["text_checked", "primary_checked"])
  const allowed = key => scope.has(key) && trusted.has(events[key].review)

  const locKey = s => JSON.stringify([s.doc, s.anchor, s.heading])
  const visibleUnits = new Set(Object.keys(units).filter(visible))
  const unitSources = [...visibleUnits].map(uid => evidenceMap[units[uid].source])
  const visibleRefs = new Set(unitSources.filter(s => s?.kind === "internal").map(locKey))

  function permittedSource(s) {
    if (s.kind === "internal") return visibleRefs.has(locKey(s))
    return visibleUnits.has(s.visible_from) && typeof s.locator === "string" && s.locator.trim() !== ""
  }

  function permitted(ids) {
    const sources = ids.map(id => evidenceMap[id]).filter(s => s && permittedSource(s))
    return sources.sort((a, b) => Number(a.kind !== "internal") - Number(b.kind !== "internal"))
  }

  const knowledge = new Map()
  for (const k of library.knowledge) {
    if (k.person === person && allowed(k.at) && visible(k.revealed_in)) {
      if (!knowledge.has(k.claim)) knowledge.set(k.claim, [])
      knowledge.get(k.claim).push(k)
    }
  }

  const items = []
  for (const c of library.claims) {
    if (!trusted.has(c.review) || (review && review !== c.review)) continue
    if (kind !== "all" && c.kind !== kind) continue
    if (!allowed(c.event) || !visible(c.revealed_in)) continue
    const e = events[c.event]
    const rel = c.relation || {}
    let via = "", when = null, knowSources = []
    if (mode === "perspective") {
      const states = knowledge.get(c.id) || []
      const latest = states.filter(k => !states.some(t => t !== k && history(t.at).has(k.at)))
      if (c.kind !== "fact" || !latest.length || latest.some(k =>
          k.state !== "knows" || !trusted.has(k.review) || k.via === "unknown" || k.via === "inferred")) {
        continue
      }
      const k = latest[0]
      via = k.via; when = k.at; knowSources = permitted(k.sources)
      if (!knowSources.length) continue
    } else {
      const involved = new Set([c.subject, rel.target, ...e.participants.map(p => p.person)])
      if (!involved.has(person)) continue
    }
    const refs = permitted(c.sources).filter(s => !evidence || s.kind === evidence)
    if (!refs.length) continue
    const links = refs.map(s => s.link)
    const relOut = {}
    for (const key of ["type", "target"]) {
      if (key in rel) relOut[key] = rel[key]
    }
    items.push({
      id: c.id, text: c.text, kind: c.kind, review: c.review,
      via, learned_at: when, event: e.id, unit: c.revealed_in, link: links[0],
      sources: refs.map(s => ({ id: s.id, kind: s.kind, link: s.link })),
      knowledge_links: knowSources.map(s => s.link),
      relation: Object.keys(relOut).length ? relOut : null,
    })
  }
  items.sort((a, b) => events[a.event].story_order - events[b.event].story_order)
  return {
    person, unit, mode, at, medium: cutoff.medium, scene_ids: sceneIds, items,
  }
}

export function searchQuery(bundle, { q = "", folder = "", category = "", limit = 30, offset = 0 } = {}) {
  const words = []
  for (const term of String(q).split(/\s+/)) {
    const n = norm(term)
    if (n && !words.includes(n)) words.push(n)
  }
  limit = Number(limit)
  offset = Number(offset)
  if (!Number.isInteger(limit) || !Number.isInteger(offset)
      || limit < 1 || limit > 100 || offset < 0 || words.length > 16 || String(q).length > 256) {
    throw new Error("查询至多 16 项、256 字，每页 1 至 100 篇")
  }
  const docs = bundle.library.documents
  const needles = new Map()
  function docNeedles(id) {
    if (!needles.has(id)) {
      needles.set(id, bundle.search[id].blocks.map(([a, t]) => [a, t, norm(t)]))
    }
    return needles.get(id)
  }

  const matched = []
  for (const d of docs) {
    if (folder && d.folder !== folder) continue
    if (category && d.category !== category) continue
    if (!words.length) {
      // SQLite: WHERE 1 when words is empty
    } else {
      const heading = bundle.search[d.id].heading
      let ok = true
      const blocks = docNeedles(d.id)
      for (const w of words) {
        const inHead = heading.includes(w)
        if (!inHead && !blocks.some(b => b[2].includes(w))) { ok = false; break }
      }
      if (!ok) continue
    }
    let rank = d.role === "main" ? 5 : (d.role === "season" ? -1 : 0)
    if (words.length) {
      const heading = bundle.search[d.id].heading
      for (const w of words) if (heading.includes(w)) rank += 20
    }
    matched.push({ row: d, rank })
  }
  matched.sort((a, b) => (b.rank - a.rank) || (a.row.path < b.row.path ? -1 : (a.row.path > b.row.path ? 1 : 0)))
  const total = matched.length
  const items = []
  for (const { row } of matched.slice(offset, offset + limit)) {
    const paragraphs = docNeedles(row.id)
    let best = null
    for (const [anchor, text, needle] of paragraphs) {
      const matches = words.filter(t => needle.includes(t))
      const score = [matches.length, text.length >= 20 ? 1 : 0, text !== row.title ? 1 : 0]
      let better = false
      if (best === null) better = true
      else {
        for (let i = 0; i < 3; i++) {
          if (score[i] !== best.score[i]) { better = score[i] > best.score[i]; break }
        }
      }
      if (better) best = { score, anchor, text, needle, matches }
      if (matches.length === words.length && text.length > 25 && !text.includes("离线全文")) {
        best = { score, anchor, text, needle, matches }
        break
      }
    }
    let excerpt, target
    const makeLink = anchor => "#/doc/" + row.id + (anchor ? "/" + encodeURIComponent(anchor) : "")
    if (best !== null) {
      const { text, needle, matches, anchor } = best
      const loc = matches.length ? Math.min(...matches.map(t => needle.indexOf(t))) : 0
      const start = Math.max(0, loc - 50)
      excerpt = (start ? "…" : "") + text.slice(start, start + 180) + (text.length > start + 180 ? "…" : "")
      target = makeLink(matches.length ? anchor : "")
    } else {
      excerpt = row.title
      target = makeLink("")
    }
    items.push({ id: row.id, title: row.title, folder: row.folder, category: row.category, excerpt, link: target })
  }
  return { total, items }
}

export function createStaticApi(bundle) {
  return async function api(path, signal) {
    const throwIfAborted = () => {
      if (signal && signal.aborted) {
        const err = new Error("Aborted")
        err.name = "AbortError"
        throw err
      }
    }
    throwIfAborted()
    if (path === "library") return bundle.library
    if (path === "portraits") return bundle.portraits
    if (path === "music") return bundle.music
    if (path === "references") return bundle.refs
    if (path.startsWith("doc/")) {
      const id = decodeURIComponent(path.slice(4))
      const page = bundle.pages[id]
      if (!page) throw new Error("未登记该文档")
      return { ...page }
    }
    if (path === "search" || path.startsWith("search?")) {
      const sp = new URLSearchParams(path.includes("?") ? path.slice(path.indexOf("?") + 1) : "")
      const limit = sp.has("limit") ? Number(sp.get("limit")) : 30
      const offset = sp.has("offset") ? Number(sp.get("offset")) : 0
      return searchQuery(bundle, {
        q: sp.get("q") || "", folder: sp.get("folder") || "", category: sp.get("category") || "",
        limit, offset,
      })
    }
    if (path === "context" || path.startsWith("context?")) {
      const sp = new URLSearchParams(path.includes("?") ? path.slice(path.indexOf("?") + 1) : "")
      return contextQuery(bundle.library, {
        person: sp.get("person") || "", unit: sp.get("unit") || "",
        mode: sp.get("mode") || "perspective", kind: sp.get("kind") || "fact",
        medium: sp.get("medium") || "", review: sp.get("review") || "",
        at: sp.get("at") || "", evidence: sp.get("evidence") || "",
      })
    }
    throw new Error("静态模式不支持该请求：" + path)
  }
}
