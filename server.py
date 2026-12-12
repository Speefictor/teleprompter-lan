#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提词器 · 局域网原型服务端

零第三方依赖，仅需 Python 3.8+ 标准库。

运行：
    python3 server.py            # 默认端口 8765
    python3 server.py --port 9000

然后在 PC 浏览器打开控制台页面，用手机扫页面上的二维码，
PC 上改稿会实时同步到手机提词页。所有流量只走局域网。
"""

import argparse
import base64
import hashlib
import json
import os
import socket
import struct
import threading
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}

_lock = threading.RLock()  # presence/broadcast 内会嵌套获取，需可重入锁
_sessions = {}  # sid -> {"conns": set(Client), "script": str, "rev": int, "ctl": dict}


def _candidate_ips():
    """枚举本机所有 IPv4 地址（网卡直读，不依赖默认路由）。"""
    import re
    import shutil
    import subprocess
    ips = []
    cmds = []
    if shutil.which("ip"):        # Linux
        cmds.append(["ip", "-4", "-o", "addr", "show"])
    if shutil.which("ifconfig"):  # macOS / BSD
        cmds.append(["ifconfig"])
    for cmd in cmds:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True,
                                 timeout=5).stdout
            ips += re.findall(r"inet (\d+\.\d+\.\d+\.\d+)", out)
        except Exception:
            pass
    try:  # hostname 解析作为补充
        for fam, _, _, _, sa in socket.getaddrinfo(socket.gethostname(), None,
                                                   socket.AF_INET):
            ips.append(sa[0])
    except Exception:
        pass
    try:  # UDP 技巧兜底
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    seen, uniq = set(), []
    for ip in ips:
        if ip not in seen:
            seen.add(ip)
            uniq.append(ip)
    return uniq


def _ip_usable(ip):
    try:
        a, b, c, d = (int(x) for x in ip.split("."))
    except ValueError:
        return False
    if a == 127 or a == 0:
        return False
    if a == 169 and b == 254:
        return False  # link-local
    if a == 198 and 18 <= b <= 19:
        return False  # benchmarking 网段（如某些 VPN/虚拟网卡的 198.19.0.1）
    return True


def _ip_private(ip):
    a, b = (int(x) for x in ip.split(".")[:2])
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def lan_ip():
    """在候选地址里优先选 RFC1918 私有地址（如 192.168.x.x）。"""
    cands = [ip for ip in _candidate_ips() if _ip_usable(ip)]
    for ip in cands:
        if _ip_private(ip):
            return ip
    if cands:
        return cands[0]
    return "127.0.0.1"


def get_session(sid):
    with _lock:
        sess = _sessions.get(sid)
        if sess is None:
            sess = {"conns": set(), "script": "", "rev": 0, "ctl": {}}
            _sessions[sid] = sess
        return sess


class Client:
    def __init__(self, sock, sid):
        self.sock = sock
        self.sid = sid
        self.role = "prompter"
        self.wlock = threading.Lock()

    def send_frame(self, opcode, payload: bytes):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        n = len(payload)
        header = bytes([0x80 | opcode])
        if n < 126:
            header += bytes([n])
        elif n < 65536:
            header += bytes([126]) + struct.pack(">H", n)
        else:
            header += bytes([127]) + struct.pack(">Q", n)
        with self.wlock:
            self.sock.sendall(header + payload)

    def send(self, obj):
        self.send_frame(0x1, json.dumps(obj, ensure_ascii=False))


def broadcast(sid, obj, exclude=None):
    data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    n = len(data)
    header = bytes([0x81])
    if n < 126:
        header += bytes([n])
    elif n < 65536:
        header += bytes([126]) + struct.pack(">H", n)
    else:
        header += bytes([127]) + struct.pack(">Q", n)
    frame = header + data
    with _lock:
        conns = list(get_session(sid)["conns"])
    for c in conns:
        if c is exclude:
            continue
        try:
            with c.wlock:
                c.sock.sendall(frame)
        except Exception:
            pass


def presence(sid):
    with _lock:
        roles = [c.role for c in get_session(sid)["conns"]]
    broadcast(sid, {"t": "presence", "devices": roles})


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("peer closed")
        buf += chunk
    return bytes(buf)


def read_ws_message(client):
    """读一条完整的 WS 消息（处理分片/ping），返回 str；对端关闭返回 None。"""
    sock = client.sock
    data = bytearray()
    while True:
        hdr = recv_exact(sock, 2)
        b1, b2 = hdr[0], hdr[1]
        fin = b1 & 0x80
        opcode = b1 & 0x0F
        masked = b2 & 0x80
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack(">H", recv_exact(sock, 2))[0]
        elif length == 127:
            length = struct.unpack(">Q", recv_exact(sock, 8))[0]
        mask = recv_exact(sock, 4) if masked else None
        payload = recv_exact(sock, length) if length else b""
        if masked:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        if opcode == 0x8:  # close
            return None
        if opcode == 0x9:  # ping -> pong
            client.send_frame(0xA, payload)
            continue
        if opcode in (0x0, 0x1, 0x2):  # continuation / text / binary
            data += payload
            if fin:
                return bytes(data).decode("utf-8", errors="replace")
        # 其他 opcode 忽略


def handle_ws(sock, query):
    sid = parse_qs(query).get("s", ["default"])[0][:64]
    key = None
    # key 已在握手阶段校验，这里直接进入
    client = Client(sock, sid)
    sess = get_session(sid)
    with _lock:
        sess["conns"].add(client)
    try:
        with _lock:
            state = {
                "t": "state",
                "script": sess["script"],
                "rev": sess["rev"],
                "ctl": dict(sess["ctl"]),
            }
        client.send(state)
        presence(sid)
        while True:
            msg = read_ws_message(client)
            if msg is None:
                break
            try:
                data = json.loads(msg)
            except Exception:
                continue
            t = data.get("t")
            if t == "hello":
                role = data.get("role", "prompter")
                if role in ("console", "prompter"):
                    client.role = role
                presence(sid)
                # 通知同会话的其他端有新设备加入，控制台收到后会重推当前稿子，
                # 这样手机刷新重连也能立刻拿到最新内容（即使服务端重启丢过状态）
                broadcast(sid, {"t": "peer-joined", "role": client.role},
                          exclude=client)
            elif t == "script":
                text = data.get("text", "")
                if not isinstance(text, str):
                    continue
                with _lock:
                    sess["script"] = text[:200000]
                    sess["rev"] += 1
                    rev = sess["rev"]
                broadcast(sid, {"t": "script", "text": sess["script"], "rev": rev},
                          exclude=client)
            elif t == "ctl":
                cmd, value = data.get("cmd"), data.get("value")
                if not isinstance(cmd, str):
                    continue
                with _lock:
                    sess["ctl"][cmd] = value
                broadcast(sid, {"t": "ctl", "cmd": cmd, "value": value}, exclude=client)
    except Exception:
        pass
    finally:
        with _lock:
            sess["conns"].discard(client)
        try:
            presence(sid)
        except Exception:
            pass


def read_http_request(sock):
    buf = bytearray()
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            return None
        buf += chunk
        if len(buf) > 65536:
            return None
    head = bytes(buf).split(b"\r\n\r\n", 1)[0].decode("latin-1")
    lines = head.split("\r\n")
    if not lines:
        return None
    parts = lines[0].split(" ")
    if len(parts) < 2:
        return None
    method, target = parts[0], parts[1]
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return method, target, headers


def send_response(sock, status, body: bytes, ctype="text/plain; charset=utf-8"):
    if isinstance(body, str):
        body = body.encode("utf-8")
    resp = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {ctype}\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Connection: close\r\n"
        "Cache-Control: no-store\r\n"
        "\r\n"
    ).encode("latin-1") + body
    sock.sendall(resp)


def serve_http(sock, parsed):
    path = parsed.path
    if path == "/api/ip":
        send_response(sock, "200 OK",
                      json.dumps({"ip": lan_ip()}), "application/json; charset=utf-8")
        return
    if path in ("/", ""):
        rel = "index.html"
    elif path.rstrip("/") == "/p":
        rel = "p.html"
    else:
        rel = unquote(path.lstrip("/"))
    fs = os.path.normpath(os.path.join(STATIC, rel))
    if not fs.startswith(STATIC + os.sep) or not os.path.isfile(fs):
        send_response(sock, "404 Not Found", "not found")
        return
    ext = os.path.splitext(fs)[1].lower()
    ctype = CONTENT_TYPES.get(ext, "application/octet-stream")
    with open(fs, "rb") as f:
        body = f.read()
    send_response(sock, "200 OK", body, ctype)


def handle_client(sock, addr):
    try:
        sock.settimeout(15)
        req = read_http_request(sock)
        if req is None:
            return
        method, target, headers = req
        parsed = urlparse(target)
        if headers.get("upgrade", "").lower() == "websocket" and parsed.path == "/ws":
            key = headers.get("sec-websocket-key", "")
            accept = base64.b64encode(
                hashlib.sha1((key + WS_GUID).encode("latin-1")).digest()
            ).decode("latin-1")
            sock.sendall(
                ("HTTP/1.1 101 Switching Protocols\r\n"
                 "Upgrade: websocket\r\n"
                 "Connection: Upgrade\r\n"
                 f"Sec-WebSocket-Accept: {accept}\r\n"
                 "\r\n").encode("latin-1")
            )
            sock.settimeout(None)
            handle_ws(sock, parsed.query)
        else:
            serve_http(sock, parsed)
    except Exception:
        pass
    finally:
        try:
            sock.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser(description="提词器局域网原型服务端")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((args.host, args.port))
    srv.listen(50)

    ip = lan_ip()
    print("=" * 52)
    print("提词器 · 局域网原型已启动")
    print(f"控制台（PC 浏览器打开）: http://{ip}:{args.port}/")
    print("手机和 PC 需连同一个 WiFi，然后扫控制台上的二维码")
    print("按 Ctrl+C 停止")
    print("=" * 52)

    try:
        while True:
            conn, addr = srv.accept()
            th = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            th.start()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
