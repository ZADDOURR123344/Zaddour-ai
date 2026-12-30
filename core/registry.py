"""Tool registry: each tool self-describes with an OpenAI-compatible JSON schema."""
import json

_TOOLS = {}

def tool(name, description, parameters):
    def deco(fn):
        _TOOLS[name] = {
            "fn": fn,
            "schema": {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                },
            },
        }
        return fn
    return deco

def names():
    return list(_TOOLS.keys())

def schemas():
    return [t["schema"] for t in _TOOLS.values()]

def execute(name, arguments):
    if name not in _TOOLS:
        return {"error": "unknown tool: %s" % name}
    try:
        args = arguments if isinstance(arguments, dict) else json.loads(arguments or "{}")
    except Exception as e:
        return {"error": "bad arguments: %s" % e}
    try:
        return {"result": _TOOLS[name]["fn"](**args)}
    except Exception as e:
        return {"error": "%s: %s" % (type(e).__name__, e)}
