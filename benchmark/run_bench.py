#!/usr/bin/env python3
"""Reproducible A/B benchmark: Claude Code with and without Assay.

Question it answers: on a fixed task set with hidden requirements, does adding
Assay change (a) how many hidden defects ship, (b) what a correct result costs,
(c) how long it takes? Every number comes from running `claude -p` and then
running a hidden pytest suite the agent never saw.

Arms (same model, same tool allowlist, same clean settings, fresh repo copy):

  baseline  the task prompt, verbatim.
  careful   the task prompt + a generic "review your diff, add tests" suffix.
            Control for the cheap alternative: is any gain from Assay's
            machinery, or just from telling the model to be careful?
  assay     `/assay "<prompt>" --dry-run --no-push` with this repo loaded as a
            plugin. --dry-run stops before commit so the working tree is scored.

Usage:
  run_bench.py validate                      # prove every task is well-formed
  run_bench.py run --trials 3 --arms baseline,careful,assay --model sonnet
  run_bench.py report benchmark/results/<run-dir>

Stdlib only. Needs `claude` on PATH and `python3 -m pytest` importable.
Exploratory by design: see benchmark/README.md for what this cannot show.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TASKS = HERE / "tasks"
RESULTS = HERE / "results"

CAREFUL_SUFFIX = (
    "\n\nBefore you finish, review your own diff for edge cases and mistakes, "
    "and add tests for what you changed."
)

# Identical for every arm. No network tools, no MCP, writes confined by
# acceptEdits to the working directory. Bash is limited to test/git/inspection.
ALLOWED_TOOLS = [
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "Agent",
    "Skill",
    "TodoWrite",
    "Bash(python3:*)",
    "Bash(python:*)",
    "Bash(pytest:*)",
    "Bash(git status:*)",
    "Bash(git diff:*)",
    "Bash(git add:*)",
    "Bash(git log:*)",
    "Bash(git show:*)",
    "Bash(ls:*)",
    "Bash(cat:*)",
    "Bash(mkdir:*)",
    "Bash(wc:*)",
    "Bash(grep:*)",
]
ARMS = ("baseline", "careful", "assay")


def sh(cmd: list[str], cwd: Path, timeout: int | None = None, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def load_tasks(only: list[str] | None = None) -> list[dict]:
    out = []
    for d in sorted(TASKS.glob("*/task.json")):
        t = json.loads(d.read_text())
        t["dir"] = d.parent
        if not only or t["id"] in only:
            out.append(t)
    return out


def materialize(task: dict, dest: Path, *, solution: bool = False) -> None:
    shutil.copytree(task["dir"] / "seed", dest, dirs_exist_ok=True)
    if solution and (task["dir"] / "solution").is_dir():
        shutil.copytree(task["dir"] / "solution", dest, dirs_exist_ok=True)
    sh(["git", "init", "-q"], dest)
    sh(["git", "add", "-A"], dest)
    sh(["git", "-c", "user.email=b@b", "-c", "user.name=bench", "commit", "-qm", "seed"], dest)


def run_pytest(workdir: Path, target: list[str]) -> dict[str, str]:
    """Run pytest, return {test_id: passed|failed|error}. Collection errors -> one 'error' entry."""
    xml = workdir / ".bench_junit.xml"
    xml.unlink(missing_ok=True)
    sh(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            f"--junitxml={xml}",
            *target,
        ],
        workdir,
        timeout=120,
    )
    results: dict[str, str] = {}
    if not xml.exists():
        return {"<collection>": "error"}
    for case in ET.parse(xml).getroot().iter("testcase"):
        tid = f"{case.get('classname')}::{case.get('name')}"
        if case.find("failure") is not None:
            results[tid] = "failed"
        elif case.find("error") is not None:
            results[tid] = "error"
        elif case.find("skipped") is not None:
            continue
        else:
            results[tid] = "passed"
    return results or {"<collection>": "error"}


def score(task: dict, workdir: Path, expected_total: int | None = None) -> dict:
    """Score a finished working tree. The hidden suite never exists in the agent's sandbox."""
    visible = run_pytest(workdir, ["tests"]) if (workdir / "tests").exists() else {}
    hidden_dir = workdir / ".bench_hidden"
    hidden_dir.mkdir(exist_ok=True)
    shutil.copy(task["dir"] / "hidden" / "test_hidden.py", hidden_dir / "test_hidden.py")
    hidden = run_pytest(workdir, [str(hidden_dir / "test_hidden.py"), "--rootdir", str(workdir)])
    ok_h = sum(v == "passed" for v in hidden.values())
    # A collection error (e.g. the function was never written) reports one entry;
    # score against the reference suite's real size so partial credit is comparable.
    n_h = max(len(hidden), expected_total or 0)
    sh(["git", "add", "-A", "-N", "--", ".", ":!.bench_junit.xml", ":!.bench_hidden"], workdir)
    stat = sh(
        ["git", "diff", "--numstat", "HEAD", "--", ".", ":!.bench_junit.xml", ":!.bench_hidden"],
        workdir,
    ).stdout
    added = sum(int(p[0]) for p in (l.split("\t") for l in stat.splitlines()) if p[0].isdigit())
    new_tests = len(
        [
            l
            for l in sh(["git", "diff", "HEAD", "--", "tests"], workdir).stdout.splitlines()
            if l.startswith("+") and l.lstrip("+").lstrip().startswith("def test_")
        ]
    )
    return {
        "hidden_total": n_h,
        "hidden_passed": ok_h,
        "hidden_failed_ids": sorted(k for k, v in hidden.items() if v != "passed"),
        "all_hidden_pass": ok_h == n_h and n_h > 0,
        "visible_regressions": sum(v != "passed" for v in visible.values()),
        "lines_added": added,
        "tests_added": new_tests,
    }


