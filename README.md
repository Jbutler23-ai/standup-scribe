# StandupScribe ✦

**Auto-generate daily standup notes from your git history. Zero dependencies. Pure Python.**

Never stare at a blank standup prompt again — just run `standup-scribe` and get a perfectly formatted update pulled straight from your commits.

---

## Features

- Recursively finds all git repos in a directory
- Outputs in **plain text**, **Markdown**, or **Slack** format
- Filters by author name or email
- Cleans up conventional commit prefixes (`fix:`, `feat:`, etc.)
- Copies directly to clipboard (`--copy`)
- Saves a dated log file (`--save`)
- Zero external dependencies — pure Python stdlib
- Works on Windows, macOS, and Linux

---

## Install

```bash
# Clone and make executable
git clone https://github.com/jbutler234/standup-scribe.git
cd standup-scribe

# Run directly
python standup_scribe.py

# Or install globally
pip install --editable .
standup-scribe
```

---

## Usage

```
standup-scribe [options]

options:
  --path PATH        Root directory to scan for git repos (default: .)
  --days N           How many days to look back (default: 1 = yesterday)
  --format FORMAT    Output format: plain | markdown | slack  (default: plain)
  --author NAME      Filter commits by author name or email
  --copy             Copy output to clipboard
  --save             Save output to ~/.standup-scribe/YYYY-MM-DD.txt
  --no-color         Disable colored terminal output
```

---

## Examples

```bash
# Basic usage — scans current dir, shows yesterday's commits
standup-scribe

# Scan your entire projects folder
standup-scribe --path ~/projects

# Look back 3 days (great for Monday standups)
standup-scribe --days 3

# Get Slack-formatted output and copy it
standup-scribe --format slack --copy

# Markdown output, your commits only, save a log
standup-scribe --format markdown --author "your@email.com" --save
```

---

## Sample Output

```
┌─────────────────────────────────┐
│      StandupScribe  ✦  v1.0     │
└─────────────────────────────────┘

Scanning: /home/user/projects
Window:   last 1 day(s)  (since 2026-06-06)

  ✓  my-api                        3 commit(s)
  ✓  frontend-app                  1 commit(s)
  –  old-project                   no activity

Total: 4 commit(s) across 3 repo(s)
──────────────────────────────────────────────────

WHAT I DID (yesterday)

  [my-api]
    • Add rate limiting middleware  (a1b2c3d)
    • Fix null pointer in user service  (e4f5g6h)
    • Update Dockerfile to use slim base  (i7j8k9l)

  [frontend-app]
    • Implement dark mode toggle  (m0n1o2p)

WHAT I'M DOING TODAY
  • [your plan here]

BLOCKERS
  • None
```

---

## License

MIT
