# Current-census independent review

This package supports an independent contract and disposition review of all 60 frozen candidate paths, including paths later retained in the 40-path closed-loop census and all exclusions.

## File to complete

Open `HUMAN-CURRENT-CENSUS-INDEPENDENT-REVIEW.xlsx`, read the `Instructions` sheet, and fill only the yellow columns J--O on the `Review` sheet.

For every row, record:

- eligibility decision;
- outcome decision when the path is closed-loop;
- whether the available contract evidence is sufficient;
- concise evidence-based reasoning;
- whether follow-up evidence is needed;
- confidence.

Do not consult the paper's current labels, the selection ledger, prior review notes, or class totals while deciding. Use `UNCLEAR` when the evidence packet does not support a defensible decision. Every `STRICT_LAUNDERING` or `DOCUMENTED_LOSSY` decision must cite a source location, public document, test, or code comment in the reasoning cell.

Save the completed file as `HUMAN-CURRENT-CENSUS-INDEPENDENT-REVIEW-COMPLETED.xlsx` in this directory. No experiment rerun is required for this review.

## Completed review

The completed workbook was imported on 2026-09-10. Mechanical comparison and source adjudication are recorded in:

- `completed-review.json`;
- `current-census-review-comparison.csv`;
- `current-census-review-adjudicated.csv`;
- `current-census-review-summary.json`;
- `current-census-review-adjudication-summary.json`;
- `CURRENT-CENSUS-INDEPENDENT-REVIEW-ADJUDICATION.md`.
