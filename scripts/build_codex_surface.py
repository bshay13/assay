#!/usr/bin/env python3
"""Render the ChatGPT/Codex skill surface (.agents/skills) from .claude/.

`.claude/` is the single source of truth. `.agents/skills/` is generated, never
edited by hand: a hand-edited copy drifts, and it did (state paths became
`~/.Codex/...` while the scripts kept writing `~/.claude/...`, a split brain).

Usage:
    python3 scripts/build_codex_surface.py            # rewrite .agents/skills
    python3 scripts/build_codex_surface.py --check    # exit 1 if it is stale

What changes between surfaces, and nothing else:
  * CLAUDE.md -> AGENTS.md (Codex's project-instruction file).
  * A short preamble telling the agent how Claude-only constructs (the Agent
    tool, opus/sonnet/haiku aliases) map onto Codex.
Runtime state stays under ~/.claude/ on both surfaces, because the Python
helpers and hooks read and write there. One state directory, not two.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_SKILLS = ROOT / ".claude" / "skills"
SRC_COMMANDS = ROOT / ".claude" / "commands"
OUT = ROOT / ".agents" / "skills"

PREAMBLE = """\
> **Codex notes (generated; edit the `.claude/` source, not this file).**
> - Where this document says to dispatch a subagent or use the Agent tool, Codex
>   has no equivalent: run that step yourself, sequentially, in a clean pass, and
>   keep its output separate from your working notes.
> - Model aliases `opus` / `sonnet` / `haiku` mean "the most capable / the default /
>   the fastest model available to you". Use the closest you have.
> - Runtime state lives under `~/.claude/` on every surface; do not create a
>   second state directory.

"""


def _split_frontmatter(text: str) -> tuple[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.DOTALL)
    return (m.group(1), text[m.end() :]) if m else ("", text)


def _translate(body: str) -> str:
    return body.replace("CLAUDE.md", "AGENTS.md")


def render() -> dict[pathlib.Path, str]:
    """Map output path -> content for the whole generated surface."""
    files: dict[pathlib.Path, str] = {}

    for skill_md in sorted(SRC_SKILLS.glob("*/SKILL.md")):
        front, body = _split_frontmatter(skill_md.read_text(encoding="utf-8", errors="replace"))
        rel = skill_md.parent.relative_to(SRC_SKILLS)
        files[OUT / rel / "SKILL.md"] = (
            f"---\n{_translate(front)}\n---\n\n{PREAMBLE}{_translate(body.lstrip(chr(10)))}"
        )
        for extra in sorted(p for p in skill_md.parent.rglob("*") if p.is_file()):
            if extra != skill_md:
                files[OUT / extra.relative_to(SRC_SKILLS)] = _translate(
                    extra.read_text(encoding="utf-8", errors="replace")
                )

    for cmd in sorted(SRC_COMMANDS.glob("*.md")):
        _, body = _split_frontmatter(cmd.read_text(encoding="utf-8", errors="replace"))
        name = f"source-command-{cmd.stem}"
        files[OUT / name / "SKILL.md"] = (
            f'---\nname: "{name}"\ndescription: "Migrated source command `{cmd.stem}`"\n---\n\n'
            f"# {name}\n\n"
            f"Use this skill when the user asks to run the migrated source command "
            f"`{cmd.stem}`.\n\n"
            f"{PREAMBLE}## Command Template\n\n{_translate(body.lstrip(chr(10)))}"
        )
    return files


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if the output is stale")
    args = ap.parse_args(argv)

    want = render()
    have = {p for p in OUT.rglob("*") if p.is_file()} if OUT.exists() else set()

    if args.check:
        stale = sorted(
            str(p.relative_to(ROOT))
            for p in set(want) | have
            if p not in want
            or p not in have
            or p.read_text(encoding="utf-8", errors="replace") != want[p]
        )
        if stale:
            print("stale generated files (run scripts/build_codex_surface.py):", file=sys.stderr)
            for s in stale:
                print(f"  {s}", file=sys.stderr)
            return 1
        return 0

    if OUT.exists():
        shutil.rmtree(OUT)
    for path, content in want.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    print(f"wrote {len(want)} files under {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
