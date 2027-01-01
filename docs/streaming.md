# Video & audio streaming

Documented for Ultimate 64‑class hardware (the C64 Ultimate is U64‑based). The console probes
`PUT /v1/streams/{video,audio}:start` without the required `ip` (the firmware refuses that before anything happens) and only
offers streaming when the route exists. It does not probe with `:stop`: that would end the picture of another copy.

## What the Ultimate sends (UDP, not browser‑playable)

| Stream | Port | Datagram |
|---|---|---|
| video | 11000 | 12‑byte LE header: seq, frame, line (bit 15 = last packet of frame), pixels/line = 384, lines/packet = 4, bpp = 4, encoding = 0 — then 768 bytes: 4 lines × 384 px of 4‑bit VIC colours, left pixel in the low nibble. 68 packets per PAL frame (384×272; NTSC 384×240). |
| audio | 11001 | 2‑byte seq + 192 stereo samples s16le (L,R), ≈ 47 983 Hz PAL / 47 940 Hz NTSC |

## Adapter (`backend/app/ultimate/streams.py`)

* Binds UDP sockets inside the backend event loop (non‑blocking; if a port can't be bound the stream is
  reported unavailable and nothing else is affected).
* `PUT /v1/streams/<x>:start?ip=<this-machine>:<port>` tells the Ultimate where to send.
* Video: packets are reassembled into frames (fast nibble unpack via `bytes.translate`), converted to JPEG
  with the Pepto palette, and served as MJPEG (`/api/streams/video.mjpeg`) — an `<img>` plays it.
* Audio: PCM chunks are fanned out over `WS /ws/audio`; the browser schedules them with WebAudio at the
  device sample rate (drops rather than buffers when a client falls behind).
* Streams are stopped on shutdown.

## Display page transport and latency readout

The Display page receives frames over `WS /ws/video` (the MJPEG URL remains as a fallback). Each message
is a 4‑byte length + JSON metadata (`complete` = time the last UDP packet of the frame arrived,
`assemblyMs`, `encodeMs`, `sent`, `srcFps`) + the JPEG. Only the newest frame is sent or decoded; stale
frames are skipped, never queued. The browser aligns its clock with the server via ping/pong and shows
(**⏱ Latency**): delay from frame complete to drawn (avg / p95), source and displayed fps, and the
breakdown (frame transfer, encode, delivery, decode + draw).

Measured on a C64 Ultimate 1.1.0s2 over wired LAN, console and browser on the same PC (2026-09-26):
50.1 fps from the C64, 49.6 fps delivered, frame complete → received by the page **4.0 ms avg / 5.0 ms p95**
(before browser decode/draw). The C64 itself needs ~17 ms to send each frame (first to last packet).
Not measurable in software: the Ultimate's internal capture and the monitor's refresh.

## Networking

* The target IP is auto‑detected (the local address used to reach the Ultimate). Override with
  `STREAM_TARGET_HOST`.
* Docker bridge networking: publish `11000/udp` and `11001/udp` (compose does) and set
  `STREAM_TARGET_HOST` to the Docker host's LAN IP. On Linux, `network_mode: host` is simplest.
* Firewalls must allow inbound UDP 11000–11001 from the Ultimate.

## Two copies of RetroPilot and one C64

