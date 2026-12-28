import vocal from './covers/vocal.jpg'
import keion from './covers/keion.jpg'
import mygo from './covers/mygo.webp'
import mujica from './covers/mujica.webp'
import toge from './covers/toge.jpg'
import kessoku from './covers/kessoku.jpg'
import { btrFolder } from './library'

export const covers = {
  'BanG Dream!': { image: vocal, slug: 'bandori', focus:'50% 38%' },
  '01_轻音少女': { image: keion, slug: 'keion', focus: '50% 48%' },
  '02_MyGO!!!!!': { image: mygo, slug: 'mygo', focus: '50% 30%' },
  '03_AveMujica': { image: mujica, slug: 'mujica', focus: '50% 18%' },
  '04_哭泣少女乐队_GBC': { image: toge, slug: 'toge', focus: '50% 44%' },
  [btrFolder]: { image: kessoku, slug: 'kessoku', focus: '50% 3%' }
}
