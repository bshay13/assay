# Assay benchmark

Does Claude Code with Assay ship fewer defects, at what cost, than Claude Code without it? This directory runs that experiment and prints the answer, including when the answer is "no".

```bash
python3 benchmark/run_bench.py validate                       # every task is well-formed (free, offline)
python3 benchmark/run_bench.py run --trials 3 --model sonnet  # real runs; costs money
python3 benchmark/run_bench.py report benchmark/results/<run>
```

Needs `claude` on PATH, `python3 -m pytest`, and API access. Stdlib only otherwise.

## Design

- **Fixed task set** (`tasks/*`): small Python repos with a natural-sounding request and **hidden requirements** a quick implementation tends to miss (edge cases, security properties, invariants). Each task ships a seed repo with visible tests, a hidden pytest suite the agent never sees, and a reference solution. `validate` proves the seed fails the hidden suite and the reference passes it.
- **Three arms**, identical model, tool allowlist, clean settings (`--setting-sources project`, no MCP), fresh git repo per trial:
  - `baseline`: the prompt, verbatim.
  - `careful`: the prompt plus "review your diff for edge cases and add tests". The control for the cheap alternative. Assay only earns credit for what it adds beyond this.
  - `assay`: `/assay "<prompt>" --dry-run --no-push`, repo loaded as a plugin. `--dry-run` stops before the commit so the working tree is scored.
- **Arms are interleaved and shuffled** so rate limits and drift hit all arms equally.
- **Metrics**: hidden-tests passed (shipped defects = hidden tests failed), fully-correct rate, visible-test regressions, USD and wall seconds per run, USD per fully-correct run, lines added, tests added, permission denials.
- **Statistics**: bootstrap 95% CI over tasks of the paired difference vs baseline. Fewer than 5 tasks or 3 trials per task is labelled EXPLORATORY and no verdict is claimed. A CI that spans zero is reported as "no detectable difference", not as a win.

## What this does not show

Read these before quoting a number.

- **Synthetic, small tasks.** Hidden traps are authored by us. They are realistic edge cases, not a sample of real work. Results do not transfer to large refactors or multi-day work.
- **Cold-start Assay.** The benchmark sandbox cannot write `~/.claude`, so operator-model, project-memory and lessons do not accumulate. Assay's compounding claims (learning from failures over weeks) are not tested here.
- **Judge-panel scope.** The panel runs inside the pipeline. This measures the end result, not each judge's precision. Per-judge acceptance still comes from `/assay-stats` on real runs.
- **No human in the loop.** Assay's design keeps the engineer as the commit authority and QA step. `--dry-run` removes both, so this benchmark measures the automated half only.
- **One model, small n.** Re-run with your model and more trials. A result that only appears at n=3 is a hypothesis.
- **Defects are what our hidden tests encode.** A defect class we did not write a test for is invisible.

## Adding a task

`tasks/<id>/` with `task.json` (`id`, `title`, `prompt`, `category`, `risk_hint`, `traps`), `seed/` (package + visible `tests/`), `hidden/test_hidden.py`, `solution/` (files overlaying the seed). The request must not hint at the trap. Run `validate`.

Results land in `benchmark/results/` (gitignored). Publish a run by committing its `trials.jsonl` and `meta.json` under `benchmark/published/` with the report output.
