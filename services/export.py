"""CSV and PDF exports for the portfolio."""
import csv
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def portfolio_csv(rows, summary) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Karat", "Weight (g)", "Purchase price (EGP/g)", "Purchase date", "Fees (EGP)",
                "Current value (EGP)", "Investment (EGP)", "Profit (EGP)", "Note"])
    for r in rows:
        w.writerow([f"{r['karat']}K", r["weight"], r["purchase_price"], r["purchase_date"] or "",
                    r["fees"], r["value"], r["investment"], r["profit"], r["note"] or ""])
    w.writerow([])
    w.writerow(["Total grams", summary["grams"]])
    w.writerow(["Total value (EGP)", summary["value"]])
    w.writerow(["Total invested (EGP)", summary["investment"]])
    w.writerow(["Profit (EGP)", summary["profit"]])
    w.writerow(["Profit (%)", summary["pct"]])
    w.writerow(["Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")])
    return buf.getvalue()


def portfolio_pdf(rows, summary, user) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title="GoldTrack portfolio")
    styles = getSampleStyleSheet()
    gold = colors.HexColor("#C9A227")
    story = [Paragraph("GoldTrack - My Gold Portfolio", styles["Title"]),
             Paragraph(f"{user.name} - {user.email}", styles["Normal"]),
             Paragraph(datetime.utcnow().strftime("Generated %d %b %Y, %H:%M UTC"), styles["Normal"]),
             Spacer(1, 8 * mm)]

    data = [["Karat", "Weight", "Buy EGP/g", "Value", "Invested", "Profit"]]
    for r in rows:
        data.append([f"{r['karat']}K", f"{r['weight']:.2f} g", f"{r['purchase_price']:,.2f}",
                     f"{r['value']:,.2f}", f"{r['investment']:,.2f}", f"{r['profit']:+,.2f}"])
    table = Table(data, colWidths=[20 * mm, 25 * mm, 30 * mm, 32 * mm, 32 * mm, 32 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#141414")),
        ("TEXTCOLOR", (0, 0), (-1, 0), gold),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8D8D8")),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAF7EC")]),
    ]))
    story += [table, Spacer(1, 8 * mm)]
    story.append(Paragraph(
        f"<b>Total:</b> {summary['grams']:.2f} g &nbsp;|&nbsp; value {summary['value']:,.2f} EGP "
        f"&nbsp;|&nbsp; invested {summary['investment']:,.2f} EGP &nbsp;|&nbsp; "
        f"profit {summary['profit']:+,.2f} EGP ({summary['pct']:+.2f}%)", styles["Normal"]))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph("Prices are indicative and based on the latest stored market update. "
                           "This report is informational and is not financial advice.",
                           styles["Italic"]))
    doc.build(story)
    return buf.getvalue()
