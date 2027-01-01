import type { Review, StoryState, StoryStep, World } from './adventure'
import { get, post, request, send } from './api'
import type { LaneLevel } from './lanePlan'
import type { PlatformLevel } from './platformPlan'
import type { Board } from './puzzlePlan'
import type { Maze } from './mazePlan'
import type { Track } from './trackPlan'
import type { Level } from './levelPlan'
import type { Drawings } from './sprites'
import type { Tune } from './tune'

export interface Check { id: string; label: string; ok: boolean; seen: string }
export interface TestReport { ok: boolean; at: string; checks: Check[]; screenshots?: string[] }
export interface Gate { id: string; label: string; ok: boolean; by: 'machine' | 'person'; seen: string }
export interface HardwareRun { at: string; simulated: boolean; product: string; firmware: string; verified: boolean; why: string }
export interface GameBuild {
  id: string; version: number; at: string; ok: boolean; bytes?: number; log: string[]
  problems: { row: number; message: string; text?: string; near?: string | null; hint?: string | null }[]
  tests: Partial<Record<TestKind, TestReport>>; hardware: HardwareRun[]
  playtests: { at: string; verdict: 'good' | 'bad'; target: string; serious: boolean; minutes: number; notes: string }[]
  approved: string | null; packages: { file: string; draft: boolean; bytes: number; at: string }[]; gameId: number | null
  gates: Gate[]; compatibility: { id: string; name: string; state: string; at: string }[]
}
/** ``why``: this game can't be had in this format, for this reason. ``saves``: high scores stay on this disk. */
export interface BuildFormat { id: string; name: string; what: string; note: string; why: string | null; saves: boolean }
export type TestKind = 'logic' | 'emulator-pal' | 'emulator-ntsc'
export type Design = Record<string, string | number | boolean | string[] | Record<string, string | number> | World>
export interface GameProject {
  proposal?: string // a job of the model that just began
  id: string; request: string; notes: string[]; version: number; approved: number | null; stage: string; usd: number; limit: number
  nameChecked: string | null; engine: EngineInfo; spec: Design; plan: Level[] | LaneLevel[] | PlatformLevel[] | Board[] | Track[] | Maze[]; problems: string[]; levels: Record<string, unknown>[]; builds: GameBuild[]; understood?: boolean; answer?: string[]
  versions: { n: number; at: string; why: string; changes: string[]; by: string }[]
  runs: { agent: string; at: string; state: string; seconds: number; tries: number; why?: string }[]
}
/** From an engine's engine.json. `editor` and `actions` say which parts of the page a game gets. */
export interface EngineInfo {
  id: string; name: string; version: string; license: string; summary: string; limitations: string[]; tip?: string
  studio: string; editor: 'waves' | 'lanes' | 'blocks' | 'world' | 'board' | 'track' | 'maze'; actions: string[]; input: string; ask: string
}
export interface Match { engine: string; name: string; studio: string; in: string }
export interface StudioAgent { id: string; name: string; does: string; seconds: number; tries: number; usd: number; approval: string; ready: boolean; on: boolean; health: string }
export interface StudioOverview {
  enabled: true; stages: string[]; stopped: boolean; agents: StudioAgent[]
  studios: { id: string; name: string; summary: string; engines: string[] }[]
  projects: { id: string; title: string; studio: string; stage: string; version: number; updatedAt: string; usd: number }[]
  numbers: { games: number; builds: number; buildsFailed: number; emulator: number; hardware: number; playtests: number; approved: number; usd: number }
  examples: { id: string; engine: string; studio: string; title: string }[]
  engines: EngineInfo[]
  ai: { configured: boolean; local: boolean; cloudAllowed: boolean; usable: boolean; offline?: boolean; limit: number }
  emulator: { ok: boolean; why: string | null }; device: { connected: boolean; simulated: boolean }
}

const at = (id: string) => `/api/gamestudio/games/${id}`
const of = (id: string, build: string) => `${at(id)}/builds/${build}`

