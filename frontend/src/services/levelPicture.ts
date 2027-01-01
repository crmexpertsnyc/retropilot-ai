export interface Cells { wide: number; tall: number; ground: number; colors: Uint8Array; shapes: Uint8Array }

/** A picture as the design holds it (see backend/app/gamestudio/picture.py): packed bytes as text. */
export async function cells(text: string): Promise<Cells> {
  const packed = Uint8Array.from(atob(text), (c) => c.charCodeAt(0))
  const raw = new Uint8Array(await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer())
  const [wide, tall, ground] = raw
  const n = wide * tall
  if (raw.length !== 3 + 9 * n) throw new Error('This is not a picture made by the studio.')
  return { wide, tall, ground, colors: raw.slice(3, 3 + n), shapes: raw.slice(3 + n) }
}
