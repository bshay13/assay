# Assay claims audit, 2026-12-07

Repo: /home/claude/assay, branch main, HEAD 90a9ef6. Read-only. The test suite was run in a scratch copy of the tree and passed (about 390 tests, 7 skipped).
Line refs are `file:line`. "README" means /home/claude/assay/README.md.

## Summary (6 lines)
1. Almost everything behavioural in Assay is prose that a model reads. Code exists in only four places: the commit-msg gate (`scripts/check_mandatory_judges.py`), the run recorder and stats (`assay_record.py`, `assay_stats.py`), the config reader (`assay_config.py`), and the statusline/banner hooks.
2. Counts are accurate: 29 judges, 14 commands, 18 skills, 9 done-gate checks and 14 integer pipeline steps all match. Tests pin judges, skills and checks, but not commands or hooks. The "5 hooks" figure counts 2 helpers.
3. Risk tier "locking" the model and effort budget, red-before-green, the vet pass, the diff-aware pre-pass, fresh-context judges and "never auto-commits" have no enforcement code. Only the security-judge floor is code-enforced, and only in clones that opt in.
4. `/assay-stats` is real code, but every input is self-reported by the model and nothing checks it. No outcome claim in the repo has data behind it. The run log is operator-local, and a repo spec says it was empty.
5. Install docs miss several pieces: the scripts, hooks and commit gate are not installed by any path. Version numbers, the hooks README and CONTRIBUTING have drifted from the code.
6. Rows per section: A enforced 24, B prose-only 31, C partially true 26 (two are verified, one is cross-ref), D untrue or stale 20, E unbacked outcome claims 11.

## Top 5 most damaging gaps
1. **The commit gate does not protect the repos Assay is used on.** `hooks/git/commit-msg:45` runs `$ROOT/scripts/check_mandatory_judges.py`, where ROOT is the toplevel of the repo being committed. `git config core.hooksPath hooks/git` (README:187) is a relative path. So it works only in a clone of the assay repo itself. I ran the hook in a fresh repo: "mandatory-judge gate could not run", exit 1. Nothing in INSTALL.md mentions the gate. The README's "a security-relevant diff never ships without the Security judge" is true only for commits to this repo.
2. **"Risk tier locks the model and effort budget" (README:86) is partly impossible and partly self-contradicted.** TRIVIAL/LOW and most MEDIUM run inline on the user's session model (assay.md:187, 215), and only an Agent dispatch takes a `model` argument. Judges explicitly ignore tier: judge-panel:123 says "not to the change's risk tier", and assay.md:207 agrees. The effort budget is a lead-counted subagent ceiling plus an "advisory" tool-call budget that assay.md:195 says the model does not self-count.
3. **"The red run is captured, inspected and checked before any implementation edit" (README:20) has no mechanism.** tdd-loop is prose. `state.json.tdd` is written by the same model that wrote the code. Check 9 (done-gate:103-135) runs at Step 10, after all edits. There are no timestamps, no runner wrapper and no edit-blocking hook. The only code is `tdd_required()` in `assay_config.py:122`.
4. **The measurement layer cannot detect its own gaps.** `assay_record.py:109` defaults `dropped`, `concerns` and `accepted` to 0 when absent. A judge whose drops were never logged therefore looks like a perfect, zero-noise judge. All inputs (`diff_before_review`, `accepted`, `dropped`, `brandon_verdict`) are filled in by the lead from memory (assay.md:300, 379-380, 504-556). The recorder validates shape only. README:120 says "each with a kill threshold", but first-pass approval has none (assay-stats.md:33).
5. **Install paths ship a broken pipeline.** Option B / Path 2 (README:168-176, INSTALL:32-46) copies only commands and skills. `scripts/` is never copied, yet assay.md:324 and 516 and assay-stats.md:15 call `${CLAUDE_PLUGIN_ROOT}/scripts/*.py`. The receipt, the run recorder, stats and config are all unreachable. The hooks are never installed by any path (hooks/README:29 says they "already live" at `~/.claude/hooks`, but nothing puts them there). The plugin loader path `~/.claude/plugins/local/` is asserted with no evidence.

---

## A. Enforced by code or tests (verified-by-code)

