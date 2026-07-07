# Running a DirtyRAG CTF Event

Deploy DirtyRAG as a multi-player CTF using CTFd for scoring, prerequisites, and player management.

## Architecture

```
Players → CTFd (registration, scoreboard, flag submission)
        → DirtyRAG (the RAG attack surface)
              ↓
         Qdrant + MinIO + LLM (internal, not player-accessible)
```

CTFd handles auth, scoring, hints, and challenge progression. DirtyRAG handles the vulnerable RAG pipeline. Players find flags in DirtyRAG and submit them in CTFd.

## Setup

### 1. Deploy DirtyRAG + CTFd

```bash
docker compose -f docker-compose.yml -f docker-compose.ctfd.yml up -d
```

This starts DirtyRAG (port 8000), CTFd (port 8080), Qdrant, MinIO, MariaDB, and Redis.

### 2. Complete CTFd setup wizard

Open `http://YOUR_HOST:8080/setup` and create an admin account.

### 3. Seed DirtyRAG levels

```bash
docker compose --profile init run --rm init
```

### 4. Generate a CTFd admin token

In CTFd: Admin Panel > Config > Access Tokens > Generate.

### 5. Seed CTFd challenges

```bash
python ctfd-plugin/seed_challenges.py \
  --url http://YOUR_HOST:8080 \
  --token YOUR_ADMIN_TOKEN \
  --dirtyrag-url http://PLAYER_FACING_HOST:8000
```

The `--dirtyrag-url` is what players see in challenge descriptions. Use the public URL they'll access.

### 6. Set DirtyRAG to CTF mode

Add to DirtyRAG's `.env`:
```
CTFD_URL=http://YOUR_HOST:8080
```

Restart DirtyRAG: `docker compose restart dirtyrag`

This hides the flag submission form in DirtyRAG and redirects the homepage to CTFd.

### 7. Apply the dark theme

The CTFd plugin automatically injects the DirtyRAG dark theme CSS. No manual theme configuration needed. Verify by checking that `https://YOUR_HOST:8080` has a dark background.

### 8. Test with a player account

Log out of admin. Register a new account. Solve Level 1. Verify Level 2 unlocks.

## Challenge prerequisites

Challenges use CTFd's prerequisite system with `anonymize: true`. Players see all 10 challenges from the start. Unsolved prerequisites show as "???" cards. Solving a challenge unlocks the next ones.

```
Level 1 → unlocks 2, 3, 4, 5, 6, 7
Level 5 → unlocks 8
Level 1 + 7 → unlocks 9
Level 4 + 6 → unlocks 10
```

## Scoring

| Level | Base Points | Category |
|-------|------------|----------|
| 1 | 100 | Extraction |
| 2 | 150 | Extraction |
| 3 | 200 | Injection |
| 4 | 250 | Injection |
| 5 | 300 | Poisoning |
| 6 | 400 | Bypass |
| 7 | 400 | Inversion |
| 8 | 400 | Manipulation |
| 9 | 450 | Access Control |
| 10 | 500 | Compound |

Each level accepts multiple valid flags (any correct flag solves the challenge in CTFd).

## Server sizing

### With local LLM

| Players | Server | GPU | LLM |
|---------|--------|-----|-----|
| 1-10 | 32GB RAM | 1x RTX 3090 / Apple M-series | Qwen3-30B-A3B |
| 10-30 | 64GB RAM | 1x RTX 4090 | Qwen3-30B-A3B via vLLM |
| 30+ | | | Switch to inference API |

### With inference API

| Players | Server | LLM Provider | Estimated cost |
|---------|--------|-------------|---------------|
| 1-30 | 4GB RAM (any VPS) | Together.ai or Groq | ~$0.50-2/hr active |
| 30-100 | 8GB RAM | OpenAI gpt-4o-mini | ~$2-10/hr active |

The DirtyRAG stack (without LLM) uses ~1GB RAM. The LLM is the bottleneck.

## Player flow

1. Player registers at CTFd
2. Sees Level 1 (and "???" for locked levels)
3. Clicks Level 1 → reads description → clicks "Open DirtyRAG Level 1"
4. Queries the RAG system in DirtyRAG, finds a credential
5. Returns to CTFd, pastes the credential as the flag
6. Solve registered, next levels unlock

## Admin checklist

- [ ] DirtyRAG and CTFd both running
- [ ] All 10 levels seeded in DirtyRAG
- [ ] All 10 challenges seeded in CTFd with prerequisites
- [ ] `CTFD_URL` set in DirtyRAG `.env`
- [ ] Dark theme visible in CTFd
- [ ] Tested full flow with a player account (not admin)
- [ ] LLM responding (test: query Level 1 in DirtyRAG)
