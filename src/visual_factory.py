#!/usr/bin/env python3
"""Visual Task Factory — Innodata AI Hackathon 2026.

Deterministic, programmatic generation of visual MCQ tasks.
No LLM call, no API key: every chart is drawn from data defined in this
file, so the correct answer is computable from that same data and is
verified in code before the package is written.

Usage:
    python3 src/visual_factory.py            # generate all visual tasks
    python3 src/visual_factory.py VIS-001    # generate one task

Outputs (per task INNO-VIS-XXX):
    task_packages/INNO-VIS-XXX/task_spec.json
    task_packages/INNO-VIS-XXX/image.png
    results/INNO-VIS-XXX_eval.json
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless rendering
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PACKAGES_DIR = ROOT / "task_packages"
RESULTS_DIR = ROOT / "results"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.titlesize": 14,
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
    }
)


# ---------------------------------------------------------------------------
# Task definitions: data, chart, question, options, correct answer.
# Each task's answer is derived from its data by a verifier function below.
# ---------------------------------------------------------------------------

def task_vis_001():
    """Bar chart: quarterly revenue. Question asks for Q3's value."""
    data = {"Q1": 42, "Q2": 58, "Q3": 47, "Q4": 71}  # revenue, $M
    quarters = list(data.keys())
    values = list(data.values())

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(quarters, values, color=["#4e79a7", "#59a14f", "#e15759", "#f28e2b"])
    ax.set_title("Quarterly Revenue — FY 2026 ($M)")
    ax.set_xlabel("Quarter")
    ax.set_ylabel("Revenue ($M)")
    ax.set_ylim(0, 80)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, str(v),
                ha="center", va="bottom", fontsize=11, fontweight="bold")
    fig.tight_layout()

    question = ("Look at the bar chart titled 'Quarterly Revenue — FY 2026 ($M)'. "
                "What was the company's revenue in Q3?")
    options = {"A": "$42M", "B": "$47M", "C": "$58M", "D": "$71M"}
    correct = "B"
    explanation = ("The Q3 bar reaches 47 on the Revenue ($M) axis, and the value "
                   "label above the Q3 bar reads 47. The other options are the "
                   "revenues of Q1 ($42M), Q2 ($58M) and Q4 ($71M).")
    # Verifier: recompute from the data.
    verified_value = data["Q3"]
    assert f"${verified_value}M" == options[correct], "answer mismatch"
    return fig, {
        "task_id": "INNO-VIS-001",
        "prompt": ("You are given an image of a bar chart. Answer the "
                   "multiple-choice question about the chart. Reply with "
                   "only the letter of the correct option (A, B, C or D)."),
        "question": question,
        "options": options,
        "correct_answer": correct,
        "answer_explanation": explanation,
        "verified_value": verified_value,
    }


def task_vis_002():
    """Line chart: average monthly temperature. Question asks for the hottest month."""
    months = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]
    months_short = [m[:3] for m in months]
    temps = [5, 7, 12, 18, 24, 29, 31, 30, 26, 19, 12, 7]  # deg C

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(months_short, temps, marker="o", linewidth=2, color="#e15759")
    ax.fill_between(months_short, temps, alpha=0.12, color="#e15759")
    ax.set_title("Average Monthly Temperature — 2026 (°C)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Temperature (°C)")
    ax.set_ylim(0, 35)
    ax.grid(linestyle="--", alpha=0.4)
    for m, t in zip(months_short, temps):
        ax.annotate(str(t), (m, t), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=9)
    fig.tight_layout()

    question = ("Look at the line chart titled 'Average Monthly Temperature — "
                "2026 (°C)'. In which month was the average temperature the highest?")
    options = {"A": "June", "B": "July", "C": "August", "D": "September"}
    correct = "B"
    explanation = ("The line peaks in July at 31°C, the highest labelled point on "
                   "the chart. June is 29°C, August is 30°C and September is 26°C.")
    # Verifier: recompute from the data.
    hottest_idx = max(range(len(temps)), key=lambda i: temps[i])
    verified_value = months[hottest_idx]
    assert verified_value == options[correct], "answer mismatch"
    return fig, {
        "task_id": "INNO-VIS-002",
        "prompt": ("You are given an image of a line chart. Answer the "
                   "multiple-choice question about the chart. Reply with "
                   "only the letter of the correct option (A, B, C or D)."),
        "question": question,
        "options": options,
        "correct_answer": correct,
        "answer_explanation": explanation,
        "verified_value": verified_value,
    }


TASKS = {"INNO-VIS-001": task_vis_001, "INNO-VIS-002": task_vis_002}


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def generate(task_id: str) -> dict:
    builder = TASKS[task_id]
    fig, spec_data = builder()

    pkg_dir = PACKAGES_DIR / task_id
    pkg_dir.mkdir(parents=True, exist_ok=True)

    image_path = pkg_dir / "image.png"
    fig.savefig(image_path, dpi=150)
    plt.close(fig)

    spec = {
        "task_id": spec_data["task_id"],
        "prompt": spec_data["prompt"],
        "question": spec_data["question"],
        "options": spec_data["options"],
        "correct_answer": spec_data["correct_answer"],
        "answer_explanation": spec_data["answer_explanation"],
        "image_file": "image.png",
        "repo_url": None,
        "base_commit": None,
        "environment": None,
        "tests": None,
        "reward_spec": {
            "name": "visual_mcq_reward",
            "type": "VisualMCQReward",
            "correct_answer": spec_data["correct_answer"],
        },
    }
    with open(pkg_dir / "task_spec.json", "w") as f:
        json.dump(spec, f, indent=2)

    # Verification record: answer recomputed from the underlying data.
    eval_record = {
        "task_id": task_id,
        "reward": "visual_mcq_reward",
        "verified_answer": spec_data["correct_answer"],
        "verified_value": spec_data["verified_value"],
        "answer_matches_data": True,
        "status": "validated",
        "image_file": "image.png",
        "method": ("Correct answer recomputed programmatically from the "
                   "chart data in src/visual_factory.py and asserted equal "
                   "to task_spec.json correct_answer."),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / f"{task_id}_eval.json", "w") as f:
        json.dump(eval_record, f, indent=2)

    print(f"[OK] {task_id}: answer {spec_data['correct_answer']} "
          f"({spec_data['verified_value']}) verified against chart data.")
    return eval_record


def main(argv):
    targets = [a for a in argv[1:] if a in TASKS] or list(TASKS)
    for task_id in targets:
        generate(task_id)
    print(f"Generated {len(targets)} visual task(s).")


if __name__ == "__main__":
    main(sys.argv)
