/** What the Game Studio shows of each kind of game before one is made. The files in public/previews come from
 *  scripts/make_previews.py: a moment of a finished example, and the joystick from there on. No video, and nothing from outside. */
export interface Preview { does: string; features: string[]; picture: string }

export const PREVIEWS: Record<string, Preview> = {
  'c64-adventure': {
    does: 'You explore rooms, talk to people and use what you find to solve the story.',
    features: ['Rooms you walk through with a pointer', 'Talks with answers to choose from', 'Things to pick up, carry and use', 'Several endings, and hints when you are stuck'],
    picture: 'The archive: the missing map page is found',
  },
  'c64-space-shooter': {
    does: 'You fly a ship, shoot wave after wave of enemies and chase the high score.',
    features: ['Four kinds of enemies in waves you plan', 'Bosses with a life bar', 'Power-ups for shots, shields and extra ships', 'One player, or two who take turns'],
    picture: 'A later level with several enemies at once',
  },
  'c64-service-lanes': {
    does: 'You run between counters, serve everybody in time and catch what comes back.',
    features: ['Up to four counters at once', 'Points that grow with each row of good catches', 'Power-ups, hazards, bonus rounds and a boss', 'One player, or two who take turns'],
    picture: 'The second level, with another backdrop',
  },
  'c64-platformer': {
    does: 'You run, jump and climb through levels, collect coins and keys and reach the door.',
    features: ['Levels you draw block by block', 'Enemies to dodge, jump on or throw things at', 'Ladders, moving platforms and a boss', 'Up to 12 heroes, and two players who take turns'],
    picture: 'A level with ladders',
  },
  'c64-puzzle': {
    does: 'You slide over ice, push crates onto plates and find every gem in as few moves as you can.',
    features: ['Boards the studio solves before you do', 'Ice, cracks, plates, gates, teleporters and enemies', 'Take back moves or start the board again', 'Stars for short solutions'],
    picture: 'A board with crates, plates and gates',
  },
  'c64-maze-shooter': {
    does: 'You walk through a maze seen through your own eyes, shoot machines and look for the way out.',
    features: ['Walls and doors in real perspective', 'Mazes you draw, and walk through on the page', 'Three kinds of machines that hunt you', 'Keys, locked doors and a map in the pause'],
    picture: 'A corridor with a machine at its end',
  },
  'c64-racing': {
    does: 'You steer from above, overtake your rivals and try to finish every road in front.',
    features: ['Tracks you draw row by row', 'Up to six rivals and several laps', 'Oil, ice, water and boosts', 'Five landscapes, from coast to city'],
    picture: 'A desert track with sand on the road',
  },
}
export const still = (engine: string, other = false) => `/previews/${engine}${other ? '-2' : ''}.png`

export interface Machine {
  picture: Uint32Array; readonly dead: string
  joystick(port: number, bits: number): void
  frame(end?: number): void
  load(was: Moment): void
}
export interface Moment { ram: Uint8Array; io: Uint8Array; cpu: number[]; vic: number[]; cells: number[][] }
export interface Demo { moment: Moment; sticks: Uint8Array; port: number; end: number }

const RAM = 65536, IO = 4096
/** One line of JSON, the memory, the chips, and the joystick for each picture. */
export function readDemo(file: Uint8Array): Demo {
  const at = file.indexOf(10) + 1
  const { cpu, vic, cells, port, end, pictures } = JSON.parse(new TextDecoder().decode(file.subarray(0, at)))
  const sticks = file.subarray(at + RAM + IO)
  if (!at || !pictures || sticks.length !== pictures) throw new Error('This preview is damaged.')
  return { moment: { ram: file.subarray(at, at + RAM), io: file.subarray(at + RAM, at + RAM + IO), cpu, vic, cells }, sticks, port, end }
}

/** Loads the player and one demo; called only when somebody opens the preview. */
export async function openDemo(engine: string, signal: AbortSignal): Promise<{ machine: Machine; demo: Demo }> {
  const player = new URL('/previews/player.js', location.href).href
  const [code, file] = await Promise.all([
    import(/* @vite-ignore */ player) as Promise<{ C64: (prg: Uint8Array, disk: null, rate: 0) => Machine }>,
    fetch(`/previews/${engine}.bin`, { signal }).then((r) => { if (!r.ok) throw new Error(`${r.status}`); return r.arrayBuffer() }),
  ])
  return { machine: code.C64(new Uint8Array(2), null, 0), demo: readDemo(new Uint8Array(file)) }
}
