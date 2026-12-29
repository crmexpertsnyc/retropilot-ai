/** A zip file without compression, made on this computer. Enough for a few small files. */
export function zip(files: Record<string, string>): Blob {
  const text = new TextEncoder(), parts: Uint8Array<ArrayBuffer>[] = [], list: Uint8Array<ArrayBuffer>[] = []
  let at = 0
  const head = (size: number, fill: (v: DataView) => void) => { const b = new Uint8Array(size); fill(new DataView(b.buffer)); return b }
  for (const [name, content] of Object.entries(files)) {
    const n = text.encode(name), data = text.encode(content), crc = crc32(data)
    // from "version needed" on, both headers hold the same 26 bytes; bit 11 says that names are UTF-8; the date is 1 January 1980
    const same = (v: DataView, o: number) => { v.setUint16(o, 20, true); v.setUint16(o + 2, 0x800, true); v.setUint16(o + 8, 0x21, true); v.setUint32(o + 10, crc, true); v.setUint32(o + 14, data.length, true); v.setUint32(o + 18, data.length, true); v.setUint16(o + 22, n.length, true) }
    parts.push(head(30, (v) => { v.setUint32(0, 0x04034b50, true); same(v, 4) }), n, data)
    const start = at
    list.push(head(46, (v) => { v.setUint32(0, 0x02014b50, true); v.setUint16(4, 20, true); same(v, 6); v.setUint32(42, start, true) }), n)
    at += 30 + n.length + data.length
  }
  const size = list.reduce((s, b) => s + b.length, 0), count = Object.keys(files).length
  const end = head(22, (v) => { v.setUint32(0, 0x06054b50, true); v.setUint16(8, count, true); v.setUint16(10, count, true); v.setUint32(12, size, true); v.setUint32(16, at, true) })
  return new Blob([...parts, ...list, end], { type: 'application/zip' })
}

export function crc32(data: Uint8Array): number {
  let c = ~0
  for (const b of data) { c ^= b; for (let k = 0; k < 8; k++) c = c >>> 1 ^ (c & 1 ? 0xedb88320 : 0) }
  return ~c >>> 0
}
