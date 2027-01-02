export const MAIN_BAND_GROUPS = {
  '結束バンド': 'btr',
  '无刺有刺': 'gbc',
  'Ave Mujica': 'avemujica',
  'MyGO!!!!!': 'mygo',
  '放课后茶时': 'kon',
}

const SECONDARY_GROUPS = {
  btr: new Set([
    'SICK HACK', 'SIDEROS｜原作', 'SIDEROS｜原作与外传', 'FOLT', 'Stray Beat｜原作',
    'なんばガールズ｜原作', '星歌旧乐队｜原作',
  ]),
  gbc: new Set([
    '钻石星尘', 'First Riff · F-272', 'First Riff · Canna Lily', '智与卢帕的旧乐队',
  ]),
}

export function resolveBandSkin(person) {
  const group = String(person?.group || '').trim()
  const mainKey = MAIN_BAND_GROUPS[group]
  if (mainKey) return { key: mainKey, tier: 1 }
  for (const [key, set] of Object.entries(SECONDARY_GROUPS)) {
    if (set.has(group)) return { key, tier: 2 }
  }
  return { key: 'archive', tier: 3 }
}

export function textOn(hex, darkText = '#170d14', lightText = '#ffffff') {
  const h = String(hex || '').replace('#', '')
  if (h.length !== 6) return lightText
  const n = parseInt(h, 16)
  const lin = v => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
  }
  const L = 0.2126 * lin((n >> 16) & 255) + 0.7152 * lin((n >> 8) & 255) + 0.0722 * lin(n & 255)
  return L > 0.38 ? darkText : lightText
}

export function cleanSkinAliases(person, max = 4) {
  const nameKey = String(person?.name || '').replace(/[\s　]+/g, '')
  const seen = new Set(nameKey ? [nameKey] : [])
  const out = []
  const aliases = Array.isArray(person?.aliases) ? person.aliases : []
  const push = a => {
    const k = String(a || '').replace(/[\s　]+/g, '')
    if (!k || seen.has(k)) return
    seen.add(k)
    out.push(a)
  }
  const nicks = aliases.filter(a => String(a).length <= 6 && !/^[A-Z]/.test(a))
  const romans = aliases.filter(a => /^[A-Za-zĀ-ſ'’\-]+$/.test(a) && String(a).length <= 12)
  nicks.slice(0, 2).forEach(push)
  romans.slice(0, 1).forEach(push)
  aliases.forEach(push)
  return out.slice(0, max)
}

export function cropStyleVars(crop) {
  if (!crop) return {}
  return { '--rw': String(crop.rw), '--rx': String(crop.rx), '--ry': String(crop.ry) }
}
