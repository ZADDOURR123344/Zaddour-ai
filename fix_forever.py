import re
s = open('zaddour_web.py', encoding='utf-8').read()

if 'import threading' not in s:
    s = s.replace('import json, os, urllib.parse, requests', 'import json, os, urllib.parse, requests, threading')

if 'import socket' not in s:
    s = 'import socket\nsocket.setdefaulttimeout(4)\ntry:\n    import urllib3.util.connection as _c\n    _c.allowed_gai_family = lambda: socket.AF_INET\nexcept Exception:\n    pass\n' + s

new_sb = '''def sb_save(uid, tok, role, content, chat_id="default"):
    def _go():
        try:
            u = sb.SUPABASE_URL.rstrip("/") + "/rest/v1/messages"
            requests.post(u, headers={**sh(tok), "Prefer":"return=minimal"},
                json={"user_id":uid,"role":role,"content":content[:4000],"chat_id":str(chat_id)[:64]},
                timeout=3)
        except Exception as e:
            print("[SB SAVE]", repr(e), flush=True)
    threading.Thread(target=_go, daemon=True).start()

def sb_hist(tok, limit=6, chat_id="default"):
    box = []
    def _go():
        try:
            cid = urllib.parse.quote(str(chat_id))
            u = sb.SUPABASE_URL.rstrip("/") + "/rest/v1/messages?select=role,content&chat_id=eq."+cid+"&order=created_at.desc&limit=%d"%limit
            r = requests.get(u, headers=sh(tok), timeout=2)
            if r.status_code == 400:
                r = requests.get(sb.SUPABASE_URL.rstrip("/") + "/rest/v1/messages?select=role,content&order=created_at.desc&limit=%d"%limit, headers=sh(tok), timeout=2)
            if r.status_code == 200:
                box.extend(list(reversed(r.json())))
        except Exception as e:
            print("[SB HIST]", repr(e), flush=True)
    t = threading.Thread(target=_go, daemon=True)
    t.start()
    t.join(0.8)
    return box

'''
s = re.sub(r'def sb_save\(.*?(?=def extract_img\()', new_sb, s, flags=re.S)

new_proc = '''def process(t, tok, uid, chat_id="default"):
    print("[PROC] start", flush=True)
    hist = sb_hist(tok, 6, chat_id) if tok else []
    print("[PROC] hist:", len(hist), flush=True)
    msgs = [{"role": h["role"], "content": h["content"]} for h in hist if h.get("role") in ("user","assistant")]
    msgs.append({"role": "user", "content": t})
    try:
        res = loop.run(msgs, max_steps=3)
    except Exception as e:
        print("[PROC LOOP ERR]", repr(e), flush=True)
        return {"reply": "خطأ مؤقت: " + str(e)[:150], "image_url": None, "intent": "error", "lang": "auto", "steps": 1}
    reply = res.get("content") or ""
    img = extract_img(res.get("tool_log"), reply)
    print("[PROC] loop done, reply len:", len(reply), flush=True)
    if tok and uid:
        sb_save(uid, tok, "user", t, chat_id)
        sb_save(uid, tok, "assistant", reply + ("\\n" + img if img else ""), chat_id)
    print("[PROC] returning", flush=True)
    return {"reply": reply, "image_url": img, "intent": "agent", "lang": "auto", "steps": res.get("steps",1)}

'''
s = re.sub(r'def process\(.*?(?=class H\()', new_proc, s, flags=re.S)
open('zaddour_web.py', 'w', encoding='utf-8').write(s)
print('FOREVER FIX DONE')
