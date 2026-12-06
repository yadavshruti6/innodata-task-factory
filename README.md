# Task Factory — Innodata AI Hackathon 2026

A deterministic factory that turns **real code changes** and **programmatic charts** into
validated, reward-scored benchmark tasks for training and evaluating AI agents.

Built by **Shruti Yadav** — B.Tech ECE, IIIT Kota, Batch 2027 ·
[GitHub](https://github.com/yadavshruti6) ·
[LinkedIn](https://www.linkedin.com/in/shruti-yadav-57108a2a3/)

> **No LLM API key is used anywhere in this project.** Coding tasks are mined from real
> repository commits; visual tasks are drawn programmatically from data defined in code,
> and every correct answer is verified by recomputation — never by a model call.

## What it does

| Pipeline | Input | Output | Reward |
|---|---|---|---|
| **Coding** (`src/coding_factory.py`) | A real repo at a fixed base commit + its later fix commit | SWE-style task package with gold patch, fail-to-pass / pass-to-pass tests | Test-pass rate |
| **Visual** (`src/visual_factory.py`) | Data defined in code | Chart image + 4-option MCQ whose answer is computable from the data | `VisualMCQReward` (exact match) |

Both pipelines end the same way: a package in `task_packages/<TASK-ID>/` plus a
verification record in `results/<TASK-ID>_eval.json`. Nothing is marked "validated"
unless its eval file exists and says so.

## Architecture

```
Clone → Diff → Spec → Patch → Validate → Package
```

- **Clone** — the coding factory clones a real open-source repository at a pinned
  base commit.
- **Diff** — the genuine change between the base commit and the fix commit is extracted.
- **Spec** — a `task_spec.json` is written: task ID, prompt, tests, reward spec.
- **Patch** — the gold patch (coding) or the chart data (visual) that defines the
  ground truth.
- **Validate** — coding: the test suite is run before and after the patch;
  visual: the correct answer is recomputed from the chart data in code and asserted
  equal to the recorded answer.
- **Package** — `task_packages/<TASK-ID>/task_spec.json` (+ `image.png` for visual
  tasks) and `results/<TASK-ID>_eval.json`.

## Validated task packages

### Coding

#### INNO-CLICK-001 — ✅ Validated (verdict: PASS)

> **Status: validated by actually running pytest.** Phase A (base commit + test patch
> only): the fail-to-pass test FAILED and all 5 pass-to-pass tests PASSED. Phase B
> (base + test patch + reference patch): all 6 tests PASSED. Full transcripts in
> `results/INNO-CLICK-001_validation.log`; machine-readable results in
> `results/INNO-CLICK-001_eval.json`. Source commit
> `c4dd0cd968f61d0ee7a163af810bd695ed893ec3` — "Stop passing a deprecated command's
> help text through `gettext`" (2026-09-09, pallets/click); base commit
> `5e7cf6b6db197de4259e91b299bd4313beb481b4`.

| Field | Value |
|---|---|
| Task ID | `INNO-CLICK-001` |
| Repo | https://github.com/pallets/click |
| Fail-to-pass tests | `tests/test_commands.py::test_deprecated_help_text_is_not_translated` (1 — FAILED on base, PASSED after patch) |
| Pass-to-pass tests | 5 (all PASSED in both phases) |
| Validation status | **PASS** (run via `run_eval.py`, exit 0) |

### Visual — ✅ Validated

#### INNO-VIS-001 — Bar chart (Quarterly Revenue, FY 2026)

- **Question:** Look at the bar chart titled "Quarterly Revenue — FY 2026 ($M)".
  What was the company's revenue in Q3?
- **Options:** A. $42M · **B. $47M ✓** · C. $58M · D. $71M
- **Correct answer: B ($47M)** — recomputed from the chart data
  (Q1 42, Q2 58, Q3 47, Q4 71) and asserted in code.
- Files: `task_packages/INNO-VIS-001/task_spec.json`,
  `task_packages/INNO-VIS-001/image.png`, `results/INNO-VIS-001_eval.json`

#### INNO-VIS-002 — Line chart (Average Monthly Temperature, 2026)

- **Question:** Look at the line chart titled "Average Monthly Temperature — 2026 (°C)".
  In which month was the average temperature the highest?
- **Options:** A. June · **B. July ✓** · C. August · D. September
- **Correct answer: B (July, 31°C)** — the maximum of the monthly data
  (Jan 5 … Jun 29, **Jul 31**, Aug 30 … Dec 7), recomputed in code.
- Files: `task_packages/INNO-VIS-002/task_spec.json`,
  `task_packages/INNO-VIS-002/image.png`, `results/INNO-VIS-002_eval.json`

## How to run

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.12. The venv lives inside the project directory (never in `/tmp`).

### Generate the visual tasks

```bash
.venv/bin/python src/visual_factory.py
# Generated 2 visual task(s).
# [OK] INNO-VIS-001: answer B (47) verified against chart data.
# [OK] INNO-VIS-002: answer B (July) verified against chart data.
```

Re-running is deterministic (fixed data, no randomness) and regenerates the chart
images, specs and eval records.

### Run the evaluation

```bash
python3 run_eval.py
```

Runs the coding + visual evaluation harness and writes fresh records under `results/`.

### Run the dashboard

```bash
python3 src/dashboard.py
# Task Factory dashboard: http://localhost:8000/
```

Open [http://localhost:8000](http://localhost:8000). The dashboard is a single
self-contained page (`web/index.html`, inline CSS/JS only — no CDN, works offline).
It serves the task packages and results, and `/api/packages` returns live JSON of
every package on disk. The coding card reads `results/INNO-CLICK-001_eval.json` live and
shows a "✓ Validated" badge with the real fail-to-pass / pass-to-pass counts; if an
eval file were missing it would show "Pending validation" instead — it never fakes a
validated badge.

## Repository layout

```
.
├── README.md
├── requirements.txt
├── .gitignore
├── run_eval.py                  # evaluation harness (coding + visual)
├── prompts/
│   └── visual_task_prompt.txt   # deterministic MCQ prompt template (no LLM call)
├── src/
│   ├── coding_factory.py        # coding pipeline (real commits → SWE tasks)
│   ├── visual_factory.py        # visual pipeline (data → chart + MCQ)
│   └── dashboard.py             # stdlib-only dashboard server
├── task_packages/
│   ├── INNO-CLICK-001/          # coding task (task_spec.json)
│   ├── INNO-VIS-001/            # visual task (task_spec.json + image.png)
│   └── INNO-VIS-002/            # visual task (task_spec.json + image.png)
├── results/
│   ├── INNO-CLICK-001_eval.json # verdict PASS (fail-to-pass 1, pass-to-pass 5)
│   ├── INNO-VIS-001_eval.json
│   └── INNO-VIS-002_eval.json
└── web/
    └── index.html               # self-contained dashboard
```

## Tech stack

- **Python 3.12** (stdlib + `matplotlib` + `Pillow`) — chart generation and verification
- **Plain HTML/CSS/JS** — dashboard, zero external dependencies
- **Python `http.server`** — dashboard server, stdlib only

## Honesty note

Every validation claim in this repo traces to a file under `results/`. If an eval file
is missing, the corresponding package is shown as *pending validation* — in the README,
in the dashboard, and in the API. No result is invented, and no badge is shown without
evidence.
