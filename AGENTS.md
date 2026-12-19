# Contributing to siplib-opt

## Pull request workflow

- Start from the current GitHub `main` on a separate branch. Submit changes through a pull request. Never push directly to `main`, force-push it, or bypass review.
- Describe the behavior change, test evidence and any skipped checks. Run `python3 -m unittest discover -s tests -v` for tool or example changes.
- Wait for Codex to review the latest revision after each push. If automatic review is missing, request a new review on the PR. Silence, a pending run, an error or a result on a previous revision cannot count as a pass.
- Fix blocking findings, resolve review conversations and rerun the relevant tests. Merge only after verifying a clean review of the current head and successful required checks.

## Code Review Rules

- Check that optimization preserves output semantics, ownership and error handling. Watch for tolerances applied to discrete data, stale references and untested boundary inputs.
- Check paired measurements for asymmetric setup, missing synchronization, hidden fallback, misleading speedups and regressions on smaller inputs.
- Check that skill instructions respect read-only audits, optional dependencies and user authorization. Keep examples reproducible with synthetic data.
- Prioritize concrete regressions introduced by the diff. Identify the location, triggering input, observable impact and a focused test. Avoid style-only findings.