| # | Claim (file:line) | Verdict | Evidence |
|---|---|---|---|
| A1 | "29-judge panel" (README:8; plugin judge-panel:6) | verified-by-code | 16+5+8 judges numbered 1-29 (judge-panel:71-119). `tests/test_judge_panel.py:28-41` asserts it. The count is in a roster that a model reads. |
| A2 | "**14 commands**" (README:100) | verified-by-code (not test-pinned) | 14 files in `.claude/commands/`. Counted by hand; no test asserts it. |
| A3 | "**18 skills**" (README:122; plugin.json:3) | verified-by-code | 18 dirs in `.claude/skills/`. `tests/test_plugin_manifest.py:37-41` pins the manifest count. |
| A4 | "nine gate checks" / "Nine checks" (README:56, 77; done-gate:3) | verified-by-code | Headings `### Check 1..9` in done-gate. `tests/test_pipeline_wiring.py:100` asserts them. Running the checks is prose, and the tier table (done-gate:205-209) skips some at TRIVIAL/LOW. |
| A5 | "14-step pipeline" (README:104; assay.md:52) | verified-by-code (by heading count) | Integer steps 1-14 exist (assay.md:54-480). 4 half-steps (8.5, 11.5, 12.5, 14b) plus Step 0 are not in the README list, so there are really 18 headings. |
| A6 | Commit gate refuses a security-relevant commit with no security verdict in the receipt (README:190-193; judge-panel:65-67) | verified-by-code, with limits | `check_mandatory_judges.py:468` `check_commit`, `REPORTED` at :35. `tests/test_mandatory_judges.py` covers it, including a real-repo test (:417). Limits are under C1-C3. |
| A7 | Detector "never trusts the pipeline's tag output" (README:191-192) | verified-by-code | `detect_security_relevance` (:284) reads only the staged diff. |
| A8 | `Security-Review: skipped -- <reason>` trailer is the escape (README:196-198) | verified-by-code | `_TRAILER` regex at :218. |
| A9 | gitleaks run as escalation, 20s timeout, exit 1 treated as security-relevant (README:222-235) | verified-by-code | `_gitleaks_flags` :357, `timeout=20` :389. The ~16ms / ~1.2s timings are unbacked. |
| A10 | Fails closed when the gate itself errors (README:204-206) | verified-by-code | Ran it: with no scripts/, `commit-msg` prints the recovery text and exits 1. |
| A11 | `git -c core.hooksPath=/dev/null commit` bypass (README:205) | verified-by-code | Git semantics; the text is printed by `commit-msg:28-41`. |
| A12 | Merges, rebases and cherry-picks not covered (README:238-241) | verified-by-code | Git does not run commit-msg for them. |
| A13 | Config falls back per key on missing file, missing key or bad JSON (README:261; CONFIG:165) | verified-by-code | Ran `assay_config.py --show` with malformed JSON: defaults returned. `tests/test_config.py`. |
| A14 | `--init`, `--show`, `--validate` (exit 1 on a bad file) (CONFIG:121-123) | verified-by-code | Ran it: rc=1 on bad JSON. Shipped defaults match the CONFIG.md JSON and table (`assay_config.py:36-70`). |
| A15 | Every config key is documented in CONFIG.md (README:134) | verified-by-code | `test_config_keys_are_documented` (pipeline_wiring:121-141). |
| A16 | "the run recorder's refusal to log a funnel that widens" (README:134; CHANGELOG:156) | verified-by-code | `assay_record.py:137-159`. Test `test_survey.py:239-250`. |
| A17 | Recorder rejects `accepted > concerns` (assay.md:550) | verified-by-code | `assay_record.py:117-120`. |
| A18 | `/assay-stats` reports each judge's drop rate (README:48; CHANGELOG:151-152) | verified-by-code | `assay_stats.py:153-164`, render at :313. The inputs are model-reported (see D1). |
| A19 | Kill thresholds stage <70%, edit-after-review <20%, judge acceptance <15% (assay-stats.md:28-32; README:120) | verified-by-code | `assay_stats.py:51-53`. Also an undocumented fifth: vet survival <15% (:56). |
| A20 | Every metric prints its n and says "insufficient data" below a floor (assay-stats.md:37-39) | verified-by-code | `_verdict` :245; floors at :45-49 (5/5/10/5/3). |
| A21 | Stats are read-only and tolerate a missing log or bad lines (assay-stats.md:60-64) | verified-by-code | `assay_stats.py:59-79`. |
| A22 | "Python 3.13" badge (README:5) | verified-by-code | `.python-version`=3.13.5, `pyproject.toml:316` `>=3.13`, ruff `py313`. The plugin scripts run on bare `python3` and need 3.11+ (`datetime.UTC`). INSTALL.md states no Python requirement. |
| A23 | Hooks surface pending proposals and findings in the banner and statusline (README:128; hooks/README:13-19) | verified-by-code | Ran them against a fake config dir. Banner and `📋 N` / `🔍 N` output as described. Needs manual settings.json wiring (see D8). |
| A24 | Hooks "Exit 0 in all cases" (hooks/README:25, 100) | verified-by-code (shell reading, plus one run) | `composed-statusline.sh`, `proposal-watcher.sh`, `finding-count.sh` read; the watchers and statusline were run and returned 0. Not tested. |

