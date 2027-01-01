/** What the page shows for each kind of game. The limits are those of the engine's design in backend/app/gamestudio. */
type NumberField = [field: string, label: string, min: number, max: number]
type TextField = [field: string, label: string, max: number]
interface GameKind {
  texts: TextField[]
  /** Several short texts: how many there are, and how one is called. */
  lists: [field: string, label: (i: number) => string, count: number, max: number][]
  numbers: NumberField[]; extraLife: string; wish: string; hint: string; levels: string
}

const TITLE: TextField[] = [['title', 'Title', 21], ['tagline', 'Line under the title', 32], ['author', 'Made by', 28]]
const BOOSTS = ['double points', 'all slow down', 'a fresh start', 'catches for you', 'one mistake is free']
const HAZARD_LABELS = ['a counter stops', 'what you send is slow', 'all hurry', 'two more people', 'one is lured away', 'all want one more', 'nothing comes back', 'who leaves returns']
const ROLE = ['Slow', 'Fast', 'Wants two things', 'Rare']
const MORE_ROLES = ['may walk away', 'comes back', 'hard to see', 'wants three things', 'pays late']

const KINDS: Record<string, GameKind> = {
  'space-shooter': {
    texts: TITLE, lists: [],
    numbers: [
      ['levels', 'Levels', 1, 20], ['bosses', 'Bosses', 0, 10], ['lives', 'Ships', 1, 9], ['enemies_per_level', 'Enemies in the first level', 4, 60],
      ['enemy_speed', 'Enemy speed %', 40, 250], ['enemy_fire', 'Enemy fire %', 20, 250], ['player_speed', 'Ship speed %', 60, 180],
      ['fire_rate', 'Fire rate %', 50, 200], ['boss_strength', 'Boss strength %', 30, 250],
    ],
    extraLife: 'An extra ship every 10,000 points', wish: 'Level 3 should be all hunters from both sides',
    hint: '“add 2 levels”, “make it easier” or “add a row of 5 weavers to level 2”', levels: 'Levels and waves',
  },
  'platformer': {
    texts: [['title', 'Title', 24], ...TITLE.slice(1), ['presents', 'Line above the title', 38]],
    lists: [['heroes', (i) => i ? `Player ${i + 1} to choose` : 'Name of the player', 12, 12], ['win_lines', (i) => `When you win, line ${i + 1}`, 4, 38]],
    numbers: [
      ['levels', 'Levels', 1, 12], ['screens_per_level', 'Screens in a level', 1, 5], ['lives', 'Lives', 1, 9], ['enemies', 'Enemies %', 0, 200],
      ['enemy_speed', 'Enemy speed %', 40, 250],
    ],
    extraLife: 'An extra life every 10,000 points', wish: 'Level 2 should be an ice cave',
    hint: '“add 2 levels”, “fewer enemies”, “make level 3 look like snow”, “new layout for level 2” or “call level 1 The Old Mine”', levels: 'Levels',
  },
  'puzzle': {
    texts: [...TITLE, ['presents', 'Line above the title', 38]], lists: [['win_lines', (i) => `When you win, line ${i + 1}`, 4, 38]],
    numbers: [['levels', 'Boards', 1, 20], ['seconds', 'Seconds for each move (0: no time limit)', 0, 20]], extraLife: '', wish: 'Board 3 should be harder',
    hint: '“add 2 boards”, “make board 3 harder”, “another board 4”, “without cracks”, “add teleporters”, “add enemies”, “with a time limit” or “make board 2 look like a garden”', levels: 'Boards',
  },
  'racing': {
    texts: [...TITLE, ['presents', 'Line above the title', 38]], lists: [['win_lines', (i) => `When you win, line ${i + 1}`, 4, 38]],
    numbers: [['levels', 'Tracks', 1, 8], ['laps', 'Laps', 1, 5], ['rivals', 'Rivals', 1, 6], ['tries', 'Tries', 1, 5], ['shots', 'Shots for each race (0: none)', 0, 9]], extraLife: '',
    wish: 'Track 2 should be longer',
    hint: '“add 2 tracks”, “make track 3 harder”, “another track 4”, “4 laps”, “without oil”, “add fuel”, “5 shots” or “make track 2 look like a desert”', levels: 'Tracks',
  },
  'first-person-shooter': {
    texts: [...TITLE, ['presents', 'Line above the title', 38], ['boss_name', 'The boss is called', 16]], lists: [['win_lines', (i) => `When you win, line ${i + 1}`, 4, 38]],
    numbers: [['levels', 'Mazes', 1, 8], ['lives', 'Lives', 1, 9], ['shots', 'Shots at the beginning', 5, 90], ['pace', 'Walking speed', 8, 18], ['boss_hits', 'Shots the boss takes', 4, 20]], extraLife: '',
    wish: 'Maze 2 should be harder',
    hint: '“add 2 mazes”, “make maze 3 harder”, “another maze 4”, “more shots”, “without locked doors”, “add hidden doors”, “add a boss”, “add a second weapon”, “add two players” or “make maze 2 look like ruins”', levels: 'Mazes',
  },
  'point-and-click-adventure': {
    texts: [['title', 'Title', 22], ...TITLE.slice(1), ['presents', 'Line above the title', 38]], lists: [], numbers: [], extraLife: '',
    wish: 'Call it The Lost Page', hint: '“call it The Lost Page”, “other colors” or “a new tune”', levels: 'Rooms and story',
  },
  'service-lanes': {
    texts: [...TITLE, ['presents', 'Line above the title', 38], ['guest', 'One of the people is a…', 10], ['gives', 'You send a…', 10], ['gets', 'You catch a…', 10], ['level_word', 'A level is called', 8], ['logo_line', 'Line under the logo', 38], ['boss_name', 'The boss is called', 18]],
    lists: [
      ['lane_names', (i) => `Counter ${i + 1}`, 4, 12], ['guest_names', (i) => `Who: ${ROLE[i].toLowerCase()}`, 4, 10], ['extra_names', (i) => `Who: ${MORE_ROLES[i]}`, 5, 10], ['ranks', (i) => `Rank ${i + 1}`, 6, 18],
      ['win_lines', (i) => `When you win, line ${i + 1}`, 4, 38], ['end_lines', (i) => `At the end, line ${i + 1}`, 2, 38], ['boost_names', (i) => `Power-up: ${BOOSTS[i]}`, 5, 18],
      ['hazard_names', (i) => `Hazard: ${HAZARD_LABELS[i]}`, 4, 20], ['extra_hazards', (i) => `Hazard: ${HAZARD_LABELS[i + 4]}`, 4, 20],
      ['trick_names', (i) => `The boss leaves: ${['one more of the people', 'all turn into another kind', 'something to catch'][i]}`, 3, 18],
    ],
    numbers: [
      ['levels', 'Levels', 1, 12], ['lives', 'Lives', 1, 9], ['customers_per_level', 'People in the first level', 4, 40],
      ['customer_speed', 'Their speed %', 40, 250], ['throw_speed', 'Throwing speed %', 60, 160],
    ],
    extraLife: 'An extra life every 100,000 points', wish: 'Level 2 should have only 3 counters',
    hint: '“add 2 levels”, “make it easier”, “more customers in level 2”, “add a boss”, “add boss problems”, “endless play”, “more kinds of customers”, “more hazards”, “no hazards” or “rename counter 1 to Phones”', levels: 'Levels',
  },
}
export const gameKind = (genre: unknown): GameKind => KINDS[String(genre)] ?? KINDS['space-shooter']

