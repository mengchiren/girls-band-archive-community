/* P16 work & core character theme mapping (24 real IDs verified against catalog) */

export const WORK_THEMES = {
  KON: {
    key: 'KON',
    name: '轻音少女',
    folder: '01_轻音少女',
    accent: '#c47c18',
    accentDark: '#f2b955',
    softLight: '#fff1d3',
    softDark: '#332717',
  },
  MyGO: {
    key: 'MyGO',
    name: 'MyGO!!!!!',
    folder: '02_MyGO!!!!!',
    accent: '#2f78ad',
    accentDark: '#6db5eb',
    softLight: '#e6f2fb',
    softDark: '#182b3b',
  },
  AveMujica: {
    key: 'AveMujica',
    name: 'Ave Mujica',
    folder: '03_AveMujica',
    accent: '#7c2d6e',
    accentDark: '#cc7bc0',
    softLight: '#f4e8f2',
    softDark: '#2e1d2c',
  },
  GBC: {
    key: 'GBC',
    name: '哭泣少女乐队',
    folder: '04_哭泣少女乐队_GBC',
    accent: '#c8323e',
    accentDark: '#f26b75',
    softLight: '#ffe9e6',
    softDark: '#361d21',
  },
  BTR: {
    key: 'BTR',
    name: '孤独摇滚！',
    folder: '05_孤独摇滚_BTR',
    accent: '#c24c8c',
    accentDark: '#ff7bc0',
    softLight: '#ffe8f0',
    softDark: '#341d2a',
  },
  BD: {
    key: 'BD',
    name: '邦多利统一库',
    folder: 'BanG Dream!',
    accent: '#244dc8',
    accentDark: '#7aa2ff',
    softLight: '#e9efff',
    softDark: '#1e283b',
  },
}

export const CORE_CHAR_THEMES = {
  // 轻音少女 · 放课后茶时
  'KON-CHAR-0001': { role: 'GT. / VO.', accent: '#d97f26', accentDark: '#f5a74f', band: '放课后茶时', workKey: 'KON', p10: true },
  'KON-CHAR-0002': { role: 'BA. / VO.', accent: '#3a5da8', accentDark: '#7da2f5', band: '放课后茶时', workKey: 'KON', p10: true },
  'KON-CHAR-0003': { role: 'DR.',       accent: '#c99b18', accentDark: '#f2c94c', band: '放课后茶时', workKey: 'KON', p10: true },
  'KON-CHAR-0004': { role: 'KEY.',      accent: '#c95d8c', accentDark: '#f290b9', band: '放课后茶时', workKey: 'KON', p10: true },
  'KON-CHAR-0005': { role: 'GT.',       accent: '#b84a4a', accentDark: '#e87d7d', band: '放课后茶时', workKey: 'KON', p10: true },

  // 孤独摇滚！ · 結束バンド
  'BTR-CHAR-0001': { role: 'GT.',       accent: '#e26ca6', accentDark: '#ff8ec4', band: '結束バンド', workKey: 'BTR', p10: true },
  'BTR-CHAR-0002': { role: 'DR.',       accent: '#d9a404', accentDark: '#f5cf47', band: '結束バンド', workKey: 'BTR', p10: true },
  'BTR-CHAR-0003': { role: 'BA.',       accent: '#3a6fb5', accentDark: '#79abf2', band: '結束バンド', workKey: 'BTR', p10: true },
  'BTR-CHAR-0004': { role: 'GT. / VO.', accent: '#d94848', accentDark: '#f77a7a', band: '結束バンド', workKey: 'BTR', p10: true },

  // 哭泣少女乐队 · 无刺有刺
  'GBC-CHAR-0001': { role: 'VO.',       accent: '#cc313d', accentDark: '#f26b75', band: '无刺有刺', workKey: 'GBC', p10: true },
  'GBC-CHAR-0002': { role: 'GT.',       accent: '#4669a3', accentDark: '#82a6e3', band: '无刺有刺', workKey: 'GBC', p10: true },
  'GBC-CHAR-0003': { role: 'DR.',       accent: '#2c8c78', accentDark: '#5ec4ae', band: '无刺有刺', workKey: 'GBC', p10: true },
  'GBC-CHAR-0004': { role: 'KEY.',      accent: '#9444a8', accentDark: '#c984de', band: '无刺有刺', workKey: 'GBC', p10: true },
  'GBC-CHAR-0005': { role: 'BA.',       accent: '#c97824', accentDark: '#f0a354', band: '无刺有刺', workKey: 'GBC', p10: true },

  // BanG Dream! · MyGO!!!!!
  'BD-CHAR-0002':  { role: 'VO.',       accent: '#5aa8d6', accentDark: '#7ec8f2', band: 'MyGO!!!!!', workKey: 'MyGO', p10: true },
  'BD-CHAR-0003':  { role: 'GT.',       accent: '#e07685', accentDark: '#f59aa8', band: 'MyGO!!!!!', workKey: 'MyGO', p10: true },
  'BD-CHAR-0004':  { role: 'GT.',       accent: '#3d9e70', accentDark: '#6ad1a0', band: 'MyGO!!!!!', workKey: 'MyGO', p10: true },
  'BD-CHAR-0005':  { role: 'BA.',       accent: '#c9963a', accentDark: '#ebbc65', band: 'MyGO!!!!!', workKey: 'MyGO', p10: true },
  'BD-CHAR-0006':  { role: 'DR.',       accent: '#6458a8', accentDark: '#9c92eb', band: 'MyGO!!!!!', workKey: 'MyGO', p10: true },

  // BanG Dream! · Ave Mujica
  'BD-CHAR-0001':  { role: 'KEY.',      stageName: 'Oblivionis', accent: '#6c91c9', accentDark: '#8fb5eb', band: 'Ave Mujica', workKey: 'AveMujica', p10: true },
  'BD-CHAR-0007':  { role: 'GT.',       stageName: 'Mortis',     accent: '#659472', accentDark: '#8cc79d', band: 'Ave Mujica', workKey: 'AveMujica', p10: true },
  'BD-CHAR-0008':  { role: 'GT. / VO.', stageName: 'Doloris',    accent: '#a8844c', accentDark: '#d9b375', band: 'Ave Mujica', workKey: 'AveMujica', p10: true },
  'BD-CHAR-0009':  { role: 'BA.',       stageName: 'Timoris',    accent: '#468899', accentDark: '#72b8c9', band: 'Ave Mujica', workKey: 'AveMujica', p10: true },
  'BD-CHAR-0010':  { role: 'DR.',       stageName: 'Amoris',     accent: '#b84b7a', accentDark: '#e67ca8', band: 'Ave Mujica', workKey: 'AveMujica', p10: true },
}