Tests that exist but only check text: `test_judge_panel` (prose strings), `test_pipeline_wiring`, `test_survey` (mostly `assert "X" in file`). They keep the prose self-consistent. They do not show the behaviour happens.

## B. Prose-only (instructions to the model, unenforced)

| # | Claim (file:line) | Verdict | Evidence |
|---|---|---|---|
| B1 | "Risk tier ... locks the model each subagent and judge runs on (Haiku -> Sonnet -> Opus)" (README:86; mermaid README:70) | prose-only, and partly untrue for judges | assay.md:197-207: "The lead dispatches every subagent ... with the tier's default model". Inline execution (TRIVIAL/LOW, most MEDIUM; assay.md:215) uses the session model. Judges use per-judge models "not [the] risk tier" (judge-panel:123, 129-131). |
| B2 | Tier "caps the effort budget" (README:86) | prose-only | assay.md:185-195. The subagent-count limit is tracked by the lead. The tool-call ceiling is "advisory"; the doc says models do not reliably tally themselves and "enforcement is deferred". |
| B3 | Tier "sets whether the TDD gate bites" (README:86) | prose-only | `tdd_required()` (`assay_config.py:122`) computes the boolean. The model decides whether to call or obey it. |
| B4 | "red run is captured, inspected, and checked before any implementation edit" (README:20) | prose-only | tdd-loop SKILL:33-70, 160-168; assay.md:254-267. Check 9 reads the model's own `state.json.tdd`. See Top-5 #3. |
| B5 | "Import and fixture errors are rejected as false reds" (CHANGELOG:84; done-gate:113-116) | prose-only | The classification is done by the model reading its own `reason` string. No regex or code anywhere. |
| B6 | "A diff-aware pre-pass narrows the judge set" (README:86) | prose-only | judge-panel:135-178. It is a haiku subagent dispatched by the lead. No code. The fail-safe "treat every tag as present" is also prose. |
| B7 | "Every judge runs in a fresh context" (README:88; judge-panel:8, 356-385) | prose-only | Depends on the lead calling the Agent tool per judge. Nothing verifies it. |
| B8 | "the lead re-opens every cited location before a concern reaches you" (README:48; judge-panel:257-307) | prose-only, and partly overclaimed | The vet pass is the lead re-reading. judge-panel:305-307 allows LOW/MEDIUM to vet only concerns with a `file:line` citation; uncited ones go to `log_for_later` unvetted. |
| B9 | "every drop is counted" (README:48; judge-panel:438-440) | prose-only | The model writes `dropped`. The recorder accepts absence as 0 (`assay_record.py:109`). |
| B10 | "engineer commits; assay never auto-commits" (README:56; implement.md:118; commit-protocol:94, 179) | prose-only | No PreToolUse hook in this repo. A model that runs `git commit` is not blocked. `hooks/git/commit-msg` is a security gate, not an approval gate. `--no-verify` skips it (commit-protocol:94 forbids it in prose only). done-gate:179-186 relies on the external hookify plugin and a `$HOME/.claude/hooks/done-gate-rules.md` that this repo does not ship. |
| B11 | "`/implement` ... stops before committing and queues the diff" (README:56) | prose-only | implement.md:46 "Do not invoke commit-protocol". No flag in assay.md for a stop-before-Check-8 mode other than `--dry-run`. |
| B12 | HIGH/CRITICAL mandatory judges 17 Karpathy, 21 Failure Mode, 18 Threat Modeler (judge-panel:51-58) | prose-only | The hook enforces only the Security judge (`MANDATORY_JUDGE = "security"`, `check_mandatory_judges.py:28`). Aggregation rule 0 is prose. |
| B13 | done-gate "blocks the commit" (done-gate:3, 8) | prose-only | The gate is a skill the model runs and reports on. "Hookify Integration" (done-gate:177-186) is conditional on an external plugin. |
| B14 | done-gate Checks 2-6 (tests, lint, types, debug code) | prose-only | The model runs the commands and judges the output. No script. |
| B15 | Spec escalation gate (README:50; assay.md:90-121) | prose-only | assay.md:121: "a judgment, not a regex". Logged to the run record by the model. |
| B16 | "/spec grills ... minimum eight" questions (README:52) | prose-only | spec-builder:111. |
| B17 | "/to-tickets" slices vertically, DAG "validated acyclic" (README:54; CHANGELOG:186) | prose-only | ticket-board:218-219. No script in `scripts/` for tickets. |
| B18 | "`/qa` ... never a fix in that session" (README:58; qa-queue description) | prose-only | Instruction only. |
| B19 | "survey ... re-opens every cited file:line", "read-only", "nothing reaches the board without your pick" (README:44-46) | prose-only | `survey_auto()` in `assay_config.py` returns the setting only. `test_survey.py:86` greps the text for "never edits". |
| B20 | `survey.auto` promotion bar, `max_promote_per_cycle` (CONFIG:147-158) | prose-only | The config reader validates values. The bar is applied by the model (survey SKILL:230). |
| B21 | Steps 12.5/13 cadence checks (stamp file older than N days) (assay.md:454-478) | prose-only | The lead is told to read a stamp file. No cron or hook. Curation is "weekly" only if `/assay` is run. |
| B22 | mcp-router "loads only the MCPs relevant ... Prevents context bloat" (mcp-router:8; description) | prose-only, doubtful | The skill can only run `claude mcp list` and pick which tools to use (:128-136). Nothing here can unload an MCP server from a session. |
| B23 | project-memory "Caps at 500 entries; archives oldest 100" (project-memory description) | prose-only | No script. |
| B24 | session-recall "Garbage collects transcripts older than 90 days" (description) | prose-only | No script. |
| B25 | skill-curator "Tracks invocation counts in skill-stats.json" (description; :78) | prose-only, depends on absent code | Relies on `skill-stats-tracker.js`, a PostToolUse hook not in this repo. |
| B26 | operator-model "reads at the start of every session" (description) | prose-only | No SessionStart hook loads it. It is loaded only via `/assay` Step 2 or a model's choice. |
| B27 | postmortem "auto-fires on halt" (README:115; assay.md:612+) | prose-only | The lead is told to invoke it. |
| B28 | Context-load "loaded on every run" for glossary (README:113; assay.md:128) | prose-only | Step 2 1b instruction. |
| B29 | "Artifact Reference Protocol", "Structured Delegation Brief rejected if incomplete" (assay.md:221-230, 277-285) | prose-only | "Lead validates all four fields" is an instruction to the model. |
| B30 | Commit-protocol "never force-push, never amend unasked, never push to main" (commit-protocol:93-123) | prose-only | No hook or wrapper. |
| B31 | "Hard Constraints" lists (assay.md:645-676; judge-panel:425-445; done-gate:231-239) | prose-only | Pure instruction, apart from the security-judge floor in A6. |

