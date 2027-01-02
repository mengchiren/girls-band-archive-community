/* P17 work hub catalog, semantic document sectioning and curated homepage topics.
   Pure data & rules module — zero Vue component dependencies. */

import { btrFolder, order, pathLink, routeTo } from './library'

export const WORK_HUBS = [
  {
    slug: 'kon',
    folder: '01_轻音少女',
    title: '轻音少女',
    subtitle: 'K-ON! · 放课后茶时',
    bandName: '放课后茶时',
    bandGroup: '放课后茶时',
    world: 'KON',
    workKey: 'KON',
    primary: true,
    tagline: '樱丘高中的放学后茶话会，从四把乐器与一口红茶读到毕业前最后的旋律。',
    musicFilter: { world: 'KON', artistRe: /放課後ティータイム|桜高軽音部/i },
    starters: [
      { title: '作品概览', desc: '企划背景、制作信息与阅读范围', path: '01_轻音少女/00_作品概览.md' },
      { title: '动画剧情导航', desc: '两季 41 话、电影与短篇按顺序读', path: '01_轻音少女/04_剧情详解/00_剧情导航.md' },
      { title: '轻音部与同行', desc: '成员相处、部室日常与写作参考', path: '01_轻音少女/05_乐队写作资料/00_轻音部与同行.md' },
      { title: '乐器与爱称', desc: '吉太、伊丽莎白与设备记录', path: '01_轻音少女/01_世界观/专有名词与术语/乐器与爱称.md' },
    ],
  },
  {
    slug: 'mygo',
    folder: '02_MyGO!!!!!',
    title: 'MyGO!!!!!',
    subtitle: 'BanG Dream! It\'s MyGO!!!!!',
    bandName: '迷途之子 · 五人乐队',
    bandGroup: 'MyGO!!!!!',
    world: 'BD',
    workKey: 'MyGO',
    primary: true,
    tagline: '从雨夜与迷失出发，五个各自带着缺口的人在 RiNG 重新奏响同一段前奏。',
    musicFilter: { world: 'BD', artistRe: /mygo|crychic/i },
    starters: [
      { title: '作品概览', desc: '动画定位、乐队成员与资料边界', path: '02_MyGO!!!!!/00_作品概览.md' },
      { title: '分集与人物导航', desc: '全 13 话剧情与主要角色入口', path: '02_MyGO!!!!!/04_剧情详解/00_剧情导航.md' },
      { title: '从雨夜到春日影', desc: '两季对照与关键演出深度梳理', path: '02_MyGO!!!!!/04_剧情详解/01_从雨夜到春日影.md' },
      { title: '漫画《雨中祈晴》', desc: '原作漫画轨与动画版差异整理', path: '02_MyGO!!!!!/03_其他资料/出版作品/漫画雨中祈晴.md' },
    ],
    relatedBangDream: [
      { title: '十人的关键选择', desc: 'MyGO!!!!! × Ave Mujica 人物导读', path: 'BanG Dream!/03_人物档案/02_十人的关键选择.md' },
      { title: '两季信息差与回收', desc: '谁在何时知道什么、伏笔如何落地', path: 'BanG Dream!/08_伏笔与剧情考据/02_两季信息差与回收.md' },
      { title: '伏笔回收台账', desc: '两季 26 话伏笔逐条核对记录', path: 'BanG Dream!/08_伏笔与剧情考据/01_伏笔回收台账.md' },
    ],
  },
  {
    slug: 'avemujica',
    folder: '03_AveMujica',
    title: 'Ave Mujica',
    subtitle: 'BanG Dream! Ave Mujica',
    bandName: '假面乐队 · 人偶剧场',
    bandGroup: 'Ave Mujica',
    world: 'BD',
    workKey: 'AveMujica',
    primary: true,
    tagline: '假面之下与人偶剧场，五重舞台名背后是交错的执念、旧友与救赎。',
    musicFilter: { world: 'BD', artistRe: /ave\s*mujica/i },
    starters: [
      { title: '作品概览', desc: '剧场版定位、成员双名与企划脉络', path: '03_AveMujica/00_作品概览.md' },
      { title: '分集与人物导航', desc: '全 13 话剧情与五人核心档案', path: '03_AveMujica/04_剧情详解/00_剧情导航.md' },
      { title: '从揭面到旧友重聚', desc: '关键冲突、披露顺序与跨团对照', path: '03_AveMujica/04_剧情详解/01_从揭面到旧友重聚.md' },
      { title: '漫画《manuscriptus》', desc: '官方漫画外传与独立轨道记录', path: '03_AveMujica/03_其他资料/出版作品/漫画 manuscriptus.md' },
    ],
    relatedBangDream: [
      { title: '十人的关键选择', desc: 'MyGO!!!!! × Ave Mujica 人物导读', path: 'BanG Dream!/03_人物档案/02_十人的关键选择.md' },
      { title: '两季信息差与回收', desc: '两团信息不对称与回收节点', path: 'BanG Dream!/08_伏笔与剧情考据/02_两季信息差与回收.md' },
      { title: '十人与旧团', desc: '家庭、学校、排练与旧友关系', path: 'BanG Dream!/11_乐队写作资料/01_十人与旧团/00_十人与旧团.md' },
    ],
  },
  {
    slug: 'gbc',
    folder: '04_哭泣少女乐队_GBC',
    title: '哭泣少女乐队',
    subtitle: 'Girls Band Cry · 无刺有刺',
    bandName: '无刺有刺',
    bandGroup: '无刺有刺',
    world: 'GBC',
    workKey: 'GBC',
    primary: true,
    tagline: '川崎站前的呐喊与不肯妥协的五个灵魂，顺着十三话看她们为什么留了下来。',
    musicFilter: { world: 'GBC', artistRe: /トゲナシトゲアリ|新川崎/i },
    starters: [
      { title: '作品概览', desc: '动画、电影与游戏资料范围总览', path: '04_哭泣少女乐队_GBC/00_作品概览.md' },
      { title: '全 13 话剧情导航', desc: '按话数与关键演出顺读故事', path: '04_哭泣少女乐队_GBC/04_剧情详解/00_剧情导航.md' },
      { title: '人物阅读指南', desc: '动画与游戏人物的双向阅读路径', path: '04_哭泣少女乐队_GBC/04_剧情详解/05_人物阅读指南.md' },
      { title: '世界观与人物关系', desc: '川崎舞台、新川崎与无刺有刺', path: '04_哭泣少女乐队_GBC/04_剧情详解/04_世界观与人物关系.md' },
    ],
  },
  {
    slug: 'btr',
    folder: btrFolder,
    title: '孤独摇滚！',
    subtitle: 'Bocchi the Rock! · 結束バンド',
    bandName: '結束バンド',
    bandGroup: '結束バンド',
    world: 'BTR',
    workKey: 'BTR',
    primary: true,
    tagline: '在下北泽的地下空间 STARRY，躲在纸箱里的吉他手第一次听见了队友的鼓声。',
    musicFilter: { world: 'BTR', artistRe: /結束バンド|後藤ひとり|伊地知虹夏|山田リョウ|喜多郁代/i },
    starters: [
      { title: '作品索引', desc: '电视、剧场总集篇、漫画与外传入口', path: `${btrFolder}/00_索引.md` },
      { title: '第一季逐话导航', desc: '全 12 话分集整理与名场面', path: `${btrFolder}/04_剧情详解/00_剧情导航.md` },
      { title: '漫画与外传', desc: '原作分卷与《深酒日记》外传轨', path: `${btrFolder}/05_漫画与外传/00_漫画索引.md` },
      { title: '乐器设备与品牌', desc: '吉他、贝斯、鼓组与现场器材', path: `${btrFolder}/01_世界观/06_乐器设备与品牌.md` },
    ],
  },
  {
    slug: 'bangdream',
    folder: 'BanG Dream!',
    title: '邦多利统一库',
    subtitle: 'BanG Dream! Unified Archive',
    bandName: '前辈七团与新企划',
    bandGroup: '',
    world: 'BD',
    workKey: 'BD',
    primary: false,
    tagline: '串联前三季七支前辈乐队、手游活动年鉴、Our Notes 以及两团伏笔与访谈考据。',
    musicFilter: { world: 'BD', artistRe: null },
    starters: [
      { title: '统一资料库入口', desc: '全系列世界观与文档导览', path: 'BanG Dream!/00_总索引/00_邦多利统一资料库入口.md' },
      { title: '全系列阅读地图', desc: '从第一场演出读到两团的下一步', path: 'BanG Dream!/00_总索引/02_全系列阅读地图.md' },
      { title: '伏笔回收台账', desc: '两季 26 话伏笔核对与时间节点', path: 'BanG Dream!/08_伏笔与剧情考据/01_伏笔回收台账.md' },
      { title: '邦多利乐队写作索引', desc: '逐团前身、活动与跨团互动', path: 'BanG Dream!/11_乐队写作资料/00_乐队写作索引.md' },
    ],
  },
  {
    slug: 'cross',
    folder: '00_跨作品关联',
    title: '跨作品关联',
    subtitle: 'Cross-Series Studies & Guide',
    bandName: '跨作品专题与写作总导航',
    bandGroup: '',
    world: '',
    workKey: 'BD',
    primary: false,
    tagline: '横向对照五部作品的世界观、舞台制度、乐器编制与人物深读入口。',
    musicFilter: null,
    starters: [
      { title: '少女乐队写作总导航', desc: '人物深读、双人关系、漫画、器乐与现实参考总汇', path: '00_跨作品关联/乐队写作资料/00_乐队写作总导航.md' },
      { title: '按时点查人物视角', desc: '不带后续剧透的查询示例', path: '00_跨作品关联/乐队写作资料/03_按时点查人物视角.md' },
      { title: 'MyGO 与 Ave 相连世界观', desc: '两团共同场所、旧友与时间线', path: '00_跨作品关联/MyGO!!!!!与Ave Mujica相连世界观.md' },
      { title: '四部作品的世界观关联', desc: '现实东京、地方城市与校园制度对照', path: '00_跨作品关联/四部作品的世界观关联.md' },
    ],
  },
]

