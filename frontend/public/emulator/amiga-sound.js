/** Sound for amiga.html: plays blocks of 1024 left + 1024 right samples and asks for more in time. */
class AmigaSound extends AudioWorkletProcessor {
  constructor() {
    super()
    this.blocks = []; this.at = 0; this.asked = 0
    this.port.onmessage = (e) => { this.blocks.push(e.data); while (this.blocks.length > 8) this.blocks.shift() }
  }

  process(_, [out]) {
    if (this.blocks.length < 3 && this.asked-- <= 0) { this.port.postMessage(0); this.asked = 4 }
    const b = this.blocks[0]
    if (b) {
      out[0].set(b.subarray(this.at, this.at + 128))
      out[1].set(b.subarray(1024 + this.at, 1024 + this.at + 128))
      if ((this.at += 128) >= 1024) { this.at = 0; this.blocks.shift() }
    }
    return true
  }
}
registerProcessor('amiga-sound', AmigaSound)
