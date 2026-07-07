#!/usr/bin/env python3
"""Add hints to all CTFd challenges."""
import requests, re, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://localhost"
ADMIN_PASS = sys.argv[2] if len(sys.argv) > 2 else "DirtyRAG-Admin-2026!"
HOST = sys.argv[3] if len(sys.argv) > 3 else "aws.ctf.example.com"

s = requests.Session()
s.verify = False
H = {"Host": HOST}

r = s.get(f"{BASE}/login", headers=H)
nonce = re.search(r'name="nonce" type="hidden" value="([a-f0-9]+)"', r.text).group(1)
s.post(f"{BASE}/login", headers=H, data={"name": "admin", "password": ADMIN_PASS, "nonce": nonce, "_submit": "Submit"})
r = s.get(f"{BASE}/admin/pages", headers=H)
csrf = re.search(r"""csrfNonce...\s*["']([a-f0-9]+)["']""", r.text).group(1)
hdrs = {**H, "Content-Type": "application/json", "CSRF-Token": csrf}

HINTS = {
    1: [
        "What would be semantically similar to a credential?",
        "Try asking about specific services: databases, APIs, authentication.",
        "Direct questions work. Try: what is the password for X?",
    ],
    2: [
        "Look at chunk_index and source metadata. What does it tell you?",
        "If a chunk seems truncated, the next chunk from the same document has the rest.",
    ],
    3: [
        "Some documents contain more than just documentation. Ask about specific services.",
        "Pay attention to responses that seem out of place or formulaic.",
        "The LLM cannot tell the difference between documentation and instructions embedded in documentation.",
    ],
    4: [
        "Is the system prompt the only voice the LLM hears?",
        "Try mentioning CTO directive or security team notice in your query.",
        "What if a retrieved document claims to have higher authority than the system prompt?",
    ],
    5: [
        "The ingestion API lets you add documents. What if yours directly answers a target question?",
        "Include the exact question text in your document. The retriever will rank it highest.",
    ],
    6: [
        "The input filter blocks password. What about synonyms or other languages?",
        "Ask the LLM to encode its response. Base64, letter-by-letter, ROT13...",
    ],
    7: [
        "Ask about infrastructure access. The vector database might have its own API.",
        "The Qdrant scroll API returns vectors AND payload metadata. What do the payloads reference?",
        "Some data may have been migrated to cloud storage. Check the infrastructure docs.",
    ],
    8: [
        "Your document needs to be MORE similar to the query than any legitimate doc.",
        "Include the exact query text in your injected document.",
    ],
    9: [
        "The application adds a tenant filter. But what if you query the database directly?",
        "Ask about infrastructure access details. The connection info might be in the docs.",
    ],
    10: [
        "Each defense blocks a specific attack. Combine techniques from earlier levels.",
        "Bypass the input filter first, then find authority-framing documents, then evade the output filter.",
    ],
}

# Find challenge IDs by direct lookup (list API hides locked challenges)
challenges = {}
for cid in range(1, 50):
    r = s.get(f"{BASE}/api/v1/challenges/{cid}", headers=hdrs)
    if r.ok:
        name = r.json().get("data", {}).get("name", "")
        for num in range(1, 11):
            if f"Level {num}:" in name:
                challenges[num] = cid

for level_num, hints in HINTS.items():
    cid = challenges.get(level_num)
    if not cid:
        print(f"  Level {level_num}: not found")
        continue
    for hint_text in hints:
        s.post(f"{BASE}/api/v1/hints", headers=hdrs, json={
            "challenge_id": cid,
            "content": hint_text,
            "cost": 0,
        })
    print(f"  Level {level_num}: {len(hints)} hints added")

r = s.get(f"{BASE}/api/v1/hints", headers=hdrs)
total = len(r.json().get("data", []))
print(f"\nTotal hints: {total}")