/** What a model suggests for a game. The game changes only when a person accepts it. */
export type ProposalState = 'working' | 'outlined' | 'question' | 'answered' | 'ready' | 'failed' | 'stopped' | 'accepted' | 'rejected'
export interface Change { n: number; do: 'set' | 'add' | 'remove'; path: string; title: string; lines: { field: string; from: string; to: string }[]; needs: number[]; why: string }
export interface Effect {
  faults: { where: string; message: string; fix: string }[]; warnings: string[]; bytes: { before: number | null; after: number; most: number } | null
  verdict?: { before: string | null; after: string }; endings: { title: string; change: string }[]
}
interface Planned { id: string; name: string; about: string }
export interface Outline {
  title: string; tagline: string; premise: string; tone: string; audience: string; rooms: (Planned & { scene: string })[]; people: (Planned & { room: string })[]; things: (Planned & { room: string })[]
  items: (Planned & { room: string })[]; steps: { id: string; about: string; how: string; on: string; item: string; after: string[]; gives: string; ends: string }[]
  endings: { id: string; title: string; about: string; good: boolean }[]; assumed: string[]; smaller: string[]
}
export interface ProposalHead { id: string; at: string; kind: string; state: ProposalState; text: string; base: number; usd: number }
export interface Proposal extends ProposalHead {
  stale: boolean; by: { provider: string; model: string; local: boolean }; steps: { what: string; state: string }[]; notes: string[]; why: string
  outline?: Outline; design?: Design; ops?: unknown[]; changes?: Change[]; effect?: Effect; answer?: string; question?: string; options?: string[]
}

/** A cover: which picture of the game, how it is laid out, and one line of text. */
export interface Cover { picture: string; layout: string; line: string }
export interface Covers {
  version: number; suggestions: Cover[]; pictures: { id: string; name: string }[]; layouts: { id: string; name: string }[]
  sizes: { id: string; name: string; width: number; height: number }[]; lines: string[]; own: string | null; chosen: (Cover & { at: string }) | null; gone: boolean
}

export interface Published { url: string; note: string; target: string; at: string }
export type WebPlace = 'itch' | 'vercel'
export interface WebPlaces { allowed: boolean; itch: boolean; vercel: boolean; games: Record<string, Partial<Record<WebPlace, Published>>> }

