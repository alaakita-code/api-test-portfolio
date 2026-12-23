# AGENTS.md

Rules for coding agents working in this repository. Checks that tooling already enforces are not repeated here.

## Change flow

1. `python tools/alaakita/ship.py start <branch>` creates a branch from the latest `main` and rewrites `.alaakita/expect.txt` as a template.
2. Make the change, then write the expected changes in `.alaakita/expect.txt`. The gate compares the diff against it.
3. `python tools/alaakita/ship.py submit "<message>"` runs the gate locally, commits, pushes and opens the pull request.
4. A person merges the pull request on GitHub. `python tools/alaakita/ship.py finish` then syncs `main`.

Do not merge a pull request.

## Text conventions

- Commit messages and pull request titles and descriptions are in English. Commit messages start with a verb.
- Code comments are in English.
- Do not add attribution lines for an AI tool (for example `Co-Authored-By`) to commits or pull requests.
- Do not put local paths, user names, keys, tokens or passwords in any file or pull request text.
- Chinese documents use Traditional Chinese with Taiwan terminology.

## Keep documents true

When a change makes a statement in `README.md`, `README.zh-TW.md` or `docs/USAGE.zh-TW.md` untrue, update it in the same pull request. Do not delete existing records; add a dated note instead.

## Tests

- API tests: see the Testing section of `README.md`.
- Tool tests: `python -m unittest discover -s tools/alaakita -p "test_*.py"`.
- Exploration tool tests: `python -m unittest discover -s tools -p "test_*.py"`.
