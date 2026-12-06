#!/usr/bin/env python3
"""Build the Task Factory solution deck (11 slides, 16:9) with reportlab.
All numbers verified against results/*_eval.json and task_spec.json.
"""
import os
from reportlab.lib.pagesizes import landscape
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE = os.path.expanduser("~/workspace/innodata-task-factory")
OUT = os.path.join(BASE, "solution-deck.pdf")

W, H = 1280, 720  # 16:9 slide
NAVY = HexColor("#0B2239")
NAVY2 = HexColor("#102E4A")
NAVY3 = HexColor("#16395C")
ACCENT = HexColor("#2E86FF")
TEAL = HexColor("#14B8A6")
GREEN = HexColor("#22C55E")
AMBER = HexColor("#F59E0B")
LIGHT = HexColor("#EAF2FA")
MUTED = HexColor("#9FB3C8")
CARD = HexColor("#12395E")
CARD2 = HexColor("#0E2C48")
LINE = HexColor("#1E4A73")
DARKTXT = HexColor("#0B2239")

c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle("Task Factory — Innodata AI Hackathon 2026 — Solution Deck")
c.setAuthor("Shruti Yadav")

def bg():
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    # accent bar top
    c.setFillColor(ACCENT)
    c.rect(0, H - 6, W, 6, stroke=0, fill=1)

def footer(n, label="TASK FACTORY  •  INNODATA AI HACKATHON 2026"):
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(56, 30, label)
    c.drawRightString(W - 56, 30, f"{n:02d} / 11")
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(56, 46, W - 56, 46)

def kicker(text, x=56, y=H - 78):
    c.setFillColor(ACCENT)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, text.upper())

def title(text, x=56, y=H - 118, size=40):
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", size)
    c.drawString(x, y, text)

def subtitle(text, x=56, y=H - 152, size=16):
    c.setFillColor(MUTED)
    c.setFont("Helvetica", size)
    c.drawString(x, y, text)

def para(lines, x=56, y=560, size=15, leading=24, color=LIGHT):
    c.setFillColor(color)
    c.setFont("Helvetica", size)
    for ln in lines:
        c.drawString(x, y, ln)
        y -= leading
    return y

def bullets(items, x=56, y=560, size=15, leading=34, w=1168, bullet_color=ACCENT):
    """items: list of (bold_lead, rest) or plain strings."""
    for it in items:
        cont = isinstance(it, tuple) and it[0] == ""
        if not cont:
            c.setFillColor(bullet_color)
            c.circle(x + 6, y + 5, 4, stroke=0, fill=1)
        tx = x + 26
        if isinstance(it, tuple):
            lead, rest = it
            c.setFillColor(white)
            c.setFont("Helvetica-Bold", size)
            c.drawString(tx, y, lead)
            lw = c.stringWidth(lead, "Helvetica-Bold", size)
            c.setFillColor(LIGHT)
            c.setFont("Helvetica", size)
            c.drawString(tx + lw + 6, y, rest)
        else:
            c.setFillColor(LIGHT)
            c.setFont("Helvetica", size)
            c.drawString(tx, y, it)
        y -= leading
    return y

def card(x, y, w, h, fill=CARD, stroke=LINE):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(1)
    c.roundRect(x, y, w, h, 14, stroke=1, fill=1)

def chip(x, y, text, fill=ACCENT, fg=white, size=11):
    w = c.stringWidth(text, "Helvetica-Bold", size) + 24
    c.setFillColor(fill)
    c.roundRect(x, y, w, 26, 13, stroke=0, fill=1)
    c.setFillColor(fg)
    c.setFont("Helvetica-Bold", size)
    c.drawString(x + 12, y + 9, text)
    return w

def flow_diagram(x, y, steps, box_w=170, box_h=64, gap=22, accent_last=True):
    """Horizontal flow of boxes with arrows, starting at (x,y) top-left."""
    cx = x
    for i, (t, s) in enumerate(steps):
        last = i == len(steps) - 1
        c.setFillColor(TEAL if (last and accent_last) else CARD)
        c.setStrokeColor(TEAL if (last and accent_last) else LINE)
        c.setLineWidth(1.2)
        c.roundRect(cx, y - box_h, box_w, box_h, 10, stroke=1, fill=1)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(cx + box_w / 2, y - 28, t)
        c.setFillColor(MUTED if not last else white)
        c.setFont("Helvetica", 10.5)
        c.drawCentredString(cx + box_w / 2, y - 48, s)
        if not last:
            ax = cx + box_w + 3
            c.setStrokeColor(ACCENT)
            c.setFillColor(ACCENT)
            c.setLineWidth(2)
            c.line(ax, y - box_h / 2, ax + gap - 8, y - box_h / 2)
            p = c.beginPath()
            p.moveTo(ax + gap - 8, y - box_h / 2 - 6)
            p.lineTo(ax + gap - 8, y - box_h / 2 + 6)
            p.lineTo(ax + gap + 2, y - box_h / 2)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
        cx += box_w + gap

