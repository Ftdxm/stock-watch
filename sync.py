#!/usr/bin/env python3
"""Sync Stock Watch to GitHub. Reads config from config.json."""

import json, subprocess, sys
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).parent
CONFIG = BASE / 'config.json'

cfg = json.loads(CONFIG.read_text())
user = cfg.get('user', {})
gh = cfg.get('github', {})
GIT_NAME = user.get('name', '')
GIT_EMAIL = user.get('email', '')
GH_USER = gh.get('username', '')
GH_REPO = gh.get('repo', 'stock-watch')

if not GIT_NAME or not GIT_EMAIL:
    print("⚠️  Set your name and email in config.json:")
    print('   "user": {"name": "your name", "email": "your@email.com"}')
    sys.exit(1)
if not GH_USER:
    print("⚠️  Set your GitHub username in config.json")
    sys.exit(1)

ORIGIN = f'https://github.com/{GH_USER}/{GH_REPO}.git'

def run(cmd, cwd=BASE, silent=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    ok = r.returncode == 0
    if not ok and not silent:
        if r.stderr and 'nothing to commit' not in r.stderr and 'already exists' not in r.stderr:
            print(f'   ⚠️  {r.stderr[:200]}')
    return ok, r.stdout

print(f'📤 Syncing to GitHub: {GH_USER}/{GH_REPO}')

# Init if needed
if not (BASE / '.git').exists():
    print('   Initializing git repo...')
    run(['git', 'init'])
    run(['git', 'checkout', '-b', 'main'])

# Set git identity from config
run(['git', 'config', 'user.name', GIT_NAME])
run(['git', 'config', 'user.email', GIT_EMAIL])

# Set remote
ok, out = run(['git', 'remote', 'get-url', 'origin'], silent=True)
remote = out.strip()
if not remote:
    run(['git', 'remote', 'add', 'origin', ORIGIN])
    print(f'   🔗 Remote set to {ORIGIN}')
elif remote != ORIGIN:
    run(['git', 'remote', 'set-url', 'origin', ORIGIN])
    print(f'   🔗 Remote updated to {ORIGIN}')

# Commit
run(['git', 'add', '-A'])
ok, out = run(['git', 'commit', '-m', f'📊 Update {datetime.now().strftime("%b %d, %Y %H:%M")}'], silent=True)
if 'nothing to commit' in out:
    print('   ✅ No changes to sync')
else:
    print(f'   ✅ Committed')

# Push
print('   ⬆️  Pushing...')
ok, out = run(['git', 'push', '-u', 'origin', 'main'])
if ok:
    print(f'✅ Done: https://github.com/{GH_USER}/{GH_REPO}')
