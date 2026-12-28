import { api } from './library'

const requests = new Map()
export function mediaData(type) {
  if (!requests.has(type)) {
    requests.set(type, api(type).then(rows => {
      if (!Array.isArray(rows)) throw Error('资料格式有误。')
      return rows
    }).catch(error => {
      requests.delete(type)
      throw error
    }))
  }
  return requests.get(type)
}

export function externalURL(value) {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && !url.username && !url.password ? url : null
  } catch {
    return null
  }
}

export const musicWorlds = {
  BD: { name: 'BanG Dream!', terms: '邦多利 邦邦 少女乐团派对 バンドリ Garupa' },
  KON: { name: '轻音少女', terms: 'K-ON! 轻音 けいおん 輕音少女' },
  GBC: { name: '哭泣少女乐队', terms: 'Girls Band Cry 少女乐队的呐喊 ガールズバンドクライ' },
  BTR: { name: '孤独摇滚！', terms: 'Bocchi the Rock 孤独摇滚 ぼっち・ざ・ろっく' },
}

function musicText(value) {
  return String(value ?? '').normalize('NFKC').toLowerCase().replace(/[\s\p{P}\p{S}]+/gu, '')
}

const bands = [
  [['放課後ティータイム'], ['放学后茶会', '放学后茶话会', '放課後TeaTime', 'Houka Go Tea Time', 'HTT']],
  [['桜高軽音部'], ['樱高轻音部', '樱丘高中轻音部', '轻音部']],
  [['トゲナシトゲアリ'], ['无刺有刺', '有刺无刺', '无刺有刺乐队', 'Togenashi Togeari', 'TogeToge']],
  [['ダイヤモンドダスト'], ['钻石星尘', '钻石粉尘', '钻石尘埃', 'Diamond Dust']],
  [['新川崎（仮）'], ['新川崎（暂）', '新川崎（临时）', '新川崎临时']],
  [['beni-shouga'], ['红生姜', '红姜']],
  [['結束バンド'], ['纽带乐队', '結束樂團', '结束乐队', '扎带乐队', 'Kessoku Band']],
  [['Poppin’Party', 'Poppin Party'], ['Popipa', 'PPP', '泡泡趴', '泡泡派对', '波琵帕']],
  [['Afterglow'], ['余晖', '夕霞', 'AG']],
  [['Pastel＊Palettes'], ['Pasupare', 'PP', '粉彩调色盘', '粉彩调色板']],
  [['Roselia'], ['R团', '蔷薇', '蔷薇乐队']],
  [['ハロー、ハッピーワールド！', 'Hello Happy World'], ['HHW', '你好快乐世界', '哈啰快乐世界', '哈啰幸福世界', 'HaroHapi']],
  [['RAISE A SUILEN'], ['RAS', '拉斯']],
  [['Morfonica'], ['蝶团', 'M团', '摩尔福尼卡']],
  [['MyGO!!!!!'], ['迷子', '迷路乐队', '买够', '买狗', 'MyGO']],
  [['Ave Mujica'], ['母鸡卡', '穆吉卡', '假面乐队', 'AveMujica']],
  [['夢限大みゅーたいぷ'], ['梦限大', '梦限大Mewtype', 'Yumemita']],
  [['一家Dumb Rock!'], ['家团', '家族DumbRock', 'Ikka Dumb Rock']],
].map(([names, aliases]) => [names.map(musicText), aliases])

export function previewAudio(link) {
  const url = externalURL(link.url)
  return !!(link.official && link.kind === '试听' && url &&
    url.host === 'audio-ssl.itunes.apple.com' &&
    /^\/itunes-assets\/AudioPreview\d+\/.+\.(?:m4a|aac|mp3)$/i.test(url.pathname))
}

function platform(link) {
  const url = externalURL(link.url)
  if (!url) return null
  if (url.hostname === 'music.apple.com') {
    const region = url.pathname.split('/')[1]
    if (region === 'cn') return { name: 'Apple Music 中国区', order: 0 }
    if (region === 'jp') return { name: 'Apple Music 日本区', order: 5, limited: true }
    return { name: 'Apple Music', order: 2, limited: true }
  }
  if (url.hostname === 'open.spotify.com') return { name: 'Spotify', order: 1 }
  if (/(?:^|\.)youtube\.com$|^youtu\.be$/i.test(url.hostname)) return { name: 'YouTube', order: 3 }
  if (url.hostname === 'www.ponycanyon.co.jp') return { name: 'Pony Canyon', order: 3 }
  if (url.hostname === 'x.com') return { name: 'X', order: 3 }
  if (url.hostname === 'audio-ssl.itunes.apple.com') return { name: 'Apple Music 短试听', order: 0 }
  if (url.hostname === 'bmu.lnk.to' || url.hostname === 'crossing.lnk.to') return { name: '发行方多平台入口', order: 4 }
  return { name: '', order: 4 }
}

export const formats = {
  '试听': '可试听', 'MV': '有 MV', '播放': '可播放', '现场': '有现场', '仅资料': '仅资料',
}

const formatKeys = new Set(Object.keys(formats))
function versionRank(row) {
  const version = row.version || ''
  if (/instrumental|伴奏|分轨|off.?vocal|music box|カラオケ/i.test(version)) return 6
  if (/短|TV size|short|片段|公演|live|现场|游戏|game|cassette|重混|remix|from the first take/i.test(version)) return 4
  if (/单曲版|Studio Mix|乐队版/.test(version)) return 0
  if (!version) return 0
  return 2
}

export function indexTrack(row) {
  const artist = musicText(row.artist)
  const aliases = bands.filter(([names]) => names.some(name => artist.includes(name))).flatMap(([, terms]) => terms)
  const work = musicWorlds[row.world]
  const linkedWork = /mygo|crychic/.test(artist) ? ['MyGO!!!!!', '迷途之子'] :
    artist.includes('avemujica') ? ['Ave Mujica', '颂乐人偶'] : []
  const title = [row.title, ...(row.aliases || [])].map(musicText)
  const fields = [...title, ...[
    row.id, row.artist, row.world, work?.name, work?.terms, row.category, row.version, row.release,
    row.date, row.lyrics, row.composer, row.arranger, ...aliases, ...linkedWork,
  ].map(musicText)]
  const access = {}
  const references = []
  for (const link of row.links || []) {
    const host = platform(link)
    if (!host) continue
    const item = { ...link, ...host, inline: previewAudio(link) }
    if (formatKeys.has(link.kind) && link.official) (access[link.kind] ||= []).push(item)
    else references.push(item)
  }
  for (const entries of Object.values(access)) entries.sort((a, b) => a.order-b.order)
  const people = [row.artist]
  if (row.lyrics) people.push('作词 ' + row.lyrics)
  if (row.composer) people.push('作曲 ' + row.composer)
  if (row.arranger) people.push('编曲 ' + row.arranger)
  return { ...row, access, references, fields, titleKeys: title, rank: versionRank(row), credits: people.slice(1).join('　·　') }
}

export const musicWords = value => value.trim().split(/\s+/).map(musicText).filter(Boolean)
export const titleRank = (row, terms) =>
  !terms.length || row.titleKeys.includes(terms.join('')) ? 0 :
    row.titleKeys.some(t => terms.some(word => t.includes(word))) ? 1 : 2

export function localPortrait(value) {
  return typeof value === 'string' && /^\/media\/portraits\/(?:BD|KON|GBC|BTR)\/[\w.-]+$/i.test(value) ? '.' + value : ''
}
