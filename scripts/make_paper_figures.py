#!/usr/bin/env python3
"""Generate publication vector figures for the SANER 2027 camera-ready paper.

Canvas dimensions and font sizes are tuned so every body label renders at
>= 7.2--8.5 pt when embedded in an IEEE two-column layout (textwidth ~ 515.5 pt).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from reportlab.lib.colors import HexColor, black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


REPO_ROOT = Path(__file__).resolve().parents[1]
OUT = REPO_ROOT / "paper" / "figures"

ARIAL = Path(r"C:\Windows\Fonts\arial.ttf")
ARIAL_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")
if ARIAL.exists() and ARIAL_BOLD.exists():
    pdfmetrics.registerFont(TTFont("PaperSans", str(ARIAL)))
    pdfmetrics.registerFont(TTFont("PaperSans-Bold", str(ARIAL_BOLD)))
else:
    pdfmetrics.registerFont(pdfmetrics.getFont("Helvetica"))
    pdfmetrics.registerFont(pdfmetrics.getFont("Helvetica-Bold"))

REGULAR = "PaperSans" if ARIAL.exists() else "Helvetica"
BOLD = "PaperSans-Bold" if ARIAL_BOLD.exists() else "Helvetica-Bold"


def draw_arrow(
    c: canvas.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color=HexColor("#34495e"),
    width: float = 1.4,
    dashed: bool = False,
) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(width)
    if dashed:
        c.setDash(4, 3)
    c.line(x1, y1, x2, y2)
    c.setDash()
    angle = math.atan2(y2 - y1, x2 - x1)
    head = 6.0
    a1 = angle + math.pi - 0.45
    a2 = angle + math.pi + 0.45
    c.line(x2, y2, x2 + head * math.cos(a1), y2 + head * math.sin(a1))
    c.line(x2, y2, x2 + head * math.cos(a2), y2 + head * math.sin(a2))
    c.restoreState()


def draw_card(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    fill: HexColor,
    stroke: HexColor = HexColor("#34495e"),
    title_color: HexColor = HexColor("#1c2833"),
    title_size: float = 10.8,
    body_size: float = 9.8,
    line_gap: float = 12.2,
    align: str = "center",
    radius: float = 5.5,
    top_pad: float = 14.5,
    title_gap: float = 13.5,
) -> None:
    c.saveState()
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(1.1)
    c.roundRect(x, y, w, h, radius, fill=1, stroke=1)

    c.setFillColor(title_color)
    c.setFont(BOLD, title_size)
    top_y = y + h - top_pad
    if align == "center":
        c.drawCentredString(x + w / 2, top_y, title)
    else:
        c.drawString(x + 7, top_y, title)

    c.setFillColor(HexColor("#2c3e50"))
    c.setFont(REGULAR, body_size)
    cur_y = top_y - title_gap
    for line in lines:
        if align == "center":
            c.drawCentredString(x + w / 2, cur_y, line)
        else:
            c.drawString(x + 7, cur_y, line)
        cur_y -= line_gap
    c.restoreState()


def operational_model() -> None:
    """Fig. 1: failure data vs. host control flow with clean non-crossing edit callouts."""
    path = OUT / "operational-model.pdf"
    width, height = 740, 392
    c = canvas.Canvas(str(path), pagesize=(width, height))
    c.setTitle("Failure data can survive while the host treats the call as successful")

    navy = HexColor("#34495e")
    blue = HexColor("#2471a3")
    red = HexColor("#b03a2e")
    green = HexColor("#1e8449")

    c.setFont(BOLD, 16.0)
    c.setFillColor(navy)
    c.drawCentredString(width / 2, height - 20, "Failure data can survive while the host treats the call as successful")

    def track_arrow(x1: float, y: float, x2: float, color) -> None:
        c.setStrokeColor(color)
        c.setLineWidth(1.8)
        c.line(x1, y, x2, y)
        c.line(x2, y, x2 - 6, y + 3.5)
        c.line(x2, y, x2 - 6, y - 3.5)

    panels = [
        (349, 239, "A. MAF Go: full MCP result retained, host error field unset", [
            ("SOURCE RESULT", "complete MCP result", "IsError=true"),
            ("WRAPPER", "raw result retained", "nil Go error"),
            ("TARGET", "raw IsError reachable", "Error=nil"),
            ("ERROR BUDGET", "payload remains", "failure count=0"),
        ], ("edit: IsError -> Error", "Error set; counter advances")),
        (175, 67, "B. BeeAI TypeScript: failure flag retained, promise resolves normally", [
            ("SOURCE RESULT", "complete MCP JSON", "isError=true"),
            ("MAPPER", "copies full JSON", "no ToolError"),
            ("TARGET", "JSON flag retained", "normal output"),
            ("AGENT POLICY", "payload visible", "step.error=null"),
        ], ("edit: isError -> ToolError", "step.error = ToolError")),
    ]
    xs = [64, 232, 400, 568]
    box_w, box_h = 136, 98

    for title_y, box_y, title, stages, repair_lines in panels:
        c.setFillColor(navy)
        c.setFont(BOLD, 13.0)
        c.drawString(16, title_y, title)

        for idx, (stage, data_text, control_text) in enumerate(stages):
            c.setFillColor(HexColor("#f8f9f9"))
            c.setStrokeColor(navy)
            c.setLineWidth(1.05)
            c.roundRect(xs[idx], box_y, box_w, box_h, 6, fill=1, stroke=1)
            c.setFillColor(navy)
            c.setFont(BOLD, 12.0)
            c.drawCentredString(xs[idx] + box_w / 2, box_y + 76, stage)
            c.setFillColor(blue)
            c.setFont(REGULAR, 11.8)
            c.drawCentredString(xs[idx] + box_w / 2, box_y + 47, data_text)
            c.setFillColor(red)
            c.setFont(BOLD, 11.8)
            c.drawCentredString(xs[idx] + box_w / 2, box_y + 18, control_text)
            if idx < 3:
                track_arrow(xs[idx] + box_w, box_y + 50, xs[idx + 1], blue)
                if idx != 1:
                    track_arrow(xs[idx] + box_w, box_y + 21, xs[idx + 1], red)

        c.setFillColor(blue)
        c.setFont(BOLD, 12.2)
        c.drawRightString(56, box_y + 46, "data")
        c.setFillColor(red)
        c.drawRightString(56, box_y + 17, "control")

        gap_left, gap_right = xs[1] + box_w, xs[2]
        mid = (gap_left + gap_right) / 2
        y_ctrl = box_y + 21
        c.setStrokeColor(red)
        c.setLineWidth(2.0)
        c.line(gap_left, y_ctrl, mid - 8, y_ctrl)
        c.line(mid + 8, y_ctrl, gap_right, y_ctrl)
        c.line(mid - 5.5, y_ctrl - 5.5, mid + 5.5, y_ctrl + 5.5)
        c.line(mid - 5.5, y_ctrl + 5.5, mid + 5.5, y_ctrl - 5.5)

        badge_w, badge_h = 206, 33
        badge_x = mid - badge_w / 2
        badge_y = box_y - 41
        c.setFillColor(HexColor("#e8f5e9"))
        c.setStrokeColor(green)
        c.setLineWidth(1.1)
        c.roundRect(badge_x, badge_y, badge_w, badge_h, 5, fill=1, stroke=1)
        c.setFillColor(green)
        c.setFont(BOLD, 11.2)
        c.drawCentredString(mid, badge_y + 19.0, repair_lines[0])
        c.setFont(REGULAR, 10.8)
        c.drawCentredString(mid, badge_y + 5.5, repair_lines[1])
        draw_arrow(c, mid, badge_y + badge_h, mid, y_ctrl - 8, color=green, width=1.5)

    c.setStrokeColor(HexColor("#bdc3c7"))
    c.setLineWidth(0.9)
    c.line(16, 190, 724, 190)

    c.setFillColor(HexColor("#566573"))
    c.setFont(REGULAR, 11.4)
    c.drawCentredString(
        width / 2,
        7,
        "Blue: diagnostic/payload data. Red: machine status for host control. Green: edit restoring host status.",
    )
    c.save()


def study_design() -> None:
    """Fig. 3: overall study design at 660 pt canvas so all labels render >= 7.5 pt at 0.98\\textwidth."""
    path = OUT / "study-design.pdf"
    width, height = 660, 322
    c = canvas.Canvas(str(path), pagesize=(width, height))
    c.setTitle("Overall study design: evidence subsets, selection rules, and execution depth")

    navy = HexColor("#34495e")
    blue = HexColor("#2471a3")
    red = HexColor("#b03a2e")
    green = HexColor("#1e8449")
    purple = HexColor("#6c3483")
    amber = HexColor("#9a7d0a")

    c.setFillColor(navy)
    c.setFont(BOLD, 13.8)
    c.drawCentredString(width / 2, height - 17, "Overall Study Design: Evidence Subsets, Selection Rules, and Execution Depth")

    # Band A container
    c.setFillColor(HexColor("#fbfcfc"))
    c.setStrokeColor(HexColor("#d5d8dc"))
    c.setLineWidth(0.9)
    c.roundRect(8, 134, 464, 162, 6, fill=1, stroke=1)
    c.setFillColor(navy)
    c.setFont(BOLD, 10.4)
    c.drawString(15, 282, "A. Main Scoped Audit (12 repos, 10 project records; frozen 2026-09-07)")

    # Card 1: 60 Candidates
    draw_card(
        c, 15, 206, 104, 68,
        "60 Candidates",
        ["12 public repos", "traced from", "failure symbols"],
        fill=HexColor("#eaf2f8"), stroke=blue,
        title_size=10.6, body_size=9.8, line_gap=12.0, top_pad=14.0, title_gap=13.5,
    )

    # Exclusions card below
    draw_card(
        c, 15, 141, 162, 57,
        "Excluded (-21, logged)",
        ["-3 no local mapper/target", "-16 no exec. consumer", "-1 doc. loss; -1 transfer"],
        fill=HexColor("#fdedec"), stroke=red, title_color=red,
        title_size=10.0, body_size=9.5, line_gap=11.6, align="left", top_pad=13.0, title_gap=12.8,
    )

    draw_arrow(c, 119, 240, 147, 240, color=navy)
    draw_arrow(c, 133, 240, 133, 198, color=red, width=1.2)

    # Card 2: 39 Retained
    draw_card(
        c, 147, 206, 108, 68,
        "39 Retained",
        ["11 repos, 8 fam.", "7 lineages", "(not prevalence)"],
        fill=HexColor("#f4f6f7"), stroke=navy,
        title_size=10.6, body_size=9.8, line_gap=12.0, top_pad=14.0, title_gap=13.5,
    )

    draw_arrow(c, 255, 250, 281, 250, color=red)
    draw_arrow(c, 255, 224, 281, 182, color=blue)

    draw_card(
        c, 281, 219, 184, 57,
        "8 Main-Audit Routing Paths",
        ["MAF Py/Go, ADK, LlamaIndex", "3-cond. + edit + public API"],
        fill=HexColor("#fdecea"), stroke=red, title_color=HexColor("#922b21"),
        title_size=10.4, body_size=9.6, line_gap=12.2, top_pad=14.5, title_gap=14.0,
    )

    draw_card(
        c, 281, 141, 184, 70,
        "31 Comparison Records",
        ["8 downstream, 4 partial,", "17 target-only, 2 unconf.", "(4 primary mapper designs)"],
        fill=HexColor("#eaf2f8"), stroke=blue, title_color=HexColor("#1b4f72"),
        title_size=10.4, body_size=9.6, line_gap=11.8, top_pad=14.0, title_gap=13.5,
    )

    # Right column card: Contract Adjudication
    draw_card(
        c, 484, 134, 168, 162,
        "Contract Adjudication",
        [
            "9 Executed Routing Paths",
            "(5 implementations)",
            "",
            "1 Direct (MAF Python)",
            "5 Conditional (ADK x2,",
            "   LlamaIndex x2, BeeAI)",
            "2 Unresolved (Llama ord.)",
            "1 Policy contrast (Go)",
            "",
            "Docs, tests, 1 ind. rev.",
        ],
        fill=HexColor("#f8f9f9"), stroke=navy,
        title_size=10.8, body_size=9.5, line_gap=11.8, align="left", top_pad=14.5, title_gap=13.5,
    )
    c.setStrokeColor(HexColor("#d5d8dc"))
    c.setLineWidth(0.8)
    c.line(491, 248, 645, 248)
    c.line(491, 175, 645, 175)

    draw_arrow(c, 465, 248, 484, 248, color=red, width=1.6)

    # Separator between Band A and Band B
    c.setStrokeColor(HexColor("#bdc3c7"))
    c.setDash(4, 3)
    c.setLineWidth(0.8)
    c.line(8, 113, 652, 113)
    c.setDash()

    c.setFillColor(navy)
    c.setFont(BOLD, 10.4)
    c.drawString(10, 99, "B. Separate, Non-Pooled Studies")

    # B1: Pre-Scoped MCP Extension
    draw_card(
        c, 8, 22, 198, 72,
        "Pre-Scoped MCP Extension",
        [
            "3 repos fixed before audit:",
            "smolagents (excl.); Strands",
            "(ok); BeeAI TS (+1 path)",
        ],
        fill=HexColor("#e8f5e9"), stroke=green, title_color=green,
        title_size=10.2, body_size=9.6, line_gap=11.8, align="left", top_pad=14.0, title_gap=13.5,
    )

    # B2: Focused Follow-Ups & Go Traces
    draw_card(
        c, 218, 22, 224, 72,
        "Focused Follow-Ups & Traces",
        [
            "Reuses 2 scopes (PydanticAI,",
            "Go native err) + 90-cell target",
            "+ 270 native Go counter traces",
        ],
        fill=HexColor("#f5eef8"), stroke=purple, title_color=purple,
        title_size=10.2, body_size=9.6, line_gap=11.8, align="left", top_pad=14.0, title_gap=13.5,
    )

    # B3: Historical & Policy Contrasts
    draw_card(
        c, 454, 22, 198, 72,
        "Historical & Policy Contrasts",
        [
            "Mastra v1.12 vs v1.17",
            "(onToolError=return); Agno,",
            "MAF persist., unknown, SK",
        ],
        fill=HexColor("#fef9e7"), stroke=amber, title_color=HexColor("#7d6608"),
        title_size=10.2, body_size=9.6, line_gap=11.8, align="left", top_pad=14.0, title_gap=13.5,
    )

    # Dashed green connector from B1 -> corridor y=121 -> Contract Adjudication
    c.saveState()
    c.setStrokeColor(green)
    c.setLineWidth(1.4)
    c.setDash(4, 3)
    c.line(206, 78, 212, 78)
    c.line(212, 78, 212, 121)
    c.line(212, 121, 566, 121)
    c.restoreState()
    draw_arrow(c, 566, 121, 566, 134, color=green, width=1.4, dashed=True)
    c.setFillColor(green)
    c.setFont(BOLD, 9.6)
    c.drawString(480, 123.5, "+1 BeeAI path")

    # Dashed purple connector from B2 -> 31 Comparison Records
    draw_arrow(c, 376, 94, 376, 141, color=purple, width=1.3, dashed=True)
    c.setFillColor(purple)
    c.setFont(BOLD, 9.5)
    c.drawString(381, 123.5, "reuses 2 scopes")

    c.setFillColor(HexColor("#566573"))
    c.setFont(REGULAR, 9.6)
    c.drawCentredString(
        width / 2,
        7,
        "Solid arrows: main-audit flow. Dashed arrows: separately scoped links (not pooled into the 39-record audit).",
    )
    c.save()


def maf_go_trace() -> None:
    """Fig. 4: directly observed native MAF Go errCount traces at 660 pt canvas (>= 7.5 pt in print)."""
    trace_dir = REPO_ROOT / "artifact" / "go-counter-trace" / "raw"
    loaded = {
        v: {
            (c["sequence"], c["threshold"]): c
            for c in json.loads((trace_dir / f"{v}-traces.json").read_text(encoding="utf-8"))["cells"]
        }
        for v in ("original", "wrapper_edit", "target_edit")
    }

    fsff3_orig = loaded["original"][("FSFF", 3)]["counter_sequence"]
    fsff3_wrap = loaded["wrapper_edit"][("FSFF", 3)]["counter_sequence"]
    fsff3_targ = loaded["target_edit"][("FSFF", 3)]["counter_sequence"]
    assert fsff3_orig == [0, 0, 0, 0] and fsff3_wrap == [1, 0, 1, 2] and fsff3_targ == [1, 0, 1, 2]

    ffs3_orig = loaded["original"][("FFS", 3)]["counter_sequence"]
    ffs3_targ = loaded["target_edit"][("FFS", 3)]["counter_sequence"]
    assert ffs3_orig == [0, 0, 0] and ffs3_targ == [1, 2, 0]

    fsff1_orig = loaded["original"][("FSFF", 1)]["counter_sequence"]
    fsff1_wrap = loaded["wrapper_edit"][("FSFF", 1)]["counter_sequence"]
    fsff1_targ = loaded["target_edit"][("FSFF", 1)]["counter_sequence"]
    assert fsff1_orig == [0, 0, 0, 0] and fsff1_wrap == [1, 0, 1, 1] and fsff1_targ == [1, 0, 1, 2]

    path = OUT / "maf-go-error-budget-trace.pdf"
    width, height = 660, 254
    c = canvas.Canvas(str(path), pagesize=(width, height))
    c.setTitle("Directly observed native MAF Go consecutive-error counter traces")

    navy = HexColor("#34495e")
    red = HexColor("#b03a2e")
    green = HexColor("#1e8449")
    blue = HexColor("#2471a3")

    c.setFillColor(navy)
    c.setFont(BOLD, 13.6)
    c.drawCentredString(width / 2, height - 18, "MAF Go: Directly Observed Native Consecutive-Error Counter (errCount) Traces")

    def draw_track(
        start_x: float,
        y: float,
        label_lines: list[str],
        label_color: HexColor,
        symbols: list[str],
        counts: list[int],
        verdict_lines: list[str],
        verdict_color: HexColor,
        stop_step: int | None = None,
    ) -> None:
        c.setFillColor(label_color)
        c.setFont(BOLD, 9.8)
        if len(label_lines) == 1:
            c.drawString(start_x, y + 14, label_lines[0])
        else:
            c.drawString(start_x, y + 20, label_lines[0])
            c.drawString(start_x, y + 8, label_lines[1])

        bx = start_x + 58
        box_w, box_h = 36, 36
        step_dx = 46
        for idx, (sym, cnt) in enumerate(zip(symbols, counts)):
            is_stop = stop_step is not None and (idx + 1) == stop_step
            fill = HexColor("#e8f5e9") if sym == "S" else HexColor("#fdecea")
            stroke = verdict_color if is_stop else navy
            lw = 2.0 if is_stop else 1.0
            c.setFillColor(fill)
            c.setStrokeColor(stroke)
            c.setLineWidth(lw)
            c.roundRect(bx, y, box_w, box_h, 4.5, fill=1, stroke=1)
            c.setFillColor(black)
            c.setFont(BOLD, 10.5)
            c.drawCentredString(bx + box_w / 2, y + 20.5, sym)
            c.setFont(REGULAR, 9.8)
            c.drawCentredString(bx + box_w / 2, y + 6.5, f"c={cnt}")
            if idx < len(symbols) - 1:
                draw_arrow(c, bx + box_w + 1.5, y + box_h / 2, bx + step_dx - 1.5, y + box_h / 2, color=navy, width=1.1)
            bx += step_dx

        vx = start_x + 58 + len(symbols) * step_dx - 3
        c.setFillColor(verdict_color)
        if len(verdict_lines) == 1:
            c.setFont(BOLD, 9.8)
            c.drawString(vx, y + 14, verdict_lines[0])
        else:
            c.setFont(BOLD, 9.8)
            c.drawString(vx, y + 20, verdict_lines[0])
            c.setFont(REGULAR, 9.5)
            c.drawString(vx, y + 7.5, verdict_lines[1])

    # Panel A (Left): Same final decision (continue), limit = 3
    c.setFillColor(navy)
    c.setFont(BOLD, 11.2)
    c.drawString(10, 212, "A. Same final decision (continue), limit = 3")
    c.setFont(REGULAR, 9.6)
    c.setFillColor(HexColor("#566573"))
    c.drawString(10, 196, "F-S-F-F: both continue, but final native c differs (2 vs. 0)")

    draw_track(10, 146, ["Wrapper /", "Target"], green, ["F", "S", "F", "F"], fsff3_targ, ["CONTINUE", "(final c=2)"], blue)
    draw_track(10, 100, ["Original", "mapper"], red, ["F", "S", "F", "F"], fsff3_orig, ["CONTINUE", "(final c=0)"], blue)

    c.setFont(REGULAR, 9.6)
    c.setFillColor(HexColor("#566573"))
    c.drawString(10, 80, "F-F-S: final decision & c=0 match; peak c=2 hidden mid-trace")
    draw_track(10, 32, ["Wrapper /", "Target"], green, ["F", "F", "S"], ffs3_targ, ["CONTINUE", "(peak c=2, end 0)"], blue)

    # Vertical divider
    c.setStrokeColor(HexColor("#bdc3c7"))
    c.setLineWidth(1.0)
    c.line(326, 26, 326, 222)

    # Panel B (Right): Reset & stop on call 4 (F-S-F-F), limit = 1
    c.setFillColor(navy)
    c.setFont(BOLD, 11.2)
    c.drawString(338, 212, "B. Reset & stop on call 4 (F-S-F-F), limit = 1")
    c.setFont(REGULAR, 9.6)
    c.setFillColor(HexColor("#566573"))
    c.drawString(338, 196, "Both edits reset on S and stop via distinct native paths")

    draw_track(338, 146, ["Target", "edit"], green, ["F", "S", "F", "F"], fsff1_targ, ["STOP @4", "(c > 1)"], green, stop_step=4)
    draw_track(338, 95, ["Wrapper", "edit"], HexColor("#117864"), ["F", "S", "F", "F"], fsff1_wrap, ["STOP @4", "(short-ckt)"], HexColor("#117864"), stop_step=4)
    draw_track(338, 44, ["Original", "mapper"], red, ["F", "S", "F", "F"], fsff1_orig, ["CONTINUE", "(final c=0)"], red)

    c.setFillColor(HexColor("#566573"))
    c.setFont(REGULAR, 9.6)
    c.drawCentredString(
        width / 2,
        9,
        "Directly observed via read-only autocall.go instrumentation (270 native runs: 90 cells x 3 variants).",
    )
    c.save()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    operational_model()
    study_design()
    maf_go_trace()
    print(OUT / "operational-model.pdf")
    print(OUT / "study-design.pdf")
    print(OUT / "maf-go-error-budget-trace.pdf")


if __name__ == "__main__":
    main()
