"""The Stop hook blocks an /assay run that never invoked judge-panel, and nothing else."""

from __future__ import annotations

import json
import subprocess
import sys

from conftest import ROOT

HOOK = ROOT / "hooks" / "assay-stop-gate.py"


def user(text):
    return json.dumps({"type": "user", "message": {"role": "user", "content": text}})


def tool(name, **inp):
    return json.dumps(
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [{"type": "tool_use", "name": name, "input": inp}],
            },
        }
    )


def run(tmp_path, lines, **extra):
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(lines) + "\n")
    payload = json.dumps({"transcript_path": str(t), **extra})
    p = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, text=True)
    assert p.returncode == 0
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_blocks_assay_run_without_judge_panel(tmp_path):
    out = run(tmp_path, [user('/assay "add x"'), tool("Edit", file_path="a.py")])
    assert out and out["decision"] == "block" and "judge-panel" in out["reason"]


def test_allows_when_skill_invoked(tmp_path):
    assert run(tmp_path, [user("/assay add x"), tool("Skill", skill="judge-panel")]) is None


def test_allows_when_judge_subagent_dispatched(tmp_path):
    lines = [user("/assay add x"), tool("Agent", description="Security judge", prompt="x")]
    assert run(tmp_path, lines) is None


def test_allows_non_assay_session(tmp_path):
    assert run(tmp_path, [user("fix the bug"), tool("Edit", file_path="a.py")]) is None


def test_allows_explicit_no_judges(tmp_path):
    assert run(tmp_path, [user('/assay "x" --no-judges')]) is None


def test_assay_stats_is_not_an_assay_run(tmp_path):
    assert run(tmp_path, [user("/assay-stats")]) is None


def test_second_stop_is_never_blocked(tmp_path):
    assert run(tmp_path, [user("/assay x")], stop_hook_active=True) is None


def test_fails_open_on_garbage(tmp_path):
    assert run(tmp_path, ["not json", user("/assay x")][:1]) is None
    p = subprocess.run([sys.executable, str(HOOK)], input="{", capture_output=True, text=True)
    assert p.returncode == 0 and not p.stdout.strip()


def test_hooks_json_wires_the_stop_hook():
    cfg = json.loads((ROOT / "hooks" / "hooks.json").read_text())
    cmd = cfg["hooks"]["Stop"][0]["hooks"][0]["command"]
    assert "assay-stop-gate.py" in cmd and "${CLAUDE_PLUGIN_ROOT}" in cmd


def expanded(args):
    """The two user entries Claude Code writes for a plugin slash command."""
    head = (
        "<command-message>assay:assay</command-message>\n"
        "<command-name>/assay:assay</command-name>\n"
        f"<command-args>{args}</command-args>"
    )
    body = "# /assay\n| `--no-judges` | Skip judge-panel. |"  # docs mention the flag
    return [
        user(head),
        json.dumps(
            {
                "type": "user",
                "message": {"role": "user", "content": [{"type": "text", "text": body}]},
            }
        ),
    ]


def test_plugin_command_form_is_gated_despite_docs_mentioning_flag(tmp_path):
    out = run(tmp_path, expanded('"add x" --dry-run'))
    assert out and out["decision"] == "block"


def test_plugin_command_form_honours_real_no_judges_arg(tmp_path):
    assert run(tmp_path, expanded('"add x" --no-judges')) is None