# ---------------------------------------------------------------- slide 1: Title
bg()
c.setFillColor(ACCENT)
c.setFont("Helvetica-Bold", 15)
c.drawString(56, H - 160, "INNODATA  AI  HACKATHON  2026")
c.setFillColor(white)
c.setFont("Helvetica-Bold", 84)
c.drawString(56, H - 260, "Task Factory")
c.setFillColor(TEAL)
c.setFont("Helvetica-Bold", 30)
c.drawString(56, H - 310, "Real commits in.  Validated benchmark tasks out.")
c.setFillColor(LIGHT)
c.setFont("Helvetica", 19)
c.drawString(56, H - 352, "A deterministic pipeline that generates testable feature requirements,")
c.drawString(56, H - 382, "reference implementations, synthetic images and verifiable reference answers")
c.drawString(56, H - 412, "— to evaluate AI coding and multimodal capabilities.")
chip(56, H - 470, "CODING TRACK", fill=ACCENT)
chip(56 + 150, H - 470, "VISUAL TRACK", fill=TEAL)
chip(56 + 308, H - 470, "NO LLM API KEY", fill=CARD, fg=LIGHT)
c.setFillColor(MUTED)
c.setFont("Helvetica", 15)
c.drawString(56, 118, "Team  shrutiyadav7861")
c.setFillColor(white)
c.setFont("Helvetica-Bold", 20)
c.drawString(56, 88, "Shruti Yadav  •  B.Tech ECE, IIIT Kota  •  Batch 2027")
c.setFillColor(MUTED)
c.setFont("Helvetica", 13)
c.drawString(56, 58, "github.com/yadavshruti6    •    linkedin.com/in/shruti-yadav-57108a2a3    •    yadavshruti6.github.io/shruti-yadav-portfolio-site")
c.showPage()

# ---------------------------------------------------------------- slide 2: Problem
bg(); footer(2)
kicker("01  •  The Problem")
title("AI evaluation needs tasks that are real —")
c.setFillColor(white); c.setFont("Helvetica-Bold", 40)
c.drawString(56, H - 158, "not hand-written or hallucinated.")
bullets([
    ("Benchmarks are the bottleneck.  ", "Training and judging coding agents needs thousands of"),
    ("", "fresh, testable tasks — hand-writing them does not scale."),
    ("LLM-generated tasks hallucinate.  ", "A model can invent a spec, a “solution” and tests"),
    ("", "that never actually ran — so the score means nothing."),
    ("Real bugs are the gold standard.  ", "SWE-style tasks mined from real repositories carry"),
    ("", "genuine ground truth: a real fix and its real tests."),
    ("Multimodal is left behind.  ", "Coding benchmarks ignore charts, images and visual"),
    ("", "reasoning — yet agents are increasingly multimodal."),
], y=500, leading=36)
c.setFillColor(AMBER); c.setFont("Helvetica-Bold", 15)
c.drawString(56, 92, "The gap:  a factory that turns real code + real data into verified tasks — automatically.")
c.showPage()

# ---------------------------------------------------------------- slide 3: Opportunity / USP
bg(); footer(3)
kicker("02  •  Opportunity & USP")
title("A deterministic factory — every task verifiable.")
bullets([
    ("Real commits, real ground truth.  ", "The commit's own diff is the reference patch;"),
    ("", "its test changes are the test patch. Nothing is invented."),
    ("Every task is verifiable.  ", "Fail-to-Pass + Pass-to-Pass tests prove the task is"),
    ("", "solvable and non-trivial — run, not assumed."),
    ("No LLM API key needed.  ", "Zero model cost, zero hallucination risk, fully"),
    ("", "reproducible: same commit in, same task out."),
    ("Coding AND visual, one factory.  ", "Code tasks from repos; chart MCQs from data —"),
    ("", "with answers recomputed from the data in code."),
], y=500, leading=36)
# stat strip
for i, (num, lab) in enumerate([("Rs 0", "LLM API cost"), ("2", "tracks — coding + visual"), ("3", "validated task packages")]):
    x = 56 + i * 400
    card(x, 78, 368, 96)
    c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 34)
    c.drawString(x + 24, 140, num)
    c.setFillColor(MUTED); c.setFont("Helvetica", 13)
    c.drawString(x + 24, 108, lab)
