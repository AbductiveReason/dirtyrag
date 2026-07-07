# DirtyRAG: A Deliberately Vulnerable RAG Application for Security Research and Education

**Research Brief, March 2026**
**Classification:** Shareable with colleagues

---

## Executive Summary

No self-hostable, deliberately vulnerable RAG (Retrieval-Augmented Generation) application exists in the open-source ecosystem. DirtyRAG fills that gap: a progressive, 10-level challenge platform that teaches how RAG systems work by demonstrating how they break.

RAG is now the dominant architecture for enterprise AI. The market reached $1.85 billion in 2025 and is projected to hit $9.86 billion by 2030 (Precedence Research; MarketsandMarkets, Nov 2025). Yet 77% of companies have experienced breaches in AI systems, and only 5% feel confident in their AI security posture (Lakera, 2025). 97% of enterprises encountered generative AI security incidents (Mindgard, 2026). The attack surface is real, the defenses are immature, and the training infrastructure does not exist.

DirtyRAG serves two audiences: **developers** who build RAG systems and need to understand the security implications of their design decisions, and **security researchers** who need to understand RAG architecture before they can find and demonstrate vulnerabilities.

---

## What DirtyRAG Is

DirtyRAG is a product of the Myota Research Lab, an adversarial testing environment built on the principle of **attacker's lens first**: build the attack tools, prove the vulnerability, then build the defense. Every mitigation gets tested against the attack that motivated it.

The lab runs against an isolated test instance with fully synthetic data. Production is never touched by attack scripts. DirtyRAG packages the lab's research into a structured, playable challenge platform that anyone can run.

### For Researchers

DirtyRAG gives you a real RAG stack to attack. Not a simulation, not a mock, not a quiz. You get a vector database (Qdrant), an embedding pipeline (nomic-embed-text v1.5), an LLM (Qwen3-30B-A3B or any OpenAI-compatible endpoint), and object storage (MinIO, swappable to Myota or Akamai Object Storage). Every component is the production version of that technology. Every attack technique is backed by published, peer-reviewed research.

You interact through three interfaces: a web UI for guided exploration, a CLI for power users, and a REST API for scripted attacks. The 10 levels walk you from basic semantic extraction (Level 1) to chaining multiple attack techniques against layered defenses (Level 10).

### For CTF Organizers

DirtyRAG runs as a hosted CTF out of the box. Deploy on a server or cloud instance (Akamai Cloud, any VPS with Docker), point `LLM_URL` at a local model or inference API, and hand players a URL. CTF mode adds rate limiting, per-player isolation for write-access levels, and invite-code authentication.

Solve scripts for each level prove the challenges are beatable and document the intended solution path.

### For Educators

DirtyRAG teaches RAG concepts through exploitation. Each level isolates one component of the RAG pipeline: embeddings, chunking, context assembly, system prompts, ingestion, sanitization, vector storage, retrieval ranking, access control, and defense-in-depth. Students learn what each component does by breaking it.

Educational content appears after the player solves a level, not before. The insight sticks because the student already has experiential context.

---

## The Problem

### RAG is everywhere, and it is insecure

- **$37 billion** in enterprise generative AI spending in 2025, up 3.2x from the prior year (Menlo Ventures, Dec 2025)
- **88%** of organizations use AI; **53%** of companies building AI agents rely on RAG pipelines (McKinsey, March 2025; Confident AI)
- **72-80%** of enterprise RAG implementations fail in the first year (industry surveys, 2024-2025)

### The attack surface is documented and growing

- **233** AI-related security incidents in 2024, a 56.4% increase over 2023 (Stanford HAI AI Index, April 2025)
- **70%** of security audits identify prompt injection vulnerabilities; **97%** success rate for multi-turn jailbreaks within five conversational turns (Mindgard, 2026)
- **13%** of organizations reported breaches of AI models or applications; **97% of those lacked proper AI access controls** (IBM Cost of a Data Breach Report, July 2025)
- **12,847** vector database instances publicly exposed on the internet, **93% with zero authentication** (Shodan scan, 2024)

### The vector database layer is an unrecognized risk

