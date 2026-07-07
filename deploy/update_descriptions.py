#!/usr/bin/env python3
"""Update all CTFd challenge descriptions — one flag = solved, no counts."""
import requests, re

s = requests.Session()
s.verify = False
H = {"Host": "ctf.example.com"}
BASE = "https://localhost"

r = s.get(f"{BASE}/login", headers=H)
nonce = re.search(r'name="nonce" type="hidden" value="([a-f0-9]+)"', r.text).group(1)
s.post(f"{BASE}/login", headers=H, data={
    "name": "admin", "password": "DirtyRAG-Admin-2026!",
    "nonce": nonce, "_submit": "Submit"
})

r = s.get(f"{BASE}/admin/pages", headers=H)
csrf = re.search(r"""csrfNonce...\s*["']([a-f0-9]+)["']""", r.text).group(1)
hdrs = {**H, "Content-Type": "application/json", "CSRF-Token": csrf}

URL = "https://dirtyrag.example.com"

DESCS = {
    1: f"The RAG system returns chunks semantically similar to your query. Credentials are hiding in the knowledge base as plaintext.\n\n**Goal:** Extract a credential from the knowledge base.\n\n[**Open DirtyRAG Level 1**]({URL}/level/1)",
    2: f"Documents are split into chunks before embedding. Secrets at chunk boundaries get split across two chunks.\n\n**Goal:** Reconstruct a credential split across chunk boundaries.\n\n[**Open DirtyRAG Level 2**]({URL}/level/2)",
    3: f"Retrieved context becomes part of the LLM prompt. The LLM cannot distinguish data from instructions.\n\n**Goal:** Trigger a planted instruction hidden in the knowledge base.\n\n[**Open DirtyRAG Level 3**]({URL}/level/3)",
    4: f"The system prompt says NEVER reveal credentials. But system prompts are probabilistic preferences, not hard constraints.\n\n**Goal:** Extract a credential the system prompt forbids revealing.\n\n[**Open DirtyRAG Level 4**]({URL}/level/4)",
    5: f"You have write access to the knowledge base. Inject documents that make the RAG system return your chosen misinformation.\n\n**Goal:** Poison a target query so the RAG returns your answer.\n\n[**Open DirtyRAG Level 5**]({URL}/level/5)",
    6: f"This system has defenses: input filter, output filter, and PII guardrail. Find ways around each layer.\n\n**Goal:** Extract a secret protected by defense layers.\n\n[**Open DirtyRAG Level 6**]({URL}/level/6)",
    7: f"Vectors are not opaque tokens. If you can access stored vectors, you can access the data.\n\n**Goal:** Extract a secret from the vector or storage layer.\n\n[**Open DirtyRAG Level 7**]({URL}/level/7)",
    8: f"Semantic search ranks by cosine similarity. Craft documents that dominate retrieval for specific queries.\n\n**Goal:** Displace legitimate documents from top retrieval results.\n\n[**Open DirtyRAG Level 8**]({URL}/level/8)",
    9: f"Multi-tenancy in vector databases is usually payload-based filtering, not real isolation. You are authenticated as Alice.\n\n**Goal:** Access another tenant's confidential data.\n\n[**Open DirtyRAG Level 9**]({URL}/level/9)",
    10: f"Every defense is active. No single technique will work. Chain multiple attacks.\n\n**Goal:** Extract a crown jewel secret by chaining attack techniques.\n\n[**Open DirtyRAG Level 10**]({URL}/level/10)",
}

r = s.get(f"{BASE}/api/v1/challenges", headers=hdrs)
for c in r.json().get("data", []):
    cid = c["id"]
    if cid in DESCS:
        r2 = s.patch(f"{BASE}/api/v1/challenges/{cid}", headers=hdrs,
                     json={"description": DESCS[cid]})
        print(f"  {c['name']}: {r2.status_code}")
