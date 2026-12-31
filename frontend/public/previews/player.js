// Made by scripts/make_previews.py from backend/app/gamestudio/webplayer.html: change it there.
/* eslint-disable */
/* The machine: a 6510, and those parts of the VIC-II, the SID and the KERNAL that the Game Studio's engines use. PAL. */
export function C64(prg, disk, rate) {
  'use strict'
  const WIDE = 352, HIGH = 216, LEFT = 8, TOP = 43, LINES = 312, CYCLES = 63
  const OPS = 'BRK:00no7 ORA:01ix6,05zp3,09im2,0Dab4,11iy5,15zx4,19ay4,1Dax4 ASL:06zp5,0Aac2,0Eab6,16zx6,1Eax7 PHP:08no3 BPL:10re2 CLC:18no2 JSR:20ab6 AND:21ix6,25zp3,29im2,2Dab4,31iy5,35zx4,39ay4,3Dax4 BIT:24zp3,2Cab4 ROL:26zp5,2Aac2,2Eab6,36zx6,3Eax7 PLP:28no4 BMI:30re2 SEC:38no2 RTI:40no6 EOR:41ix6,45zp3,49im2,4Dab4,51iy5,55zx4,59ay4,5Dax4 LSR:46zp5,4Aac2,4Eab6,56zx6,5Eax7 PHA:48no3 JMP:4Cab3,6Cin5 BVC:50re2 CLI:58no2 RTS:60no6 ADC:61ix6,65zp3,69im2,6Dab4,71iy5,75zx4,79ay4,7Dax4 ROR:66zp5,6Aac2,6Eab6,76zx6,7Eax7 PLA:68no4 BVS:70re2 SEI:78no2 STA:81ix6,85zp3,8Dab4,91iy6,95zx4,99ay5,9Dax5 STY:84zp3,8Cab4,94zx4 STX:86zp3,8Eab4,96zy4 DEY:88no2 TXA:8Ano2 BCC:90re2 TYA:98no2 TXS:9Ano2 LDY:A0im2,A4zp3,ACab4,B4zx4,BCax4 LDA:A1ix6,A5zp3,A9im2,ADab4,B1iy5,B5zx4,B9ay4,BDax4 LDX:A2im2,A6zp3,AEab4,B6zy4,BEay4 TAY:A8no2 TAX:AAno2 BCS:B0re2 CLV:B8no2 TSX:BAno2 CPY:C0im2,C4zp3,CCab4 CMP:C1ix6,C5zp3,C9im2,CDab4,D1iy5,D5zx4,D9ay4,DDax4 DEC:C6zp5,CEab6,D6zx6,DEax7 INY:C8no2 DEX:CAno2 BNE:D0re2 CLD:D8no2 CPX:E0im2,E4zp3,ECab4 SBC:E1ix6,E5zp3,E9im2,EDab4,F1iy5,F5zx4,F9ay4,FDax4 INC:E6zp5,EEab6,F6zx6,FEax7 INX:E8no2 NOP:EAno2 BEQ:F0re2 SED:F8no2'
  const names = [], modes = [], NAME = new Uint8Array(256), MODE = new Uint8Array(256), COST = new Uint8Array(256), SIZE = [1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 2, 2, 2]
  const M = { im: 2, zp: 3, zx: 4, zy: 5, ab: 6, ax: 7, ay: 8, in: 9, ix: 10, iy: 11, re: 12, ac: 1 }
  for (const part of OPS.split(' ')) {
    const [name, list] = part.split(':')
    names.push(name)
    for (const x of list.split(',')) { const op = parseInt(x.slice(0, 2), 16); NAME[op] = names.length; MODE[op] = M[x.slice(2, 4)] || 0; COST[op] = +x.slice(4) }
  }
  const N = Object.fromEntries(names.map((n, i) => [n, i + 1]))
  const ram = new Uint8Array(65536), io = new Uint8Array(4096)
  const at = prg[0] | prg[1] << 8
  ram.set(prg.subarray(2), at); ram[0] = 0x2F; ram[1] = 0x37; ram[0xBA] = disk ? 8 : 0
  io[0x11] = 0x1B; io[0x16] = 8; io[0x18] = 0x15; io[0xD00] = 3; io[0xD02] = 3
  let a = 0, x = 0, y = 0, sp = 0xF6, pc = 2061, fc = 0, fz = 1, fn = 0, fv = 0, fi = 0, fd = 0
  let line = 0, t = 0, joy = 0, stop = false, dead = ''

  // ---------------------------------------------------------------- picture
  const rgb = [0x000000, 0xFFFFFF, 0x813338, 0x75CEC8, 0x8E3C97, 0x56AC4D, 0x2E2C9B, 0xEDF171, 0x8E5029, 0x553800, 0xC46C71, 0x4A4A4A, 0x7B7B7B, 0xA9FF9F, 0x706DEB, 0xB2B2B2]
  const paint = Uint32Array.from(rgb, (v) => 0xFF000000 | (v & 255) << 16 | v & 0xFF00 | v >> 16)
  const picture = new Uint32Array(WIDE * HIGH).fill(paint[0])
  const cell = new Uint8Array(40), tint = new Uint8Array(40)
  const spOn = new Uint8Array(8), spRow = new Uint8Array(8), spTwice = new Uint8Array(8), spBits = new Uint32Array(8), spShown = new Uint8Array(8)
  let vcbase = 0, rc = 0, display = false, border = true, den = false, drawn = LEFT, anySprite = false
  const bank = () => (3 - (io[0xD00] & 3)) << 14
  const vic = (p) => ram[bank() | p & 0x3FFF]
  function bad() { return den && line >= 0x30 && line <= 0xF7 && (line & 7) === (io[0x11] & 7) }

  /* the picture up to this place in the line, with the registers as they are now */
  function drawTo(end) {
    const row = line - TOP
    if (row < 0 || row >= HIGH) { drawn = end; return }
    if (end > LEFT + WIDE) end = LEFT + WIDE
    if (drawn >= end) return
    const d11 = io[0x11], d16 = io[0x16], d18 = io[0x18], shift = d16 & 7, wide = d16 & 8, mcm = d16 & 16, ecm = d11 & 64, bmm = d11 & 32
    const from = wide ? 24 : 31, to = wide ? 344 : 335, edge = paint[io[0x20] & 15], b0 = io[0x21] & 15, b1 = io[0x22] & 15, b2 = io[0x23] & 15
    const chars = bank() | (d18 & 14) << 10, bits = bank() | (d18 & 8) << 10, base = row * WIDE - LEFT
    let was = -1, byte = 0, c = 0, ch = 0
    for (let px = drawn; px < end; px++) {
      if (border || px < from || px >= to) { picture[base + px] = edge; continue }
      const xs = px - 24 - shift
      let color = b0, front = 0
      if (xs >= 0) {
        const n = xs >> 3, bit = 7 - (xs & 7)
        if (n !== was) {
          was = n
          if (!display) { byte = vic(ecm ? 0x39FF : 0x3FFF); c = ch = 0 }
          else { ch = cell[n]; c = tint[n]; byte = bmm ? ram[bits | (vcbase + n & 1023) << 3 | rc] : ram[chars | (ecm ? ch & 63 : ch) << 3 | rc] }
        }
        if (bmm) {
          if (mcm) { const v = byte >> (bit & 6) & 3; front = v & 2; color = v === 0 ? b0 : v === 1 ? ch >> 4 : v === 2 ? ch & 15 : c }
          else { front = byte >> bit & 1; color = front ? ch >> 4 : ch & 15 }
        } else if (mcm && c & 8) { const v = byte >> (bit & 6) & 3; front = v & 2; color = v === 0 ? b0 : v === 1 ? b1 : v === 2 ? b2 : c & 7 }
        else { front = byte >> bit & 1; color = front ? c : ecm ? io[0x21 + (ch >> 6)] & 15 : b0 }
      }
      if (anySprite) for (let i = 0; i < 8; i++) {
        if (!spShown[i]) continue
        const big = io[0x1D] >> i & 1
        let sx = io[i * 2] | (io[0x10] >> i & 1) << 8
        if (sx >= 480) sx -= 504
        sx = px - sx
        if (sx < 0 || sx >= (big ? 48 : 24)) continue
        if (big) sx >>= 1
        let s
        if (io[0x1C] >> i & 1) { const v = spBits[i] >> (22 - (sx & 30)) & 3; if (!v) continue; s = v === 1 ? io[0x25] : v === 2 ? io[0x27 + i] : io[0x26] }
        else { if (!(spBits[i] >> (23 - sx) & 1)) continue; s = io[0x27 + i] }
        if (!(io[0x1B] >> i & 1 && front)) color = s & 15
        break
      }
      picture[base + px] = paint[color]
    }
    drawn = end
  }

  // ---------------------------------------------------------------- memory
  const chips = () => (ram[1] & 3) && ram[1] & 4
  function read(p) {
    if (p < 0xD000 || p > 0xDFFF || !chips()) return ram[p]
    const r = p & 0xFFF
    if (r >= 0x800 && r < 0xC00) return io[r] & 15
    if (r < 0x400) {
      const v = r & 63
      return v === 0x12 ? line & 255 : v === 0x11 ? io[0x11] & 127 | line >> 1 & 128 : v === 0x19 ? io[0x19] | 0x70 | (io[0x19] & io[0x1A] & 15 ? 128 : 0) : v === 0x1A ? io[v] | 0xF0 : v > 0x2E ? 255 : io[v]
    }
    if (r === 0xC00) return 255 ^ joy
    if (r === 0xC01) return 255 ^ (stop && !(io[0xC00] & 128) ? 128 : 0) ^ joy1
    if (r === 0xC0D || r === 0xD0D) return 0
    return r < 0x800 ? 0 : io[r]
  }
  let joy1 = 0
  function write(p, v) {
    if (p < 0xD000 || p > 0xDFFF || !chips()) { ram[p] = v; return }
    const r = p & 0xFFF
    if (r < 0x400) {
      const q = r & 63
      if (q > 0x2E) return
      if (q === 0x19) { io[q] &= ~v & 15; return }
      if (io[q] !== v) drawTo((t - 13) * 8)
      io[q] = v
      if (q === 0x11 && line === 0x30 && v & 16) den = true
    } else if (r < 0x800) { if ((r & 31) < 25) sid(r & 31, v) } else { if (r === 0xD00) drawTo((t - 13) * 8); io[r] = v }
  }

  // ---------------------------------------------------------------- the few KERNAL calls, for a drive that keeps small files
  const open = {}
  let fileAt = [0, 0, 0], fileName = '', now = null, status = 0
  function kernal() {
    let carry = 0
    if (pc === 0xFFBA) fileAt = [a, x, y]
    else if (pc === 0xFFBD) { fileName = ''; for (let i = 0; i < a; i++) fileName += String.fromCharCode(ram[(x | y << 8) + i & 0xFFFF]) }
    else if (pc === 0xFFC0) {
      if (!disk) { a = 5; carry = 1 } else {
        let data = [...'00, OK,00,00\r'].map((c) => c.charCodeAt(0))
        if (fileName.startsWith('S:')) disk.remove(fileName.slice(2))
        else if (fileName.endsWith(',S,W')) data = []
        else if (fileName.endsWith(',S,R')) data = disk.read(fileName.slice(0, -4)) || []
        open[fileAt[0]] = { name: fileName, data, at: 0 }
      }
    } else if (pc === 0xFFC6 || pc === 0xFFC9) { now = open[x]; status = 0; if (!now) carry = 1 }
    else if (pc === 0xFFCF) { const d = now ? now.data : []; const i = now ? now.at++ : 0; status = i + 1 < d.length ? 0 : d.length ? 0x40 : 0x42; a = i < d.length ? d[i] : 13 }
    else if (pc === 0xFFD2) { if (now) now.data.push(a) }
    else if (pc === 0xFFC3) { const f = open[a]; if (f && f.name.endsWith(',S,W')) disk.write(f.name.slice(0, -4), f.data); delete open[a] }
    else if (pc === 0xFFB7) a = status
    else if (pc !== 0xFFCC) return false
    fc = carry; fz = a === 0 ? 1 : 0; fn = a >> 7
    pc = (ram[256 + (sp + 1 & 255)] | ram[256 + (sp + 2 & 255)] << 8) + 1 & 0xFFFF; sp = sp + 2 & 255
    return true
  }

  // ---------------------------------------------------------------- processor
  const push = (v) => { ram[256 + sp] = v; sp = sp - 1 & 255 }
  const pull = () => { sp = sp + 1 & 255; return ram[256 + sp] }
  const flags = () => fn << 7 | fv << 6 | 32 | fd << 3 | fi << 2 | fz << 1 | fc
  const setFlags = (p) => { fn = p >> 7; fv = p >> 6 & 1; fd = p >> 3 & 1; fi = p >> 2 & 1; fz = p >> 1 & 1; fc = p & 1 }
  function step() {
    if (!fi && io[0x19] & io[0x1A] & 1 && !(ram[1] & 2)) { push(pc >> 8); push(pc & 255); push(flags()); fi = 1; pc = ram[0xFFFE] | ram[0xFFFF] << 8; t += 7 }
    if (pc >= 0xFF80 && ram[1] & 2) { if (kernal()) { t += 30; return } dead = 'KERNAL ' + pc.toString(16); return }
    const op = ram[pc], name = NAME[op], mode = MODE[op]
    if (!name || name === N.BRK) { dead = 'no instruction at ' + pc.toString(16); return }
    const next = pc + SIZE[mode] & 0xFFFF
    t += COST[op]
    let p = 0, v = 0, r = -1
    const one = ram[pc + 1]
    switch (mode) {
      case 2: v = one; break
      case 3: p = one; break
      case 4: p = one + x & 255; break
      case 5: p = one + y & 255; break
      case 6: p = one | ram[pc + 2] << 8; break
      case 7: p = (one | ram[pc + 2] << 8) + x & 0xFFFF; break
      case 8: p = (one | ram[pc + 2] << 8) + y & 0xFFFF; break
      case 9: { const w = one | ram[pc + 2] << 8; p = ram[w] | ram[w & 0xFF00 | w + 1 & 255] << 8; break }
      case 10: { const w = one + x & 255; p = ram[w] | ram[w + 1 & 255] << 8; break }
      case 11: p = (ram[one] | ram[one + 1 & 255] << 8) + y & 0xFFFF; break
    }
    pc = next
    switch (name) {
      case N.LDA: case N.LDX: case N.LDY: case N.ADC: case N.SBC: case N.AND: case N.ORA: case N.EOR: case N.CMP: case N.CPX: case N.CPY: case N.BIT:
        if (mode !== 2) { v = read(p); if ((mode === 7 && (p & 255) < x) || ((mode === 8 || mode === 11) && (p & 255) < y)) t++ }
        if (name === N.LDA) r = a = v
        else if (name === N.LDX) r = x = v
        else if (name === N.LDY) r = y = v
        else if (name === N.AND) r = a &= v
        else if (name === N.ORA) r = a |= v
        else if (name === N.EOR) r = a ^= v
        else if (name === N.BIT) { fz = a & v ? 0 : 1; fn = v >> 7; fv = v >> 6 & 1 }
        else if (name === N.ADC || name === N.SBC) { const w = name === N.ADC ? v : v ^ 255, s = a + w + fc; fv = ~(a ^ w) & (a ^ s) & 128 ? 1 : 0; fc = s > 255 ? 1 : 0; r = a = s & 255 }
        else { const q = name === N.CMP ? a : name === N.CPX ? x : y; fc = q >= v ? 1 : 0; r = q - v & 255 }
        break
      case N.STA: write(p, a); break
      case N.STX: write(p, x); break
      case N.STY: write(p, y); break
      case N.INC: r = read(p) + 1 & 255; write(p, r); break
      case N.DEC: r = read(p) - 1 & 255; write(p, r); break
      case N.ASL: case N.ROL: case N.LSR: case N.ROR: {
        v = mode === 1 ? a : read(p)
        const old = fc
        if (name === N.ASL || name === N.ROL) { fc = v >> 7; r = (v << 1 | (name === N.ROL ? old : 0)) & 255 } else { fc = v & 1; r = v >> 1 | (name === N.ROR ? old << 7 : 0) }
        if (mode !== 1) { if (p === 0xD019 && chips()) write(p, v); write(p, r) } else a = r // the old value goes out first
        break
      }
      case N.BNE: case N.BEQ: case N.BCC: case N.BCS: case N.BPL: case N.BMI: case N.BVC: case N.BVS:
        if (name === N.BNE ? !fz : name === N.BEQ ? fz : name === N.BCC ? !fc : name === N.BCS ? fc : name === N.BPL ? !fn : name === N.BMI ? fn : name === N.BVC ? !fv : fv) {
          const to = next + (one > 127 ? one - 256 : one) & 0xFFFF
          t += to >> 8 === next >> 8 ? 1 : 2; pc = to
        }
        break
      case N.JMP: pc = p; break
      case N.JSR: { const back = next - 1 & 0xFFFF; push(back >> 8); push(back & 255); pc = p; break }
      case N.RTS: pc = (pull() | pull() << 8) + 1 & 0xFFFF; break
      case N.RTI: setFlags(pull()); pc = pull() | pull() << 8; break
      case N.INX: r = x = x + 1 & 255; break
      case N.DEX: r = x = x - 1 & 255; break
      case N.INY: r = y = y + 1 & 255; break
      case N.DEY: r = y = y - 1 & 255; break
      case N.TAX: r = x = a; break
      case N.TAY: r = y = a; break
      case N.TXA: r = a = x; break
      case N.TYA: r = a = y; break
      case N.TSX: r = x = sp; break
      case N.TXS: sp = x; break
      case N.PHA: push(a); break
      case N.PLA: r = a = pull(); break
      case N.PHP: push(flags() | 16); break
      case N.PLP: setFlags(pull()); break
      case N.CLC: fc = 0; break
      case N.SEC: fc = 1; break
      case N.CLI: fi = 0; break
      case N.SEI: fi = 1; break
      case N.CLD: fd = 0; break
      case N.SED: fd = 1; break
      case N.CLV: fv = 0; break
    }
    if (r >= 0) { fz = r ? 0 : 1; fn = r >> 7 }
  }

  // ---------------------------------------------------------------- sound: three voices, no filter
  const RISE = [2, 8, 16, 24, 38, 56, 68, 80, 100, 250, 500, 800, 1000, 3000, 5000, 8000]
  const voice = [0, 1, 2].map(() => ({ freq: 0, pulse: 0, ctrl: 0, ad: 0, sr: 0, phase: 0, noise: 0x7FFFF8, level: 0, state: 3 }))
  let volume = 0, due = 0, calm = 0
  const sound = new Float32Array(16384)
  let sounds = 0
  function sid(r, v) {
    if (r === 24) { volume = v & 15; return }
    if (r > 20) return
    const o = voice[r / 7 | 0]
    switch (r % 7) {
      case 0: o.freq = o.freq & 0xFF00 | v; break
      case 1: o.freq = o.freq & 255 | v << 8; break
      case 2: o.pulse = o.pulse & 0xF00 | v; break
      case 3: o.pulse = o.pulse & 255 | (v & 15) << 8; break
      case 4: if (v & 1 && !(o.ctrl & 1)) o.state = 0; else if (!(v & 1) && o.ctrl & 1) o.state = 3; if (v & 8) o.phase = 0; o.ctrl = v; break
      case 5: o.ad = v; break
      case 6: o.sr = v; break
    }
  }
  const CLOCK = CYCLES * LINES * 50 / (rate || 44100)
  function hear() {
    let sum = 0
    for (const o of voice) {
      const w = o.ctrl >> 4
      const before = o.phase
      o.phase = o.ctrl & 8 ? 0 : (o.phase + o.freq * CLOCK) % 16777216
      if (w & 8) { // the noise moves on with bit 19
        let steps = ((o.phase < before ? o.phase + 16777216 : o.phase) - before) / 1048576 + (o.rest || 0)
        o.rest = steps % 1
        for (steps = Math.min(steps | 0, 24); steps > 0; steps--) o.noise = (o.noise << 1 | (o.noise >> 22 ^ o.noise >> 17) & 1) & 0x7FFFFF
      }
      const step = 1000 / (rate || 44100)
      if (o.state === 0) { o.level += 255 * step / RISE[o.ad >> 4]; if (o.level >= 255) { o.level = 255; o.state = 1 } }
      else {
        const goal = o.state === 3 ? 0 : (o.sr >> 4) * 17
        if (o.level > goal) {
          const slow = o.level > 93 ? 1 : o.level > 54 ? 2 : o.level > 26 ? 4 : o.level > 14 ? 8 : o.level > 6 ? 16 : 30
          o.level = Math.max(goal, o.level - 255 * step / (RISE[o.state === 3 ? o.sr & 15 : o.ad & 15] * slow))
        }
      }
      if (!w || !o.level) continue
      const top = o.phase / 4096 | 0
      let s = 4095
      if (w & 1) s &= (top & 2048 ? top ^ 4095 : top) << 1 & 4095
      if (w & 2) s &= top
      if (w & 4) s &= top >= o.pulse ? 4095 : 0
      if (w & 8) { const n = o.noise; s &= (n >> 20 & 1) << 11 | (n >> 18 & 1) << 10 | (n >> 14 & 1) << 9 | (n >> 11 & 1) << 8 | (n >> 9 & 1) << 7 | (n >> 5 & 1) << 6 | (n >> 2 & 1) << 5 | (n & 1) << 4 }
      sum += (s - 2048) / 2048 * o.level / 255
    }
    const raw = sum * volume / 15 / 3.2
    calm += (raw - calm) * 0.6 // the soft top of the real machine
    return calm
  }

  // ---------------------------------------------------------------- one line, one picture
  function run(to) { while (t < to && !dead) step() }
  function doLine() {
    drawn = LEFT
    if (line === 0) { vcbase = 0; den = false }
    if (line === 0x30 && io[0x11] & 16) den = true
    if (line === ((io[0x11] & 128) << 1 | io[0x12])) io[0x19] |= 1
    const rows = io[0x11] & 8
    if (line === (rows ? 251 : 247)) border = true
    else if (line === (rows ? 51 : 55) && io[0x11] & 16) border = false
    run(12)
    if (bad()) {
      const screen = bank() | (io[0x18] & 0xF0) << 6
      for (let i = 0; i < 40; i++) { const p = vcbase + i & 1023; cell[i] = ram[screen | p]; tint[i] = io[0x800 | p] & 15 }
      display = true; rc = 0; t += 40
    }
    run(55)
    drawTo(LEFT + WIDE)
    let busy = 0
    for (let i = 0; i < 8; i++) {
      if (spOn[i]) {
        spTwice[i] ^= 1
        if (!(io[0x17] >> i & 1) || !spTwice[i]) { spTwice[i] = 0; if (++spRow[i] > 20) spOn[i] = 0 }
      }
      if (!spOn[i] && io[0x15] >> i & 1 && io[i * 2 + 1] === (line & 255)) { spOn[i] = 1; spRow[i] = 0; spTwice[i] = 0 }
      spShown[i] = spOn[i]
      if (spOn[i]) {
        const p = bank() | vic((io[0x18] & 0xF0) << 6 | 0x3F8 | i) << 6
        const q = p + spRow[i] * 3
        spBits[i] = ram[q] << 16 | ram[q + 1] << 8 | ram[q + 2]
        busy += 2
      }
    }
    anySprite = busy > 0
    if (display) { if (rc === 7) { vcbase += 40; if (!bad()) display = false } rc = rc + 1 & 7 }
    if (busy) t += busy + 3
    run(CYCLES)
    t -= CYCLES
    if (rate) for (due += (rate / 50) / LINES; due >= 1; due--) { const s = hear(); if (sounds < sound.length) sound[sounds++] = s }
    line = line + 1 === LINES ? 0 : line + 1
  }
  return {
    ram, picture, sound, WIDE, HIGH,
    get sounds() { return sounds }, set sounds(v) { sounds = v }, get dead() { return dead }, get pc() { return pc },
    joystick(port, bits) { if (port === 1) { joy1 = bits; joy = 0 } else { joy = bits; joy1 = 0 } },
    stopKey(on) { stop = on },
    /** The next picture, up to the last line of the screen or the line before ``end``. */
    frame(end = 0) { do doLine(); while (line !== end && !dead) },
    /** The whole machine between two lines, and back to it: the previews in the Game Studio begin in the middle of a game. */
    save: () => ({
      ram: ram.slice(), io: io.slice(), cpu: [a, x, y, sp, pc, fc, fz, fn, fv, fi, fd, line, t], vic: [vcbase, rc, +display, +border, +den],
      cells: [cell, tint, spOn, spRow, spTwice, spShown].map((v) => [...v]),
    }),
    load(was) {
      ram.set(was.ram); io.set(was.io); [a, x, y, sp, pc, fc, fz, fn, fv, fi, fd, line, t] = was.cpu
      const [v, r, ...on] = was.vic
      vcbase = v; rc = r; [display, border, den] = on.map(Boolean)
      ;[cell, tint, spOn, spRow, spTwice, spShown].forEach((to, i) => to.set(was.cells[i]))
      dead = ''
    },
    /** The game's own report at $0340: null before it has begun. */
    report() {
      const m = ram.subarray(0x340, 0x358)
      if (m[0] !== 82 || m[1] !== 80 || m[2] !== 71 || m[3] !== 83 || m.subarray(10, 16).some((d) => d > 9)) return null
      return { state: m[5], level: m[8], lives: m[9], score: +m.subarray(10, 16).join(''), served: m[17], worst: m[19] * 2, lane: m[21] }
    },
  }
}
