"""Deterministic coding-task factory (Innodata AI Hackathon 2026 — Task Factory).

Turns a real repository commit into a validated coding-task package WITHOUT
any LLM call: the task statement is rendered from a fixed template filled
with the commit message, the changed-file list and the test names.

Pipeline
--------
1. ``get_commit_info``  — metadata for a commit (SHA, parent, message, date).
2. ``split_diffs``       — code-only diff (``src/``) vs test-only diff (``tests/``).
3. ``extract_new_tests`` — pytest node IDs of tests added by the commit.
4. ``collect_pass_to_pass`` — neighbouring tests in the same files that
   existed before the commit (verified by ``pytest --collect-only`` at the
   base commit); used as regression (pass-to-pass) tests.
5. ``build_task_package`` — writes task_spec.json, reference_patch.diff,
   test_patch.diff, tests.json, a Dockerfile, and copies of the test files.

Only the Python standard library + subprocess (git / pytest) is used.
No API keys, no network calls to an LLM, no personal data.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_URL = "https://github.com/pallets/click"

# A test name token is "distinctive" if it is not a generic word. Used to
# find neighbouring pass-to-pass tests in the same file.
_GENERIC_TOKENS = {
    "test", "tests", "a", "an", "the", "is", "it", "of", "to", "in", "on",
    "for", "with", "and", "or", "not", "no", "empty", "new", "old",
}

# ---------------------------------------------------------------------------
# git helpers
# ---------------------------------------------------------------------------


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def get_commit_info(repo: Path, sha: str) -> dict:
    """Return metadata for ``sha``: full SHA, parent, message, date, author."""
    fmt = "%H%x00%P%x00%ad%x00%an%x00%s%x00%b"
    out = _git(repo, "log", "-1", f"--format={fmt}", "--date=short", sha)
    full, parents, date, author, subject, body = out.rstrip("\n").split("\x00")
    return {
        "sha": full,
        "parent": parents.split()[0],  # first parent = base commit
        "parents": parents.split(),
        "date": date,
        "author": author,
        "subject": subject,
        "body": body.strip(),
        "message": f"{subject}\n\n{body.strip()}".strip(),
    }


def split_diffs(repo: Path, info: dict) -> tuple[str, str]:
    """Return (reference_patch, test_patch) for the commit.

    reference_patch: diff of source files only (``src/``).
    test_patch:      diff of test files only (``tests/``).
    Docs / changelog / config changes are intentionally dropped.
    """
    parent, sha = info["parent"], info["sha"]
    reference_patch = _git(repo, "diff", parent, sha, "--", "src/")
    test_patch = _git(repo, "diff", parent, sha, "--", "tests/")
    return reference_patch, test_patch


def changed_files(repo: Path, info: dict, pathspec: str) -> list[str]:
    out = _git(repo, "diff", "--name-only", info["parent"], info["sha"], "--", pathspec)
    return [line for line in out.splitlines() if line.strip()]


# ---------------------------------------------------------------------------
# test discovery
# ---------------------------------------------------------------------------

_TEST_DEF_RE = re.compile(r"^\+def (test_\w+)\s*\(")
_CLASS_RE = re.compile(r"^[ +]class (\w+)")


def extract_new_tests(repo: Path, info: dict) -> dict[str, list[str]]:
    """Parse the test diff for newly added test functions.

    Returns {test_file: [test_function, ...]}. Class-scoped tests are
    reported as ``ClassName::test_name`` when the class line is visible in
    the diff context; top-level tests are reported bare.
    """
    test_patch = _git(repo, "diff", info["parent"], info["sha"], "--", "tests/")
    found: dict[str, list[str]] = {}
    current_file = ""
    current_class = ""
    for line in test_patch.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[len("+++ b/"):]
            current_class = ""
            continue
        m = _CLASS_RE.match(line)
        if m:
            current_class = m.group(1)
            continue
        m = _TEST_DEF_RE.match(line)
        if m and current_file.endswith(".py"):
            name = m.group(1)
            if current_class:
                name = f"{current_class}::{name}"
            found.setdefault(current_file, []).append(name)
    return found


def collect_tests_at_base(
    repo: Path, base_sha: str, test_files: list[str], python: str
) -> list[str]:
    """Collect pytest node IDs for ``test_files`` at the base commit.

    Uses a temporary git worktree so the main checkout is untouched.
    Returns node IDs such as ``tests/test_x.py::test_y`` (parametrised
    variants included, e.g. ``::test_y[True]``).
    """
    import tempfile

    worktree = Path(tempfile.mkdtemp(prefix="coding-factory-base-"))
    try:
        subprocess.run(
            ["git", "-C", str(repo), "worktree", "add", "--detach",
             str(worktree), base_sha],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [python, "-m", "pytest", "--collect-only", "-q", *test_files],
            cwd=worktree, capture_output=True, text=True,
        )
        node_ids: list[str] = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if "::" in line and not line.startswith(("==", "tests collected",
                                                      "no tests")):
                node_ids.append(line)
        return node_ids
    finally:
        subprocess.run(
            ["git", "-C", str(repo), "worktree", "remove", "--force",
             str(worktree)],
            capture_output=True, text=True,
        )
        shutil.rmtree(worktree, ignore_errors=True)


def pick_pass_to_pass(
    fail_to_pass: list[str], collected: list[str], limit: int = 5
) -> list[str]:
    """Pick regression tests: same file as a fail-to-pass test, sharing a
    distinctive name token with it, excluding the fail-to-pass tests."""
    fail_set = set(fail_to_pass)
    fail_files = {n.split("::")[0] for n in fail_to_pass}
    tokens: set[str] = set()
    for node in fail_to_pass:
        name = node.split("::")[-1].split("[")[0]
        tokens |= {t for t in name.split("_") if t not in _GENERIC_TOKENS}

    def score(node: str) -> int:
        name = node.split("::")[-1].split("[")[0]
        return sum(1 for t in name.split("_") if t in tokens)

    candidates = [
        n for n in collected
        if n.split("::")[0] in fail_files and n not in fail_set and score(n) > 0
    ]
    candidates.sort(key=score, reverse=True)
    return candidates[:limit]


# ---------------------------------------------------------------------------
# package building
# ---------------------------------------------------------------------------

DOCKERFILE_TEMPLATE = """# Task environment for {task_id}
# Base image: python:3.10-slim (repo requires Python >= 3.10).
# NOTE: this is a spec file. Do NOT build it on the hackathon VM
# (no Docker daemon there); it is validated by running pytest directly.
FROM python:3.10-slim