c.showPage()

# ---------------------------------------------------------------- slide 4: Features
bg(); footer(4)
kicker("03  •  Features")
title("What Task Factory does")
feats = [
    ("Coding pipeline", "Clone a real repo at a pinned base commit, extract the\nfix diff, and emit a SWE-style task package with\ngold patch + fail-to-pass / pass-to-pass tests.", "src/coding_factory.py"),
    ("Visual pipeline", "Data defined in code is drawn programmatically\n(matplotlib) as a chart, with a 4-option MCQ whose\nanswer is recomputed from the data.", "src/visual_factory.py"),
    ("Evaluation driver", "Runs pytest before and after the reference patch\nand records a machine-readable verdict (PASS/FAIL)\nwith full logs — run_eval.py, exit 0 = PASS.", "run_eval.py"),
    ("Web dashboard", "Stdlib-only server serving every package and its\nlive validation status — a “Validated” badge only\nappears when its eval JSON exists.", "src/dashboard.py"),
    ("Reward spec", "UnitTestReward (test-pass rate) for coding and\nVisualMCQReward (exact match) for visual tasks —\nscoring an agent needs no human judgement.", "task_spec.json"),
]
x = 56
for i, (t, d, f) in enumerate(feats):
    col = i % 3
    row = i // 3
    bx = 56 + col * 400
    by = 470 - row * 200
    card(bx, by - 150, 368, 170)
    c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 11)
    c.drawString(bx + 20, by - 22, f"0{i+1}")
    c.setFillColor(white); c.setFont("Helvetica-Bold", 17)
    c.drawString(bx + 20, by - 50, t)
    c.setFillColor(LIGHT); c.setFont("Helvetica", 12.5)
    yy = by - 74
    for ln in d.split("\n"):
        c.drawString(bx + 20, yy, ln); yy -= 18
    c.setFillColor(TEAL); c.setFont("Helvetica-Bold", 11)
    c.drawString(bx + 20, by - 138, f)
c.showPage()

# ---------------------------------------------------------------- slide 5: Process flow
bg(); footer(5)
kicker("04  •  Process Flow")
title("Clone → Diff → Spec → Patch → Validate → Package")
subtitle("One deterministic pass. No model call anywhere in the loop.")
flow_diagram(56, 520, [
    ("1  Clone", "real repo @ base"),
    ("2  Diff", "fix commit diff"),
    ("3  Spec", "task_spec.json"),
    ("4  Patch", "gold + test patch"),
    ("5  Validate", "pytest before/after"),
    ("6  Package", "task + eval JSON"),
], box_w=172, gap=26)
# detail row
card(56, 300, 560, 130)
c.setFillColor(white); c.setFont("Helvetica-Bold", 16)
c.drawString(80, 398, "Coding path — mined from reality")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(80, 368, "pallets/click @ base 5e7cf6b6 → fix commit c4dd0cd9")
c.drawString(80, 342, "“Stop passing a deprecated command's help text")
c.drawString(80, 318, "through gettext” (2026-09-09)")
card(664, 300, 560, 130)
c.setFillColor(white); c.setFont("Helvetica-Bold", 16)
c.drawString(688, 398, "Visual path — drawn from data")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(688, 368, "Data defined in code → matplotlib chart image")
c.drawString(688, 342, "MCQ options generated with the correct answer")
c.drawString(688, 318, "recomputed from the data and asserted in code")
c.setFillColor(MUTED); c.setFont("Helvetica", 13)
c.drawString(56, 240, "Deterministic prompts/ templates fill in commit metadata only — the prompt never contains the reference diff or solution code.")
c.showPage()