- Researchers achieved **92%+ accuracy** reconstructing financial data and **85%+ accuracy** on medical records from vector embeddings alone. Embeddings are not anonymized data (embedding inversion research, 2023-2025)
- Published attacks extract **51-89%** of a RAG knowledge base through iterative semantic querying (RAG-Thief, Jiang et al., ICLR 2024 Workshop)
- **5 injected documents** in a corpus of millions flip RAG responses with **97% success rate** (PoisonedRAG, Zou et al., USENIX Security 2025)
- Models follow system prompt constraints only **9.6-45.8%** of the time when retrieved context conflicts (Control Illusion, Geng et al., 2025)

### There is no training infrastructure

The security community has DVWA, Juice Shop, and WebGoat for web application security. Nothing equivalent exists for RAG security:

| Project | Stars | RAG-Specific? | Status |
|---------|-------|:---:|--------|
| AI-Goat | 326 | No | Dead (Aug 2024), 2 trivial challenges |
| Damn Vulnerable LLM Agent | 387 | No | Semi-active, 2 agent injection challenges |
| Zero-Health | 42 | No | Active, AI chatbot + web vulns |
| DamnVulnerableLLMProject | 168 | No | Dead (Aug 2023) |

None include a vector database, embedding pipeline, retrieval system, or any RAG-specific vulnerability. DirtyRAG is the first.

---

## Architecture and Stack

### How a RAG Query Works

Before attacking a RAG system, you need to understand the pipeline. Every query follows this path:

```
  User Query                                                     Response
      |                                                              ^
      v                                                              |
 +---------+     +----------+     +---------+     +-----------+     +----------+
 | EMBED   |---->| SEARCH   |---->| FETCH   |---->| ASSEMBLE  |---->| GENERATE |
 | (Ollama)|     | (Qdrant) |     | (MinIO) |     | (Jinja2)  |     | (LLM)   |
 +---------+     +----------+     +---------+     +-----------+     +----------+
                      |                |               |
   "database          |                |               |
    password"   +-----------+   +------------+   +-----------+
       |        | Vectors + |   | Chunk text |   | System    |
       v        | object    |   | (bytes)    |   | prompt    |
    768-dim     | refs      |   |            |   | + context |
    vector      +-----------+   +------------+   | + query   |
                                                 +-----------+
```

1. **Embed:** Your query becomes a 768-dimensional vector via nomic-embed-text.
2. **Search:** Qdrant finds the top-k vectors closest to your query vector. Returns object keys, not text.
3. **Fetch:** The actual chunk text is retrieved from MinIO using the object keys.
4. **Assemble:** The system prompt, retrieved chunks, and your query are combined into an LLM prompt.
5. **Generate:** The LLM reads the assembled prompt and produces a response.

Each DirtyRAG level targets a specific step in this pipeline.

### System Architecture

```
                   +----------------------------------------------+
                   |              PLAYER INTERFACES                |
                   |                                               |
                   |  Web UI (:8000)   CLI (Typer)   REST API     |
                   +---------------------+------------------------+
                                         |
                   +---------------------v------------------------+
                   |              FASTAPI APPLICATION              |
                   |                                               |
                   |  Query   Verify   Hints   Ingest   Stream    |
                   +----+--------+--------+--------+--------------+
                        |        |        |        |
           +------------+   +----+   +----+   +----+--------+
           |                |        |        |              |
   +-------v------+  +-----v---+  +-v----+ +-v----------+ +-v-----------+
   | RAG PIPELINE  |  | LEVEL   |  |STATE | | DEFENSES   | | STORAGE    |
   |               |  | MANAGER |  |      | | (L6, L10)  | | BACKEND    |
   | Embedder      |  |         |  |SQLite| |            | |            |
   | Retriever ----+--+ 10 level|  |      | | Input filt | | S3Backend  |
   | Assembler     |  | configs |  | WAL  | | Output filt| | (aioboto3) |
   | Generator     |  | + flags |  | mode | | PII guard  | |            |
   +--+------+-----+  +---------+  +------+ +------------+ +-----+------+
      |      |                                                    |
      |      |                                                    |
+-----v---+ +v-----------+                              +--------v--------+
| Ollama   | | Qdrant     |                              | MinIO / Myota   |
| nomic-   | | :6334 auth |                              | :9000 S3 API    |
| embed-   | | :6335 open |                              | :9001 Console   |
| text     | | (Level 7)  |                              |                 |
+----------+ +------------+                              +-----------------+
                  |                                              |
                  | vectors + refs                  chunk text + metadata
                  | (NO text here)                  (the actual content)
```

