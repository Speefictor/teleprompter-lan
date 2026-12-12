# Teleprompter LAN

[中文版](README.zh-CN.md)

> A no-install web teleprompter. Your computer is the console for writing and controlling the script; your phone joins by scanning a QR code, and every edit syncs in real time. All traffic stays on your LAN. Pure Python standard library — zero dependencies, zero setup.

## Features

- **Page-flip mode**: one paragraph per page, turned with the remote — pacing stays fully in your hands; long paragraphs split automatically to fit the screen; the mode persists on the phone.
- **Live sync**: edits on the PC reach the phone within ~400ms; playback controls from the phone (play/pause, speed) sync back to the PC.
- **Prompter mode**: fullscreen, large text only, adjustable font size and speed, wake lock; tap the text to show a floating control bar.
- **Mirror mode**: flips the text horizontally for beamsplitter rigs mounted in front of the camera lens.
- **Markdown rendering**: headings, bold (highlighted yellow), italic, lists, quotes, dividers, inline code.
- **Reading guide lines**: two lines at 30% and 52% height frame the reading zone in prompter mode; toggleable.
- **Bluetooth remote**: plain keyboard events — START/STOP plays/pauses, Up/Down adjust speed, +/− adjust font size, Left/Right nudge the scroll; double-press START while paused restarts from the top.
- **Settings memory**: speed, font size, mirror and guide lines persist on the phone across refreshes.
- **Multiple sessions**: one computer can host several sessions; a refreshed phone rejoins with its content intact.

## Quick start

1. Install Python 3.8+ (`python3 --version`).
2. Connect your phone and computer to the **same Wi-Fi**.
3. Run in this directory:

   ```sh
   python3 server.py
   ```

   The terminal prints the LAN address (e.g. `http://192.168.1.5:8765/`). Custom port: `python3 server.py --port 9000`.
4. Open the address in the computer's browser and scan the QR code with your phone.
5. Write in the console; the phone updates live. Tap "Enter prompter mode" to start recording.

## Remote key map

Measured on a generic Bluetooth remote (diagnose your own at the `keys.html` page):

| Key | Action |
|---|---|
| START/STOP (Home) | Play/pause; double-press within 400ms while paused = restart from the top |
| Up / Down | Speed +15 / −15 |
| + / − (PgUp / PgDn) | Font size +4 / −4 |
| Left / Right | Nudge scroll position |

## Project structure

```
server.py          # Server: static files + WebSocket (stdlib only, zero dependencies)
static/
  index.html       # PC console (editor + QR code + playback controls)
  p.html           # Phone prompter page (fullscreen prompter mode)
  keys.html        # Remote key diagnostic page
  qrcode.min.js    # QR code library (local file, no external CDN)
```

## Changelog

- v0.12: Page-flip mode — one paragraph per page, remote-controlled paging (START/→ next, ←/↑ previous); long paragraphs auto-split to fit the screen; mode persists on the phone
- v0.10: Two leading blank lines; new ↺ restart button
- v0.9: All settings auto-saved on the phone; +/− now adjust font size
- v0.8: Markdown rendering; reading guide lines in prompter mode
- v0.7: Remote key map measured; on-screen action feedback
- v0.6: Remote support; key diagnostic page added
- v0.4: Content auto-restored after a phone refresh
- v0.3: Mirror mode (beamsplitter rigs)
- v0.2: Fixed LAN IP selection and QR generation; prompter mode added
- v0.1: LAN prototype — QR pairing, live sync, two-way playback control

## License

MIT — see [LICENSE](LICENSE).
