"""Guard the things a stranger hits first: repo identity, version, personalize.sh."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tomllib

import pytest
from conftest import MANIFEST, ROOT

CANONICAL_OWNER = "bshay13"
DOCS = ["README.md", "INSTALL.md", "CONTRIBUTING.md", "CHANGELOG.md", "pyproject.toml"]


def test_no_stale_owner_in_urls():
    """Every github.com URL in docs and manifests points at the real owner."""
    files = [ROOT / d for d in DOCS] + [MANIFEST]
    bad = []
    for f in files:
        for m in re.finditer(r"github\.com/([A-Za-z0-9_.-]+)", f.read_text()):
            if m.group(1) not in {CANONICAL_OWNER, "shadcn", "Anthropics", "anthropics"}:
                bad.append(f"{f.name}: {m.group(0)}")
    assert not bad, bad


def test_version_has_one_source_of_truth():
    plugin = json.loads(MANIFEST.read_text())["version"]
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    readme = re.search(r"Status: v(\d+\.\d+\.\d+)", (ROOT / "README.md").read_text())
    changelog = re.search(r"^## \[?(\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(), re.M)
    assert plugin == pyproject, (plugin, pyproject)
    assert readme and readme.group(1) == plugin, (readme and readme.group(1), plugin)
    assert changelog and changelog.group(1) == plugin, (changelog and changelog.group(1), plugin)


@pytest.fixture
def repo_copy(tmp_path):
    dst = tmp_path / "repo"
    (dst / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts" / "personalize.sh", dst / "scripts")
    shutil.copy(ROOT / "scripts" / "assay_config.py", dst / "scripts")
    for d in (".claude", ".agents"):
        (dst / d / "skills" / "x").mkdir(parents=True)
        (dst / d / "skills" / "x" / "SKILL.md").write_text(
            "The engineer runs auto-co and margin-invest; Brandon too.\n"
            "Surface to the engineer: the engineer's call. Engineer-in-the-loop stays.\n"
        )
    return dst


def test_personalize_handles_special_chars_in_both_surfaces(repo_copy, tmp_path):
    env = {"HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin:/usr/local/bin"}
    (tmp_path / "home" / ".claude").mkdir(parents=True)
    r = subprocess.run(
        ["bash", str(repo_copy / "scripts" / "personalize.sh"), "R&D/Dana", "Acme/Co", "a.b"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 0, r.stderr + r.stdout
    for d in (".claude", ".agents"):
        text = (repo_copy / d / "skills" / "x" / "SKILL.md").read_text()
        assert text == (
            "R&D/Dana runs Acme/Co and a.b; R&D/Dana too.\n"
            "Surface to R&D/Dana: R&D/Dana's call. Engineer-in-the-loop stays.\n"
        ), (d, text)


def test_personalize_does_not_use_mapfile():
    """mapfile needs bash 4; stock macOS ships 3.2."""
    assert "mapfile" not in (ROOT / "scripts" / "personalize.sh").read_text()


def test_skills_do_not_name_the_original_author():
    """The skills address the human by role. A name here reads wrong to every other user."""
    hits = []
    for base in (".claude", ".agents"):
        for f in (ROOT / base).rglob("*.md"):
            if "Brandon" in f.read_text(encoding="utf-8", errors="replace"):
                hits.append(str(f.relative_to(ROOT)))
    assert not hits, hits
