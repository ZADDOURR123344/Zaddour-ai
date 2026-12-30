import sys
from core import loop

q = sys.argv[1] if len(sys.argv) > 1 else "احسب 17*23+41 بالكود ثم قل الناتج"
print("Q:", q)
res = loop.run([{"role": "user", "content": q}])
print("STEPS:", res["steps"])
print("TOOLS:", [(t["tool"], t["args"][:80]) for t in res["tool_log"]])
print("ANSWER:\n", res["content"][:400])
