#!/usr/bin/env python3
"""
StandupScribe - Auto-generate daily standup notes from git history.
Zero dependencies. Pure Python stdlib. Works anywhere.
"""

import subprocess
import sys
import os
import argparse
from datetime import datetime, timedelta
from pathlib import Path


class C:
    RESET   = '\033[0m'
    BOLD    = '\033[1m'
    DIM     = '\033[2m'
    RED     = '\033[91m'
    GREEN   = '\033[92m'
    YELLOW  = '\033[93m'
    BLUE    = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN    = '\033[96m'


def no_color():
    for attr in vars(C):
        if not attr.startswith('_'):
            setattr(C, attr, '')


def git(*args, cwd=None):
    try:
        r = subprocess.run(
            ['git'] + list(args),
            capture_output=True, text=True, cwd=cwd
        )
        return r.stdout.strip() if r.returncode == 0 else ''
    except FileNotFoundError:
        return ''


def get_commits(repo: Path, since: str, author: str | None = None) -> list[dict]:
    fmt = '%H\x1f%s\x1f%ai\x1f%an\x1f%ae'
    raw = git('log', '--no-merges', f'--since={since}', f'--format={fmt}', cwd=repo)
    commits = []
    for line in raw.splitlines():
        if not line:
            continue
        parts = line.split('\x1f')
        if len(parts) < 5:
            continue
        c = {
            'hash':    parts[0][:7],
            'subject': parts[1],
            'date':    parts[2],
            'name':    parts[3],
            'email':   parts[4],
        }
        if author and author.lower() not in (c['name'] + c['email']).lower():
            continue
        commits.append(c)
    return commits


def clean_subject(s: str) -> str:
    for prefix in ('fix: ', 'feat: ', 'chore: ', 'docs: ', 'refactor: ',
                   'test: ', 'style: ', 'perf: ', 'ci: ', 'build: '):
        if s.lower().startswith(prefix):
            return s[len(prefix):].capitalize()
    return s


def find_repos(root: Path, max_depth: int = 4) -> list[Path]:
    found = []

    def _walk(p: Path, depth: int):
        if depth > max_depth:
            return
        if (p / '.git').is_dir():
            found.append(p)
            return
        try:
            for child in sorted(p.iterdir()):
                if child.is_dir() and not child.name.startswith('.'):
                    _walk(child, depth + 1)
        except PermissionError:
            pass

    _walk(root, 0)
    return found


def render_plain(repo_data: dict[str, list[dict]], days: int) -> str:
    lines = ['WHAT I DID' + (f' (last {days} days)' if days > 1 else ' (yesterday)'), '']
    has_any = False
    for repo, commits in repo_data.items():
        if not commits:
            continue
        has_any = True
        lines.append(f'  [{repo}]')
        for c in commits:
            lines.append(f'    • {clean_subject(c["subject"])}  ({c["hash"]})')
        lines.append('')
    if not has_any:
        lines.append('  • No commits found in this window.')
        lines.append('')
    lines += ['WHAT I\'M DOING TODAY', '  • [your plan here]', '', 'BLOCKERS', '  • None']
    return '\n'.join(lines)


def render_markdown(repo_data: dict[str, list[dict]], days: int) -> str:
    ts = datetime.now().strftime('%Y-%m-%d')
    lines = [f'# Standup — {ts}', '']
    lines += ['## Yesterday' if days == 1 else f'## Last {days} Days', '']
    has_any = False
    for repo, commits in repo_data.items():
        if not commits:
            continue
        has_any = True
        lines.append(f'### `{repo}`')
        for c in commits:
            lines.append(f'- {clean_subject(c["subject"])} ([`{c["hash"]}`])')
        lines.append('')
    if not has_any:
        lines.append('_No commits in this window._\n')
    lines += ['## Today', '- [ ] [your plan here]', '', '## Blockers', '- None']
    return '\n'.join(lines)


def render_slack(repo_data: dict[str, list[dict]], days: int) -> str:
    lines = [':spiral_calendar_pad: *Daily Standup*', '']
    lines.append('*Yesterday:*' if days == 1 else f'*Last {days} days:*')
    has_any = False
    for repo, commits in repo_data.items():
        if not commits:
            continue
        has_any = True
        lines.append(f'  *{repo}*')
        for c in commits:
            lines.append(f'  • {clean_subject(c["subject"])}')
        lines.append('')
    if not has_any:
        lines.append('  • No commits found.\n')
    lines += ['*Today:*', '  • [your plan here]', '', '*Blockers:*', '  • None :white_check_mark:']
    return '\n'.join(lines)


