# Verification

- **Select the checks from the requirements**, before you change the code.
- **Inspect the result that the person sees.** For a change to the page, start
  the server and look at the page in a browser. A passing unit test proves
  only what it checks.
- **A claim names its evidence.** Say what you ran, on which revision, what
  you observed, and what you did not check.
- **Use a temporary history file** for a manual check:
  `uv run health-studio --port 8765 --history-path /tmp/history.jsonl`.
  Never use the person's real history file.
- **Before you report done**, run `uv run pytest`, `uv run ruff check .` and
  `uv run ruff format --check .`.
