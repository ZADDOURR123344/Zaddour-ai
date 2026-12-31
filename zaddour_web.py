import threading, json, os, socket, urllib.parse, requests, threading
socket.setdefaulttimeout(3)
try:
 import urllib3.util.connection as c; c.allowed_gai_family=lambda: socket.AF_INET
except: pass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import config, llm, supabase_config as sb
from core import loop

def sh(tok=None):
    h = {"apikey": sb.SUPABASE_KEY, "Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    return h

def sb_signup(e, p):
    r = requests.post(sb.SUPABASE_URL+"/auth/v1/signup", headers=sh(), json={"email":e,"password":p}, timeout=20)
    return r.status_code, r.json()

def sb_login(e, p):
    r = requests.post(sb.SUPABASE_URL+"/auth/v1/token?grant_type=password", headers=sh(), json={"email":e,"password":p}, timeout=20)
    return r.status_code, r.json()