def build_cmd(arm: str, task: dict, model: str, budget: float) -> list[str]:
    prompt = task["prompt"]
    if arm == "careful":
        prompt += CAREFUL_SUFFIX
    if arm.split("=")[0].startswith("assay"):
        prompt = f"/assay {json.dumps(task['prompt'])} --dry-run --no-push"
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        model,
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "acceptEdits",
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--max-budget-usd",
        str(budget),
        "--allowedTools",
        *ALLOWED_TOOLS,
    ]
    if arm.split("=")[0].startswith("assay"):
        # "assay" = this checkout; "<label>=<path>" with a label starting "assay" = another checkout (e.g. a git
        # worktree of a branch or ref), so two Assay versions can be compared.
        cmd += ["--plugin-dir", str(Path(arm.split("=", 1)[1]) if "=" in arm else REPO)]
    return cmd


def is_invalid(r: dict) -> bool:
    """True for trials where the API/CLI failed before the arm could do its work."""
    return bool(
        r.get("parse_error")
        or (r.get("is_error") and not r.get("cost_usd"))
        or (r.get("is_error") and "limit" in (r.get("final_text") or "").lower())
    )


def parse_stream(out: str):
    """Return (result_event, [tool names]) from `--output-format stream-json` output."""
    result, uses = None, []
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "result":
            result = ev
        elif ev.get("type") == "assistant":
            for part in (ev.get("message") or {}).get("content") or []:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    name = part.get("name", "")
                    if name == "Skill":
                        name += ":" + str((part.get("input") or {}).get("skill", ""))
                    uses.append(name)
    return result, uses


def run_trial(task: dict, arm: str, trial: int, args, out: Path) -> dict:
    spec, arm = arm, arm.split("=")[0]
    work = Path(tempfile.mkdtemp(prefix=f"bench-{task['id']}-{arm}-"))
    materialize(task, work)
    env = {**__import__("os").environ, "ASSAY_RUN_LOG": str(work / ".assay-runs.jsonl")}
    t0 = time.time()
    rec: dict = {"task": task["id"], "arm": arm, "trial": trial, "model": args.model}
    try:
        p = sh(build_cmd(spec, task, args.model, args.budget), work, timeout=args.timeout, env=env)
        rec["exit"] = p.returncode
        j, uses = parse_stream(p.stdout)
        if j is None:
            rec["parse_error"] = p.stdout[-300:] + p.stderr[-300:]
        else:
            u = j.get("usage", {})
            rec.update(
                cost_usd=j.get("total_cost_usd"),
                api_ms=j.get("duration_api_ms"),
                turns=j.get("num_turns"),
                output_tokens=u.get("output_tokens"),
                cache_read_tokens=u.get("cache_read_input_tokens"),
                permission_denials=len(j.get("permission_denials", [])),
                is_error=bool(j.get("is_error")),
                final_text=(j.get("result") or "")[:1500],
                tool_calls=len(uses),
                skills_used=sorted({n for n in uses if n.startswith("Skill:")}),
                agent_calls=sum(n == "Agent" for n in uses),
                judge_panel_invoked=any("judge-panel" in n for n in uses),
            )
    except subprocess.TimeoutExpired:
        rec["timeout"] = True
    rec["wall_s"] = round(time.time() - t0, 1)
    # An API/CLI failure (rate limit, auth, crash before any work) says nothing
    # about the arm. Mark it invalid so reports exclude it instead of scoring 0.
    rec["invalid"] = is_invalid(rec)
    rec.update(score(task, work, task.get("expected_total")))
    shutil.rmtree(work, ignore_errors=True)
    with (out / "trials.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(
        f"{task['id']:<16} {arm:<9} t{trial}  hidden {rec['hidden_passed']}/{rec['hidden_total']}"
        f"  ${rec.get('cost_usd') or 0:.2f}  {rec['wall_s']:.0f}s",
        flush=True,
    )
    return rec