export function isCoreCharacter(id) {
  return Boolean(id && Object.prototype.hasOwnProperty.call(CORE_CHAR_THEMES, id))
}

export function getWorkThemeByFolder(folder) {
  if (!folder) return WORK_THEMES.BD
  return Object.values(WORK_THEMES).find(theme => theme.folder === folder) || WORK_THEMES.BD
}

export function getWorkThemeById(id) {
  const value = String(id || '').toUpperCase()
  if (value.startsWith('KON-') || value === 'KON') return WORK_THEMES.KON
  if (value.startsWith('GBC-') || value === 'GBC') return WORK_THEMES.GBC
  if (value.startsWith('BTR-') || value === 'BTR') return WORK_THEMES.BTR
  if (value.startsWith('MYGO') || value.includes('MYGO')) return WORK_THEMES.MyGO
  if (value.startsWith('AVE') || value.includes('MUJICA')) return WORK_THEMES.AveMujica
  if (value.startsWith('BD-') || value === 'BD') return WORK_THEMES.BD
  return WORK_THEMES.BD
}

function getWorkThemeByGroup(group) {
  const g = String(group || '')
  if (!g) return null
  if (/mygo/i.test(g)) return WORK_THEMES.MyGO
  if (/ave\s*mujica/i.test(g)) return WORK_THEMES.AveMujica
  if (/放课后茶时|轻音|樱丘/.test(g)) return WORK_THEMES.KON
  if (/无刺有刺|钻石星尘|智与卢帕|井芹/.test(g)) return WORK_THEMES.GBC
  if (/結束バンド|纽带|starry|sick hack|sideros|folt|秀华|后藤|伊地知|山田|喜多|克林姆|なんば|stray beat/i.test(g)) {
    return WORK_THEMES.BTR
  }
  return null
}

export function getCharTheme(person) {
  if (person && isCoreCharacter(person.id)) {
    return {
      ...CORE_CHAR_THEMES[person.id],
      id: person.id,
    }
  }
  const work = getWorkThemeByGroup(person?.group) || getWorkThemeById(person?.id)
  return {
    id: person?.id || '',
    role: '',
    stageName: undefined,
    accent: work.accent,
    accentDark: work.accentDark,
    band: person?.group || work.name,
    workKey: work.key,
    p10: false,
  }
}

export function getCurrentTheme() {
  if (typeof document === 'undefined') return 'light'
  const theme = document.documentElement.dataset.theme
  return theme === 'light' || theme === 'sepia' || theme === 'dark' ? theme : 'light'
}
