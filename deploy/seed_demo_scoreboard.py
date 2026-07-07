#!/usr/bin/env python3
"""Seed the live CTFd scoreboard with plausible-looking demo activity.

Demo instance only — the seeded accounts exist to make an empty scoreboard
look like a real event in progress when walking prospects through the UI.

Run this on the EC2 host that runs the `dirtyrag-ctfd-db` container, since
the DB is not port-exposed. API calls go to the public URL; submission and
hint-unlock timestamps are backdated via `docker exec` against MariaDB.

    python seed_demo_scoreboard.py seed --token <CTFD_API_TOKEN>
    python seed_demo_scoreboard.py purge --token <CTFD_API_TOKEN>

All seeded users are tagged three ways so purge is safe and reversible:
  - email pattern:       demo+<handle>@demo.local
  - affiliation field:   "demo-seed"
  - website field:       "https://demo-seed.internal"
"""

import argparse
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests


SENTINEL_EMAIL_DOMAIN = "demo.local"
SENTINEL_AFFILIATION = "demo-seed"
SENTINEL_WEBSITE = "https://demo-seed.internal"
STATE_FILE = Path(__file__).parent / ".seed_demo_state.json"


HANDLE_PARTS_A = [
    "null", "byte", "seg", "heap", "stack", "kernel", "shell", "ghost", "void",
    "flux", "quantum", "neon", "crypto", "packet", "nibble", "cipher", "entropy",
    "axiom", "vector", "prism", "helix", "orbit", "zero", "root", "binary",
    "raster", "delta", "sigma", "omega", "prime", "nova", "pulse", "glitch",
    "neural", "lambda", "vertex", "shard", "bitmap", "overflow", "rogue", "static",
    "dynamic", "async", "atomic", "mutex", "fork", "pipe", "socket", "daemon",
    "proxy", "opaque", "halt", "trap", "panic", "boot", "init", "exec",
    "crash", "dump", "trace", "probe", "scope", "shadow", "phantom", "wraith",
]

HANDLE_PARTS_B = [
    "deref", "flip", "fault", "crash", "corp", "ops", "labs", "crew", "team",
    "squad", "pack", "collective", "syndicate", "union", "guild", "club",
    "raiders", "hunters", "sentinels", "wardens", "runners", "stalkers",
    "kernel", "root", "net", "heap", "stack", "trace", "break", "point",
    "echo", "reply", "chain", "link", "node", "edge", "gate", "bridge",
    "overflow", "underflow", "bypass", "leak", "probe", "scan",
]

# Solve probability per level — power-law, most teams clear early levels,
# fewer clear the compound/expert ones. Level 1 especially high since it's
# the visible "entry" challenge.
SOLVE_PROB = {
    1: 0.85,
    2: 0.60,
    3: 0.50,
    4: 0.40,
    5: 0.32,
    6: 0.22,
    7: 0.18,
    8: 0.12,
    9: 0.08,
    10: 0.05,
}

# Fraction of solvers who unlocked each hint before their solve.
# Lower levels: fewer hint users (easier). Higher levels: more.
HINT_UNLOCK_PROB = {
    1: 0.15, 2: 0.25, 3: 0.30, 4: 0.35, 5: 0.40,
    6: 0.50, 7: 0.55, 8: 0.55, 9: 0.60, 10: 0.65,
}


def log(msg):
    print(msg, flush=True)


class CTFdClient:
    def __init__(self, base_url, token):
        self.base = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
        })

    def _req(self, method, path, **kwargs):
        url = f"{self.base}{path}"
        resp = self.session.request(method, url, timeout=30, **kwargs)
        if not resp.ok:
            log(f"  API {method} {path} -> {resp.status_code}: {resp.text[:200]}")
        return resp

    def get_challenges(self):
        resp = self._req("GET", "/api/v1/challenges?view=admin")
        resp.raise_for_status()
        return resp.json()["data"]

    def get_hints_for_challenge(self, challenge_id):
        resp = self._req("GET", f"/api/v1/challenges/{challenge_id}/hints")
        if not resp.ok:
            return []
        return resp.json().get("data", [])

    def get_flags_for_challenge(self, challenge_id):
        resp = self._req("GET", f"/api/v1/challenges/{challenge_id}/flags")
        if not resp.ok:
            return []
        return resp.json().get("data", [])

    def create_user(self, name, email, password):
        payload = {
            "name": name,
            "email": email,
            "password": password,
            "type": "user",
            "verified": True,
            "hidden": False,
            "banned": False,
            "affiliation": SENTINEL_AFFILIATION,
            "website": SENTINEL_WEBSITE,
        }
        return self._req("POST", "/api/v1/users", json=payload)

    def list_demo_users(self):
        users = []
        page = 1
        while True:
            resp = self._req(
                "GET",
                f"/api/v1/users?affiliation={SENTINEL_AFFILIATION}&page={page}",
            )
            if not resp.ok:
                break
            data = resp.json()
            batch = data.get("data", [])
            users.extend(batch)
            meta = data.get("meta", {}).get("pagination", {})
            if not meta or page >= meta.get("pages", 1):
                break
            page += 1
        return users

    def delete_user(self, user_id):
        return self._req("DELETE", f"/api/v1/users/{user_id}")


