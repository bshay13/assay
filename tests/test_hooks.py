"""Shell hooks and scripts must have a shebang and the executable bit set."""

from __future__ import annotations

import os

import pytest
from conftest import ROOT

SCRIPTS = sorted((ROOT / "hooks").glob("*.sh")) + sorted((ROOT / "scripts").glob("*.sh"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_script_has_shebang(script):
    first_line = script.read_text().splitlines()[0]
    assert first_line.startswith("#!"), f"{script.name}: missing shebang"


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_script_is_executable(script):
    assert os.access(script, os.X_OK), f"{script.name}: not executable"


def test_gate_guards_a_repo_that_has_no_scripts_dir(tmp_path):
    """One assay clone can guard any repo via an absolute core.hooksPath."""
    import subprocess

    from conftest import ROOT

    repo = tmp_path / "other"
    repo.mkdir()

    def git(*a, check=True):
        return subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *a],
            cwd=repo,
            capture_output=True,
            text=True,
            check=check,
        )

    git("init", "-q")
    (repo / "README.md").write_text("hi\n")
    git("add", "-A")
    git("commit", "-qm", "init")
    git("config", "core.hooksPath", str(ROOT / "hooks" / "git"))
    assert not (repo / "scripts").exists()

    (repo / "notes.md").write_text("more words\n")
    git("add", "-A")
    assert git("commit", "-qm", "docs: notes", check=False).returncode == 0

    (repo / "auth").mkdir()
    (repo / "auth" / "session.py").write_text("x = 1\n")
    git("add", "-A")
    blocked = git("commit", "-qm", "feat: auth", check=False)
    assert blocked.returncode != 0
    assert "BLOCKED by the mandatory-judge gate" in blocked.stderr
