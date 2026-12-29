/**
 * What every arcade game is made of. The arcade: small games of our own, 320 by 200 dots in C64 colours. Each game is a world that moves in steps of
 * 1/60 second and can draw itself; nothing here knows the page, so the rules can be tested.
 */
export interface Pad { left: boolean; right: boolean; up: boolean; down: boolean; fire: boolean; /** fire went down in this step */ hit: boolean; /** a letter typed in this step */ key: string }
export interface World { score: number; lives: number; over: boolean; step(pad: Pad): Sound | null; draw(g: CanvasRenderingContext2D): void }
export type Sound = 'good' | 'bad' | 'tick' | 'low' | 'one' | 'two' | 'three' | 'four'
export interface Game { id: string; name: string; text: string; keys: string; typing?: boolean; make: (rnd?: () => number) => World }

export const INK = ['#000000', '#ffffff', '#9f4e44', '#6abfc6', '#a057a3', '#5cab5e', '#50459b', '#c9d487', '#a1683c', '#6d5412', '#cb7e75', '#626262', '#898989', '#9ae29b', '#887ecb', '#adadad']
export const NO_PAD: Pad = { left: false, right: false, up: false, down: false, fire: false, hit: false, key: '' }
export const W = 320, H = 200

export type G = CanvasRenderingContext2D
export const box = (g: G, c: number, x: number, y: number, w: number, h: number) => { g.fillStyle = INK[c]; g.fillRect(Math.round(x), Math.round(y), w, h) }
export const text = (g: G, s: string, x: number, y: number, c: number, size = 8) => { g.font = `${size}px unscii8, monospace`; g.textBaseline = 'top'; g.fillStyle = INK[c]; g.fillText(s, Math.round(x), Math.round(y)) }
export const hud = (g: G, w: World, right = '') => { text(g, `SCORE ${w.score}`, 4, 2, 7); text(g, right || (w.lives > 0 ? `LIVES ${w.lives}` : ''), 250, 2, 3) }
export const near = (ax: number, ay: number, aw: number, ah: number, bx: number, by: number, bw: number, bh: number) => ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by
