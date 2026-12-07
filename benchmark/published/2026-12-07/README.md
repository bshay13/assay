# Raw trial records, 2026-12-07

One JSON object per trial (`trials.jsonl`), plus `meta.json` per run. Headline numbers use `final` (arms baseline, careful, assay) only.

- `pilot1`, `main6`, `new4`, `fix2`: earlier runs. `main6`/`new4`/`fix2` contain the pre-fix env-config and safe-download prompts in part; kept for transparency.
- `final`: the headline run. Its `assay3` arm ran with a first version of the Stop hook that never fired (it misread the expanded command text). **Ignore `assay3` in `final`.**
- `enf`: the corrected Stop-hook arm (`assay3`). 20 of 29 trials hit the account's 5-hour usage limit; the report excludes them (`is_invalid`). 9 valid trials.
- Labels `assay2` = adversary-pass branch, `assay3` = judge-step Stop hook branch.
