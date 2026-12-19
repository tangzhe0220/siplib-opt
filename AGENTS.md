# Contributing to siplib-opt

## Pull request workflow

- Start from the current GitHub `main` on a separate branch. Submit changes through a pull request. Never push directly to `main`, force-push it, or bypass review.
- Describe the behavior change, test evidence and any skipped checks. Run `python3 -m unittest discover -s tests -v` for tool or example changes.
- After each push, wait for a completed Codex cloud review of the exact PR head SHA and a successful `Codex / review` commit status. Check the review summary and any inline threads as well. A passing workflow run alone only confirms that the publisher ran.
- If the review is missing or failed, leave the PR open. Check the [status workflow](.github/workflows/codex-review-status.yml) and request a fresh cloud review with `@codex review` on the PR. If the connector changes its summary format, repair the integration before relying on it. Never substitute local feedback, an earlier revision or a manually posted success.
- Fix blocking findings, resolve review conversations and rerun the relevant tests. Merge only after verifying a clean review of the current head and successful required checks.

## Code Review Rules

- Check that optimization preserves output semantics, ownership and error handling. Watch for tolerances applied to discrete data, stale references and untested boundary inputs.
- Check paired measurements for asymmetric setup, missing synchronization, hidden fallback, misleading speedups and regressions on smaller inputs.
- Check that skill instructions respect read-only audits, optional dependencies and user authorization. Keep examples reproducible with synthetic data.
- Prioritize concrete regressions introduced by the diff. Identify the location, triggering input, observable impact and a focused test. Avoid style-only findings.