export const gameStudio = {
  webPlaces: () => get<WebPlaces>('/api/gamestudio/web/places'),
  webPublish: (place: WebPlace, body: { page: string; game: string; target: string; agreed: true }) => post<Published>(`/api/gamestudio/web/publish/${place}`, body),
  overview: () => get<StudioOverview | { enabled: false }>('/api/gamestudio'),
  create: (text: string, ai: boolean, choice: { studio?: string; engine?: string; sure?: boolean; blank?: boolean } = {}) => post<GameProject>('/api/gamestudio/games', { text, ai, ...choice }),
  match: (text: string) => post<{ matches: Match[] }>('/api/gamestudio/match', { text }),
  example: (id: string) => post<GameProject>(`/api/gamestudio/examples/${id}`),
  control: (body: { stopped?: boolean; agent?: string; on?: boolean }) => request('PUT', '/api/gamestudio/agents', body),
  game: (id: string) => get<GameProject>(at(id)),
  change: (id: string, text: string, ai: boolean) => post<GameProject>(`${at(id)}/change`, { text, ai }),
  edit: (id: string, fields: Design) => request<GameProject>('PUT', `${at(id)}/design`, fields),
  /** The picture as the C64 shows it. The version is in the address, so a new logo is seen at once. */
  logo: (id: string, version: number) => `${at(id)}/logo.png?v=${version}`,
  drawings: (id: string) => get<Drawings>(`${at(id)}/drawings`),
  tune: (seed: number, mood: string) => get<{ title: Tune; game: Tune }>(`/api/gamestudio/tunes?seed=${seed}&mood=${mood}`),
  copy: (id: string, template = false) => post<GameProject>(`${at(id)}/copy`, { template }),
  setLogo: (id: string, file: Blob, white: boolean) => send<GameProject>(`${at(id)}/logo?white=${white}`, file),
  levelPicture: (file: Blob) => send<{ picture: string }>('/api/gamestudio/level-picture', file),
  covers: (id: string) => get<Covers>(`${at(id)}/covers`),
  /** ``stamp``: changes when the pictures may have changed, so an old one is never shown. */
  cover: (id: string, c: Cover, size: string, stamp: string) => `${at(id)}/cover.png?${new URLSearchParams({ picture: c.picture, layout: c.layout, line: c.line, size, v: stamp })}`,
  setCover: (id: string, c: Cover) => request<Covers>('PUT', `${at(id)}/cover`, c),
  noCover: (id: string) => request<Covers>('DELETE', `${at(id)}/cover`),
  ownCover: (id: string, file: Blob) => send<Covers>(`${at(id)}/cover/picture`, file),
  saveLevels: (id: string, plan: unknown[]) => request<GameProject>('PUT', `${at(id)}/design`, { plan }),
  tryLevel: (id: string, level: number, plan: unknown[]) => post<{ sha256: string; joystickPort: number }>(`${at(id)}/try`, { level, plan }),
  /** ``base``: the version the change began with. A newer one is never overwritten. */
  saveWorld: (id: string, world: World, base: number) => request<GameProject>('PUT', `${at(id)}/design?base=${base}`, { world }),
  /** ``given``: a room to try, with things changed for this test. Without it, the whole game from the beginning. */
  tryWorld: (id: string, world: World, level: number, given?: Record<string, number>) => post<{ sha256: string; joystickPort: number }>(`${at(id)}/try`, { level, world, given }),
  review: (id: string, world: World) => post<Review>(`${at(id)}/review`, { world }),
  step: (id: string, world: World, state: StoryState | null, move?: (string | number)[]) => post<StoryStep>(`${at(id)}/step`, { world, state, move }),
  proposals: (id: string) => get<ProposalHead[]>(`${at(id)}/ai`),
  proposal: (id: string, p: string) => get<Proposal>(`${at(id)}/ai/${p}`),
  propose: (id: string, body: { text: string; kind?: string; outline?: Outline; after?: string }) => post<Proposal>(`${at(id)}/ai`, body),
  lookAt: (id: string, p: string, changes: number[] | null) => post<{ effect: Effect; design: Design }>(`${at(id)}/ai/${p}/look`, { changes }),
  accept: (id: string, p: string, changes: number[] | null) => post<GameProject>(`${at(id)}/ai/${p}/accept`, { changes }),
  decide: (id: string, p: string, what: 'stop' | 'reject' | 'fit') => post<Proposal>(`${at(id)}/ai/${p}/${what}`),
  revert: (id: string, version: number) => post<GameProject>(`${at(id)}/revert`, { version }),
  approveDesign: (id: string, version: number) => post<GameProject>(`${at(id)}/approve-design`, { version }),
  nameChecked: (id: string, title: string) => post<GameProject>(`${at(id)}/name-checked`, { title }),
  build: (id: string) => post<GameProject>(`${at(id)}/builds`),
  test: (id: string, b: string, kind: TestKind) => post<GameProject>(`${of(id, b)}/test/${kind}`),
  hardware: (id: string, b: string) => post<GameProject>(`${of(id, b)}/hardware`),
  playtest: (id: string, b: string, body: { verdict: string; target: string; serious: boolean; minutes: number; notes: string }) =>
    post<GameProject>(`${of(id, b)}/playtest`, body),
  approve: (id: string, b: string) => post<GameProject>(`${of(id, b)}/approve`),
  pack: (id: string, b: string, version: string, source: boolean) => post<GameProject>(`${of(id, b)}/package`, { version, source }),
  library: (id: string, b: string) => post<GameProject>(`${of(id, b)}/library`),
  editor: (id: string, b: string) => post<{ projectId: string }>(`${of(id, b)}/editor`),
  formats: (id: string, b: string) => request<{ formats: BuildFormat[] }>('GET', `${of(id, b)}/formats`),
  as: (id: string, b: string, kind: string) => `${of(id, b)}/as/${kind}`,
  web: (id: string, b: string) => `${of(id, b)}/web`,
  file: (id: string, b: string, name: string) => `${of(id, b)}/files/${name}`,
}
