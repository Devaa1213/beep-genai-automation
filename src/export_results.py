"""Merge pass-1 labels + adjudication of pass-1/pass-2 disagreements + replies -> final CSV and XLSX.
Original messages are never modified; message order/IDs come from the input file."""
import csv, json
from common import DATA, OUT, read_messages
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment


def final_labels():
    p1 = {r["message_id"]: r["intent"] for r in csv.DictReader(open(OUT / "pass1_labels.csv"))}
    adj = json.load(open(DATA / "adjudication.json", encoding="utf-8"))
    return {k: adj[k]["final"] if k in adj else v for k, v in p1.items()}


def main():
    rows = read_messages()
    labels = final_labels()
    replies = json.load(open(OUT / "replies.json", encoding="utf-8"))
    table = [(r["message_id"], labels[r["message_id"]], replies.get(r["message_id"], "")) for r in rows]
    with open(OUT / "final_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["message_id", "intent", "draft_reply"]); w.writerows(table)
    wb = Workbook(); ws = wb.active; ws.title = "results"
    ws.append(["message_id", "intent", "draft_reply"])
    for t in table: ws.append(list(t))
    for c in ws[1]: c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 12; ws.column_dimensions["B"].width = 28; ws.column_dimensions["C"].width = 110
    for row in ws.iter_rows(min_row=2):
        row[2].alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    wb.save(OUT / "final_results.xlsx")
    print(f"exported {len(table)} rows")


if __name__ == "__main__":
    main()
