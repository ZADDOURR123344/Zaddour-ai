s = open('zaddour_web.py', encoding='utf-8').read()
old = '''def process(t, tok, uid, chat_id="default"):
    res = loop.run([{"role":"user","content":t}])'''
new = '''def process(t, tok, uid, chat_id="default"):
    hist = sb_hist(tok, 10, chat_id) if tok else []
    msgs = [{"role": h["role"], "content": h["content"]} for h in hist if h.get("role") in ("user","assistant")]
    msgs.append({"role": "user", "content": t})
    res = loop.run(msgs)'''
if old in s:
    s = s.replace(old, new)
    open('zaddour_web.py','w',encoding='utf-8').write(s)
    print('MEMORY PATCH OK')
else:
    print('PATTERN NOT FOUND')
