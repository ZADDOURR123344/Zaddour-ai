import json, os, subprocess, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import requests, config, llm, supabase_config as sb

SYS = "أنت Zaddour AI (زدور AI). أجب بلغة المستخدم. تجيب على الأسئلة، تكتب وتشغل الكود، وتنشئ الصور. لا تقل إنك ChatGPT."
ROUTER = 'Return JSON only: {"intent":"question|code|image|mixed","lang":"ar/en/..","img_prompt":"...","run":false}'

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

def sb_save(uid, tok, role, content):
    try:
        requests.post(sb.SUPABASE_URL+"/rest/v1/messages", headers={**sh(tok),"Prefer":"return=minimal"}, json={"user_id":uid,"role":role,"content":content[:4000]}, timeout=15)
    except: pass

def sb_hist(tok, limit=10):
    try:
        r = requests.get(sb.SUPABASE_URL+"/rest/v1/messages?select=role,content&order=created_at.desc&limit=%d"%limit, headers=sh(tok), timeout=15)
        if r.status_code == 200: return list(reversed(r.json()))
    except: pass
    return []

def route(t):
    try:
        print("[ROUTE] classifying...", flush=True)
        r = llm.chat([{"role":"system","content":ROUTER},{"role":"user","content":t}], 0)
        print("[ROUTE] done", flush=True)
        return json.loads(r[r.find("{"):r.rfind("}")+1])
    except:
        if "ارسم" in t or "صورة" in t: return {"intent":"image","lang":"ar","img_prompt":t,"run":False}
        if "كود" in t or "برمج" in t: return {"intent":"code","lang":"ar","img_prompt":"","run":False}
        return {"intent":"question","lang":"auto","img_prompt":t,"run":False}

def img_url(p):
    return "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p or "art") + "?width=1024&height=1024&nologo=true"

def run_py(txt):
    i = txt.find("```python")
    if i < 0: return ""
    end = txt.find("```", i+9)
    if end < 0: return ""
    s = txt[i+9:end].strip()
    os.makedirs("data", exist_ok=True)
    fn = "data/web_%d.py" % int(time.time())
    open(fn, "w").write(s)
    try:
        p = subprocess.run(["python3", fn], capture_output=True, text=True, timeout=15)
        return "\n---OUT---\n" + (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "\nERR:" + str(e)

def process(t, tok, uid):
    info = route(t)
    it, lang, ip, rc = info.get("intent","question"), info.get("lang","auto"), info.get("img_prompt",t), info.get("run",False)
    if it == "image":
        ans = "تم إنشاء الصورة بواسطة Zaddour AI"
        if tok and uid:
            sb_save(uid, tok, "user", t)
            sb_save(uid, tok, "assistant", ans)
        return {"reply":ans, "image_url":img_url(ip), "intent":it, "lang":lang}
    hist = sb_hist(tok) if tok else []
    msgs = [{"role":"system","content":SYS+" Lang:"+str(lang)}]
    for h in hist[-8:]:
        if h.get("role") in ("user","assistant"):
            msgs.append({"role":h["role"],"content":str(h.get("content",""))[:2000]})
    msgs.append({"role":"user","content":t})
    ans = llm.chat(msgs)
    if it == "code" and rc:
        ans += run_py(ans)
    if tok and uid:
        sb_save(uid, tok, "user", t)
        sb_save(uid, tok, "assistant", ans)
    return {"reply":ans, "image_url":img_url(ip) if it=="mixed" else None, "intent":it, "lang":lang}

class H(BaseHTTPRequestHandler):
    def send_b(self, code, ctype, b):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def j(self, c, p):
        self.send_b(c, "application/json; charset=utf-8", json.dumps(p, ensure_ascii=False).encode())

    def do_GET(self):
        if self.path in ("/", "/index.html") and os.path.exists("index.html"):
            self.send_b(200, "text/html; charset=utf-8", open("index.html", "rb").read())
        else:
            self.j(404, {"error": "not found"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(n).decode() or "{}")
            if self.path == "/api/signup":
                c, r = sb_signup(d.get("email",""), d.get("password",""))
                if c == 200 and "access_token" not in r:
                    c, r = sb_login(d.get("email",""), d.get("password",""))
                return self.j(c, r)
            if self.path == "/api/login":
                c, r = sb_login(d.get("email",""), d.get("password",""))
                return self.j(c, r)
            if self.path == "/api/history":
                tok = d.get("token")
                if not tok: return self.j(401, {"error": "no token"})
                return self.j(200, {"messages": sb_hist(tok, 20)})
            if self.path == "/api/chat":
                print("[REQ /api/chat]", flush=True)
                m = (d.get("message") or "").strip()
                if not m: return self.j(400, {"error": "empty"})
                return self.j(200, process(m, d.get("token"), d.get("user_id")))
            self.j(404, {"error": "not found"})
        except Exception as e:
            print("[ERR POST]", repr(e), flush=True)
            self.j(500, {"error": str(e)})

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    print("Zaddour AI v3 running on port", os.getenv("PORT","7860"), flush=True)
    print("API_KEY prefix:", str(getattr(config,"API_KEY",""))[:6], "len:", len(str(getattr(config,"API_KEY",""))), flush=True)
    ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "7860"))), H).serve_forever()
