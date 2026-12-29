w = open('zaddour_web.py', encoding='utf-8').read()

# طباعة حالة المفتاح عند التشغيل وربط المنفذ
w = w.replace(
    'print("Zaddour AI v3 running: http://localhost:7860")',
    'print("Zaddour AI v3 running on port", os.getenv("PORT","7860"), flush=True)\n    print("API_KEY prefix:", str(getattr(config,"API_KEY",""))[:6], "len:", len(str(getattr(config,"API_KEY",""))), flush=True)'
)

# طباعة كل طلب chat ونتيجته في السجل
w = w.replace(
    'if self.path == "/api/chat":',
    'if self.path == "/api/chat":\n                print("[REQ /api/chat]", flush=True)'
)

# جعل route سريعة ولا تنتظر طويلاً
w = w.replace(
    'r = llm.chat([{"role":"system","content":ROUTER},{"role":"user","content":t}], 0)',
    'print("[ROUTE] classifying...", flush=True)\n        r = llm.chat([{"role":"system","content":ROUTER},{"role":"user","content":t}], 0)\n        print("[ROUTE] done", flush=True)'
)

w = w.replace(
    'except Exception as e:\n            self.j(500, {"error": str(e)})',
    'except Exception as e:\n            print("[ERR POST]", repr(e), flush=True)\n            self.j(500, {"error": str(e)})'
)

open('zaddour_web.py', 'w', encoding='utf-8').write(w)

# طباعة أخطاء llm.chat بوضوح
l = open('llm.py', encoding='utf-8').read()
l = l.replace(
    'if r.status_code != 200:',
    'print("[GROQ] status:", r.status_code, r.text[:200], flush=True)\n    if r.status_code != 200:'
)
open('llm.py', 'w', encoding='utf-8').write(l)
print("LOGS PATCHED")
