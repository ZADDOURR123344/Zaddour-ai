import urllib.parse, requests, config
def chat(m,temperature=0.7,model=None):
    u=config.BASE_URL.rstrip("/")+"/chat/completions"
    h={"Authorization":"Bearer "+config.API_KEY,"Content-Type":"application/json"}
    p={"model":model or config.MODEL,"messages":m,"temperature":temperature}
    r=requests.post(u,headers=h,json=p,timeout=config.TIMEOUT)
    if r.status_code!=200: raise RuntimeError(str(r.status_code)+": "+r.text)
    return r.json()["choices"][0]["message"]["content"]
def generate_image(prompt):
    return "https://image.pollinations.ai/prompt/"+urllib.parse.quote(prompt)+"?width=1024&height=1024&nologo=true"
