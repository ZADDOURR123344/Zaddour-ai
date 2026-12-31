import threading, json, os, socket, urllib.parse, requests, threading
socket.setdefaulttimeout(3)
try:
 import urllib3.util.connection as c; c.allowed_gai_family=lambda: socket.AF_INET
except: pass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import config, llm, supabase_config as sb
from core import loop

def sh(tok=None):
    h = {"apikey": sb.SUPABASE_KEY, "Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    return h

def sb_signup(e, p):
    r = requests.post(sb.SUPABASE_URL+"/auth/v1/signup", headers=sh(), json={"email":e,"password":p}, timeout=20)
    return r.status_code, r.json()

def sb_login(e, p):
    r = requests.post(sb.SUPABASE_URL+"/auth/v1/token?grant_type=password", headers=sh(), json={"email":e,"password":p}, timeout=20)
    return r.status_code, r.json()

def sb_save_sync(uid, tok, role, content, chat_id="default"):
    threading.Thread(target=lambda: sb_save_sync(uid, tok, role, content, chat_id), daemon=True).start()
def sb_save_sync(uid, tok, role, content, chat_id="default"):
    threading.Thread(target=lambda: sb_save_sync(uid, tok, role, content, chat_id), daemon=True).start()
def sb_save_sync(uid, tok, role, content, chat_id="default"):
    def _go():
        try:
            requests.post(sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages",
                headers={**sh(tok), "Prefer":"return=minimal"},
                json={"user_id":uid,"role":role,"content":content[:4000],"chat_id":str(chat_id)[:64]},
                timeout=3)
        except Exception as e:
            print("[SB SAVE]", repr(e), flush=True)
    threading.Thread(target=_go, daemon=True).start()

def sb_hist(tok, limit=6, chat_id="default"):
    res = []
    def _go():
        try:
            cid = urllib.parse.quote(str(chat_id))
            u = sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages?select=role,content&chat_id=eq."+cid+"&order=created_at.desc&limit=%d"%limit
            r = requests.get(u, headers=sh(tok), timeout=3)
            if r.status_code == 400:
                r = requests.get(sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages?select=role,content&order=created_at.desc&limit=%d"%limit, headers=sh(tok), timeout=3)
            if r.status_code == 200:
                res.extend(list(reversed(r.json())))
        except Exception as e:
            print("[SB HIST]", repr(e), flush=True)
    t = threading.Thread(target=_go, daemon=True)
    t.start()
    t.join(1.2)
    return res

def extract_img(tool_log, text=""):
    for t in tool_log or []:
        if t.get("tool") == "generate_image":
            try:
                obj = json.loads(t["result"])
                res = obj.get("result", obj)
                if isinstance(res, dict) and res.get("image_url"):
                    return res["image_url"]
            except Exception: pass
    if "image.pollinations.ai" in (text or ""):
        for w in text.split():
            if "image.pollinations.ai" in w: return w.strip("()[]<>`\"'")
    return None

def sb_save(*a, **k):
    threading.Thread(target=lambda: sb_save_sync(*a, **k), daemon=True).start()

def process(t, tok, uid, chat_id="default"):
    print("[PROC] start", flush=True)
    hist = []
    msgs = [{"role": h["role"], "content": h["content"]} for h in hist if h.get("role") in ("user","assistant")]
    msgs.append({"role": "user", "content": t})
    try:
        res = loop.run(msgs, max_steps=3)
    except Exception as e:
        print("[LOOP ERR]", repr(e), flush=True)
        return {"reply": "عذراً حدث خطأ مؤقت: " + str(e)[:120], "image_url": None, "intent": "error", "lang": "auto", "steps": 1}
    reply = res.get("content") or ""
    img = extract_img(res.get("tool_log"), reply)
    if tok and uid:
        sb_save(uid, tok, "user", t, chat_id)
        sb_save(uid, tok, "assistant", reply + ("\n" + img if img else ""), chat_id)
    print("[PROC] done", flush=True)
    return {"reply": reply, "image_url": img, "intent": "agent", "lang": "auto", "steps": res.get("steps",1)}

class H(BaseHTTPRequestHandler):
    def send_b(self, code, ctype, b):
        try:
            self.send_response(code); self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError): pass
    def j(self, c, p): self.send_b(c, "application/json; charset=utf-8", json.dumps(p, ensure_ascii=False).encode())
    def do_GET(self):
        static = {"/":("index.html","text/html; charset=utf-8"),"/index.html":("index.html","text/html; charset=utf-8"),
                  "/manifest.json":("manifest.json","application/manifest+json; charset=utf-8"),
                  "/sw.js":("sw.js","application/javascript; charset=utf-8"),
                  "/icon-192.png":("icon-192.png","image/png"),"/icon-512.png":("icon-512.png","image/png")}
        p = self.path.split("?")[0]
        if p in static and os.path.exists(static[p][0]):
            return self.send_b(200, static[p][1], open(static[p][0],"rb").read())
        self.j(404, {"error":"not found"})
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length",0))
            d = json.loads(self.rfile.read(n).decode() or "{}")
            if self.path == "/api/signup":
                c,r = sb_signup(d.get("email",""), d.get("password",""))
                if c==200 and "access_token" not in r: c,r = sb_login(d.get("email",""), d.get("password",""))
                return self.j(c,r)
            if self.path == "/api/login": c,r = sb_login(d.get("email",""), d.get("password","")); return self.j(c,r)
            if self.path == "/api/history":
                tok = d.get("token")
                if not tok: return self.j(401, {"error":"no token"})
                return self.j(200, {"messages": sb_hist(tok, 30, d.get("chat_id","default"))})
            if self.path == "/api/chat":
                print("[REQ /api/chat]", flush=True)
                m = (d.get("message") or "").strip()
                if not m: return self.j(400, {"error":"empty"})
                return self.j(200, process(m, d.get("token"), d.get("user_id"), d.get("chat_id","default")))
            self.j(404, {"error":"not found"})
        except Exception as e:
            print("[ERR POST]", repr(e), flush=True)
            self.j(500, {"error": str(e)})
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.getenv("PORT","7860"))
    print("Zaddour AI v5 running on port", port, flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