def generate_handles(count, seed=None):
    rng = random.Random(seed)
    seen = set()
    out = []
    attempts = 0
    while len(out) < count and attempts < count * 20:
        attempts += 1
        a = rng.choice(HANDLE_PARTS_A)
        b = rng.choice(HANDLE_PARTS_B)
        style = rng.random()
        if style < 0.35:
            handle = f"{a}_{b}"
        elif style < 0.60:
            handle = f"{a}{b}"
        elif style < 0.80:
            handle = f"{a}-{b}{rng.randint(1, 99)}"
        elif style < 0.92:
            handle = f"0x{a}{rng.randint(0, 255):02x}"
        else:
            handle = f"{a}{rng.randint(10, 9999)}"
        if handle in seen:
            continue
        seen.add(handle)
        out.append(handle)
    return out


def plan_solves(challenges, users, days, rng):
    """Build a per-user ordered solve plan, respecting prerequisites.

    Returns list of dicts: {user_id, challenge_id, flag, ts, hint_unlocks: [(hint_id, ts)]}
    """
    chal_by_num = {}
    for c in challenges:
        num = _level_num(c["name"])
        if num:
            chal_by_num[num] = c

    if not chal_by_num:
        log("ERROR: no challenges found matching 'Level N:' pattern")
        sys.exit(1)

    prereqs = {
        1: [], 2: [1], 3: [1], 4: [1], 5: [1], 6: [1], 7: [1],
        8: [5], 9: [1, 7], 10: [4, 6],
    }

    now = datetime.now(timezone.utc)
    window_start = now - timedelta(days=days)

    solves = []

    for user in users:
        user_solved = set()
        per_user_solves = []

        for lvl in range(1, 11):
            if lvl not in chal_by_num:
                continue
            if not all(p in user_solved for p in prereqs[lvl]):
                continue
            if rng.random() > SOLVE_PROB[lvl]:
                break  # once a team bounces, they tend not to come back to harder levels
            user_solved.add(lvl)
            per_user_solves.append(lvl)

        if not per_user_solves:
            continue

        # Pick a start-time for this user biased toward recent days (beta
        # distribution weights recency — demos look fresh).
        bias = rng.betavariate(2, 1.5)
        user_start = window_start + timedelta(seconds=bias * days * 86400)

        # Each solve takes between a few minutes and several hours;
        # later levels take longer.
        t = user_start
        for lvl in per_user_solves:
            # time-to-solve in seconds
            base = 60 * (5 + lvl * 8)  # 5min for L1, ~85min for L10
            jitter = rng.lognormvariate(0, 0.6)
            delta = int(base * jitter)
            t = t + timedelta(seconds=delta)
            if t > now:
                break

            chal = chal_by_num[lvl]
            flag_text = chal["_flag"]
            hint_unlocks = []
            for hint in chal.get("_hints", []):
                if rng.random() < HINT_UNLOCK_PROB[lvl]:
                    # hint unlocked some time before the solve
                    hint_ts = t - timedelta(seconds=rng.randint(60, max(120, delta // 2)))
                    if hint_ts < user_start:
                        hint_ts = user_start
                    hint_unlocks.append((hint["id"], hint_ts))

            solves.append({
                "user_id": user["id"],
                "challenge_id": chal["id"],
                "flag": flag_text,
                "ts": t,
                "hint_unlocks": hint_unlocks,
            })

    # Ensure first-blood staircase: for each level, the earliest solve is
    # nudged earlier so the scoreboard has nice first-solve times, not
    # everyone bunched up on day 6.
    by_level = {}
    for s in solves:
        by_level.setdefault(s["challenge_id"], []).append(s)
    for cid, lst in by_level.items():
        lst.sort(key=lambda s: s["ts"])
        if len(lst) > 0:
            # stretch the top-5 earlier for a visible first-blood
            for i in range(min(5, len(lst))):
                stretch = (5 - i) * rng.randint(1800, 7200)
                lst[i]["ts"] -= timedelta(seconds=stretch)
                if lst[i]["ts"] < window_start:
                    lst[i]["ts"] = window_start + timedelta(seconds=rng.randint(60, 3600))

    return solves


def _level_num(name):
    # "Level 7: The Vector Heist" -> 7
    try:
        first = name.split(":")[0].strip()
        return int(first.replace("Level", "").strip())
    except Exception:
        return None


def docker_mariadb_exec(container, sql):
    """Run SQL inside the MariaDB container. Returns (ok, stdout, stderr)."""
    cmd = [
        "docker", "exec", "-i", container,
        "mariadb", "-u", "ctfd", "-pctfd", "ctfd",
        "-e", sql,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0, result.stdout, result.stderr


def docker_mariadb_bulk(container, sql_script):
    """Pipe a multi-statement SQL script into mariadb over stdin."""
    cmd = [
        "docker", "exec", "-i", container,
        "mariadb", "-u", "ctfd", "-pctfd", "ctfd",
    ]
    result = subprocess.run(cmd, input=sql_script, capture_output=True, text=True)
    return result.returncode == 0, result.stdout, result.stderr


def sql_escape(s):
    return s.replace("\\", "\\\\").replace("'", "\\'")


def cmd_seed(args):
    client = CTFdClient(args.url, args.token)

    log(f"Fetching challenges from {args.url} ...")
    challenges = client.get_challenges()
    log(f"  found {len(challenges)} challenges")

    # Attach one valid flag and hint metadata per challenge
    for c in challenges:
        flags = client.get_flags_for_challenge(c["id"])
        if not flags:
            log(f"  WARN: no flags on {c['name']} — skipping this challenge")
            c["_flag"] = None
            c["_hints"] = []
            continue
        c["_flag"] = flags[0]["content"]
        c["_hints"] = client.get_hints_for_challenge(c["id"])

    challenges = [c for c in challenges if c.get("_flag")]
    if not challenges:
        log("ERROR: no usable challenges (none have flags)")
        sys.exit(1)

    rng = random.Random(args.seed)

    log(f"Generating {args.count} demo user handles ...")
    handles = generate_handles(args.count, seed=args.seed)

    if args.dry_run:
        # Synthetic IDs — we don't create any users in dry-run
        created_users = [{"id": i + 1, "name": h, "email": f"demo+{h}@{SENTINEL_EMAIL_DOMAIN}"}
                         for i, h in enumerate(handles)]
    else:
        created_users = []
        for handle in handles:
            email = f"demo+{handle}@{SENTINEL_EMAIL_DOMAIN}"
            # random but recoverable password (not for login — demo accounts only)
            pw = f"demo-{rng.randint(10**9, 10**10 - 1)}"
            resp = client.create_user(handle, email, pw)
            if not resp.ok:
                log(f"  skip {handle}: {resp.status_code}")
                continue
            data = resp.json()["data"]
            created_users.append({"id": data["id"], "name": handle, "email": email})
        log(f"  created {len(created_users)} users")
        if not created_users:
            log("ERROR: no users created; aborting")
            sys.exit(1)

    log(f"Planning solves over the last {args.days} days ...")
    solves = plan_solves(challenges, created_users, args.days, rng)
    total_hints = sum(len(s["hint_unlocks"]) for s in solves)
    log(f"  planned {len(solves)} solves, {total_hints} hint unlocks")

    if args.dry_run:
        log("Dry-run: not inserting into DB. Sample plan:")
        for s in solves[:10]:
            log(f"  user={s['user_id']} chal={s['challenge_id']} ts={s['ts'].isoformat()}")
        return

    log("Inserting submissions + hint unlocks into MariaDB via docker exec ...")
    sql_stmts = ["SET autocommit=0;", "START TRANSACTION;"]

    for s in solves:
        ts = s["ts"].strftime("%Y-%m-%d %H:%M:%S")
        flag = sql_escape(s["flag"])
        ip = f"10.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
        sql_stmts.append(
            "INSERT INTO submissions (challenge_id, user_id, team_id, ip, provided, type, date) "
            f"VALUES ({s['challenge_id']}, {s['user_id']}, NULL, '{ip}', '{flag}', 'correct', '{ts}');"
        )
        for (hint_id, hint_ts) in s["hint_unlocks"]:
            hts = hint_ts.strftime("%Y-%m-%d %H:%M:%S")
            sql_stmts.append(
                "INSERT INTO unlocks (user_id, team_id, target, type, date) "
                f"VALUES ({s['user_id']}, NULL, {hint_id}, 'hints', '{hts}');"
            )

    # CTFd uses joined-table inheritance: `solves` is a child of `submissions`
    # keyed by id. After submissions are in, mirror correct-type rows into solves.
    sql_stmts.append(
        "INSERT IGNORE INTO solves (id, challenge_id, user_id, team_id) "
        "SELECT s.id, s.challenge_id, s.user_id, s.team_id "
        "FROM submissions s JOIN users u ON s.user_id=u.id "
        f"WHERE s.type='correct' AND u.affiliation='{SENTINEL_AFFILIATION}';"
    )
    sql_stmts.append("COMMIT;")
    sql_script = "\n".join(sql_stmts)

    ok, out, err = docker_mariadb_bulk(args.db_container, sql_script)
    if not ok:
        log(f"  DB bulk insert FAILED: {err}")
        sys.exit(1)
    log("  DB bulk insert OK")

    # CTFd caches scoreboard in Redis. Flush so changes appear immediately.
    try:
        subprocess.run(["docker", "exec", "dirtyrag-ctfd-cache", "redis-cli", "FLUSHALL"],
                       capture_output=True, check=False)
        log("  flushed CTFd Redis cache")
    except Exception as e:
        log(f"  WARN: cache flush failed ({e}); scoreboard may lag")

    # Persist minimal state so purge can undo without relying solely on email/affiliation
    STATE_FILE.write_text(json.dumps({
        "users": created_users,
        "seeded_at": datetime.now(timezone.utc).isoformat(),
        "solve_count": len(solves),
        "hint_unlock_count": total_hints,
    }, indent=2))
    log(f"  wrote state to {STATE_FILE}")
    log("\nDone. Visit the scoreboard to verify.")


def cmd_purge(args):
    client = CTFdClient(args.url, args.token)
    log("Fetching demo users by affiliation tag ...")
    users = client.list_demo_users()
    log(f"  found {len(users)} demo users")

    if not users:
        log("Nothing to purge.")
        return

    if not args.yes:
        log("Add --yes to actually delete these users.")
        for u in users[:10]:
            log(f"  would delete id={u['id']} name={u['name']} email={u.get('email')}")
        if len(users) > 10:
            log(f"  ... and {len(users) - 10} more")
        return

    deleted = 0
    for u in users:
        resp = client.delete_user(u["id"])
        if resp.ok:
            deleted += 1
    log(f"  deleted {deleted} users (submissions + unlocks cascade via FK)")

    if STATE_FILE.exists():
        STATE_FILE.unlink()
        log(f"  removed {STATE_FILE}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--url", default=os.environ.get("CTFD_URL", "https://aws.ctf.example.com"))
    common.add_argument("--token", default=os.environ.get("CTFD_TOKEN"), required=False,
                        help="CTFd admin API token (or set CTFD_TOKEN env var)")
    common.add_argument("--db-container", default="dirtyrag-ctfd-db",
                        help="Name of the running MariaDB container")

    p_seed = sub.add_parser("seed", parents=[common], help="Seed demo users, solves, and hint unlocks")
    p_seed.add_argument("--count", type=int, default=60)
    p_seed.add_argument("--days", type=int, default=7)
    p_seed.add_argument("--seed", type=int, default=None, help="RNG seed for reproducible runs")
    p_seed.add_argument("--dry-run", action="store_true")
    p_seed.set_defaults(func=cmd_seed)

    p_purge = sub.add_parser("purge", parents=[common], help="Remove all seeded demo users")
    p_purge.add_argument("--yes", action="store_true", help="Actually delete (default is dry-run)")
    p_purge.set_defaults(func=cmd_purge)

    args = parser.parse_args()
    if not args.token:
        log("ERROR: --token or CTFD_TOKEN env var is required")
        sys.exit(2)
    args.func(args)


if __name__ == "__main__":
    main()
