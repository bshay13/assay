"""Validate the ChatGPT/Codex skill surface shipped with the repository."""

from __future__ import annotations

from conftest import ROOT, parse_frontmatter

CODEX_SKILLS = ROOT / ".agents" / "skills"
ASSAY_SKILL = CODEX_SKILLS / "source-command-assay" / "SKILL.md"


def test_codex_assay_skill_is_shipped():
    assert ASSAY_SKILL.is_file(), "ChatGPT/Codex assay skill is missing"
    frontmatter = parse_frontmatter(ASSAY_SKILL.read_text())
    assert frontmatter == {
        "name": "source-command-assay",
        "description": "Migrated source command `assay`",
    }
    assert "# /assay — Master Orchestrator" in ASSAY_SKILL.read_text()


def test_codex_supporting_skills_have_frontmatter():
    skill_files = sorted(CODEX_SKILLS.glob("*/SKILL.md"))
    assert skill_files, "ChatGPT/Codex supporting skills are missing"
    for skill_file in skill_files:
        frontmatter = parse_frontmatter(skill_file.read_text())
        assert frontmatter and frontmatter.get("name"), f"missing frontmatter: {skill_file}"
        assert frontmatter.get("description"), f"missing description: {skill_file}"


def test_codex_surface_is_generated_from_claude_source():
    """`.agents/skills` must equal what the generator renders. Edit `.claude/`, then
    run `python3 scripts/build_codex_surface.py`."""
    import subprocess
    import sys

    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_codex_surface.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr


def test_codex_surface_has_no_split_brain_state_paths():
    leaks = [
        str(p.relative_to(ROOT))
        for p in CODEX_SKILLS.rglob("*.md")
        if ".Codex" in p.read_text() or "~/.codex" in p.read_text()
    ]
    assert not leaks, f"state must stay under ~/.claude on every surface: {leaks}"


def test_every_command_has_a_codex_skill():
    for cmd in (ROOT / ".claude" / "commands").glob("*.md"):
        assert (CODEX_SKILLS / f"source-command-{cmd.stem}" / "SKILL.md").is_file(), cmd.stem
