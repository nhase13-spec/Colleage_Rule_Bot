"""
HTML report from batch Q&A output (stdlib only).

  python scripts/run_batch_qa.py --mock
  python scripts/open_report.py
"""

from __future__ import annotations

import csv
import json
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "output" / "qa_results.csv"
DEFAULT_JSON = ROOT / "output" / "batch_report.json"
OUT_HTML = ROOT / "output" / "report.html"


def main():
    import sys

    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not csv_path.is_file():
        print("CSV not found. Run:")
        print("  python scripts/run_batch_qa.py --mock")
        sys.exit(1)

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    summary = []
    if DEFAULT_JSON.is_file():
        summary = json.loads(DEFAULT_JSON.read_text(encoding="utf-8"))

    status_colors = {"ok": "#d4edda", "needs_review": "#fff3cd", "refused": "#f8d7da"}
    summary_rows = ""
    for s in summary:
        bg = status_colors.get(s.get("status", ""), "#fff")
        exp = s.get("expected_status") or ""
        summary_rows += (
            f"<tr style='background:{bg}'>"
            f"<td>{s.get('id','')}</td>"
            f"<td><b>{s.get('status','')}</b></td>"
            f"<td>{exp}</td>"
            f"<td>{s.get('pages') or ''}</td>"
            f"<td>{(s.get('answer') or '')[:120]}</td>"
            f"<td>{s.get('notes') or ''}</td>"
            f"</tr>"
        )

    table_rows = ""
    if rows:
        for r in rows[:200]:
            table_rows += (
                "<tr>"
                + "".join(f"<td>{(r.get(h) or '')}</td>" for h in rows[0].keys())
                + "</tr>"
            )

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>College Rule Bot — Report</title>
<style>
body {{ font-family: Segoe UI, sans-serif; margin: 24px; max-width: 1200px; }}
table {{ border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 13px; }}
th, td {{ border: 1px solid #ccc; padding: 6px 8px; text-align: left; }}
th {{ background: #f0f0f0; }}
</style></head><body>
<h1>College Rule Bot — batch report</h1>
<h2>Summary</h2>
<table><tr><th>id</th><th>status</th><th>expected</th><th>pages</th><th>answer</th><th>notes</th></tr>
{summary_rows or '<tr><td colspan="6">No batch_report.json</td></tr>'}
</table>
<h2>CSV rows</h2>
<table><tr>{"".join(f"<th>{h}</th>" for h in rows[0].keys()) if rows else ""}</tr>
{table_rows}
</table>
<p>Generated from {csv_path.name}</p>
</body></html>"""

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    webbrowser.open(OUT_HTML.resolve().as_uri())
    print("Wrote", OUT_HTML)


if __name__ == "__main__":
    main()