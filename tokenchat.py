#!/usr/bin/env python3
"""
tokenchat - chat web lokal untuk model AI apa pun (Ollama, LM Studio, OpenAI, OpenRouter, dll.)
dengan penghitung token dan estimasi biaya. Satu file, tanpa dependensi, Python 3.8+.

Jalankan (contoh Ollama lokal, gratis):
    LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 python tokenchat.py

Jalankan (contoh API berbayar):
    LLM_BASE_URL=https://api.openai.com/v1 LLM_API_KEY=sk-... LLM_MODEL=gpt-4o-mini \
    PRICE_IN_PER_M=0.15 PRICE_OUT_PER_M=0.60 python tokenchat.py

Lalu buka http://127.0.0.1:8080

Variabel lingkungan:
    LLM_BASE_URL    endpoint kompatibel OpenAI (default: http://localhost:11434/v1)
    LLM_API_KEY     API key (disimpan di server, tidak pernah dikirim ke browser)
    LLM_MODEL       nama model
    PRICE_IN_PER_M  harga per 1 juta token input (USD), untuk estimasi biaya
    PRICE_OUT_PER_M harga per 1 juta token output (USD)
    PORT            port web (default 8080)

Keamanan: server hanya mendengarkan 127.0.0.1. Jangan diekspos ke internet tanpa
autentikasi dan HTTPS.
"""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
API_KEY = os.environ.get("LLM_API_KEY", "")
MODEL = os.environ.get("LLM_MODEL", "llama3.2")
PRICE_IN = float(os.environ.get("PRICE_IN_PER_M", "0"))
PRICE_OUT = float(os.environ.get("PRICE_OUT_PER_M", "0"))
PORT = int(os.environ.get("PORT", "8080"))
USAGE_FILE = Path(os.environ.get("USAGE_FILE", "usage.json"))
MAX_BODY = 1_000_000

_lock = threading.Lock()


def load_usage():
    try:
        return json.loads(USAGE_FILE.read_text())
    except (OSError, ValueError):
        return {"prompt": 0, "completion": 0, "requests": 0}


_usage = load_usage()


def totals():
    cost = _usage["prompt"] / 1e6 * PRICE_IN + _usage["completion"] / 1e6 * PRICE_OUT
    return {**_usage, "cost_usd": round(cost, 6)}


def record(prompt, completion):
    with _lock:
        _usage["prompt"] += prompt
        _usage["completion"] += completion
        _usage["requests"] += 1
        USAGE_FILE.write_text(json.dumps(_usage))
        return totals()


def call_llm(messages):
    body = json.dumps({"model": MODEL, "messages": messages}).encode()
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = "Bearer " + API_KEY
    req = urllib.request.Request(BASE_URL + "/chat/completions", data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)


def valid_messages(msgs):
    return (
        isinstance(msgs, list) and 0 < len(msgs) <= 200
        and all(isinstance(m, dict) and m.get("role") in ("system", "user", "assistant")
                and isinstance(m.get("content"), str) for m in msgs)
    )


HTML = """<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>tokenchat</title>
<style>
 body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#eee;display:flex;flex-direction:column;height:100vh}
 header{padding:10px 16px;background:#1b1b1b;display:flex;justify-content:space-between;font-size:14px}
 #log{flex:1;overflow:auto;padding:16px}
 .m{max-width:760px;margin:0 auto 12px;padding:10px 14px;border-radius:10px;white-space:pre-wrap;line-height:1.5}
 .user{background:#2a3b55}.assistant{background:#222}.err{background:#5a2222}
 .meta{font-size:12px;opacity:.6;margin-top:6px}
 form{display:flex;gap:8px;padding:12px;background:#1b1b1b}
 textarea{flex:1;resize:none;background:#111;color:#eee;border:1px solid #333;border-radius:8px;padding:8px;font:inherit}
 button{background:#3b82f6;color:#fff;border:0;border-radius:8px;padding:0 18px;cursor:pointer}
 button:disabled{opacity:.5}
</style></head><body>
<header><span>tokenchat &middot; __MODEL__</span><span id="tot">memuat...</span></header>
<div id="log"></div>
<form id="f"><textarea id="q" rows="2" placeholder="Tulis pesan... (Enter kirim, Shift+Enter baris baru)"></textarea><button id="b">Kirim</button></form>
<script>
const log=document.getElementById('log'),q=document.getElementById('q'),b=document.getElementById('b'),tot=document.getElementById('tot');
let history=[];
function add(cls,text,meta){const d=document.createElement('div');d.className='m '+cls;d.textContent=text;
 if(meta){const s=document.createElement('div');s.className='meta';s.textContent=meta;d.appendChild(s);}
 log.appendChild(d);log.scrollTop=log.scrollHeight;}
function showTotals(t){tot.textContent='Total: '+(t.prompt+t.completion)+' token ('+t.requests+' request) \\u00b7 ~$'+t.cost_usd;}
fetch('/api/usage').then(r=>r.json()).then(showTotals);
async function send(){
 const text=q.value.trim();if(!text)return;q.value='';b.disabled=true;
 history.push({role:'user',content:text});add('user',text);
 try{
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:history})});
  const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);
  history.push({role:'assistant',content:d.reply});
  add('assistant',d.reply,'token: '+d.usage.prompt+' masuk / '+d.usage.completion+' keluar');
  showTotals(d.totals);
 }catch(e){history.pop();add('err','Error: '+e.message);}
 b.disabled=false;q.focus();
}
document.getElementById('f').addEventListener('submit',e=>{e.preventDefault();send();});
q.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}});
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _host_ok(self):
        # tolak Host asing (mencegah DNS rebinding)
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code, payload, ctype="application/json"):
        data = payload.encode() if isinstance(payload, str) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, {"error": "host ditolak"})
        if self.path == "/":
            return self._send(200, HTML.replace("__MODEL__", MODEL.replace("<", "")), "text/html")
        if self.path == "/api/usage":
            return self._send(200, totals())
        self._send(404, {"error": "tidak ditemukan"})

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, {"error": "host ditolak"})
        if self.path != "/api/chat":
            return self._send(404, {"error": "tidak ditemukan"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                return self._send(413, {"error": "ukuran body tidak valid"})
            msgs = json.loads(self.rfile.read(length)).get("messages")
        except (ValueError, AttributeError):
            return self._send(400, {"error": "JSON tidak valid"})
        if not valid_messages(msgs):
            return self._send(400, {"error": "format messages tidak valid"})
        try:
            data = call_llm(msgs)
            reply = data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            return self._send(502, {"error": f"model mengembalikan HTTP {e.code}"})
        except (urllib.error.URLError, TimeoutError):
            return self._send(502, {"error": f"tidak bisa menghubungi {BASE_URL}"})
        except (KeyError, IndexError, TypeError, ValueError):
            return self._send(502, {"error": "respons model tidak dikenali"})
        u = data.get("usage") or {}
        pt, ct = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        self._send(200, {"reply": reply, "usage": {"prompt": pt, "completion": ct}, "totals": record(pt, ct)})

    def log_message(self, *a):
        pass


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"tokenchat jalan di http://127.0.0.1:{PORT}  (model: {MODEL}, endpoint: {BASE_URL})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")


if __name__ == "__main__":
    main()