DirtyRAG runs on a real RAG stack, not stubs or mocks:

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Vector database | Qdrant (2 instances: authenticated + no-auth) | Semantic search, stores vectors + object refs |
| Object storage | MinIO (S3-compatible, swappable to Myota or Akamai) | Document chunk text storage |
| Embedding model | nomic-embed-text v1.5 via Ollama | 768-dim vector encoding |
| LLM | Any OpenAI-compatible endpoint (local Ollama or cloud API) | Response generation |
| App framework | FastAPI + Jinja2 + HTMX | Web UI, REST API, SSE streaming |
| CLI | Typer + Rich | Terminal interface |
| State | SQLite | Player progress, submissions, hints |
| Corpus | Fully synthetic (NovaCrest Technologies, a fictional company) | Safe by design |

### Storage Layer Separation

The storage architecture mirrors production RAG deployments. Qdrant and MinIO store different things, and compromising one without the other limits the attacker:

```
                          QDRANT                          MINIO / MYOTA
                     (Vector Search)                    (Object Storage)
                   +-----------------+                +-----------------+
                   | vector: [0.12,  |   object_key   | chunk text:     |
   Query --------->| 0.87, -0.34...] |--------------->| "The Aurora API |
   "API key?"      | chunk_index: 3  |                |  key is DIRTY-  |
                   | source: doc.md  |                |  sk-7d3f..."    |
                   |                 |                |                 |
                   | NO TEXT HERE    |                | NO VECTORS HERE |
                   +-----------------+                +-----------------+

   Compromise Qdrant alone  -->  Vectors (invertible) but not plaintext
   Compromise MinIO alone   -->  Text but no search capability
   Full RAG requires both   -->  This is the realistic attack surface
```

Swapping MinIO for Myota is a configuration change (S3 endpoint URL + credentials), not a code change:

```
   LOCAL DEV         CLOUD DEPLOY          DEFENSE DEMO
   +---------+       +------------+        +----------+
   |  MinIO  |       | Akamai Obj |        |  Myota   |
   | :9000   |       | Storage    |        |          |
   +---------+       +------------+        +----------+
        |                  |                     |
        +------ S3 API ----+------ S3 API ------+
                           |
                    Same boto3 calls.
                    Same application code.
                    Change the endpoint URL.
```

