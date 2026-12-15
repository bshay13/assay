# CLAUDE.md

assay is a Claude Code plugin: markdown commands, skills, shell hooks, and a pytest suite that checks the plugin's structure. Public repo: `github.com/bshay13/assay`.

## Live configuration

The skills and commands under `~/.claude/` are symlinks into this repo's `.claude/`. An edit here changes Brandon's Claude Code setup on the next session. A push publishes it.

## Layout

- `.claude/commands/` - slash commands (`/assay`, `/spec`, `/to-tickets`, `/implement`, `/qa`, ...)
- `.claude/skills/` - skills, one directory per skill with a `SKILL.md`
- `.agents/skills/` - Codex packaging of the same skills
- `hooks/` - shell hooks
- `tests/` - structure tests (CI gate)
- `CONFIG.md` - per-install settings file format

## Commands

```bash
uv sync
uv run pytest                        # structure tests
uv run pytest -k <substring>         # one test by name
uv run ruff check .
uv run ruff format --check .         # CI uses --check
```

## Conventions

- Conventional Commits. User-facing changes go under `[Unreleased]` in `CHANGELOG.md`.
- The structure tests enforce invariants: skill and command names match their directories and filenames, relative doc links resolve, and the judge roster holds 29 judges.

## Division of labor

- **Plans:** strategic and architectural roadmaps come from ChatGPT and land in `plans/current_plan.md`. Read it before starting planned work. Do not rewrite it; flag disagreements to Brandon.
- **Research:** external docs, API specs and research syntheses come from Gemini Pro / NotebookLM and land in `research/`. Treat them as source grounding and cite the file you used.
- **Execution:** the coding agent (Claude Code or Codex) is the engineering executor and orchestrator. It turns the plan into changes, delegates, and verifies.

## Verification

Never mark a task complete on an assumption. Completion needs observable evidence: a passing test suite, a zero exit code, or a verified build. Report the command that produced the evidence. If a check fails or was skipped, say so.

## Output

Brandon reads output in Ghostty and reviews diffs in VS Code.

- Plain GitHub-flavored markdown. No raw ANSI escape sequences, no color codes, and no box-drawing art in prose.
- Keep lines and tables narrow enough to wrap cleanly at standard terminal width.
- Reference files with workspace-relative paths, as `path/to/file.md:42`.
- Keep diffs small and reviewable: one concern per change, no drive-by reformatting.
