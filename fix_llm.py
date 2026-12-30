s = open('llm.py', encoding='utf-8').read()

old = '''def chat_completion(messages, tools=None, temperature=0.5, model=None):
    """Chat completion with optional tools -> raw response dict."""
    url = config.BASE_URL.rstrip("/") + "/chat/completions"
    payload = {"model": model or config.MODEL, "messages": messages, "temperature": temperature}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    r = requests.post(url, headers=_headers(), json=payload, timeout=config.TIMEOUT)
    if r.status_code != 200:
        raise RuntimeError("HTTP %s: %s" % (r.status_code, r.text[:300]))
    return r.json()'''

new = '''def chat_completion(messages, tools=None, temperature=0.5, model=None, max_retries=4):
    """Chat completion with tools, retrying with lower temperature on tool_use_failed."""
    url = config.BASE_URL.rstrip("/") + "/chat/completions"
    temp = temperature

    for attempt in range(max_retries):
        payload = {
            "model": model or config.MODEL,
            "messages": messages,
            "temperature": temp,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        r = requests.post(url, headers=_headers(), json=payload, timeout=config.TIMEOUT)

        if r.status_code == 200:
            return r.json()

        body = r.text[:500]

        # خطأ tool_use_failed: أعد المحاولة بدرجة حرارة أقل
        if r.status_code == 400 and "tool_use_failed" in body:
            print(f"[LLM] tool_use_failed (attempt {attempt+1}/{max_retries}), lowering temperature...", flush=True)
            temp = max(0.1, temp - 0.2)
            continue

        # أي خطأ آخر: ارفع فوراً
        raise RuntimeError("HTTP %s: %s" % (r.status_code, body))

    raise RuntimeError("HTTP 400 after %d retries: %s" % (max_retries, r.text[:300]))'''

if old in s:
    s = s.replace(old, new)
    open('llm.py', 'w', encoding='utf-8').write(s)
    print("LLM PATCHED: retry on tool_use_failed")
else:
    print("Pattern not found - check llm.py manually")