WORKDIR /app

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

# Check out the repository at the base commit (the task starting point).
RUN git clone {repo_url} . \\
    && git checkout {base_commit}

# Install the package (editable) and the test runner.
RUN pip install --no-cache-dir -e . \\
    && pip install --no-cache-dir pytest

# The test patch is applied by the harness before evaluation; the
# reference patch is the gold solution and must NOT be applied here.
CMD ["pytest", "tests/", "-x", "-q"]
"""


def render_prompt(template_path: Path, context: dict) -> str:
    template = template_path.read_text(encoding="utf-8")
    return template.format(**context)


def build_task_package(
    repo: Path,
    sha: str,
    task_id: str,
    out_dir: Path,
    prompt_template: Path,
    python: str,
    pass_to_pass: list[str] | None = None,
    test_command: str = "pytest tests/ -x -q",
) -> dict:
    """Build the full task package for ``sha`` into ``out_dir``.

    Returns the task_spec dict that was written to task_spec.json.
    """
    info = get_commit_info(repo, sha)
    if len(info["parents"]) != 1:
        raise ValueError(
            f"commit {sha} is a merge commit ({len(info['parents'])} parents); "
            "pick a single-parent commit"
        )
    reference_patch, test_patch = split_diffs(repo, info)
    if not reference_patch.strip():
        raise ValueError(f"commit {sha} has no source (src/) changes")
    if not test_patch.strip():
        raise ValueError(f"commit {sha} has no test (tests/) changes")

    new_tests = extract_new_tests(repo, info)
    if not new_tests:
        raise ValueError(f"commit {sha} adds no new test functions")
    fail_to_pass = [
        f"{path}::{name}"
        for path, names in sorted(new_tests.items())
        for name in names
    ]
    test_files = sorted(new_tests)

    if pass_to_pass is None:
        collected = collect_tests_at_base(repo, info["parent"], test_files, python)
        pass_to_pass = pick_pass_to_pass(fail_to_pass, collected)

    src_files = changed_files(repo, info, "src/")
    context = {
        "repo_url": REPO_URL,
        "base_commit": info["parent"],
        "commit_message": info["subject"],
        "commit_date": info["date"],
        "files_changed": "\n".join(f"- `{f}`" for f in src_files),
        "test_names": "\n".join(f"- `{t}`" for t in fail_to_pass),
        "test_command": test_command,
    }
    prompt = render_prompt(prompt_template, context)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "reference_patch.diff").write_text(reference_patch, encoding="utf-8")
    (out_dir / "test_patch.diff").write_text(test_patch, encoding="utf-8")
    (out_dir / "tests.json").write_text(
        json.dumps(
            {"fail_to_pass": fail_to_pass, "pass_to_pass": pass_to_pass},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "Dockerfile").write_text(
        DOCKERFILE_TEMPLATE.format(
            task_id=task_id, repo_url=REPO_URL, base_commit=info["parent"]
        ),
        encoding="utf-8",
    )

    # Copy the test files the package uses, as they exist AT THE SOURCE
    # COMMIT, so the package is self-contained for inspection.
    tests_dir = out_dir / "tests"
    tests_dir.mkdir(exist_ok=True)
    for path in test_files:
        content = _git(repo, "show", f"{info['sha']}:{path}")
        (tests_dir / Path(path).name).write_text(content, encoding="utf-8")

    spec = {
        "task_id": task_id,
        "prompt": prompt,
        "repo_url": REPO_URL,
        "base_commit": info["parent"],
        "source_commit": info["sha"],
        "source_commit_message": info["subject"],
        "source_commit_date": info["date"],
        "environment": {
            "dockerfile": "Dockerfile",
            "test_command": test_command,
        },
        "tests": {
            "fail_to_pass": fail_to_pass,
            "pass_to_pass": pass_to_pass,
        },
        "reward_spec": {
            "name": "unit_test_reward",
            "type": "UnitTestReward",
            "fail_to_pass": fail_to_pass,
            "pass_to_pass": pass_to_pass,
        },
    }
    (out_dir / "task_spec.json").write_text(
        json.dumps(spec, indent=2) + "\n", encoding="utf-8"
    )
    return spec


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Build a coding-task package from a real repo commit."
    )
    parser.add_argument("--repo", required=True, help="path to the git repo")
    parser.add_argument("--commit", required=True, help="commit SHA to convert")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--out", required=True, help="output package directory")
    parser.add_argument(
        "--prompt-template",
        default="prompts/coding_task_prompt.txt",
        help="path to the prompt template",
    )
    parser.add_argument(
        "--python", default=sys.executable,
        help="python with pytest, used for --collect-only at the base commit",
    )
    parser.add_argument(
        "--pass-to-pass", nargs="*", default=None,
        help="explicit pass-to-pass node IDs (default: auto-pick neighbours)",
    )
    args = parser.parse_args(argv)

    spec = build_task_package(
        repo=Path(args.repo),
        sha=args.commit,
        task_id=args.task_id,
        out_dir=Path(args.out),
        prompt_template=Path(args.prompt_template),
        python=str(Path(args.python).absolute()),  # absolute() on purpose:
        # resolve() would follow the venv symlink to /usr/bin/python3.12,
        # which has no pytest installed.
        pass_to_pass=args.pass_to_pass,
    )
    print(f"Built {args.task_id} from {spec['source_commit']}")
    print(f"  base_commit : {spec['base_commit']}")
    print(f"  fail_to_pass: {spec['tests']['fail_to_pass']}")
    print(f"  pass_to_pass: {spec['tests']['pass_to_pass']}")
    print(f"  output      : {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
