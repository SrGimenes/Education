import io
from datetime import date

from docx import Document


def generate_checklist(machine: str, part: str, activity: str, due_date: str) -> bytes:
    doc = Document()
    doc.add_heading(f"Maintenance Checklist — {machine}", level=1)
    doc.add_paragraph(f"Date: {date.today().isoformat()}")
    doc.add_paragraph(f"Part: {part}")
    doc.add_paragraph(f"Activity: {activity}")
    doc.add_paragraph(f"Previous Due Date: {due_date}")
    doc.add_paragraph("")

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Step"
    hdr[1].text = "Description"
    hdr[2].text = "Done ✓"

    for i, step in enumerate(["Inspect", "Clean", "Replace if needed", "Test", "Sign off"], 1):
        row = table.add_row().cells
        row[0].text = str(i)
        row[1].text = step
        row[2].text = "☐"

    doc.add_paragraph("")
    doc.add_paragraph("Technician Signature: ___________________")
    doc.add_paragraph("Manager Signature: ___________________")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