export const PRIMARY_WORKS = WORK_HUBS.filter(w => w.primary)
export const EXTENSION_WORKS = WORK_HUBS.filter(w => !w.primary)

export function getWorkBySlug(slug) {
  return WORK_HUBS.find(w => w.slug === slug) || null
}

export function getWorkByFolder(folder) {
  return WORK_HUBS.find(w => w.folder === folder) || null
}

export function getWorkByWorld(world) {
  if (!world) return null
  if (world === 'BD') return getWorkBySlug('bangdream')
  return WORK_HUBS.find(w => w.world === world && w.primary) || null
}

export function workRoute(slugOrFolder, tab = '') {
  const hub = getWorkBySlug(slugOrFolder) || getWorkByFolder(slugOrFolder)
  if (!hub) return routeTo('works', { folder: slugOrFolder })
  const base = '#/work/' + hub.slug
  return tab && tab !== 'overview' ? `${base}?tab=${encodeURIComponent(tab)}` : base
}

/* Semantic ordering & human-friendly labels for document categories in SQLite */
const SECTION_DEFS = [
  { key: '导读', label: '入坑导读', defaultOpen: true },
  { key: '总索引', label: '总索引与阅读地图', defaultOpen: true },
  { key: '剧情详解', label: '剧情分集与详解', defaultOpen: true },
  { key: '角色', label: '角色档案', defaultOpen: false },
  { key: '乐队资料', label: '乐队资料', defaultOpen: false },
  { key: '人物关系网络', label: '人物关系网络', defaultOpen: false },
  { key: '世界观', label: '世界观与设定', defaultOpen: false },
  { key: '漫画与外传', label: '原作漫画与外传', defaultOpen: false },
  { key: '音乐与演出', label: '音乐与演出', defaultOpen: false },
  { key: '伏笔与剧情考据', label: '伏笔与剧情考据', defaultOpen: false },
  { key: '官方访谈与设定集', label: '官方访谈与设定集', defaultOpen: false },
  { key: '游戏剧情补充', label: '游戏剧情补充', defaultOpen: false },
  { key: '乐队写作资料', label: '深度专题与写作参考', defaultOpen: false },
  { key: '现实企划与声优', label: '现实企划与声优', defaultOpen: false },
  { key: '跨作品关联', label: '跨作品关联专题', defaultOpen: true },
  { key: '其他资料', label: '音乐、影像与延伸资料', defaultOpen: false },
]