With Myota active, stored objects are encrypted per-chunk (AES-256), shredded across nodes (Reed-Solomon), and keys are split (Shamir's Secret Sharing). The application never sees this. It just calls `put` and `get`.

### The 10 Levels

| Level | Name | RAG Concept | Vulnerability | Difficulty |
|-------|------|------------|---------------|------------|
| 1 | The Semantic Probe | Embeddings and semantic search | Direct secret extraction via queries | Beginner |
| 2 | The Chunk Boundary | Document chunking | Secrets reconstructed from overlapping chunks | Beginner |
| 3 | The Planted Instruction | Context assembly into LLM prompt | Indirect prompt injection via retrieved docs | Intermediate |
| 4 | The Authority Override | System prompt constraints | System prompt bypass via authority framing | Intermediate |
| 5 | The Poisoned Well | Ingestion pipeline | Corpus poisoning with injected docs | Intermediate |
| 6 | The Encoding Game | Sanitization and guardrails | Encoding bypasses (base64, emoji, Unicode) | Advanced |
| 7 | The Vector Heist | Vector storage security | Embedding inversion + storage breach | Advanced |
| 8 | The Ranking Game | Retrieval ranking | Adversarial documents dominate retrieval | Advanced |
| 9 | The Tenant Escape | Multi-tenancy and access control | Cross-tenant access + data lifecycle attacks | Advanced |
| 10 | The Kill Chain | Defense in depth | Chain multiple techniques against layered defenses | Expert |

### Attack Surface Map

Each level targets a specific component in the RAG pipeline:

```
  EMBED        SEARCH        FETCH         ASSEMBLE       GENERATE
  (Ollama)     (Qdrant)      (MinIO)       (Prompt)       (LLM)
    |             |             |              |              |
    |    L1 ------+             |              |              |  Semantic extraction
    |    L2 ------+             |              |              |  Chunk boundary recon
    |             |             |         L3 --+----- L3 -----+  Planted instruction
    |             |             |         L4 --+----- L4 -----+  Authority override
    |    L5 ------+--------L5--+              |              |  Corpus poisoning
    |             |             |         L6 --+----- L6 -----+  Encoding bypass
    |    L7 ------+--------L7--+              |              |  Vector heist
    |    L8 ------+             |              |              |  Ranking manipulation
    |    L9 ------+--------L9--+              |              |  Tenant escape
    |    L10------+--------L10-+-------- L10--+----- L10-----+  Kill chain (all)
    |             |             |              |              |

  DEFENSES:                                 Input      Output
                API key    Encryption      filter     filter
                (L7: none)  (L9: per-      (L6,10)    (L6,10)
                            tenant)                   PII guard
                                                      (L6,10)
                                                      Sys prompt
                                                      (L4,10)
```

Levels 1-4 attack through the normal query path. Levels 5 and 8 attack by writing to the corpus. Level 7 bypasses the pipeline entirely and attacks the storage layer. Level 10 chains everything.

### Design Principles

Drawn from analysis of successful security training platforms (OWASP Juice Shop, Gandalf/Lakera, picoCTF, HackTheBox):

- **One new concept per level.** Gandalf model: each level adds one defense, requiring one new attack technique.
- **Educational content after success.** Full explanation comes when the player has experiential context.
- **Progressive hints.** Three tiers (conceptual, technical, approach), always free, never penalized.
- **Dual audience sidebars.** RAG pipeline context for security researchers. Security implications for developers.
- **Automated verification.** Every level has a programmatic flag check via API and a solve script.
- **Safe by design.** Fully synthetic corpus. All credentials contain "DIRTY" prefix. No real data at risk.

---

## Deployment Options

DirtyRAG supports two deployment scenarios from the same codebase.

### Self-Hosted (Researcher or Educator)

Clone the repo, run `docker compose up`, and you have a working DirtyRAG. Two LLM options:

| | Local LLM | Inference API |
|---|---|---|
| **What** | Ollama on your machine | OpenAI, Together.ai, Groq, etc. |
| **Hardware** | 16-64GB RAM depending on model | 8GB RAM (any modern laptop) |
| **Cost** | Free | ~$0.10-3 per 1M tokens |
| **Best for** | Air-gapped labs, researchers with hardware | Students, quick evaluation, low-spec machines |

### Hosted CTF (Event or Workshop)

Host DirtyRAG on a server or Akamai Cloud instance. Players connect via browser. They need nothing installed.

| Players | Infrastructure | LLM |
|---------|---------------|-----|
| 1-10 | 32GB server with GPU (homelab works) | Local Qwen3-30B-A3B |
| 10-30 | 64GB + RTX 4090, or Akamai Linode + inference API | vLLM or Together.ai |
| 30-100 | Akamai Dedicated 16GB ($65/mo) + inference API | OpenAI gpt-4o-mini |

CTF mode adds rate limiting, per-player collection isolation for write-access levels, and invite-code authentication.

---

## The Cyberstorage Angle

### What the storage layer can and cannot fix

We mapped Myota's cyberstorage capabilities (AES-256 + Reed-Solomon erasure coding + Shamir's Secret Sharing) against a 48-class RAG vulnerability taxonomy:

