import json, re, urllib.parse, requests, config

def _headers():
    return {"Authorization": "Bearer " + config.API_KEY, "Content-Type": "application/json"}

def chat(messages, temperature=0.7, model=None):
    url = config.BASE_URL.rstrip("/") + "/chat/completions"
    p = {"model": model or config.MODEL, "messages": messages, "temperature": temperature}
    print("[LLM] sending", len(messages), "msgs", flush=True)
    r = requests.post(url, headers=_headers(), json=p, timeout=config.TIMEOUT)
    print("[LLM] got", r.status_code, flush=True)
    if r.status_code != 200:
        raise RuntimeError("HTTP %s: %s" % (r.status_code, r.text[:200]))
    return r.json()["choices"][0]["message"]["content"]

def chat_completion(messages, tools=None, temperature=0.5, model=None):
    url = config.BASE_URL.rstrip("/") + "/chat/completions"
    p = {"model": model or config.MODEL, "messages": messages, "temperature": temperature}
    if tools:
        p["tools"] = tools
    print("[LLM] sending", len(messages), "msgs", flush=True)
    r = requests.post(url, headers=_headers(), json=p, timeout=config.TIMEOUT)
    print("[LLM] got", r.status_code, flush=True)
    if r.status_code == 200:
        return r.json()
    if r.status_code == 400 and "tool_use_failed" in r.text:
        try:
            fg = r.json()["error"].get("failed_generation", "")
            nm = re.search(r'"name"\s*:\s*"([^"]+)"', fg)
            am = re.search(r'"arguments"\s*:\s*(.+)', fg, re.S)
            if nm:
                fn = nm.group(1)
                raw = am.group(1).strip() if am else "{}"
                raw = re.sub(r'["}]+\s*$', '', raw).strip()
                if fn == "run_python" and not raw.startswith("{"):
                    args = json.dumps({"code": raw})
                else:
                    args = raw if raw.startswith("{") else json.dumps({raw})
                return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
                    {"id": "call_fix", "type": "function", "function": {"name": fn, "arguments": args}}
                ]}}]}
        except Exception:
            pass
    raise RuntimeError("HTTP %s: %s" % (r.status_code, r.text[:250]))

def generate_image(prompt):
    return "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt or "art") + "?width=1024&height=1024&nologo=true"
