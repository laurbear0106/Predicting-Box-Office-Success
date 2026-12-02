@AGENTS.md

The rules live in AGENTS.md so every coding agent reads the same file. Most important:
after any change to `moviemodel/`, run `python -m pytest -q tests` and make sure it
passes, and add tests for every new feature or bug fix.