/** A text to begin with for each engine. An engine without one is still offered, by its name. */
export const EXAMPLES: Record<string, string> = {
  'c64-space-shooter': 'Create a Commodore 64 space shooter with ten levels, joystick support, original SID music, three boss battles, power-ups and a high-score system.',
  'c64-adventure': 'A point-and-click adventure called "The Lost Page": a quiet night in an old archive, with calm music.',
  'c64-platformer': 'A platform game with five levels of three screens in an old castle: run, jump, find the keys and reach the door. 4 lives.',
  'c64-puzzle': 'A puzzle game in a frozen warehouse with ten boards: slide over ice, push crates onto plates, find every gem and reach the way out.',
  'c64-maze-shooter': 'A first-person shooter with five mazes in an old vault: walk, shoot machines, find the keys and get out. 3 lives.',
  'c64-racing': 'A racing game with five tracks through the desert, the snow and a city at night: three laps against five rivals, with oil and boosts, and one track that needs fuel.',
  'c64-service-lanes': 'A lane game called "Front Desk" about running a small business: serve customers at four counters called Sales, Support, Success and Billing, and catch their contracts. Five levels and 3 lives.',
}

/** What to ask before a game is made, when a text does not fit the chosen studio or fits several. Empty: nothing. */
export function question(found: { engine: string; studio: string }[], studio: string): 'other' | 'several' | '' {
  if (studio) return found.length && !found.some((m) => m.studio === studio) ? 'other' : ''
  return new Set(found.map((m) => m.studio)).size > 1 ? 'several' : ''
}

/** A list with one text changed. Empty texts at the end are left out. */
export function listWith(list: string[], i: number, text: string): string[] {
  const out = [...list]
  while (out.length <= i) out.push('')
  out[i] = text
  while (out.length > 1 && !out[out.length - 1]) out.pop()
  return out.length === 1 && !out[0] ? [] : out
}