What the Ultimate does ([documentation](https://1541u-documentation.readthedocs.io/en/latest/data_streams.html), and
[`data_streamer.cc`](https://github.com/GideonZ/1541ultimate/blob/master/software/io/network/data_streamer.cc) in the firmware
source): each stream has **one** destination. A second `:start` replaces it, `:stop` ends the stream for everybody, and there is
no call that says where it goes. One copy serves any number of browsers; two copies with their own address compete.

* **Connected copies share it** (`services/screen_share.py`). Copies connected under Play → Library sync that use the same C64
  keep one WebSocket open (`/api/sync/v1/screen`, with the key from connecting). The copy that receives the stream passes it on:
  the picture without loss, the sound as it came. It works in both directions over that one connection, so also with a Windows
  app that listens on its own computer only. When the first copy quits, the other asks the C64 itself after a few seconds. "The
  same C64" is its unique ID, or else the same address in the settings; only a fingerprint of these is exchanged.
* **Copies that are not connected** cannot know of each other. A stream that falls silent is asked back once; when it falls
  silent again within a minute, this copy leaves it to the other one and the page says so, with *Show it here instead* and the
  addresses it knows (connected copies, and copies on the same computer). It cannot name a copy on another computer that was
  never connected. A cover picture that the console takes by itself never takes the stream back.
* A copy sends `:stop` only while the stream still arrives, so closing one page does not end the other's picture.
* When nothing arrives at all it asks three times and then says so, instead of taking the stream from a copy that does receive it.

**Multicast** is supported by the Ultimate (the factory setting is `239.0.1.64:11000`), and is not used here: about 21 Mbit/s goes
to every port of a switch without IGMP snooping, Wi-Fi usually carries multicast slowly and with losses, and one copy's `:stop`
would still end it for all.

### Checklist for a real C64 Ultimate

Step 5 was confirmed on a real C64 Ultimate for the picture (2026-12-25). Sound on both and steps 6 and 7 were not reported yet.

Both computers run this version, the C64 is on its network cable, and both copies show it as connected.

1. Not connected to each other: open C64 Screen on the desktop, then start RetroPilot on the laptop without opening its screen.
   The desktop's picture goes on.
2. Open C64 Screen on the laptop. Within about 20 seconds one copy shows the picture and the other the message; nothing flickers
   back and forth after that.
3. On the copy with the message press *Show it here instead*. The picture moves there, and the other one gets the message.
4. Close the page with the message. The picture on the other computer goes on.
5. Connect the two: on the desktop Play → Library sync → *Show a code*; on the laptop enter the desktop's address and the code.
   Open C64 Screen on both. Both show the picture; switch the sound on at both.
6. Close the page on the copy that was first. The other one goes on. Then quit that RetroPilot completely: the other one has the
   picture again within about 15 seconds.
7. Switch the C64 off and on. The picture comes back on both.

## Limits / next steps

* MJPEG is capped at 25 fps by default (`?fps=` on the MJPEG URL, max 50).
* A WebCodecs/WebRTC path would reduce latency; heavier native encoding would run as a separate service
  consuming the same UDP packets — the adapter boundary is `StreamService`.
* Simulation mode renders the simulated text screen as a picture and has no audio.

## Go live, recording and OBS

* **Viewer counting:** the Display page, the OBS stream view, a live broadcast/recording and screenshot
  capture each "join" the stream; the Ultimate's stream starts for the first and stops 5 s after the last.
* **Go live / Record** (`POST /api/live/{live|record}/start`, `/api/live/stop`): one ffmpeg process gets raw
  RGB frames at a constant 50 fps (latest frame, repeated if none arrived) plus the PCM audio relayed over
  local UDP, padded with silence so audio never lags real time (starved audio would stall ffmpeg's
  interleaving). Input probing is disabled (`-probesize 32 -analyzeduration 0`) — otherwise ffmpeg analyses
  ~5 s of live input before starting. Output: H.264 zerolatency + AAC, picture doubled with sharp pixels then
  scaled to 720p height, 1280×720. RTMP to Twitch/YouTube/custom, or MP4 in `DATA_DIR/recordings`.
  ffmpeg comes from `FFMPEG_PATH`, the PATH, or the bundled `imageio-ffmpeg` package.
  Verified on a real C64 Ultimate: 50 fps at 0.996× real-time speed, clean stop (moov written) in 0.3 s.
* **OBS:** Browser Source → `http://<host>:8064/stream-view` (1280×720, "Control audio via OBS").
  `?audio=0` mutes, `?bg=transparent` for overlays.
* **Screenshots** are PNGs rendered from the raw VIC frame (lossless, 768×544) in `DATA_DIR/screenshots`.