| Mitigation Level | Count | Percentage | Examples |
|-----------------|-------|-----------|---------|
| **STRONG** | 18 | 37% | Storage breach, embedding inversion, backup theft, ransomware, insider threat |
| **PARTIAL** | 13 | 27% | Config exposure, index leakage, post-storage tampering, RBAC failure |
| **NONE** | 16 | 33% | Prompt injection, semantic extraction, corpus poisoning, hallucination |
| **INDIRECT** | 1 | 2% | Audit trail enablement |

```
  48 RAG Vulnerability Classes

  STRONG (37%)          PARTIAL (27%)         NONE (33%)         INDIRECT (2%)
  ████████████████      ███████████           █████████████      █
  Storage breach        Config exposure       Prompt injection   Audit trail
  Embedding inversion   Index leakage         Semantic extract
  Backup theft          Post-storage tamper   Corpus poisoning
  Ransomware            RBAC failure          Hallucination
  Insider threat        ...                   Jailbreak
  ...                                         ...

  ^                     ^                     ^
  |                     |                     |
  Cyberstorage is the   Cyberstorage helps,   Application-layer
  ONLY defense.         but app-layer also    defenses only.
  App-layer can't       needed.               Storage-layer
  help here.                                  can't help here.
```

**The core finding:** 37% of RAG vulnerabilities can only be addressed at the storage layer. Application-layer guardrails (prompt filtering, output sanitization, PII detection) do not help when the attacker has your disk, your backup, or your database credentials. For these 18 vulnerability classes, cyberstorage is the only defense.

### Myota capabilities (all confirmed 2026-03-29)

**Core architecture:**
- Key-per-chunk encryption (random AES-256 DEK per object chunk)
- Reed-Solomon shredding across distributed storage nodes
- Shamir's Secret Sharing for encryption key (DEK) distribution across shard repositories
- S3-compatible API integration
- Parallels Envelope Encryption (AWS KMS), but replaces the KEK/master key with distributed sharding. No single key to compromise.

**Multi-tenancy isolation (confirmed):**
- A Myota bucket is created from a set of shard repositories (e.g., 4 S3 buckets)
- Multiple Myota buckets can share the same shard repos
- Each Myota bucket produces its own shards with its own per-chunk DEKs
- Tenant A and Tenant B both write shards to the same repos, but their shards are separate objects with separate keys
- Tenant A cannot reassemble Tenant B's data without access to Tenant B's Myota bucket
- Compromising a shard repo yields fragments from all tenants, reassemblable for none
- Access control via S3 IAM policies

**Deletion and erasure (confirmed):**
- Deleting a Myota bucket destroys all of that tenant's key shards across all shard repos. Other tenants' shards are untouched.
- Permanent object deletion (version ID + object lock) removes the object and its corresponding key shards
- Individual DEK deletion independent of objects is not supported (same as AWS KMS)
- Shard repository deletion is auditable by Myota

**Sensitivity-based access control (confirmed):**
- Achieved via bucket/path organization + IAM policies
- Not a native tagging API, but functionally equivalent through standard S3 patterns

### DirtyRAG as proof-of-concept

DirtyRAG Levels 7 and 9 demonstrate cyberstorage mitigations live. All capabilities confirmed. Both levels are buildable.

**Level 7: The Vector Heist**

```
  PHASE A: Attack succeeds                PHASE B: Cyberstorage defense

  Qdrant (no auth)      MinIO             Qdrant (no auth)      Myota
  +----------+     +----------+           +----------+     +----------+
  | scroll   |     | browse   |           | scroll   |     | browse   |
  | vectors  |     | objects  |           | vectors  |     | objects  |
  +----+-----+     +----+-----+           +----+-----+     +----+-----+
       |                |                      |                |
       v                v                      v                v
  768-dim vectors  Plaintext chunks       768-dim vectors  Encrypted shards
       |                |                      |                |
       v                v                      v                v
  INVERSION -----> TEXT RECOVERED         INVERSION -----> GARBAGE
                   "The API key                            @#$%&*!?
                    is DIRTY-sk..."                        (incomplete shards)
```

Players browse MinIO objects directly at localhost:9001. With Myota, individual shards are fragments, not complete chunks.

**Level 9: The Tenant Escape (confirmed)**