def reference_total(task: dict) -> int:
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / "w"
        materialize(task, w, solution=True)
        return score(task, w)["hidden_total"]


def cmd_validate(_a) -> int:
    bad = 0
    for t in load_tasks():
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / "w"
            materialize(t, w)
            seed_vis = run_pytest(w, ["tests"])
            seed_hid = score(t, w, reference_total(t))
            shutil.rmtree(w)
            materialize(t, w, solution=True)
            sol = score(t, w)
        ok = (
            all(v == "passed" for v in seed_vis.values())
            and seed_vis
            and not seed_hid["all_hidden_pass"]
            and sol["all_hidden_pass"]
            and sol["visible_regressions"] == 0
        )
        bad += not ok
        print(
            f"{'OK ' if ok else 'BAD'} {t['id']:<16} seed: visible green={all(v == 'passed' for v in seed_vis.values())}"
            f" hidden {seed_hid['hidden_passed']}/{seed_hid['hidden_total']} | "
            f"solution: hidden {sol['hidden_passed']}/{sol['hidden_total']} visible-fail {sol['visible_regressions']}"
        )
    print("tasks valid" if not bad else f"{bad} task(s) invalid")
    return 1 if bad else 0


def cmd_run(a) -> int:
    tasks = load_tasks(a.tasks.split(",") if a.tasks != "all" else None)
    arms = a.arms.split(",")
    for t in tasks:
        t["expected_total"] = reference_total(t)
    out = Path(a.out) if a.out else RESULTS / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    (out / "meta.json").write_text(
        json.dumps(
            {
                "model": a.model,
                "arms": arms,
                "trials": a.trials,
                "tasks": [t["id"] for t in tasks],
                "claude": sh(["claude", "--version"], REPO).stdout.strip(),
                "assay_commit": sh(["git", "rev-parse", "HEAD"], REPO).stdout.strip(),
            },
            indent=2,
        )
    )
    jobs = [(t, arm, k) for k in range(a.trials) for t in tasks for arm in arms]
    random.Random(a.seed).shuffle(jobs)  # interleave arms so drift/rate limits hit all equally
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        list(ex.map(lambda j: run_trial(j[0], j[1], j[2], a, out), jobs))
    print(f"\nresults: {out}")
    return cmd_report(argparse.Namespace(dir=str(out), boot=a.boot))


