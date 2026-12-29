import os, json, time, base64, subprocess, llm, config

SYS = "You are a multilingual AI agent. Reply in the user's language. You can answer questions, write/debug code in any language, and generate images."
ROUTER = 'Return JSON only: {"intent":"question|code|image|mixed","lang":"ar/en/..","img_prompt":"...","run":false}'

def route(t):
    try:
        r = llm.chat([{"role":"system","content":ROUTER},{"role":"user","content":t}], 0)
        return json.loads(r[r.find("{"):r.rfind("}")+1])
    except:
        return {"intent":"question","lang":"auto","img_prompt":t,"run":False}

def run_py(txt):
    i = txt.find("```python")
    if i < 0: return ""
    s = txt[i+9:txt.find("```", i+9)].strip()
    os.makedirs("data", exist_ok=True)
    fn = "data/run_%d.py" % int(time.time())
    open(fn,"w").write(s)
    try:
        p = subprocess.run(["python3",fn],capture_output=True,text=True,timeout=15)
        return "\n---OUT---\n" + p.stdout + (p.stderr or "")
    except Exception as e:
        return "\nERR:" + str(e)

def img(p):
    os.makedirs("data", exist_ok=True)
    v = llm.generate_image(p)
    if v.startswith("http"): return v
    fn = "data/img_%d.png" % int(time.time())
    open(fn,"wb").write(base64.b64decode(v))
    return fn

def main():
    print("Agent ready. /exit to quit.")
    while True:
        try: u = input("\nYou> ").strip()
        except: break
        if not u or u == "/exit": break
        info = route(u)
        it, lang, ip, rc = info.get("intent","question"), info.get("lang","auto"), info.get("img_prompt",u), info.get("run",False)
        print("[%s | %s]" % (it, lang))
        try:
            if it == "image":
                print(img(ip))
            elif it == "code":
                ans = llm.chat([{"role":"system","content":SYS+" Write code in fenced blocks. Lang:"+lang},{"role":"user","content":u}])
                print(ans)
                if rc: print(run_py(ans))
            else:
                print(llm.chat([{"role":"system","content":SYS+" Lang:"+lang},{"role":"user","content":u}]))
                if it == "mixed": print(img(ip))
        except Exception as e:
            print("ERR:", e)

if __name__ == "__main__": main()
