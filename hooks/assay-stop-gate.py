#!/usr/bin/env python3
"""Stop hook: an /assay run may not end without having invoked judge-panel.

/assay Step 8 says "Always invoke the skill" — the panel decides which judges
fire, including none at TRIVIAL. In practice the model sometimes decides for
itself that review is unnecessary and finishes with "the judge panel did not
run". Prose cannot stop that; this hook can. It reads the session transcript
and, if the run was started with /assay but never called the judge-panel skill
(or a judge subagent), blocks the stop once and says what to do.

Deliberately narrow and fail-open: any parse problem, a run without /assay, an
explicit --no-judges, or a second stop attempt all allow the stop. It enforces
that the step happened, not that its verdict was good.

Stdlib only; works on the Python 3.9 that ships with macOS.
"""

import json
import re
import sys

_ASSAY = re.compile(r"/(?:assay:)?assay(?![\w-])")
_NAME = re.compile(r"<command-name>\s*(/[^<\s]+)\s*</command-name>")
_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)


def _texts(entry):
    msg = entry.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                yield part.get("text", "")


def _tool_uses(entry):
    msg = entry.get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        for part in content:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                yield part


def analyse(lines):
    """Return (assay_invoked, no_judges_flag, judge_step_done) from transcript lines."""
    assay = no_judges = judged = False
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") == "user":
            for text in _texts(entry):
                # Only the invocation counts. The expanded command body that
                # follows it is documentation and mentions --no-judges itself.
                name = _NAME.search(text)
                if name:
                    if _ASSAY.fullmatch(name.group(1)):
                        assay = True
                        args = _ARGS.search(text)
                        if "--no-judges" in (args.group(1) if args else ""):
                            no_judges = True
                elif text.lstrip().startswith("/") and _ASSAY.match(text.lstrip()):
                    assay = True
                    if "--no-judges" in text:
                        no_judges = True
        for use in _tool_uses(entry):
            name = use.get("name", "")
            args = use.get("input") or {}
            if name == "Skill" and "judge-panel" in str(args.get("skill", "")):
                judged = True
            if name in ("Agent", "Task"):
                keys = ("description", "subagent_type", "prompt")
                blob = " ".join(str(args.get(k, "")) for k in keys)
                if "judge" in blob.lower():
                    judged = True
    return assay, no_judges, judged


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if payload.get("stop_hook_active"):
        return 0  # one nudge only; never trap the session in a loop
    path = payload.get("transcript_path")
    if not path:
        return 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            assay, no_judges, judged = analyse(f)
    except OSError:
        return 0
    if assay and not no_judges and not judged:
        print(
            json.dumps(
                {
                    "decision": "block",
                    "reason": (
                        "/assay Step 8 has not run: judge-panel was never invoked. "
                        "Invoke the judge-panel skill now with the changeset and risk tier, "
                        "even for LOW or TRIVIAL (the skill decides which judges fire, "
                        "possibly none), apply any revise findings, then finish. "
                        "If a judge cannot run, say so explicitly in the final report."
                    ),
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