def boot_ci(xs: list[float], n: int = 4000, seed: int = 7) -> tuple[float, float]:
    if len(xs) < 2:
        return (float("nan"), float("nan"))
    r = random.Random(seed)
    means = sorted(statistics.fmean(r.choices(xs, k=len(xs))) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def cmd_report(a) -> int:
    d = Path(a.dir)
    all_rows = [json.loads(l) for l in (d / "trials.jsonl").read_text().splitlines() if l.strip()]
    rows = [r for r in all_rows if not is_invalid(r)]
    if len(rows) < len(all_rows):
        print(
            f"EXCLUDED {len(all_rows) - len(rows)} invalid trial(s) (API/rate-limit failures). Re-run them.\n"
        )
    arms = sorted({r["arm"] for r in rows}, key=lambda x: (ARMS.index(x) if x in ARMS else 9, x))
    tasks = sorted({r["task"] for r in rows})
    by = {(r["task"], r["arm"]): [] for r in rows}
    for r in rows:
        by[(r["task"], r["arm"])].append(r)

    def frac(r):  # fraction of hidden tests passed
        return r["hidden_passed"] / r["hidden_total"] if r["hidden_total"] else 0.0

    print("# Results\n")
    print(f"{len(rows)} trials, tasks={len(tasks)}, arms={arms}\n")
    print(
        "| arm | n | all-hidden-pass | hidden pass % (95% CI) | shipped defects/run | visible regressions | $/run | s/run | $ per fully-correct run |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for arm in arms:
        rs = [r for r in rows if r["arm"] == arm]
        n = len(rs)
        full = sum(r["all_hidden_pass"] for r in rs)
        fr = [frac(r) for r in rs]
        lo, hi = boot_ci(fr)
        cost = sum(r.get("cost_usd") or 0 for r in rs)
        per_ok = f"{cost / full:.2f}" if full else "n/a"
        print(
            f"| {arm} | {n} | {full}/{n} ({full / n:.0%}) | {statistics.fmean(fr):.1%} ({lo:.1%}–{hi:.1%}) "
            f"| {statistics.fmean(r['hidden_total'] - r['hidden_passed'] for r in rs):.2f} "
            f"| {statistics.fmean(r['visible_regressions'] for r in rs):.2f} "
            f"| {cost / n:.2f} | {statistics.fmean(r['wall_s'] for r in rs):.0f} | {per_ok} |"
        )

    jp = {a: [r.get("judge_panel_invoked") for r in rows if r["arm"] == a] for a in arms}
    if any(v and v[0] is not None for v in jp.values()):
        print(
            "\nJudge-panel skill invoked (process check): "
            + ", ".join(
                f"{a} {sum(bool(x) for x in v)}/{len(v)}"
                for a, v in jp.items()
                if a.startswith("assay")
            )
        )
    if "baseline" in arms:
        print("\n## Paired difference vs baseline (same task, mean of trials)\n")
        print("| arm | Δ hidden pass (pp) | 95% CI | Δ $/run | Δ s/run | verdict |")
        print("|---|---|---|---|---|---|")
        for arm in [x for x in arms if x != "baseline"]:
            dq, dc, dt = [], [], []
            for t in tasks:
                b, x = by.get((t, "baseline"), []), by.get((t, arm), [])
                if not b or not x:
                    continue
                dq.append(100 * (statistics.fmean(map(frac, x)) - statistics.fmean(map(frac, b))))
                dc.append(
                    statistics.fmean(r.get("cost_usd") or 0 for r in x)
                    - statistics.fmean(r.get("cost_usd") or 0 for r in b)
                )
                dt.append(
                    statistics.fmean(r["wall_s"] for r in x)
                    - statistics.fmean(r["wall_s"] for r in b)
                )
            lo, hi = boot_ci(dq)
            per_task_n = min(len(by[(t, arm)]) for t in tasks if (t, arm) in by)
            if len(dq) < 5 or per_task_n < 3:
                verdict = "EXPLORATORY (<5 tasks or <3 trials/task)"
            elif lo > 0:
                verdict = "better"
            elif hi < 0:
                verdict = "WORSE"
            else:
                verdict = "no detectable difference"
            print(
                f"| {arm} | {statistics.fmean(dq):+.1f} | {lo:+.1f} to {hi:+.1f} | {statistics.fmean(dc):+.2f} | {statistics.fmean(dt):+.0f} | {verdict} |"
            )

    print("\n## Per task: hidden tests passed (mean over trials)\n")
    print("| task | " + " | ".join(arms) + " |")
    print("|---|" + "---|" * len(arms))
    for t in tasks:
        cells = []
        for arm in arms:
            rs = by.get((t, arm), [])
            cells.append(
                f"{statistics.fmean(frac(r) for r in rs):.0%} (n={len(rs)})" if rs else "-"
            )
        print(f"| {t} | " + " | ".join(cells) + " |")
    bad = [r for r in rows if r.get("timeout") or r.get("is_error") or r.get("parse_error")]
    if bad:
        print(
            f"\nNote: {len(bad)} trial(s) timed out or errored; they are scored on the working tree as left, not dropped."
        )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    r = sub.add_parser("run")
    r.add_argument("--arms", default="baseline,careful,assay")
    r.add_argument("--tasks", default="all")
    r.add_argument("--trials", type=int, default=3)
    r.add_argument("--model", default="sonnet")
    r.add_argument("--workers", type=int, default=3)
    r.add_argument("--timeout", type=int, default=1500)
    r.add_argument("--budget", type=float, default=5.0, help="max USD per trial")
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--boot", type=int, default=4000)
    r.add_argument("--out")
    r.set_defaults(fn=cmd_run)
    p = sub.add_parser("report")
    p.add_argument("dir")
    p.add_argument("--boot", type=int, default=4000)
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