# ---------------------------------------------------------------- slide 6: Wireframes / dashboard
bg(); footer(6)
kicker("05  •  Wireframes — Dashboard")
title("One page. Every package. Live validation status.")
# mock dashboard window
card(56, 130, 760, 400, fill=CARD2)
c.setFillColor(NAVY3); c.roundRect(56, 478, 760, 52, 14, stroke=0, fill=1)
c.setFillColor(white); c.setFont("Helvetica-Bold", 16)
c.drawString(80, 498, "Task Factory — Dashboard")
c.setFillColor(TEAL); c.setFont("Helvetica-Bold", 12)
c.drawString(640, 498, "localhost:8000")
rows = [
    ("INNO-CLICK-001", "Coding  •  pallets/click", "✓ VALIDATED", GREEN),
    ("INNO-VIS-001", "Visual  •  Bar chart — Q3 revenue $47M", "✓ VALIDATED", GREEN),
    ("INNO-VIS-002", "Visual  •  Line chart — hottest month July, 31°C", "✓ VALIDATED", GREEN),
]
yy = 440
for tid, desc, badge, col in rows:
    c.setFillColor(white); c.setFont("Helvetica-Bold", 15)
    c.drawString(80, yy, tid)
    c.setFillColor(MUTED); c.setFont("Helvetica", 12.5)
    c.drawString(80, yy - 22, desc)
    bw = c.stringWidth(badge, "Helvetica-Bold", 11) + 22
    c.setFillColor(col); c.roundRect(700, yy - 14, bw, 24, 12, stroke=0, fill=1)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 11)
    c.drawString(711, yy - 6, badge)
    yy -= 78
    if yy > 200:
        c.setStrokeColor(LINE); c.setLineWidth(0.7); c.line(80, yy + 22, 792, yy + 22)
c.setFillColor(MUTED); c.setFont("Helvetica", 12)
c.drawString(80, 160, "Served by src/dashboard.py (Python http.server, stdlib only)  •  /api/packages returns live JSON")
# side notes
bullets([
    ("Package cards: ", "task ID, track, source, reward spec."),
    ("Validation badge: ", "reads results/*_eval.json live —"),
    ("", "no eval file, no “Validated” badge. Ever."),
    ("Detail view: ", "spec, patches, test lists, pytest logs."),
], x=856, y=500, size=14, leading=32)
c.showPage()

# ---------------------------------------------------------------- slide 7: Architecture
bg(); footer(7)
kicker("06  •  Architecture")
title("Factories in, packages out — with proof attached.")
# diagram: two factories -> packages -> eval -> dashboard
def abox(x, y, w, h, t, s, fill=CARD, sc=LINE):
    c.setFillColor(fill); c.setStrokeColor(sc); c.setLineWidth(1.2)
    c.roundRect(x, y, w, h, 12, stroke=1, fill=1)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(x + w/2, y + h - 30, t)
    c.setFillColor(MUTED); c.setFont("Helvetica", 12)
    yy = y + h - 52
    for ln in s.split("\n"):
        c.drawCentredString(x + w/2, yy, ln); yy -= 18
abox(56, 380, 340, 130, "coding_factory.py", "real commits → SWE task\nspec + gold/test patches")
abox(440, 380, 340, 130, "visual_factory.py", "data in code → chart PNG\n+ MCQ, answer recomputed")
abox(824, 380, 400, 130, "prompts/  (templates)", "deterministic templates\nfill commit metadata only")
# arrows down
for ax in (226, 610, 1024):
    c.setStrokeColor(ACCENT); c.setLineWidth(2)
    c.line(ax, 378, ax, 340)
    p = c.beginPath(); p.moveTo(ax-6, 348); p.lineTo(ax+6, 348); p.lineTo(ax, 338); p.close()
    c.setFillColor(ACCENT); c.drawPath(p, stroke=0, fill=1)
abox(120, 210, 500, 130, "task_packages/", "INNO-CLICK-001  •  INNO-VIS-001\nINNO-VIS-002 — spec + image + patches", fill=NAVY3, sc=ACCENT)
abox(680, 210, 480, 130, "run_eval.py  →  results/", "pytest before/after patch\nverdict PASS + full logs", fill=NAVY3, sc=TEAL)
c.setStrokeColor(ACCENT); c.setLineWidth(2); c.line(622, 275, 676, 275)
c.setFillColor(ACCENT)
p = c.beginPath(); p.moveTo(668, 269); p.lineTo(668, 281); p.lineTo(678, 275); p.close()
c.drawPath(p, stroke=0, fill=1)
abox(360, 78, 560, 76, "dashboard.py  —  web/index.html", "single self-contained page, no CDN, works offline", fill=CARD2, sc=LINE)
c.setStrokeColor(ACCENT); c.setLineWidth(2); c.line(640, 208, 640, 156)
p = c.beginPath(); p.moveTo(634, 164); p.lineTo(646, 164); p.lineTo(640, 154); p.close()
c.drawPath(p, stroke=0, fill=1)
c.showPage()