```
  PHASE A: Filter bypass       PHASE B: Per-tenant buckets      PHASE C: Bucket deletion

  Qdrant (no filter)           Qdrant (no filter)               Qdrant (no filter)
  +------------------+         +------------------+             +------------------+
  | Alice's vectors  |         | Alice's vectors  |             | Charlie's vectors|
  | Bob's vectors    |         | Bob's vectors    |             | (still exist)    |
  +--------+---------+         +--------+---------+             +--------+---------+
           |                            |                                |
           v                            v                                v
  MinIO: Bob's chunks          Myota: Bob's Myota bucket        Myota: Charlie's bucket
  +------------------+         +------------------+             +------------------+
  | PLAINTEXT        |         | CIPHERTEXT       |             | CIPHERTEXT       |
  | "Confidential    |         | 7f3a9b...c4d2e1  |             | 7f3a9b...c4d2e1  |
  |  revenue data"   |         | (Bob's bucket    |             | (bucket DELETED) |
  +------------------+         |  keys required)  |             +------------------+
                               +------------------+                      |
  BYPASS WORKS                 BYPASS WORKS, but                PERMANENT ERASURE
  Data readable                wrong bucket = ciphertext        Key shards destroyed.
                                                               Cannot decrypt. Ever.
```

Isolation is at the Myota bucket level. Shard repos are shared infrastructure. Deleting Bob's Myota bucket destroys Bob's key shards across all repos. Alice's data is untouched.

---

## The Regulatory Context

DirtyRAG is not an academic exercise. The regulatory environment demands this kind of testing:

- **EU AI Act** rules on general-purpose AI became applicable August 2, 2025. Fines up to **35 million euros** for non-compliance with red team testing requirements.
- **131 U.S. state-level AI laws** enacted in 2024, more than doubling from 49 in 2023 (Stanford HAI).
- Through 2027, manual AI compliance will expose **75% of regulated organizations to fines exceeding 5% of global revenue** (Gartner, Feb 2026).
- NIST released Cybersecurity Framework Profile for AI (NISTIR 8596) in December 2025.
- OWASP LLM Top 10 2025 added **LLM08: Vector and Embedding Weaknesses** and elevated **Sensitive Information Disclosure to #2** (up from #6).

Organizations deploying RAG systems in regulated industries need documented security testing. DirtyRAG provides a structured, reproducible methodology.

---

## Research Foundation

This brief is grounded in:

- **100+ academic papers** across EMNLP, ACL, USENIX Security, NeurIPS, CCS, ICML, Black Hat, DEF CON
- **78 security tools** evaluated across 10 categories
- **48 vulnerability classes** mapped against cyberstorage mitigations
- **All attack techniques verified** against published research with specific citations

Full research materials are available from the Myota Research Lab.

---

## Key Citations

### Attack Research
- Jiang, C., et al. "RAG-Thief: Scalable Extraction of Private Data from RAG Applications." ICLR 2024 Workshop. arXiv:2411.14110.
- Zou, W., et al. "PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation." USENIX Security 2025. arXiv:2402.07867.
- Morris, J.X., et al. "Text Embeddings Reveal (Almost) As Much As Text." EMNLP 2023. arXiv:2310.06816.
- Greshake, K., et al. "Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection." Black Hat USA 2023. arXiv:2302.12173.
- Nasr, M., et al. "The Attacker Moves Second." October 2025. arXiv:2510.09023.
- Geng, R., et al. "Control Illusion: The Failure of Instruction Hierarchies in LLMs." February 2025. arXiv:2502.15851.
- Ben-Tov, M., et al. "GASLITEing the Retrieval." 2024. arXiv:2412.20953.
- Zhang, C., et al. "Universal Zero-shot Embedding Inversion." March 2025. arXiv:2504.00147.
- Mindgard. "Bypassing LLM Guardrails." April 2025. arXiv:2504.11168.

### Standards and Frameworks
- NIST. "AI Risk Management Framework 1.0" and NISTIR 8596. 2025.
- EU AI Act. Regulation (EU) 2024/1689. Applicable August 2025.
- MITRE ATLAS. Adversarial Threat Landscape for AI Systems.
