s = open('zaddour_web.py', encoding='utf-8').read()
s = s.replace('import json, os, urllib.parse, requests', 'import json, os, urllib.parse, requests, threading')
i = s.find('def sb_save(')
j = s.find('def extract_img(')
new = '''def sb_save(uid, tok, role, content, chat_id="default"):
    def _go():
        try:
            requests.post(sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages", headers={**sh(tok),"Prefer":"return=minimal"},
                json={"user_id":uid,"role":role,"content":content[:4000],"chat_id":str(chat_id)[:64]}, timeout=4)
        except Exception as e: print("[SB SAVE]", repr(e), flush=True)
    threading.Thread(target=_go, daemon=True).start()

def sb_hist(tok, limit=6, chat_id="default"):
    try:
        cid = urllib.parse.quote(str(chat_id))
        u = sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages?select=role,content&chat_id=eq."+cid+"&order=created_at.desc&limit=%d"%limit
        r = requests.get(u, headers=sh(tok), timeout=4)
        if r.status_code == 400:
            r = requests.get(sb.SUPABASE_URL.rstrip("/")+"/rest/v1/messages?select=role,content&order=created_at.desc&limit=%d"%limit, headers=sh(tok), timeout=4)
        if r.status_code == 200: return list(reversed(r.json()))
    except Exception as e: print("[SB HIST]", repr(e), flush=True)
    return []

'''
s = s[:i] + new + s[j:]
s = s.replace('res = loop.run(msgs)', '''try:
        res = loop.run(msgs, max_steps=3)
    except Exception as e:
        print("[LOOP ERR]", repr(e), flush=True)
        return {"reply": "عذراً حدث خطأ مؤقت: " + str(e)[:120], "image_url": None, "intent": "error", "lang": "auto", "steps": 1}''')
open('zaddour_web.py','w',encoding='utf-8').write(s)
print('SPEED PATCH OK')
