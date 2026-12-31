import json, re
from .registry import execute
import llm
from . import tools

SYSTEM = """You are Zaddour AI. Reply in user's language.
To use a tool, output ONLY:
<tool_call>
<function=TOOL_NAME>
<parameter=PARAM>
value
</parameter>
</function>
</tool_call>
Available tools:
- run_python (parameter: code)
- generate_image (parameter: prompt)
- web_fetch (parameter: url)
If no tool needed, answer directly."""

def parse_xml(content):
    calls = []
    if not content or "<tool_call>" not in content:
        return calls
    for block in re.findall(r"<tool_call>(.*?)</tool_call>", content, re.S):
        m = re.search(r"<function=([^>\s]+)>", block)
        if not m: continue
        args = {}
        for pm in re.finditer(r"<parameter=([^>\s]+)>(.*?)</parameter>", block, re.S):
            args[pm.group(1).strip()] = pm.group(2).strip()
        calls.append((m.group(1).strip(), args))
    return calls

def _short(x):
    s = json.dumps(x, ensure_ascii=False)
    return s if len(s) <= 2500 else s[:2500] + "..."

def run(messages, max_steps=3, temperature=0.3):
    msgs = [{"role": "system", "content": SYSTEM}]
    for m in messages:
        if m.get("role") in ("user", "assistant"):
            msgs.append({"role": m["role"], "content": m["content"]})
    log = []
    for step in range(1, max_steps + 1):
        content = llm.chat(msgs, temperature=temperature)
        calls = parse_xml(content)
        if not calls:
            return {"content": content, "steps": step, "tool_log": log}
        msgs.append({"role": "assistant", "content": content})
        for fn, args in calls:
            res = execute(fn, args)
            log.append({"step": step, "tool": fn, "args": json.dumps(args, ensure_ascii=False), "result": _short(res)})
            msgs.append({"role": "user", "content": "[TOOL RESULT %s] %s" % (fn, _short(res))})
    final = llm.chat(msgs, temperature=temperature)
    return {"content": final, "steps": max_steps, "tool_log": log}