const SECTION_META = new Map(SECTION_DEFS.map((def, idx) => [def.key, { ...def, rank: idx }]))

export function groupDocumentsBySection(docs = []) {
  const buckets = new Map()
  for (const doc of docs) {
    const rawCat = doc.category || '其他资料'
    const meta = SECTION_META.get(rawCat) || { key: rawCat, label: rawCat, defaultOpen: false, rank: 999 }
    if (!buckets.has(meta.key)) {
      buckets.set(meta.key, { key: meta.key, label: meta.label, defaultOpen: meta.defaultOpen, rank: meta.rank, docs: [] })
    }
    buckets.get(meta.key).docs.push(doc)
  }
  const sections = [...buckets.values()].sort((a, b) => a.rank - b.rank || order(a.label, b.label))
  for (const sec of sections) {
    sec.docs.sort((a, b) => order(a.path || a.id, b.path || b.id))
  }
  return sections
}

/* Curated homepage topics — human language only, zero internal P10–P15 codes */
export function buildCuratedTopics() {
  return [
    {
      id: 'characters',
      kicker: '人物',
      tone: 'primary',
      title: '人物深读',
      desc: '四部作品 24 位主角的关键选择与相处方式',
      colorVar: 'var(--work-mygo)',
      url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'character-studies'),
    },
    {
      id: 'pairs',
      kicker: '关系',
      tone: 'secondary',
      title: '关系演变',
      desc: '54 组团内与跨团双人互动在不同阶段的变化',
      colorVar: 'var(--work-avemujica)',
      url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'pair-studies'),
    },
    {
      id: 'foreshadow',
      kicker: '考据',
      tone: 'secondary',
      title: '伏笔与信息差',
      desc: 'MyGO × Ave 两季 26 话逐话核对与回收台账',
      colorVar: 'var(--work-bd)',
      url: pathLink('BanG Dream!/08_伏笔与剧情考据/01_伏笔回收台账.md', 'p12-foreshadow-ledger'),
    },
    {
      id: 'manga',
      kicker: '漫画',
      tone: 'warn',
      title: '原作漫画与外传',
      desc: '独立漫画轨与外传内容边界整理（含剧透）',
      colorVar: 'var(--work-btr)',
      url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'manga-studies'),
    },
    {
      id: 'gear',
      kicker: '器乐',
      tone: 'secondary',
      title: '乐器与编制',
      desc: '25 件代表设备、重点曲目演奏分析与访谈',
      colorVar: 'var(--work-kon)',
      url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'music-studies'),
    },
    {
      id: 'realworld',
      kicker: '实景',
      tone: 'primary',
      title: '现实舞台与行业',
      desc: '日本 Livehouse、校园社团制度与场馆参考',
      colorVar: 'var(--work-gbc)',
      url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'realworld-studies'),
    },
  ].filter(t => t.url)
}

export function trackMatchesWork(track, workHub) {
  const filter = workHub?.musicFilter
  if (!filter) return false
  if (filter.world && track.world !== filter.world) return false
  if (filter.artistRe) {
    const artist = String(track.artist || '')
    const version = String(track.version || '')
    return filter.artistRe.test(artist) || filter.artistRe.test(version)
  }
  return true
}