# ---------------------------------------------------------------- slide 8: Technologies
bg(); footer(8)
kicker("07  •  Technologies")
title("A deliberately boring, free, open-source stack.")
techs = [
    ("Python 3.12", "Factories, eval harness,\ndashboard server"),
    ("pytest", "Fail-to-pass / pass-to-pass\nverification, real runs"),
    ("matplotlib", "Programmatic chart\nimages (visual tasks)"),
    ("Pillow", "Image handling for\nchart packages"),
    ("HTML / CSS / JS", "Self-contained dashboard\n— inline, no CDN"),
    ("Docker (spec)", "Reproducible task\nenvironment per package"),
    ("GitHub", "Source repos + project\nhosting and versioning"),
    ("Vercel", "Free-tier hosting for\nthe live prototype"),
]
for i, (t, d) in enumerate(techs):
    bx = 56 + (i % 4) * 302
    by = 470 - (i // 4) * 190
    card(bx, by - 140, 278, 160)
    c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 17)
    c.drawString(bx + 20, by - 36, t)
    c.setFillColor(LIGHT); c.setFont("Helvetica", 12.5)
    yy = by - 62
    for ln in d.split("\n"):
        c.drawString(bx + 20, yy, ln); yy -= 18
c.setFillColor(MUTED); c.setFont("Helvetica", 13)
c.drawString(56, 92, "No proprietary services, no paid APIs, no vendor lock-in — the whole factory runs on a laptop.")
c.showPage()

# ---------------------------------------------------------------- slide 9: Cost
bg(); footer(9)
kicker("08  •  Cost")
title("Total running cost: Rs 0.")
rows = [
    ("LLM API calls", "Rs 0", "Deterministic factory — no model is ever called."),
    ("Python, pytest, matplotlib, Pillow", "Rs 0", "Open-source libraries."),
    ("Dashboard hosting (stdlib server)", "Rs 0", "Python http.server; Vercel free tier for the live demo."),
    ("Task generation (3 validated packages)", "Rs 0", "Real commits + programmatic charts — no data labelling."),
    ("GitHub hosting", "Rs 0", "Public repository."),
]
y = 520
c.setFillColor(MUTED); c.setFont("Helvetica-Bold", 12)
c.drawString(56, y, "ITEM"); c.drawString(700, y, "COST"); c.drawString(820, y, "NOTE")
y -= 18
c.setStrokeColor(LINE); c.line(56, y, W-56, y); y -= 34
for item, cost, note in rows:
    c.setFillColor(white); c.setFont("Helvetica-Bold", 15)
    c.drawString(56, y, item)
    c.setFillColor(GREEN); c.setFont("Helvetica-Bold", 16)
    c.drawString(700, y, cost)
    c.setFillColor(MUTED); c.setFont("Helvetica", 13)
    c.drawString(820, y, note)
    y -= 48
card(56, 92, 1168, 84, fill=NAVY3, stroke=TEAL)
c.setFillColor(white); c.setFont("Helvetica-Bold", 17)
c.drawString(84, 140, "Scaling to 1,000 tasks costs the same as scaling to 3:  compute only.")
c.setFillColor(MUTED); c.setFont("Helvetica", 13)
c.drawString(84, 114, "Every new task is one more real commit or one more chart — never one more API bill.")
c.showPage()

# ---------------------------------------------------------------- slide 10: Deliverables
bg(); footer(10)
kicker("09  •  Deliverables")
title("Built, validated, and ready to demo.")
bullets([
    ("GitHub repository: ", "full source — factories, eval harness, dashboard, prompts."),
    ("Live prototype: ", "dashboard serving all 3 validated task packages."),
    ("Demo video: ", "end-to-end run — generate → validate → dashboard."),
    ("Validated task packages (3):", ""),
], y=520, leading=34)
# package table
headers = ["Task ID", "Track", "Source / content", "Verified result"]
xs = [82, 300, 470, 900]
y = 330
card(56, 150, 1168, 210, fill=CARD2)
c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 12.5)
for xh, htxt in zip(xs, headers):
    c.drawString(xh, 322, htxt.upper())
