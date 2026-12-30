s = open('zaddour_web.py', encoding='utf-8').read()
if 'import threading' not in s:
    s = s.replace('import json, os, urllib.parse, requests', 'import json, os, urllib.parse, requests, threading')

# استبدال sb_save و sb_hist بنسخة لا تعطل الرد إطلاقاً
i = s.find('def sb_save(')
j = s.find('def extract_img(')
if i != -1 and j != -1:
    new_sb = '''def sb_save(uid, tok, role, content, chat_id="default"):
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

'''
    s = s[:i] + new_sb + s[j:]

# إضافة طباعة بداية ونهاية المعالجة
if '[PROC] start' not in s:
    s = s.replace('def process(t, tok, uid, chat_id="default"):',
                  'def process(t, tok, uid, chat_id="default"):\n    print("[PROC] start", flush=True)')
if '[PROC] done' not in s:
    s = s.replace('return {"reply": reply, "image_url": img, "intent": "agent", "lang": "auto", "steps": res.get("steps",1)}',
                  'print("[PROC] done", flush=True)\n    return {"reply": reply, "image_url": img, "intent": "agent", "lang": "auto", "steps": res.get("steps",1)}')

open('zaddour_web.py', 'w', encoding='utf-8').write(s)
print('FINAL FIX OK')
