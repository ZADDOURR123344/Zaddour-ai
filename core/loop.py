import json, re
from .registry import schemas, execute
import llm

SYSTEM = "You are Zaddour AI agent. Reply in user language. Tools: run_python (code), generate_image (displays image automatically), web_fetch (text URL). For images call generate_image and confirm briefly; DO NOT describe image or say you cannot create it. Never use web_fetch for images."

def parse_xml(content):
    calls = []
    if not content or "<tool_call>" not in content:
        return calls
    for block in re.findall(r"<tool_call>(.*?)</tool_call>", content, re.S):
        m = re.search(r"<function=([^>]+)>", block)
        if not m:
            continue
        args = {}
        for pm in re.finditer(r"<parameter=([^>]+)>(.*?)</parameter>", block, re.S):
            args[pm.group(1).strip()] = pm.group(2).strip()
        calls.append({"id": "call_xml_%d" % (len(calls)+1), "type": "function",
                      "function": {"name": m.group(1).strip(), "arguments": json.dumps(args, ensure_ascii=False)}})
    return calls

def _short(x):
    s = json.dumps(x, ensure_ascii=False)
    return s if len(s) <= 3000 else s[:3000] + "..."

def run(messages, max_steps=2, temperature=0.5):
    msgs = [{"role": "system", "content": SYSTEM}]
    for m in messages:
        if m.get("role") in ("user", "assistant"):
            msgs.append({"role": m["role"], "content": m["content"]})
    log = []
    for step in range(1, max_steps + 1):
        print("[LOOP] step", step, flush=True)
        print("[LOOP] calling LLM", flush=True)
        try:
            resp = llm.chat_completion(msgs, tools=schemas(), temperature=temperature)
        except Exception as e:
            print("[LOOP FALLBACK ERR]", repr(e), flush=True)
            return {"content": llm.chat([m for m in msgs if m.get("role") in ("system","user","assistant") and not m.get("tool_calls")]), "steps": step, "tool_log": log}
        msg = resp["choices"][0]["message"]
        content = msg.get("content") or ""
        calls = msg.get("tool_calls") or parse_xml(content)
        print("[LOOP] calls:", len(calls), flush=True)
        if not calls:
            return {"content": content, "steps": step, "tool_log": log}
        if "<tool_call>" in content:
            content = ""
        msgs.append({"role": "assistant", "content": content, "tool_calls": calls})
        for tc in calls:
            fn = tc["function"]["name"]
            raw = tc["function"].get("arguments") or "{}"
            res = execute(fn, raw)
            log.append({"step": step, "tool": fn, "args": raw, "result": _short(res)})
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": _short(res)})
    try:
        fb = llm.chat([m for m in msgs if m.get("role") in ("system","user","assistant") and not m.get("tool_calls")])
    except Exception as e:
        fb = "عذراً، حدث خطأ مؤقت."
    return {"content": fb, "steps": max_steps, "tool_log": log} # FALLBACK_CHAT
