# Benchmark results, 2026-12-07

Model: `sonnet` via `claude -p` (Claude Code 2.1.337). Tasks: 10 small Python repos with hidden requirements (`tasks/`). Arms: `baseline` (prompt only), `careful` (prompt + "review your diff, add tests"), `assay` (`/assay "<prompt>" --dry-run --no-push`, this repo as plugin at the commit under test). Raw per-trial records: `published/2026-12-07/`. Method and limits: [README.md](./README.md).

## The answer

**On this task set, Assay did not measurably increase output. It cost 2.7x more and took 2.1x longer than baseline for a +6 point gain in hidden-test pass rate whose confidence interval spans zero.** One line of prompt (`careful`) got a statistically clearer gain for +25% cost.

Final run, 6 tasks x 5 trials x 3 arms (`published/2026-12-07/final`, tasks as revised after the fairness fixes below):

| arm | hidden tests passed (95% CI) | fully correct runs | $/run | s/run |
|---|---|---|---|---|
| baseline | 91.0% (84.5-96.4) | 17/30 | 0.08 | 25 |
| careful | 94.2% (88.0-99.2) | 23/30 | 0.10 | 32 |
| assay | 97.1% (95.9-98.3) | 17/30 | 0.22 | 53 |

Paired difference vs baseline, bootstrapped over tasks: careful +3.2 pp (0.5 to 6.6), assay +6.0 pp (-2.0 to +20.6, no detectable difference). Assay vs careful: +2.9 pp, not significant, 2.2x the cost.

Per task (hidden tests passed): the whole assay advantage is one task.

| task | baseline | careful | assay |
|---|---|---|---|
| env-config | 57% | 68% | **99%** |
| csv-import-idempotent | 99% | 100% | 95% |
| interval-merge | 93% | 99% | 93% |
| money-split | 97% | 99% | 96% |
| safe-download | 100% | 100% | 100% |
| ttl-cache | 100% | 100% | 100% |

Excluding env-config, assay is 1 point below baseline. On env-config (type-coercion edge cases implied by an example in the prompt) Assay's red-first loop and self-written tests caught what baseline did not (hidden tests passed per run: assay 24/24 in 4 of 5 runs and 23/24 in the fifth; see the raw records). That is the one place the pipeline demonstrably earned its cost. Four further harder-looking tasks (bugfix-misleading, rename-refactor, retry-wrapper, ttl-cache) are saturated: baseline scores 100%, so they cannot show a gain.

## What else we found

1. **The 29-judge panel almost never ran.** In the assay arm the `judge-panel` skill was invoked in 1 of 30 runs. Runs at self-declared HIGH risk finished with "the judge panel did not run". The step is prose; nothing enforces it. About 40% of earlier assay-arm final reports said judges were skipped. So this benchmark mostly measures "Assay minus its judge panel": red-green TDD, spec gate, and risk tiering.
2. **A Stop hook that forces the panel** (branch `claude/enforce-judge-step`) raised invocation to 9 of 9 valid runs and hidden pass to 100% on those 9, at **$1.10/run (14x baseline) and 143 s/run**. Only 9 trials are valid: the other 20 hit the account's 5-hour usage limit and are excluded (the harness now marks and excludes API failures). n=9 across 4 tasks is a hint, not evidence. Rerun before trusting it.
3. **An "adversary pass" variant** (fresh context writes probing tests) did not beat plain Assay: 93% vs 98% on env-config, no gain elsewhere. Not shipped.
4. **Unfair tasks were caught and fixed mid-study.** First-pass tasks tested arbitrary API choices the prompt did not state (exception types, an `environ=` parameter). Every arm failed them identically, which is how we noticed. The prompts now state the contract; only edge-case correctness is hidden. Earlier runs on those two tasks (`main6`, `new4` for env-config/safe-download) are kept in `published/` for transparency but are not in the headline.
5. Assay arm permission denials: its pipeline writes session state to `~/.claude/memory`, which the sandbox blocks, so session-resume and memory features did not run. This favours baseline slightly and means cold-start Assay is what was tested.

## What this does not show

Small synthetic tasks, one model, no human in the loop, 5 trials per cell, cold-start memory. Assay's design bets on large, risky, multi-file work and on a human reviewing at commit and QA; none of that is tested here. "No detectable difference" on tasks a strong model already solves says Assay is not free, not that it cannot help. It does say the README's quality claims have no measured support yet.

## Judge drop rate / false-positive rate

Not produced. The panel ran in too few valid trials, and the run log is written outside the sandbox. Per-judge numbers still require `/assay-stats` on real runs, whose inputs are model self-reports (see [claims audit](../docs/claims-audit-2026-12-07.md), gap 4).

## Reproduce

```bash
python3 benchmark/run_bench.py validate
python3 benchmark/run_bench.py run --trials 5 --arms baseline,careful,assay --model sonnet
```
Compare two Assay versions with `--arms baseline,assay,assayB=/path/to/other/checkout`.
