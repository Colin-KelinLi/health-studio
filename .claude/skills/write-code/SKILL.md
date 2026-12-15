---
name: write-code
description: >-
  Write or change code, tests or the browser page of Health Studio.
  Use this skill before the first edit of each piece of work.
---

# Write code

Do the steps in sequence. Do not skip a step because the change is small.

## Procedure

1. **Agree the scope.** State in one or two sentences what the person will see when the work is done. If the request permits two different results, ask before you write code.

2. **Read the rules for the files that you change.** Claude Code loads the rules in `.claude/rules/`. Other agents must use this table.

   | When you change | Read |
   | --- | --- |
   | Any code | [design-review](../../rules/design-review.md): *Before you implement*, *Code style*, *Naming* |
   | A pydantic model, or a value that comes from the form, the API or the history file | [design-review](../../rules/design-review.md): *Pydantic models* |
   | An indicator, a score curve, a weight, a level or advice text | [health-scoring](../../rules/health-scoring.md) |
   | A test | [testing](../../rules/testing.md) |

3. **Search before you build.** Look in this repository, then in the pinned libraries (FastAPI, pydantic, the standard library), for the mechanism. Read the library's documentation for the pinned version in `uv.lock`. Do not add a dependency, a wrapper or a helper when an existing one does the job.

4. **Design before you write.** Do the nine steps of *Before you implement* in [design-review](../../rules/design-review.md). For this repository, also answer these questions:

   | Question | Rule |
   | --- | --- |
   | Which module owns the change? | The table *Repository layout* in [AGENTS.md](../../../AGENTS.md). `scoring` and `history` do not import each other or FastAPI. |
   | Does the page need a new label, unit, limit or example? | It goes in `HealthMetrics` or in `INDICATORS`. The page holds no threshold and no indicator text. |
   | Does the change store something new? | Store inputs only. Compute each result on read. |
   | Which inputs must be refused? | The model refuses them, with an error `type` that the page translates. |
   | Does the change read, store, log or send a health value? | Read *Rules of this app* in [AGENTS.md](../../../AGENTS.md) first. |

   If a design step shows a problem with the request, stop and tell the user before you write the code.

5. **Write the code and its tests together.** Write the caller's code first; it becomes the test. A test calls `assess_health` or the HTTP API and asserts the result that a person sees. Add logging for each state change, I/O boundary and branch that drops data. Never log a health value or a score.

6. **Write both languages.** Each text that the page shows has a Chinese and an English form.

7. **Check the written code** against *Code style* and *Naming* in [design-review](../../rules/design-review.md). Correct each finding, or record why it stays.

8. **Check the delivered behavior** as [verification](../../rules/verification.md) specifies. For a change that the page shows, start the server with a temporary history file and use the page in a browser: enter values, submit, and read the result in both languages.

9. **Run the checks.**

   ```bash
   uv run pytest
   uv run ruff check .
   uv run ruff format --check .
   ```

10. **Simplify.** After the last code change and before you commit or show the work, run the built-in `/simplify` command. Use `AGENTS.md` and `.claude/rules/` as the project standards.

11. **Prove each new test.** Break the behavior, see the test fail for its reason, and restore the code. If the code or the test changes after this check, do it again.

12. **Commit each logical part** as [commits](../../rules/commits.md) specifies. Do not push before the user confirms.

13. **Report.** Say what you changed, what you observed, and what you did not check.
