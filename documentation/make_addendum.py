"""Rebuild the one-page verification addendum from the two reference logs."""
from pathlib import Path
import re

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "results" / "reference_logs"
OUTPUT = ROOT / "Junction_Search_Verification_Addendum.pdf"
SNAPSHOT = "https://github.com/evanxiao78-arch/Junction-Search-SSTD2027/tree/submission-20261219-aoe"
INK, MUTED, TEAL = "#152F43", "#425D6D", "#00665F"


def rows():
    interaction = (LOGS / "verify_interaction.log").read_text(encoding="utf-8")
    austin = (LOGS / "verify_austin.log").read_text(encoding="utf-8")
    first, second = [], []
    for key, name in [("span_by_depth", "Off"), ("span_by_depth_F", "On"),
                      ("filtered minus unfiltered", "On minus off")]:
        matches = re.findall(r"^  " + key + r": ([+-]\d+) \| (.*)$", interaction, re.M)
        assert len(matches) == 2
        row = [name]
        for net, interval in matches:
            rate, lo, hi = map(float, re.findall(r"-?\d+\.\d+", interval))
            row.extend([net, f"{rate:.2f}  [{lo:.2f}, {hi:.2f}]"])
        first.append(row)
    for line in austin.splitlines():
        if " shared | W/T/L " not in line:
            continue
        desc, _, _, easy, hard, total, interval = line.split(" | ")
        scores, shared, _ = desc.split()
        gains = [item.split()[-1] for item in (easy, hard, total)]
        assert int(gains[0]) + int(gains[1]) == int(gains[2])
        rate, lo, hi = map(float, re.findall(r"-?\d+\.\d+", interval))
        second.append(["Refreshed" if scores == "Refresh" else scores, shared, *gains,
                       f"{rate:.2f}  [{lo:.2f}, {hi:.2f}]"])
    assert len(second) == 4
    return first, second


def build():
    first, second = rows()
    c = Canvas(str(OUTPUT), pagesize=letter, invariant=1)
    c.setTitle("Junction Search | Verification addendum, 20 December 2026")
    c.setAuthor("Junction Search authors")

    def text(x, y, s, size=10.5, font="Helvetica", color=INK, right=False):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        (c.drawRightString if right else c.drawString)(x, y, s)

    def rule(y, color="#B2C9CE"):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(0.7)
        c.line(41, y, 571, y)

    def paragraph(y, s, lines=3):
        lineset = simpleSplit(s, "Helvetica", 10.5, 530)
        assert len(lineset) <= lines, s
        for j, line in enumerate(lineset):
            text(41, y - j * 14, line)

    def table(top, edges, header, body):
        for i, row in enumerate([header, *body]):
            y = top - 22 * i
            c.setFillColor(HexColor("#DBEDEE" if i == 0 else "#F3F7F8" if i % 2 == 0 else "#FFFFFF"))
            c.rect(41, y - 22, 530, 22, fill=1, stroke=0)
            for j, (value, left, right) in enumerate(zip(row, edges[:-1], edges[1:], strict=True)):
                size, font = (9, "Helvetica-Bold") if i == 0 else (10.3, "Helvetica")
                assert c.stringWidth(value, font, size) < right - left - 10, value
                text(right - 7 if j else left + 7, y - 14.6, value, size, font, INK, j > 0)
        rule(top - 22 * (1 + len(body)))

    text(41, 752, "SSTD 2027   /   PAPER 19                                    VERIFICATION ADDENDUM", 9, "Helvetica-Bold", TEAL)
    text(571, 752, "20 DECEMBER 2026", 9, "Helvetica-Bold", MUTED, True)
    rule(741, TEAL)
    text(41, 707, "Span, depth and delayed entry", 25, "Times-Bold")
    paragraph(685, "This post-deadline note documents two analyses in the paper using the original archived records. "
              "The eight-page supplement and both experimental archives remain unchanged.", 2)

    text(41, 632, "Does the interaction require inlet filtering?", 16, "Times-Bold")
    text(571, 633, "SEC. 5.4   /   p. 9", 9, "Helvetica-Bold", TEAL, True)
    paragraph(610, "With one shared check out of twelve, fixed weights A and own lists, the joint gain exceeded the sum "
              "of the individual gains in both panels. We compute I3 - I2 - A3 + A2 on each map and repeat with "
              "the four filtered policies. Rates and pointwise 95% intervals are per 100 maps.")
    table(561, [41, 137, 201, 352, 423, 571],
          ["Inlet filter", "Main", "Rate [95% CI]", "Bakersfield", "Rate [95% CI]"], first)
    paragraph(455, "The columns for the main panel (7,144 maps) and Bakersfield (5,760 maps) count net proofs. "
              "Both intervals for the paired change include zero. The direct filtering gain, I3F minus I3, answers a separate question.", 2)

    text(41, 404, "Which requests account for the Austin results?", 16, "Times-Bold")
    text(571, 405, "SEC. 5.7   /   p. 10", 9, "Helvetica-Bold", TEAL, True)
    paragraph(382, "Table 9 compares I3F with I3 for wins, ties and losses. This exploratory breakdown compares I3F with T "
              "on 587 cells. We group requests by the additional hits needed after the shared checks. The final column gives "
              "the net rate and its pointwise 95% interval per 100 cells.")
    table(334, [41, 139, 204, 278, 348, 421, 571],
          ["Scores", "Shared", "1-2 hits", "3+ hits", "Net proofs", "Rate [95% CI]"], second)
    paragraph(206, "With refreshed scores, gains on requests needing at least three hits fell from 46 to 10. "
              "After six shared checks, those gains no longer covered losses on easier requests. Both the pending requests "
              "and the remaining budget changed. All four intervals for the net rate include zero.")

    rule(151)
    text(41, 130, "Reproduce both analyses", 13, "Times-Bold")
    text(571, 130, "python -B -X utf8 verify.py", 10, "Courier-Bold", TEAL, True)
    paragraph(110, "Checks 14 and 15 use 10,000 paired resamples of 2 km blocks. Check 14 holds register weights fixed "
              "and uses 284 main and 73 Bakersfield blocks. Check 15 uses 209 Austin blocks. The reference logs "
              "give the seeds, estimates and intervals.", 3)
    rule(58)
    text(41, 41, "Deadline snapshot   /   5f6777f", 9, "Helvetica-Bold", TEAL)
    c.linkURL(SNAPSHOT, (40, 38, 192, 52), relative=0, thickness=0)
    text(571, 41, "Junction Search     /     Verification addendum     /     1", 9, "Helvetica", MUTED, True)
    c.showPage()
    c.save()


if __name__ == "__main__":
    build()
