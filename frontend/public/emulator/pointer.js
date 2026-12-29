// A mouse or a finger for games of the Adventure Studio, in the emulator page (play.html). A C64 knows no mouse here, so the place
// is written into five bytes of its memory that only those games read ("mailbox" in engines/adventure/engine.asm). A game without
// the mark and the "P" is never touched, and on a real C64 the joystick does everything.
(function () {
  const MARK = [0x52, 0x50, 0x47, 0x53, 1] // "RPGS", 1 at $0340
  const NUMBER = 0x20, X = 0x21, Y = 0x22, HIT = 0x23, READS = 0x24, STATE = 5, FRAME = 6

  // Where a place on the page is on the C64: x 0-159, y 0-199, or null outside its picture.
  // box: the canvas on the page; video: width, height and shape of the emulator's picture, which stands in the middle of the box.
  function placeOnC64(clientX, clientY, box, video) {
    const wide = Math.min(box.width, box.height * video.aspect), high = wide / video.aspect
    const px = (clientX - box.left - (box.width - wide) / 2) / wide * video.width
    const py = (clientY - box.top - (box.height - high) / 2) / high * video.height
    const x = px - (video.width - 320) / 2, y = py - Math.floor((video.height - 201) / 2) // the border: 35 lines on PAL, 23 on NTSC
    return x >= 0 && x < 320 && y >= 0 && y < 200 ? { x: Math.floor(x / 2), y: Math.floor(y) } : null
  }

  const marked = (h, at) => MARK.every((b, i) => h[at + i] === b) && h[at + STATE] < 9
  const candidates = (h) => {
    const out = []
    for (let i = h.indexOf(MARK[0]); i >= 0; i = h.indexOf(MARK[0], i + 1)) if (marked(h, i)) out.push(i)
    return out
  }

  // emulator: a function that gives EmulatorJS's object. Only called for games made by the studio.
  function attach(emulator) {
    let at = -1, looking = false, free = false, next = 0, pause = 1000
    const heap = () => emulator().Module.HEAPU8
    const find = () => { // the copy whose picture counter runs is the memory of the C64
      if (looking || Date.now() < next) return
      looking = true
      const h = heap(), were = candidates(h).map((i) => [i, h[i + FRAME]])
      setTimeout(() => {
        const g = heap(), alive = were.find(([i, f]) => marked(g, i) && g[i + FRAME] !== f)
        if (alive && g[alive[0] + READS] !== 0x50) return // one of our games, but without a pointer: never look again
        at = alive ? alive[0] : -1
        if (alive && !free) { free = true; emulator().toggleVirtualGamepad?.(false) } // taps do everything; the buttons would cover the room
        looking = false
        next = Date.now() + pause
        pause = Math.min(pause * 1.5, 6000)
      }, 120)
    }
    const move = (ev, hit) => {
      const e = emulator(), canvas = e?.canvas
      if (!e?.started || !canvas || !e.gameManager || ev.target !== canvas) return
      const h = heap()
      if (at < 0 || !marked(h, at)) { at = -1; canvas.style.cursor = ''; return find() }
      const dim = (k, other) => e.gameManager.getVideoDimensions(k) || other
      const p = placeOnC64(ev.clientX, ev.clientY, canvas.getBoundingClientRect(),
        { aspect: dim('aspect', 4 / 3), width: dim('width', 384), height: dim('height', 272) })
      canvas.style.cursor = p ? 'none' : ''
      canvas.requestPointerLock = () => {} // the emulator would catch the mouse at the first click, and it could never leave again
      if (!p) return
      h[at + X] = p.x
      h[at + Y] = p.y
      h[at + NUMBER]++
      if (hit) h[at + HIT]++
    }
    window.addEventListener('pointermove', (ev) => move(ev, false), true)
    window.addEventListener('pointerdown', (ev) => { if (ev.button === 0) move(ev, true) }, true)
    // found before the first touch, so that no tap is lost
    const early = setInterval(() => { if (at >= 0) clearInterval(early); else if (emulator()?.started) find() }, 500)
    window.__pointer = () => at
  }

  globalThis.C64Pointer = { placeOnC64, attach }
})()
