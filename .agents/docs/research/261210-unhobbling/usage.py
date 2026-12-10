#!/usr/bin/env python3
"""Regenerate the usage counts in ../261210-unhobbling.md.

Reads ~/.claude/projects transcripts modified in the last N days (default 60) and prints:
  1. unique subagent dispatches by subagent_type (deduplicated by tool_use id)
  2. per skill: transcripts that invoked it, and per reference file: transcripts that read it
  3. what fsd leads dispatched after reading fsd/references/closeout.md

"Use" excludes transcripts from this harness's own repo, /private/tmp scratch projects and eval runs, because developing the harness reads the same files and dispatches the same roles. Pass --all to include them.

Usage: python3 usage.py [--days N] [--all]
"""
import collections, glob, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
ROOT = os.path.expanduser('~/.claude/projects')

days = int(sys.argv[sys.argv.index('--days') + 1]) if '--days' in sys.argv else 60
include_all = '--all' in sys.argv
cut = time.time() - days * 86400

skills_dir = os.path.join(REPO, 'plugin', 'skills')
refs = sorted(
    os.path.relpath(p, skills_dir)
    for p in glob.glob(skills_dir + '/**/*.md', recursive=True)
    if os.path.basename(p) != 'SKILL.md'
)
skills = sorted({r.split('/')[0] for r in refs})
cmd_re = re.compile(r'<command-name>/kein:([\w-]+)')


def excluded(proj):
    return not include_all and ('kein-harness' in proj or proj.startswith('-private-tmp') or 'eval' in proj.lower())


def blocks(line):
    try:
        d = json.loads(line)
    except Exception:
        return []
    c = (d.get('message') or {}).get('content')
    if isinstance(c, str):
        return [{'type': 'text', 'text': c}]
    return [b for b in c or [] if isinstance(b, dict)]


dispatch = {}
invoked = collections.defaultdict(set)
reads = collections.defaultdict(set)
after_closeout = collections.Counter()
closeout_sessions = closeout_silent = 0

for path in glob.glob(ROOT + '/**/*.jsonl', recursive=True):
    if os.path.getmtime(path) < cut:
        continue
    proj = path[len(ROOT) + 1:].split('/')[0]
    if excluded(proj):
        continue
    is_main = path.count('/') == ROOT.count('/') + 2
    closeout_read = False
    seen_after = set()
    with open(path, errors='replace') as f:
        for line in f:
            if 'skills/' not in line and 'kein:' not in line and 'subagent_type' not in line:
                continue
            for b in blocks(line):
                if b.get('type') == 'text':
                    for m in cmd_re.finditer(b.get('text', '')):
                        invoked[m.group(1)].add(path)
                    continue
                if b.get('type') != 'tool_use':
                    continue
                name, inp = b.get('name'), b.get('input') or {}
                if name in ('Agent', 'Task') and inp.get('subagent_type'):
                    dispatch.setdefault(b.get('id'), inp['subagent_type'])
                    if closeout_read:
                        seen_after.add(inp['subagent_type'])
                if name == 'Skill':
                    invoked[str(inp.get('skill', '')).split(':')[-1]].add(path)
                if name in ('Read', 'Bash', 'Grep'):
                    blob = json.dumps(inp)
                    for r in refs:
                        if 'skills/' + r in blob:
                            reads[r].add(path)
                    if is_main and name in ('Read', 'Bash') and 'fsd/references/closeout.md' in blob:
                        closeout_read = True
    if is_main and closeout_read:
        closeout_sessions += 1
        closeout_silent += not seen_after
        after_closeout.update(seen_after)

print(f'# window: {days} days, scope: {"all" if include_all else "use only"}\n')
print(f'## 1. unique dispatches: {len(dispatch)}')
for k, v in collections.Counter(dispatch.values()).most_common():
    print(f'{v:6d} {k}')
print('\n## 2. skill invocations (transcripts) and reference reads (transcripts)')
for s in skills:
    print(f'{s}: invoked in {len(invoked[s])}')
    for r in refs:
        if r.split('/')[0] == s:
            print(f'    {len(reads[r]):5d}  {r}')
print(f'\n## 3. main transcripts that read fsd closeout.md: {closeout_sessions}, no dispatch after: {closeout_silent}')
for k, v in after_closeout.most_common():
    print(f'{v:6d} {k}')
