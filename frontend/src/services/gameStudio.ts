import type { Review, StoryState, StoryStep, World } from './adventure'
import { get, post, request, send } from './api'
import type { LaneLevel } from './lanePlan'
import type { PlatformLevel } from './platformPlan'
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
export type TestKind = 'logic' | 'emulator-pal' | 'emulator-ntsc'
export type Design = Record<string, string | number | boolean | string[] | Record<string, string | number> | World>
export interface GameProject {
  id: string; request: string; notes: string[]; version: number; approved: number | null; stage: string; usd: number; limit: number
  nameChecked: string | null; engine: EngineInfo; spec: Design; plan: Level[] | LaneLevel[] | PlatformLevel[]; problems: string[]; levels: Record<string, unknown>[]; builds: GameBuild[]; understood?: boolean; answer?: string[]
  versions: { n: number; at: string; why: string; changes: string[]; by: string }[]
  runs: { agent: string; at: string; state: string; seconds: number; tries: number; why?: string }[]
}
/** From an engine's engine.json. `editor` and `actions` say which parts of the page a game gets. */
export interface EngineInfo {
  id: string; name: string; version: string; license: string; summary: string; limitations: string[]
  studio: string; editor: 'waves' | 'lanes' | 'blocks' | 'world'; actions: string[]; input: string; ask: string
}
export interface Match { engine: string; name: string; studio: string; in: string }
export interface StudioAgent { id: string; name: string; does: string; seconds: number; tries: number; usd: number; approval: string; ready: boolean; on: boolean; health: string }
export interface StudioOverview {
  enabled: true; stages: string[]; stopped: boolean; agents: StudioAgent[]
  studios: { id: string; name: string; summary: string; engines: string[] }[]
  projects: { id: string; title: string; studio: string; stage: string; version: number; updatedAt: string; usd: number }[]
  numbers: { games: number; builds: number; buildsFailed: number; emulator: number; hardware: number; playtests: number; approved: number; usd: number }
  examples: { engine: string; studio: string; title: string }[]
  engines: EngineInfo[]
  ai: { configured: boolean; local: boolean; cloudAllowed: boolean; usable: boolean; limit: number }
  emulator: { ok: boolean; why: string | null }; device: { connected: boolean; simulated: boolean }
}

const at = (id: string) => `/api/gamestudio/games/${id}`
const of = (id: string, build: string) => `${at(id)}/builds/${build}`

export const gameStudio = {
  overview: () => get<StudioOverview | { enabled: false }>('/api/gamestudio'),
  create: (text: string, ai: boolean, choice: { studio?: string; engine?: string; sure?: boolean; blank?: boolean } = {}) => post<GameProject>('/api/gamestudio/games', { text, ai, ...choice }),
  match: (text: string) => post<{ matches: Match[] }>('/api/gamestudio/match', { text }),
  example: (engine: string) => post<GameProject>(`/api/gamestudio/examples/${engine}`),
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
  saveLevels: (id: string, plan: unknown[]) => request<GameProject>('PUT', `${at(id)}/design`, { plan }),
  tryLevel: (id: string, level: number, plan: unknown[]) => post<{ sha256: string; joystickPort: number }>(`${at(id)}/try`, { level, plan }),
  /** ``base``: the version the change began with. A newer one is never overwritten. */
  saveWorld: (id: string, world: World, base: number) => request<GameProject>('PUT', `${at(id)}/design?base=${base}`, { world }),
  /** ``given``: a room to try, with things changed for this test. Without it, the whole game from the beginning. */
  tryWorld: (id: string, world: World, level: number, given?: Record<string, number>) => post<{ sha256: string; joystickPort: number }>(`${at(id)}/try`, { level, world, given }),
  review: (id: string, world: World) => post<Review>(`${at(id)}/review`, { world }),
  step: (id: string, world: World, state: StoryState | null, move?: (string | number)[]) => post<StoryStep>(`${at(id)}/step`, { world, state, move }),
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
  file: (id: string, b: string, name: string) => `${of(id, b)}/files/${name}`,
}
