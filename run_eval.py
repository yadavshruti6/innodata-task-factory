#!/usr/bin/env python3
"""Re-run validation for a coding-task package (Innodata Task Factory).

Usage (from the project root):
    python run_eval.py --task-id INNO-CLICK-001

What it does, honestly and observably:
  1. Checks out the task's base commit in a scratch git worktree.
  2. Applies the package's test_patch, runs fail_to_pass + pass_to_pass.
     Expected: fail_to_pass FAIL, pass_to_pass PASS.
  3. Applies the package's reference_patch, re-runs the same tests.
     Expected: everything PASSES.
  4. Prints a PASS/FAIL verdict and writes results/<TASK_ID>_eval.json
     plus the full pytest transcripts to results/<TASK_ID>_validation.log.

No results are invented: the verdict is computed only from the pytest
runs this script actually performed. Exit code 0 = validated, 1 = failed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# pytest -v lines look like:
#   tests/test_x.py::test_y[param with spaces] PASSED [ 33%]
# The node ID may contain spaces inside [...] params, so match lazily up
# to the status word that precedes the "[ NN%]" progress marker.
RESULT_RE = re.compile(
    r"^(tests/.+?)\s+(PASSED|FAILED|ERROR|SKIPPED)\s+\[\s*\d+%\]\s*$"
)


def run(cmd, cwd, env=None, log=None):
    """Run a command, stream its output to the log file, return (rc, text)."""
    merged_env = dict(os.environ)
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd, cwd=str(cwd), env=merged_env,
        capture_output=True, text=True,
    )
    text = ""
    if proc.stdout:
        text += proc.stdout
    if proc.stderr:
        text += proc.stderr
    if log is not None:
        log.write(f"\n$ {' '.join(str(c) for c in cmd)}\n")
        log.write(text)
        log.write(f"[exit code {proc.returncode}]\n")
        log.flush()
    return proc.returncode, text


def parse_pytest_verbose(text: str) -> dict[str, str]:
    """Parse `pytest -v` output into {node_id: PASSED|FAILED|ERROR|SKIPPED}."""
    results: dict[str, str] = {}
    for line in text.splitlines():
        m = RESULT_RE.match(line.strip())
        if m:
            results[m.group(1)] = m.group(2)
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--repo", default=str(ROOT / ".cache" / "click"))
    parser.add_argument("--package-dir", default=None)
    parser.add_argument("--venv-python", default=str(ROOT / ".venv" / "bin" / "python"))
    parser.add_argument("--results-dir", default=str(ROOT / "results"))
    parser.add_argument("--worktree", default=None)
    args = parser.parse_args(argv)

    package_dir = Path(args.package_dir or (ROOT / "task_packages" / args.task_id))
    results_dir = Path(args.results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    log_path = results_dir / f"{args.task_id}_validation.log"
    eval_path = results_dir / f"{args.task_id}_eval.json"
    worktree = Path(args.worktree or (ROOT / ".cache" / f"eval-{args.task_id}"))

    spec = json.loads((package_dir / "task_spec.json").read_text())
    tests = json.loads((package_dir / "tests.json").read_text())
    fail_to_pass = tests["fail_to_pass"]
    pass_to_pass = tests["pass_to_pass"]
    base_commit = spec["base_commit"]
    all_tests = fail_to_pass + pass_to_pass

    started = datetime.now(timezone.utc).isoformat()
    eval_data: dict = {
        "task_id": args.task_id,
        "repo_url": spec["repo_url"],
        "base_commit": base_commit,
        "source_commit": spec.get("source_commit"),
        "source_commit_message": spec.get("source_commit_message"),
        "started_utc": started,
        "phases": {},
        "verdict": "NOT_RUN",
    }

    with open(log_path, "w", encoding="utf-8") as log:
        log.write(f"# Validation log for {args.task_id}\n")
        log.write(f"# Started: {started} UTC\n")
        log.write(f"# base_commit: {base_commit}\n")
        log.write(f"# source_commit: {spec.get('source_commit')}\n")
        log.write(f"# fail_to_pass: {fail_to_pass}\n")
        log.write(f"# pass_to_pass: {pass_to_pass}\n")

        # --- prepare worktree at the base commit -------------------------
        repo = Path(args.repo)
        if worktree.exists():
            log.write(f"\n## Resetting existing worktree {worktree}\n")
            run(["git", "-C", str(worktree), "checkout", base_commit], cwd=ROOT, log=log)
            run(["git", "-C", str(worktree), "checkout", "--", "."], cwd=ROOT, log=log)
            run(["git", "-C", str(worktree), "clean", "-fd"], cwd=ROOT, log=log)
        else:
            log.write(f"\n## Creating worktree {worktree} at {base_commit}\n")
            rc, _ = run(
                ["git", "-C", str(repo), "worktree", "add", "--detach",
                 str(worktree), base_commit],
                cwd=ROOT, log=log,
            )
            if rc != 0:
                print("ERROR: could not create worktree at base commit")
                eval_data["verdict"] = "ERROR"
                eval_data["error"] = "worktree creation failed"
                eval_path.write_text(json.dumps(eval_data, indent=2) + "\n")
                return 1

        # Prove which click source pytest will import: the worktree's src
        # (PYTHONPATH) must win over the venv's editable install.
        env = {"PYTHONPATH": str(worktree / "src")}
        rc, out = run(
            [args.venv_python, "-c", "import click; print(click.__file__)"],
            cwd=worktree, env=env, log=log,
        )
        log.write(f"# click imported from worktree src: "
                  f"{str(worktree / 'src') in out}\n")

        # --- Phase A: base commit + test patch ---------------------------
        log.write("\n## Phase A: base commit + test_patch\n")
        rc, _ = run(
            ["git", "-C", str(worktree), "apply", str(package_dir / "test_patch.diff")],
            cwd=ROOT, log=log,
        )
        if rc != 0:
            print("ERROR: test_patch did not apply cleanly on the base commit")
            eval_data["verdict"] = "ERROR"
            eval_data["error"] = "test_patch failed to apply"
            eval_path.write_text(json.dumps(eval_data, indent=2) + "\n")
            return 1

        rc, out_a = run(
            [args.venv_python, "-m", "pytest", "-v", "--tb=short", *all_tests],
            cwd=worktree, env=env, log=log,
        )
        results_a = parse_pytest_verbose(out_a)
        eval_data["phases"]["base_with_test_patch"] = {
            "description": "base commit + test_patch applied (reference patch NOT applied)",
            "pytest_exit_code": rc,
            "results": {t: results_a.get(t, "NOT_COLLECTED") for t in all_tests},
        }

        # --- Phase B: base + test patch + reference patch ----------------
        log.write("\n## Phase B: base commit + test_patch + reference_patch\n")
        rc, _ = run(
            ["git", "-C", str(worktree), "apply",
             str(package_dir / "reference_patch.diff")],
            cwd=ROOT, log=log,
        )
        if rc != 0:
            print("ERROR: reference_patch did not apply cleanly")
            eval_data["verdict"] = "ERROR"
            eval_data["error"] = "reference_patch failed to apply"
            eval_path.write_text(json.dumps(eval_data, indent=2) + "\n")
            return 1

        rc, out_b = run(
            [args.venv_python, "-m", "pytest", "-v", "--tb=short", *all_tests],
            cwd=worktree, env=env, log=log,
        )
        results_b = parse_pytest_verbose(out_b)
        eval_data["phases"]["base_with_both_patches"] = {
            "description": "base commit + test_patch + reference_patch applied",
            "pytest_exit_code": rc,
            "results": {t: results_b.get(t, "NOT_COLLECTED") for t in all_tests},
        }

        # --- verdict ------------------------------------------------------
        phase_a = eval_data["phases"]["base_with_test_patch"]["results"]
        phase_b = eval_data["phases"]["base_with_both_patches"]["results"]
        a_ok = (
            all(phase_a.get(t) == "FAILED" for t in fail_to_pass)
            and all(phase_a.get(t) == "PASSED" for t in pass_to_pass)
        )
        b_ok = all(phase_b.get(t) == "PASSED" for t in all_tests)
        eval_data["verdict"] = "PASS" if (a_ok and b_ok) else "FAIL"
        eval_data["finished_utc"] = datetime.now(timezone.utc).isoformat()

        log.write("\n## Verdict\n")
        log.write(f"Phase A (fail_to_pass FAIL, pass_to_pass PASS): "
                  f"{'OK' if a_ok else 'NOT OK'}\n")
        log.write(f"Phase B (all PASS after reference patch): "
                  f"{'OK' if b_ok else 'NOT OK'}\n")
        log.write(f"VERDICT: {eval_data['verdict']}\n")

    eval_path.write_text(json.dumps(eval_data, indent=2) + "\n")

    print(f"Task {args.task_id}: verdict {eval_data['verdict']}")
    print(f"  Phase A (base + test patch):")
    for t in all_tests:
        print(f"    {phase_a.get(t)}  {t}")
    print(f"  Phase B (base + test + reference patch):")
    for t in all_tests:
        print(f"    {phase_b.get(t)}  {t}")
    print(f"  eval json: {eval_path}")
    print(f"  full log : {log_path}")
    return 0 if eval_data["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
