# Teleprompter LAN · 局域网提词器

> **中文**：免安装的网页版提词器。电脑当控制台写稿、控速，手机扫码打开提词页，稿子改动实时同步。所有流量只走局域网，Python 标准库零依赖，打开就能用。
>
> **English**: A no-install web teleprompter. Your computer is the console for writing and controlling the script; your phone joins by scanning a QR code, and every edit syncs in real time. All traffic stays on your LAN. Pure Python standard library — zero dependencies, zero setup.

## 中文

### 功能

- **实时同步**：PC 改稿后 400ms 内同步到手机；手机上的播控（播放/暂停、语速）也会同步回 PC。
- **提词模式**：全屏只剩大字号文本，可调字号和语速，防锁屏；点按文字呼出悬浮控制条。
- **镜像模式**：文字水平翻转，配合挂在相机镜头前的分光镜 / 提词器硬件使用。
- **Markdown 渲染**：标题、加粗（醒目黄）、斜体、列表、引用、分隔线、行内代码。
- **阅读辅助线**：提词模式默认在 30% 与 52% 高度显示两条线，框出阅读区，可开关。
- **蓝牙遥控器**：标准键盘事件，START/STOP 播停、↑↓ 语速、＋－ 字号、←→ 微调；暂停时双击 START 回到顶部重播。
- **设置记忆**：语速、字号、镜像、辅助线自动保存在手机本地，刷新也不丢失。
- **多会话**：一台电脑可开多个会话，互不干扰；手机刷新后自动恢复内容。

### 快速开始

1. 电脑安装 Python 3.8+（`python3 --version` 验证）。
2. 手机和电脑连**同一个 WiFi**。
3. 在本目录运行：

   ```sh
   python3 server.py
   ```

   终端会显示局域网地址（形如 `http://192.168.1.5:8765/`）。改端口：`python3 server.py --port 9000`。
4. 电脑浏览器打开该地址，手机扫页面上的二维码进入提词页。
5. 在控制台写稿，手机端实时更新；点「进入提词模式」开始录制。

### 遥控器键位

实测于一款通用蓝牙遥控器（自己的遥控器可用 `keys.html` 诊断页确认键值）：

| 按键 | 动作 |
|---|---|
| START/STOP（Home） | 播放/暂停；暂停时 400ms 内连按两下 = 回到顶部重播 |
| ↑ / ↓ | 语速 +15 / −15 |
| ＋ / －（PgUp / PgDn） | 字号 +4 / −4 |
| ← / → | 滚动位置微调 |

## English

### Features

- **Live sync**: edits on the PC reach the phone within ~400ms; playback controls from the phone (play/pause, speed) sync back to the PC.
- **Prompter mode**: fullscreen, large text only, adjustable font size and speed, wake lock; tap the text to show a floating control bar.
- **Mirror mode**: flips the text horizontally for beamsplitter rigs mounted in front of the camera lens.
- **Markdown rendering**: headings, bold (highlighted yellow), italic, lists, quotes, dividers, inline code.
- **Reading guide lines**: two lines at 30% and 52% height frame the reading zone in prompter mode; toggleable.
- **Bluetooth remote**: plain keyboard events — START/STOP plays/pauses, Up/Down adjust speed, +/− adjust font size, Left/Right nudge the scroll; double-press START while paused restarts from the top.
- **Settings memory**: speed, font size, mirror and guide lines persist on the phone across refreshes.
- **Multiple sessions**: one computer can host several sessions; a refreshed phone rejoins with its content intact.

### Quick start

1. Install Python 3.8+ (`python3 --version`).
2. Connect your phone and computer to the **same Wi-Fi**.
3. Run in this directory:

   ```sh
   python3 server.py
   ```

   The terminal prints the LAN address (e.g. `http://192.168.1.5:8765/`). Custom port: `python3 server.py --port 9000`.
4. Open the address in the computer's browser and scan the QR code with your phone.
5. Write in the console; the phone updates live. Tap "Enter prompter mode" to start recording.

### Remote key map

Measured on a generic Bluetooth remote (diagnose your own at the `keys.html` page):

| Key | Action |
|---|---|
| START/STOP (Home) | Play/pause; double-press within 400ms while paused = restart from the top |
| Up / Down | Speed +15 / −15 |
| + / − (PgUp / PgDn) | Font size +4 / −4 |
| Left / Right | Nudge scroll position |

## 文件结构 · Project structure

```
server.py          # 服务端：静态文件 + WebSocket（仅标准库，零依赖）
static/
  index.html       # PC 控制台（编辑器 + 二维码 + 播控）
  p.html           # 手机提词页（含全屏提词模式）
  keys.html        # 遥控器按键诊断页
  qrcode.min.js    # 二维码生成库（本地文件，无外部 CDN）
```

## 更新记录 · Changelog

- v0.11：双击 START 回到顶部重播；段间距收紧到 1.2 倍行距
- v0.10：文本开头留两个空行；新增 ↺ 重头开始按钮
- v0.9：手机端自动保存全部设置；＋/－ 改调字号
- v0.8：Markdown 渲染；提词模式阅读辅助线
- v0.7：遥控器键位实测，操作反馈提示
- v0.6：遥控器支持，新增按键诊断页
- v0.4：手机刷新后自动恢复内容
- v0.3：镜像模式（分光镜装备）
- v0.2：修复局域网 IP 选取与二维码生成；新增提词模式
- v0.1：局域网原型——二维码配对、实时同步、双向播控

## License

MIT — see [LICENSE](LICENSE).
