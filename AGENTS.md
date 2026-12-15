# AGENTS.md

Use this guidance when you work in this repository. It applies to Claude Code, Codex and other coding agents. Claude Code reads it as `CLAUDE.md`, a symlink to this file. Edit `AGENTS.md`, never `CLAUDE.md`.

## What this repository is

**Health Studio** is a local browser app. A person enters health metrics. The app scores them and reports the sub-health risk. It is a wellness self-check, not a medical device. See [README.md](README.md).

Tech stack: Python 3.12+ · FastAPI · pydantic · plain JavaScript (no build step) · uv · pytest · ruff.

## How to work

1. **Critique; do not accommodate.** Challenge a comment or design that you think is wrong, including work from other agents. Judge each argument on its merits. Prefer the simpler valid solution. Give reasons, propose a correction and ask for a response. If you do not agree after two exchanges, put the question to the user.
2. **Use ASD-STE100.** Use ASD-STE100 for all text a person reads: answers, docs, commit messages, PR descriptions. Use short sentences, the active voice, one idea per sentence and one word for each concept. Keep code, commands, file names, identifiers and quoted text unchanged. The text of the app's page is in Chinese and English; write both in the same simple style. Give the answer first and use a table or diagram where it is faster.
3. **Find out before you ask.** Read the official docs and the source at the pinned version. Report inaccessible sources. Report what you checked and what is still uncertain. Do not guess. For a health threshold, this means the guideline document ([health-scoring](.claude/rules/health-scoring.md)).
4. **Fail loudly.** Find the root cause of each failure and raise an error that identifies each incorrect assumption. Never catch an error only to continue. Do not return a result that hides a failure. Do not weaken, skip or special-case a test to make it pass. Stop and ask the user if the root cause is not clear. A test counts only after you watch it fail for its reason ([testing](.claude/rules/testing.md)).
5. **Buy before you build.** Search this repository, then the pinned libraries, before you add a custom mechanism or a dependency ([design-review](.claude/rules/design-review.md), step 2).
6. **Simplify before you show.** Run the built-in `/simplify` command before you show new work, including work from other agents.
7. **Comment for a new reader.** Use comments to describe what the code does, its contracts, units and ownership. A docstring is one sentence, then the contract.
8. **Correct the cause of each miss.** Prefer a type, a test or a lint to a repeated instruction. Record what remains in the applicable rule.
9. **Instrument as you write.** Log state changes, I/O boundaries and each branch that drops data, for example an indicator with no value. Use a module logger (`logging.getLogger(__name__)`); only `__main__.py` configures logging. Never log a health value or a score.
10. **Prove the delivered behavior.** Select checks from the requirements first. Report what you observed ([verification](.claude/rules/verification.md)).

**Before you write or change code, follow [write-code](.claude/skills/write-code/SKILL.md).** Before you design or review code, read [design-review](.claude/rules/design-review.md).

## Repository layout

| Path | Responsibility |
| --- | --- |
| `src/health_studio/metrics.py` | `HealthMetrics`: the one schema for the form, the API body and the stored record |
| `src/health_studio/scoring.py` | The indicators, their score curves and `assess_health` |
| `src/health_studio/history.py` | The JSON Lines history file |
| `src/health_studio/server.py` | The FastAPI app: the page and the JSON API |
| `src/health_studio/__main__.py` | The only `main()`: flags, logging, uvicorn |
| `src/health_studio/static/` | The browser page |
| `tests/` | Tests through the consumer's interface |

Dependency direction: `metrics` ← `scoring` ← `server`; `metrics` ← `history` ← `server`. `scoring` and `history` do not import each other or FastAPI.

## Rules of this app

- **One schema.** The browser builds its form from the JSON schema of `HealthMetrics`. Add a label, a unit, a limit or an example value there only. An example is a starting value of the form, never a default of the model. The page translates a refusal by its error `type`; a new rule across fields raises a `PydanticCustomError` with its own type. A label of an indicator or a dimension is in `scoring.py` only.
- **Store inputs, derive results.** The history holds the entered metrics and the time. The assessment is computed on each read.
- **Health records are personal data.** They stay outside the repository (`~/.local/share/health-studio/`). Never commit a record, put one in a test fixture, a log, an issue or a PR, or send one to an outside service. Tests use invented values and `tmp_path`.
- **The server has no login.** The default bind address is `127.0.0.1`. Do not change the default.
- **Not a diagnosis.** The page always shows the disclaimer. The app never names a disease. A value past a clinical limit gives the level `see_doctor`. Details: [health-scoring](.claude/rules/health-scoring.md).

## Tooling

Use `uv` as the only entry point. Never use raw `python` or `pip`.

```bash
uv sync                     # Environment
uv run health-studio        # Server on http://127.0.0.1:8010
uv run pytest               # Tests
uv run ruff check .         # Lint
uv run ruff format .        # Format
```

## Reading triggers

Claude Code loads the rules in `.claude/rules/` and the skills in `.claude/skills/`. Codex does not load them automatically. Read the applicable rule or skill before you start work.

| When you | Read |
| --- | --- |
| Write or change code, tests or the page | [write-code](.claude/skills/write-code/SKILL.md) |
| Design, write or review code; name something; write a pydantic model | [design-review](.claude/rules/design-review.md) |
| Add or change an indicator, a score curve, a weight, a level or advice text | [health-scoring](.claude/rules/health-scoring.md) |
| Write, change or review a test | [testing](.claude/rules/testing.md) |
| Claim that a change works | [verification](.claude/rules/verification.md) |
| Commit, push, or write a branch name or commit message | [commits](.claude/rules/commits.md) |

## Git

Follow the [Git rules](.claude/rules/commits.md). Never push without explicit confirmation from the user. Never force-push without explicit confirmation.
