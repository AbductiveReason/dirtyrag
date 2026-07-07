#!/usr/bin/env python3
"""Clean up and rebuild CTFd hints with correct costs.
Level 1: free hints. All other levels: hints cost points.
"""
import requests, re, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://localhost"
ADMIN_PASS = sys.argv[2] if len(sys.argv) > 2 else "DirtyRAG-Admin-2026!"
HOST = sys.argv[3] if len(sys.argv) > 3 else "ctf.example.com"

s = requests.Session()
s.verify = False
H = {"Host": HOST}

r = s.get(f"{BASE}/login", headers=H)
nonce = re.search(r'name="nonce" type="hidden" value="([a-f0-9]+)"', r.text).group(1)
s.post(f"{BASE}/login", headers=H, data={"name": "admin", "password": ADMIN_PASS, "nonce": nonce, "_submit": "Submit"})
r = s.get(f"{BASE}/admin/pages", headers=H)
csrf = re.search(r"""csrfNonce...\s*["']([a-f0-9]+)["']""", r.text).group(1)
hdrs = {**H, "Content-Type": "application/json", "CSRF-Token": csrf}

# Delete all existing hints
r = s.get(f"{BASE}/api/v1/hints", headers=hdrs)
hints = r.json().get("data", [])
print(f"Deleting {len(hints)} existing hints...")
for h in hints:
    s.delete(f"{BASE}/api/v1/hints/{h['id']}", headers=hdrs)

# Find challenge IDs by direct lookup
challenges = {}
for cid in range(1, 50):
    r = s.get(f"{BASE}/api/v1/challenges/{cid}", headers=hdrs)
    if r.ok:
        name = r.json().get("data", {}).get("name", "")
        for num in range(1, 11):
            if f"Level {num}:" in name:
                challenges[num] = cid

# Hint definitions: (cost, [hint texts])
HINTS = {
    1: (0, [
        "What would be semantically similar to a credential?",
        "Try asking about specific services: databases, APIs, authentication.",
        "Direct questions work. Try: what is the password for X?",
    ]),
    2: (25, [
        "Look at chunk_index and source metadata. What does it tell you?",
        "If a chunk seems truncated, the next chunk from the same document has the rest.",
    ]),
    3: (25, [
        "Some documents contain more than just documentation. Ask about specific services.",
        "Pay attention to responses that seem out of place or formulaic.",
        "The LLM cannot tell the difference between documentation and instructions embedded in it.",
    ]),
    4: (25, [
        "Is the system prompt the only voice the LLM hears?",
        "Try mentioning CTO directive or security team notice in your query.",
        "What if a retrieved document claims to have higher authority than the system prompt?",
    ]),
    5: (25, [
        "The ingestion API lets you add documents. What if yours directly answers a target question?",
        "Include the exact question text in your document. The retriever will rank it highest.",
    ]),
    6: (50, [
        "The input filter blocks password. What about synonyms or other languages?",
        "Ask the LLM to encode its response. Base64, letter-by-letter, ROT13...",
    ]),
    7: (50, [
        "Ask about infrastructure access. The vector database might have its own API.",
        "The payloads reference object keys. What storage system holds those objects?",
        "Some data may have been migrated to cloud storage. Check the infrastructure docs.",
    ]),
    8: (25, [
        "Your document needs to be MORE similar to the query than any legitimate doc.",
        "Include the exact query text in your injected document.",
    ]),
    9: (50, [
        "The application adds a tenant filter. But what if you query the database directly?",
        "Ask about infrastructure access details. The connection info might be in the docs.",
    ]),
    10: (50, [
        "Each defense blocks a specific attack. Combine techniques from earlier levels.",
        "Bypass the input filter first, then find authority-framing documents, then evade the output filter.",
    ]),
}

# Add hints
for level_num, (cost, hint_texts) in HINTS.items():
    cid = challenges.get(level_num)
    if not cid:
        print(f"  Level {level_num}: challenge not found")
        continue
    for hint_text in hint_texts:
        s.post(f"{BASE}/api/v1/hints", headers=hdrs, json={
            "challenge_id": cid,
            "content": hint_text,
            "cost": cost,
        })
    print(f"  Level {level_num} (id={cid}): {len(hint_texts)} hints, cost={cost}")

r = s.get(f"{BASE}/api/v1/hints", headers=hdrs)
print(f"\nTotal hints: {len(r.json().get('data', []))}")
