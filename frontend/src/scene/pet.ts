/** The pet at the bottom of the menu. What it does is a function of time, so it can be tested. Own drawings, facing right. */
import { C } from '../opening/draw.ts'

export type PetId = 'cat' | 'dog' | 'robot'
export type Pose = 'walk0' | 'walk1' | 'sit' | 'sleep'
export const PETS: [PetId, string][] = [['cat', 'Cat'], ['dog', 'Dog'], ['robot', 'Robot']]
export const PET_W = 16, PET_H = 12

const CAT = ['............8..8', '8...........8888', '8...........8070', '8...........8888', '.8..........88a8', '.88898898898888.', '..889889889888..', '..888888888888..', '..888888888888..']
const DOG = ['...........888..', '...........88888', '...........98088', '1..........98888', '.1.........98880', '.1118881118888..', '..118888111111..', '..111888111111..', '..111111111111..']
const ROBOT = ['.........7......', '.........c......', '.....ffffffffff.', '.....f00000000f.', '.....f03300330f.', '.....f00000000f.', '.....ffffffffff.', '...f...bbbbb....', '...ffffffffffff.', '.......f52ff.f..']
export const SPRITES: Record<PetId, Record<Pose, string[]>> = {
  cat: {
    walk0: [...CAT, '..88..8...88.8..', '..8...8...8...8.', '.88..88..88..88.'],
    walk1: [...CAT, '...88.8....888..', '...8.8.....8.8..', '..88.88...88.88.'],
    sit: ['......8..8......', '......8888......', '......0870......', '......8888......', '......8a88......', '.......888......', '......88888.....', '.....888888.....', '.....8898888....', '..8..8888888....', '.8...8898888....', '..8888811811....'],
    sleep: ['................', '................', '................', '................', '................', '................', '.....88888......', '...8898898888...', '..88988988.88.8.', '..888888888888..', '..8888888808808.', '...88888888a88..'],
  },
  dog: {
    walk0: [...DOG, '..11..1...11.1..', '..1...1...1...1.', '.88..88..88..88.'],
    walk1: [...DOG, '...11.1....111..', '...1.1.....1.1..', '..88.88...88.88.'],
    sit: ['.....888888.....', '.....888888.....', '....98088089....', '....98888889....', '....98800889....', '......1111......', '.....111111.....', '.....118111.....', '....11881111....', '....11111111.1..', '....11111111.1..', '....88.11.8811..'],
    sleep: ['................', '................', '................', '................', '................', '................', '....111888......', '..1111888811....', '.1111188811888..', '.1..111111988888', '..1111111198808.', '...88111119888 .'.replace(' ', '8')],
  },
  robot: {
    walk0: [...ROBOT, '....bbbbbbbbbb..', '....bcbbcbbcbb..'],
    walk1: [...ROBOT, '....bbbbbbbbbb..', '....bbcbbcbbcb..'],
    sit: [...ROBOT, '....bbbbbbbbbb..', '....bcbbcbbcbb..'],
    sleep: ['................', '................', '.....ffffffffff.', '.....f00000000f.', '.....f0bb00bb0f.', '.....f00000000f.', '.....ffffffffff.', '.......bbbbb....', '...ffffffffffff.', '...f...fbbff.f..', '....bbbbbbbbbb..', '....bcbbcbbcbb..'],
  },
}

/** Asleep at night, otherwise it walks to one side, sits, walks back and sits. `since`: seconds since it was stroked. */
export function petAt(s: number, room: number, hour: number, since = Infinity): { x: number; pose: Pose; left: boolean; up: number; heart: boolean } {
  const heart = since < 2, up = since < 0.9 ? Math.round(Math.abs(Math.sin((since / 0.9) * Math.PI * 2)) * 4) : 0
  if ((hour >= 23 || hour < 6) && since > 12) return { x: Math.round(room * 0.4), pose: 'sleep', left: false, up: 0, heart: false }
  const walk = 14, sit = 11, t = s % (2 * (walk + sit)), back = t >= walk + sit, own = t % (walk + sit), way = Math.min(1, own / walk)
  return { x: Math.round(room * (back ? 1 - way : way)), pose: own < walk ? (`walk${Math.floor(own * 5) % 2}` as Pose) : 'sit', left: back, up, heart }
}

export function drawPet(g: CanvasRenderingContext2D, id: PetId, W: number, H: number, at: ReturnType<typeof petAt>, s: number) {
  g.clearRect(0, 0, W, H)
  const y = H - PET_H - at.up
  SPRITES[id][at.pose].forEach((row, r) => [...row].forEach((d, i) => { if (d !== '.') { g.fillStyle = C[parseInt(d, 16)]; g.fillRect(at.x + (at.left ? PET_W - 1 - i : i), y + r, 1, 1) } }))
  if (at.heart) { g.fillStyle = C[10]; ['.1.1.', '11111', '.111.', '..1..'].forEach((row, r) => [...row].forEach((d, i) => { if (d === '1') g.fillRect(at.x + 6 + i, Math.max(0, y - 6) + r, 1, 1) })) }
  // A slow breath of dots while it sleeps.
  if (at.pose === 'sleep') { g.fillStyle = C[14]; for (let i = 0; i <= Math.floor(s) % 3; i++) g.fillRect(at.x + 15 + i * 3, y + 4 - i * 3, 2, 2) }
}