c.setStrokeColor(LINE); c.line(82, 306, 1198, 306)
data = [
    ("INNO-CLICK-001", "Coding", "pallets/click, commit c4dd0cd9", "PASS — 1 fail-to-pass, 5 pass-to-pass"),
    ("INNO-VIS-001", "Visual", "Bar chart — Quarterly Revenue FY 2026", "Answer B — $47M (Q3)"),
    ("INNO-VIS-002", "Visual", "Line chart — Avg Monthly Temp 2026", "Answer B — July, 31°C"),
]
yy = 282
for row in data:
    c.setFillColor(white); c.setFont("Helvetica-Bold", 14)
    c.drawString(xs[0], yy, row[0])
    c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
    c.drawString(xs[1], yy, row[1])
    c.drawString(xs[2], yy, row[2])
    c.setFillColor(GREEN); c.setFont("Helvetica-Bold", 13.5)
    c.drawString(xs[3], yy, row[3])
    yy -= 44
c.setFillColor(MUTED); c.setFont("Helvetica", 12)
c.drawString(82, 168, "Each package ships with task_spec.json (+ image.png for visual) and a results/*_eval.json record.")
c.showPage()

# ---------------------------------------------------------------- slide 11: Validation proof / closing
bg(); footer(11)
kicker("10  •  Validation Proof & Closing")
title("Proof, not promises — INNO-CLICK-001: PASS.")
# left: pytest evidence
card(56, 150, 600, 380, fill=CARD2)
c.setFillColor(white); c.setFont("Helvetica-Bold", 17)
c.drawString(84, 492, "run_eval.py  —  pytest, two phases")
c.setFillColor(MUTED); c.setFont("Helvetica", 13)
c.drawString(84, 464, "Base commit 5e7cf6b6  •  fix commit c4dd0cd9")
c.setFillColor(AMBER); c.setFont("Helvetica-Bold", 14)
c.drawString(84, 428, "Phase A — base + test patch only  (exit code 1)")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(84, 400, "✗  test_deprecated_help_text_is_not_translated — FAILED")
c.drawString(84, 376, "✓  5 pass-to-pass tests — PASSED")
c.setFillColor(GREEN); c.setFont("Helvetica-Bold", 14)
c.drawString(84, 340, "Phase B — base + test + reference patch  (exit code 0)")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(84, 312, "✓  All 6 tests PASSED — including the fail-to-pass test")
c.drawString(84, 288, "✓  Full test_commands.py (104 tests) passes in patched state")
c.setFillColor(MUTED); c.setFont("Helvetica", 12)
c.drawString(84, 246, "Full transcripts: results/INNO-CLICK-001_validation.log")
c.drawString(84, 222, "Machine record: results/INNO-CLICK-001_eval.json")
c.setFillColor(GREEN); c.setFont("Helvetica-Bold", 20)
c.drawString(84, 182, "VERDICT:  PASS")
# right: visual proof + next steps
card(688, 150, 536, 380, fill=CARD2)
c.setFillColor(white); c.setFont("Helvetica-Bold", 17)
c.drawString(716, 492, "Visual tasks — recomputed, not guessed")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(716, 458, "INNO-VIS-001:  Q3 revenue = $47M  →  answer B  ✓")
c.drawString(716, 432, "INNO-VIS-002:  hottest month = July, 31°C  →  B  ✓")
c.drawString(716, 406, "Both answers asserted equal to chart data in code.")
c.setFillColor(white); c.setFont("Helvetica-Bold", 16)
c.drawString(716, 362, "Next steps")
c.setFillColor(LIGHT); c.setFont("Helvetica", 13.5)
c.drawString(716, 334, "1.  Mine more repos — scale to 100+ coding tasks.")
c.drawString(716, 308, "2.  More chart types — pie, scatter, heatmap MCQs.")
c.drawString(716, 282, "3.  Agent leaderboard — score models on the factory.")
c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 15)
c.drawString(716, 236, "Task Factory — real tasks, real proof.")
c.setFillColor(MUTED); c.setFont("Helvetica", 12.5)
c.drawString(716, 210, "Shruti Yadav  •  Team shrutiyadav7861  •  IIIT Kota, Batch 2027")
c.drawString(716, 188, "github.com/yadavshruti6")
c.showPage()

c.save()
print("saved", OUT, os.path.getsize(OUT), "bytes")
