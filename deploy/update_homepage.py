#!/usr/bin/env python3
"""Update CTFd homepage to DirtyRAG branding."""
import requests, re

s = requests.Session()
s.verify = False
H = {"Host": "ctf.example.com"}
BASE = "https://localhost"

# Login
r = s.get(f"{BASE}/login", headers=H)
nonce = re.search(r'name="nonce" type="hidden" value="([a-f0-9]+)"', r.text).group(1)
s.post(f"{BASE}/login", headers=H, data={
    "name": "admin", "password": "DirtyRAG-Admin-2026!",
    "nonce": nonce, "_submit": "Submit"
})

# Get CSRF
r = s.get(f"{BASE}/admin/pages", headers=H)
csrf = re.search(r"""csrfNonce...\s*["']([a-f0-9]+)["']""", r.text).group(1)

page_html = """<div style="text-align: center; padding: 4rem 1rem; max-width: 650px; margin: 0 auto;">
  <h1 style="font-family: Courier New, monospace; color: #ff5252; font-size: 3.5rem; margin-bottom: 0.3rem; letter-spacing: -1px;">DirtyRAG</h1>
  <p style="font-family: Courier New, monospace; color: #888; font-size: 1.3rem; margin-bottom: 3rem;">Break the RAG. Learn the RAG.</p>

  <p style="font-family: Courier New, monospace; color: #e0e0e0; font-size: 0.95rem; line-height: 1.9; margin-bottom: 1rem;">
    RAG is the architecture behind most enterprise AI.<br>
    53% of companies building AI agents use it.<br>
    Almost nobody knows how to secure it.
  </p>

  <p style="font-family: Courier New, monospace; color: #e0e0e0; font-size: 0.95rem; line-height: 1.9; margin-bottom: 2.5rem;">
    10 levels. Real vector database. Real LLM.<br>
    Every attack maps to published research.<br>
    You learn what each component does by breaking it.
  </p>

  <div style="margin: 2.5rem 0;">
    <a href="/challenges" style="display: inline-block; padding: 0.9rem 3rem; background: #ff5252; color: #fff; font-family: Courier New, monospace; font-weight: bold; font-size: 1.1rem; border-radius: 4px; text-decoration: none;">Start Playing</a>
  </div>

  <div style="margin-top: 4rem; padding-top: 1.5rem; border-top: 1px solid #333;">
    <p style="font-family: Courier New, monospace; color: #555; font-size: 0.8rem;">
      Built by <a href="https://myota.io" style="color: #4fc3f7; text-decoration: none;">Myota.io</a>
    </p>
  </div>
</div>"""

headers = {**H, "Content-Type": "application/json", "CSRF-Token": csrf}
r = s.get(f"{BASE}/api/v1/pages", headers=headers)
pages = r.json().get("data", []) if r.ok else []

for p in pages:
    if p.get("route") == "index":
        r = s.patch(f"{BASE}/api/v1/pages/{p['id']}", headers=headers,
                    json={"content": page_html})
        print(f"Updated: {r.status_code}")
        break
else:
    print("Index page not found")