## C. Partially true

| # | Claim (file:line) | Verdict | Evidence |
|---|---|---|---|
| C1 | "Turn it on per clone: `git config core.hooksPath hooks/git`" (README:187) | partially true | Opt-in per clone. Applies only to a repo containing `scripts/check_mandatory_judges.py` (Top-5 #1). In a target project it blocks every commit (fail-closed). |
| C2 | "never trusts the pipeline's tag output, so it still works when detection never ran" (README:191-193) | partially true | Detection is independent. The receipt is minted by a prose step from the model's `state.json.judges` (`write_judge_receipt.py:32-35`). The module admits it defeats a skipped step, not a forged receipt (`check_mandatory_judges.py:10-12`). |
| C3 | "`--no-verify` is not the answer" (README:206) | partially true | Correct as advice. `--no-verify` does skip commit-msg, and nothing prevents it. |
| C4 | "Check 8 never bypassed, even by `--force`" (assay.md:668) | partially true | The model must honour it. |
| C5 | "nine gate checks" run for each ticket (README:56) | partially true | At TRIVIAL only checks 4, 5, 8 apply; at LOW checks 2, 3 and 9 are skipped (done-gate:205-211). |
| C6 | README Mermaid "ship -> DONE GATE -> COMMIT" with "14 steps" (README:64-84, 104) | partially true | The diagram omits Steps 8.5 survey, 11.5 deploy, 12.5 cadence survey and 14b run record. |
| C7 | Step 8.5 / 12.5 survey fires "after the judges" (README:46) | partially true | Fires only at LOW+ when `survey.in_pipeline` is true (assay.md:339-343). |
| C8 | `/assay-stats` "four metrics ... each with a kill threshold" (assay-stats.md:3, README:120) | partially true | Four are documented, but first-pass approval has no kill line (assay-stats.md:33). A fifth output (survey funnel with its own kill) is undocumented in that table. |
| C9 | "Edit-after-review" measures whether the panel changed the diff (assay-stats.md:31) | partially true | It compares stat lines only (`assay_stats.py:115`). A rewrite with the same files, added and deleted counts reads as unchanged. |
| C10 | "Stage fire rate" (assay-stats.md:30) | partially true | Fire and eligibility are listed by the model. `STAGES` has no `deploy`, `curate` or `revise` fire tracking beyond names (`assay_record.py:50-64`). |
| C11 | CONTRIBUTING "Every hook/script has a shebang and exec bit" (CONTRIBUTING:292) | partially true | `test_hooks.py:11` globs `hooks/*.sh` and `scripts/*.sh` only. `hooks/git/commit-msg` and the `.py` scripts are not covered (commit-msg is executable). |
| C12 | `/assay-stats` note: resolve script "three levels up" with readlink (assay-stats.md:18-21) | partially true | Works for a symlink install (Path 3) only. |
| C13 | ChatGPT/Codex surface (README:144-150; INSTALL:5-14) | partially true | `.agents/skills/` has 18 skills plus 13 `source-command-*`; `source-command-assay-stats` is missing (14 commands in Claude vs 13). The Codex copies rewrite paths to `~/.Codex/...` (e.g. done-gate copy :106) while `assay_config.py:30` and the recorder default to `~/.claude/`. The `assay:` prefix in `assay:source-command-assay` is unverified. The copies are generated; no test checks they stay in sync (`test_codex_surface.py` checks frontmatter only). |
| C14 | "Install: Option A ... Restart Claude Code. /assay should now be available" (README:152-166; INSTALL:16-30) | partially true / unbacked | The manifest exists and is valid per tests. `~/.claude/plugins/local/` as an auto-loader path is not evidenced and, to my knowledge, is not a documented discovery route (marketplace or `--plugin-dir` are). Nothing tests it. |
| C15 | "Personalize: `personalize.sh "<name>" "<p1>" "<p2>"`" (README:268; INSTALL:78) | partially true | The script reads only `$1-$3` (`personalize.sh:30-32`). INSTALL.md:78 passes a 4th arg (`<project-3>`) that is silently ignored. It rewrites `.claude/**/*.md` only, so `.agents/skills`, `CONFIG.md`'s email string and `hooks/` are untouched; CONFIG.md:174 lists the email as swappable, but the script does not do it. |
| C16 | "Dependencies: None required" (README:275) | partially true | Scripts need `python3` (3.11+). Step 11.5 invokes `ecc:canary-watch` (assay.md:433), which is an `ecc` plugin. mcp-router lists `ecc:*` names (:19-114). CHANGELOG:217-220 says all uninstalled-plugin delegation was removed. |
| C17 | "Required directories" (INSTALL:83-93) | partially true | Creates `specs/active` and `specs/shipped`, but spec-builder writes flat `specs/<id>.md` plus `_index.md` (spec-builder:170-188). It omits `findings/`, `tickets/` and `last-survey-run.txt` (created on demand, unverified). |
| C18 | "Skills ... self-contained enough to run without the global config" (INSTALL:100) | unbacked / partially true | Skills cite `~/.claude/CLAUDE.md` for risk tiers and the completion contract. CONFIG.md:226-252 supplies only a minimal template. |
| C19 | done-gate "Check Sequence 1-7 then 9 then 8" | partially true | The numbering is out of order by design (done-gate:144-148). "Nine checks" ordering reads confusingly but is documented. |
| C20 | judge-panel Token Budget "CRITICAL: 16-25 judges" (:409) | partially true | CRITICAL means all of Tier 1 and Tier 2 (21) plus the relevant Tier 3 (up to 8); the range is an estimate, not enforced. |
| C21 | README commit-gate trailer false-positive rate via `git log --grep` (README:200-202) | partially true | The grep works only if the user's repo has the hook enabled (see C1). |
| C22 | "`/morning` read-only", "`/eod` gated writes" (README:116-117) | partially true | Instruction-level only (prose-only). Listed here because the descriptions say "never" while no hook enforces it. |
| C23 | "Hooks ... All five skip proposals whose `_proposal_metadata.md` ... promoted/rejected" (hooks/README:21-23) | untrue, see D5 | Only `proposal-watcher.sh` does. |
| C24 | CONFIG.md "personalize.sh writes it [the runtime config] on install" (CONFIG:118) | verified | `personalize.sh:70-76` runs `--init`. |
| C25 | README "Tested" list (README:134) | partially true | Items listed are tested. The list omits that most tests are text assertions over the markdown. |
| C26 | README commit gate "Merges ... not covered" (README:238) | verified (same as A12) | n/a |

## D. Untrue or stale

| # | Claim (file:line) | Verdict | Evidence |
|---|---|---|---|
| D1 | "`/assay-stats` ... is the pipeline earning its cost" (description and README:120) | untrue as framed | assay-stats.md:50-56 itself says it cannot compare with or without `/assay`; it reports which stages are live. No cost/benefit figure beyond median tokens. |
| D2 | "Status: v0.1.1" (README:10) | stale | `plugin.json:4` is 0.2.0; `pyproject.toml:313` is 0.1.1; CHANGELOG has a 0.2.0 heading (no date, no compare link, placed above `[Unreleased]`). |
| D3 | CHANGELOG:161 "Plugin manifest: 18 skills, 14 commands, 5 hooks" | untrue | plugin.json has no hooks key and no "14" or "5". It lists 13 commands in prose (omits `/assay-stats`). Only the skill count is test-pinned. |
| D4 | "**5 hooks**" (README:126; hooks/README:21) | untrue as stated | 3 are hooks (2 SessionStart, 1 statusLine); 2 are helper scripts. The 6th file, `hooks/git/commit-msg`, is not counted. None is auto-registered by `plugin.json`. |
| D5 | hooks/README:21-23 "All five ... Skip proposals whose `_proposal_metadata.md` contains `# Status: promoted`/`rejected`" | untrue | `proposal-count.sh:15-21` counts any subdir with SKILL.md. Reproduced: 3 proposals (1 pending, 1 promoted, 1 rejected): count=3, banner "3 ... pending", list shows 1; statusline `📋 3`. |
| D6 | hooks/README:29 "scripts already live at `~/.claude/hooks/<name>.sh` as symlinks (or copies)" | untrue | No install path, script or doc does this (INSTALL.md has no hooks section). |
| D7 | hooks/README:95 "single-digit milliseconds" | unbacked | Not measured anywhere. |
| D8 | hooks/README:71 composed statusline runs caveman "if present" | partially true | `composed-statusline.sh:9-11` skips it when it is a symlink; the doc does not say so. |
| D9 | README:94-95 demo GIF commented out "once recorded" | stale | `demo/assay.gif` (188 KB) exists. |
| D10 | CONTRIBUTING:282 "`tests/` does not test application logic - there is none" | untrue | `scripts/` has 1,600+ lines of logic with 600+ lines of tests (`test_mandatory_judges.py`, `test_assay_instrumentation.py`, `test_config.py`, `test_survey.py`). |
| D11 | CONTRIBUTING:285-294 test table (8 files) | stale | 13 test files exist. Missing from the table: `test_survey`, `test_assay_instrumentation`, `test_mandatory_judges`, `test_decode_safety`, `test_codex_surface`. |
| D12 | CONTRIBUTING:274 "CI runs exactly what you can run locally" | partially true / stale | CI also runs `uv sync --locked` (`ci.yml:389`); `lefthook.yml` points at author-specific global hooks (`~/.config/git/hooks`). |
| D13 | CHANGELOG omits shipped user-facing work | stale | No entry for the mandatory-judge commit-msg gate and gitleaks (commits 026ba49..008e45f), Codex/ChatGPT packaging (589f44b), per-judge model assignment, or CI pinning and dependabot (90a9ef6). CONTRIBUTING:305 requires entries. |
| D14 | CHANGELOG:217-220 "All live delegation to uninstalled plugins" removed | untrue | `assay.md:433` still says "Invoke **ecc:canary-watch**". The dead-plugin test checks a short denylist (`test_pipeline_wiring.py:19-26`) that does not include it. |
| D15 | assay.md references commands that do not exist: `/share` (:482, 501, 638), `/curate` (skill-curator:3, 144, 257, 294, 304, 329), `/done-gate` (done-gate:174, 186) | untrue | No `.claude/commands/share.md`, `curate.md` or `done-gate.md`. `/implement review` (implement.md:70, 73, 118) is a documented form with no entry in its `argument-hint` or Invocation list. The proposal banner points at `/skill-curator`, also not a command. |
| D16 | INSTALL "Verify: `/assay "test task - print hello"`" (INSTALL:106) | unbacked | Not tested; with Path 2 the script calls fail (Top-5 #5). |
| D17 | INSTALL:30 "Skills surface via the Skill tool's available list" | unbacked | Not testable here. |
| D18 | README:14-16 "Why" describes failure modes of agentic coding | unbacked (framing) | See E. |
| D19 | README:29-42 diagram: `/implement -.->|queued diffs| C["you commit"]` | partially true | `/implement review` is the stated path (implement.md:73), not in the diagram or invocation list. |
| D20 | judge-panel:263-265 "Twenty-nine fresh-context reviewers ... produce concerns faster than they produce signal" (README:48) | unbacked | No drop-rate data anywhere in the repo; the spec doc says the log was empty at ship (docs/superpowers/specs/2026-07-30-...:45-48). |

## E. Unbacked outcome claims (benefits with no measurement)

| # | Claim (file:line) | Verdict | Evidence |
|---|---|---|---|
| E1 | "Assay is the guardrail layer ... refuses to let the second kind quietly become the first" (README:16) | unbacked | No before/after data. assay-stats.md:50-56 says only an A/B would show it, and none exists. |
| E2 | "An agent's ceiling is the quality of your feedback loops" (README:21) | unbacked | A thesis; no experiment. |
| E3 | "A standards-clean diff that solves a slightly different problem does not ship" (README:88) | unbacked and prose-only | The spec axis is in judge-panel:387-399 only. |
| E4 | Per-judge models "collapse panel cost without dropping a single judge" (judge-panel:123) | unbacked | No cost figure; the token budget (:401-411) is an estimate. |
| E5 | Two-axis judging and the vet pass improve review quality ("only worth paying if the false-positive rate is material", judge-panel:300-303) | unbacked | The doc itself says it is "instrumented precisely so that question gets answered with data". The data does not exist in the repo. |
| E6 | Survey: "fires ... because a cadence nobody automates is a cadence nobody runs" (README:46) | unbacked | The cadence is a stamp-file check inside `/assay`; not automated outside it. |
| E7 | Vertical slicing proves "integration at the first commit" (README:54) | unbacked | Design claim only. |
| E8 | `/architecture` "entropy control ... every few days" (command description) | unbacked | CHANGELOG:12-15 admits the cadence is not automated. |
| E9 | First-pass approval is "the number the whole pipeline exists to move" (assay-stats.md:33) | unbacked | No baseline or data. The spec dated 2026-07-30 estimates about 4 lifetime `/assay` invocations. |
| E10 | Cache discipline guidance (assay.md:11-20) | unbacked | Labelled "guidance, not a hard mechanism" by the doc itself. |
| E11 | "Patterns adapted from Anthropic's multi-agent research system" (plugin.json:3, README:23) | partially true | The design note (assay.md:678-680) says "architectural moves, not performance promises". No performance claim is made; none is measured. |

## Notes for the main session (facts that may be worth remembering)
- Repo owner and operator per CONFIG/plugin.json: Brandon Shay (github shadybad). The run log (`~/.claude/memory/global/assay-runs.jsonl`) is not in the repo, so the "is it working" data was not available to this audit.
- No file in the repo was modified. Scratch copies and test runs are under the session scratchpad only.
