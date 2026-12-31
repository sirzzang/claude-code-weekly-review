# claude-code-weekly-review

A Claude Code skill that finds what the user keeps repeating across conversations. Users get the `weekly-prompt-review/` folder and nothing else.

```
weekly-prompt-review/SKILL.md           what Claude does, step by step
weekly-prompt-review/scripts/review.py  reads the records, prints messages, counts conversations
tests/test_review.py                    python3 tests/test_review.py
```

## Rules

- `review.py` only reads. No network, no subprocess, no file writes, standard library only, Python 3.9 or later. It must work when it is copied alone to a temporary folder, because some installers run it that way.
- Claude groups messages by meaning. The script does all counting.
- `projects` never prints message text. Messages are printed only after the user has said what to leave out.
- Secrets are replaced before a message is cut to length, never after.
- Never put a real conversation into tests, examples, issues or commits. Make one up.
- The record format of Claude Code is not documented. When it changes, add a test with a made-up record of the new shape first.
- The old version with the Stop hook is at the tag `v1-hook`.

## Checks

```bash
python3 tests/test_review.py
ruff check --target-version py39 --line-length 130 .
```

## Commit messages

Conventional Commits: `<type>: <description>`, with `feat`, `fix`, `docs`, `chore` or `ci`.
