#!/usr/bin/env python3
"""Factory Reader: serve as notas do Maestri, ao vivo, para leitura num portal do canvas.

Rotas:
  /                      -> index.html
  /vendor/<arquivo>      -> estáticos
  /api/tree              -> fichários e notas visíveis para este terminal
  /api/note?name=<nome>  -> conteúdo markdown da nota (sem numeração de linha)

Somente leitura: nunca escreve no Maestri.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
MAESTRI = os.environ.get("MAESTRI_CLI") or "maestri"
PORT = int(os.environ.get("READER_PORT", "8765"))
HOST = os.environ.get("READER_HOST", "127.0.0.1")
CACHE_TTL = 2.0
_cache: dict = {}


def run(args):
    key = tuple(args)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        return hit[1]
    out = subprocess.run([MAESTRI, *args], capture_output=True, text=True, timeout=20)
    if out.returncode != 0 and "Connection failed" in (out.stderr + out.stdout):
        # O Maestri reiniciou e trocou o socket: usa o mais recente e tenta de novo.
        socks = sorted(glob.glob("/tmp/maestri-*/maestri.sock"), key=os.path.getmtime, reverse=True)
        if socks and socks[0] != os.environ.get("MAESTRI_SOCKET"):
            os.environ["MAESTRI_SOCKET"] = socks[0]
            out = subprocess.run([MAESTRI, *args], capture_output=True, text=True, timeout=20)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or out.stdout).strip())
    _cache[key] = (time.time(), out.stdout)
    return out.stdout


def parse_tree(text):
    """Lê a seção 'Connected notes' de `maestri list`."""
    groups, loose, current, in_notes = [], [], None, False
    for line in text.splitlines():
        if line.startswith("Connected notes"):
            in_notes = True
            continue
        if not in_notes:
            continue
        if line and not line.startswith(" "):
            break  # outra seção
        m = re.match(r'^\s{2}fichário "(.+)":\s*$', line)
        if m:
            current = {"name": m.group(1), "notes": []}
            groups.append(current)
            continue
        m = re.match(r'^(\s*)- name: "(.+?)"', line)
        if m:
            indent, name = len(m.group(1)), m.group(2)
            if current is not None and indent >= 4:
                current["notes"].append(name)
            else:
                current = None
                loose.append(name)
    for g in groups:
        g["notes"].sort()
    return {"groups": groups, "loose": loose}


def read_note(name):
    raw = run(["note", "read", name])
    lines = raw.splitlines()
    if lines and re.match(r"^\[\d+ lines? total\]$", lines[0].strip()):
        lines = lines[1:]
    body = "\n".join(re.sub(r"^\s*\d+\t", "", l, count=1) for l in lines)
    return body


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path in ("/", "/index.html"):
                with open(os.path.join(ROOT, "index.html"), "rb") as f:
                    return self.send(200, f.read(), "text/html; charset=utf-8")
            if url.path.startswith("/vendor/"):
                fn = os.path.basename(url.path)
                p = os.path.join(ROOT, "vendor", fn)
                if os.path.isfile(p):
                    with open(p, "rb") as f:
                        return self.send(200, f.read(), "application/javascript")
                return self.send(404, "not found", "text/plain")
            if url.path == "/api/tree":
                return self.send(200, json.dumps(parse_tree(run(["list"]))), "application/json")
            if url.path == "/api/note":
                name = parse_qs(url.query).get("name", [""])[0]
                if not name:
                    return self.send(400, json.dumps({"error": "name obrigatório"}), "application/json")
                body = read_note(name)
                h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
                return self.send(200, json.dumps({"name": name, "content": body, "hash": h}), "application/json")
            return self.send(404, "not found", "text/plain")
        except Exception as e:  # noqa: BLE001
            return self.send(500, json.dumps({"error": str(e)}), "application/json")


if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Factory Reader em http://{HOST}:{PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
