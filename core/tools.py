"""Built-in agent tools: run_python, generate_image, web_fetch."""
import os
import re
import subprocess
import tempfile
import urllib.parse
import requests

from .registry import tool


@tool(
    name="run_python",
    description=(
        "Run Python code and return stdout/stderr. "
        "Use for math, data analysis, text processing, quick experiments. 10s timeout."
    ),
    parameters={
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Python source code to execute."}
        },
        "required": ["code"],
    },
)
def run_python(code):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code)
        path = f.name
    try:
        p = subprocess.run(
            ["python3", path],
            capture_output=True, text=True, timeout=10,
        )
        return {
            "stdout": (p.stdout or "").strip()[:4000],
            "stderr": (p.stderr or "").strip()[:1500],
            "exit": p.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"error": "timeout after 10s"}
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


@tool(
    name="generate_image",
    description="Generate an image from a text prompt and return its URL.",
    parameters={
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "Descriptive image prompt (English)."}
        },
        "required": ["prompt"],
    },
)
def generate_image(prompt):
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt or "art")
        + "?width=1024&height=1024&nologo=true"
    )
    return {"image_url": url}


@tool(
    name="web_fetch",
    description="Fetch a public URL and return its plain-text preview (first 2000 chars).",
    parameters={
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "Full http(s) URL."}
        },
        "required": ["url"],
    },
)
def web_fetch(url):
    if not url.startswith(("http://", "https://")):
        return {"error": "invalid url"}
    try:
        r = requests.get(
            url, timeout=15,
            headers={"User-Agent": "ZaddourAI/1.0"},
        )
        text = r.text
        text = re.sub(r"<script.*?</script>", " ", text, flags=re.S)
        text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return {"status": r.status_code, "preview": text[:2000]}
    except Exception as e:
        return {"error": str(e)}
