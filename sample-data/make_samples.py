"""Regenerates the fictional sample PDFs in this folder:  python make_samples.py   (needs: pip install reportlab)"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent


def make(name, title, lines):
    c = canvas.Canvas(str(OUT / name), pagesize=A4, invariant=1)  # invariant: reproducible bytes
    w, h = A4
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, h - 40, "FICTIONAL SAMPLE DOCUMENT - NOT A REAL DEED - FOR TERRALEDGER DEMO ONLY")
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, h - 90, title)
    c.setFont("Helvetica", 11)
    y = h - 130
    for ln in lines:
        c.drawString(50, y, ln)
        y -= 20
    c.save()


BASE = ["Deed No: SAMPLE-2026-0142", "Date: 12 November 2026", "Notary: Demo Notary (fictional)",
        "Transferor: A. B. Perera (fictional)", "Transferee: C. D. Silva (fictional)",
        "Land: Lot 7 in Plan No. SAMPLE-4410, Peradeniya (fictional)", "Extent: 20.5 perches"]
make("deed_original.pdf", "Deed of Transfer", BASE + ["Consideration: Rs. 4,500,000"])
make("deed_tampered.pdf", "Deed of Transfer", BASE + ["Consideration: Rs. 1,500,000"])  # one altered figure
make("folio_extract.pdf", "Registry Folio Extract", ["Folio: SAMPLE-F/88/120 (fictional)", "Parcel: Lot 7 in Plan SAMPLE-4410",
     "Registered instrument: Deed SAMPLE-2026-0142", "Status: extract for demonstration only"])