RENDERERS = {'plain': render_plain, 'markdown': render_markdown, 'slack': render_slack}


def copy_to_clipboard(text: str):
    try:
        if sys.platform == 'win32':
            subprocess.run(['clip'], input=text.encode('utf-16-le'), check=True)
        elif sys.platform == 'darwin':
            subprocess.run(['pbcopy'], input=text.encode(), check=True)
        else:
            subprocess.run(['xclip', '-selection', 'clipboard'], input=text.encode(), check=True)
        return True
    except Exception:
        return False


def save_log(text: str, fmt: str):
    log_dir = Path.home() / '.standup-scribe'
    log_dir.mkdir(exist_ok=True)
    ext = {'plain': 'txt', 'markdown': 'md', 'slack': 'txt'}.get(fmt, 'txt')
    fname = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.{ext}"
    fname.write_text(text, encoding='utf-8')
    return fname


def header():
    print(f"\n{C.BOLD}{C.CYAN}┌─────────────────────────────────┐{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}│      StandupScribe  ✦  v1.0     │{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}└─────────────────────────────────┘{C.RESET}\n")


def main():
    parser = argparse.ArgumentParser(
        prog='standup-scribe',
        description='Auto-generate daily standup notes from git history.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
examples:
  standup-scribe                     scan current directory, plain output
  standup-scribe --days 2            look back 2 days
  standup-scribe --format markdown   output as Markdown
  standup-scribe --format slack      output as Slack message
  standup-scribe --path ~/projects   scan a specific directory
  standup-scribe --author alice      filter by author name or email
  standup-scribe --copy              copy output to clipboard
  standup-scribe --save              save to ~/.standup-scribe/YYYY-MM-DD.txt
        ''',
    )
    parser.add_argument('--path',   default='.',         help='root path to scan for git repos')
    parser.add_argument('--days',   type=int, default=1, help='days to look back  (default: 1)')
    parser.add_argument('--format', default='plain',     choices=RENDERERS, help='output format')
    parser.add_argument('--author',                      help='filter by author name or email')
    parser.add_argument('--copy',   action='store_true', help='copy output to clipboard')
    parser.add_argument('--save',   action='store_true', help='save output to ~/.standup-scribe/')
    parser.add_argument('--no-color', action='store_true')
    args = parser.parse_args()

    if args.no_color or not sys.stdout.isatty():
        no_color()

    header()

    root  = Path(args.path).resolve()
    since = (datetime.now() - timedelta(days=args.days)).strftime('%Y-%m-%dT00:00:00')

    print(f"{C.DIM}Scanning: {root}{C.RESET}")
    print(f"{C.DIM}Window:   last {args.days} day(s)  (since {since[:10]}){C.RESET}\n")

    repos = find_repos(root)
    if not repos:
        print(f"{C.YELLOW}No git repositories found under {root}.{C.RESET}")
        sys.exit(0)

    repo_data: dict[str, list[dict]] = {}
    for repo in repos:
        commits = get_commits(repo, since=since, author=args.author)
        name = repo.name
        suffix = 2
        while name in repo_data:
            name = f'{repo.name}-{suffix}'
            suffix += 1
        repo_data[name] = commits
        dot = f"{C.GREEN}✓{C.RESET}" if commits else f"{C.DIM}–{C.RESET}"
        count = f"{C.BOLD}{len(commits)}{C.RESET} commit(s)" if commits else f"{C.DIM}no activity{C.RESET}"
        print(f"  {dot}  {C.BOLD}{name:<28}{C.RESET}  {count}")

    total = sum(len(v) for v in repo_data.values())
    print(f"\n{C.BOLD}Total: {total} commit(s) across {len(repos)} repo(s){C.RESET}")
    print(f"{C.DIM}{'─' * 50}{C.RESET}\n")

    output = RENDERERS[args.format](repo_data, args.days)
    print(output)

    if args.copy:
        ok = copy_to_clipboard(output)
        print(f"\n{C.GREEN}✓ Copied to clipboard{C.RESET}" if ok
              else f"\n{C.YELLOW}⚠ Clipboard copy failed{C.RESET}")

    if args.save:
        path = save_log(output, args.format)
        print(f"\n{C.GREEN}✓ Saved to {path}{C.RESET}")


if __name__ == '__main__':
    main()
