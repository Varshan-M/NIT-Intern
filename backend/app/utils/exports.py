"""PDF Tax Invoice, PDF Report, Excel (.xlsx), and CSV export generators."""

from __future__ import annotations

import csv
import io
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import Settings


def generate_invoice_pdf(invoice: dict[str, Any], settings: Settings) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"<b>{settings.FACTORY_NAME}</b>", styles["Title"]))
    elements.append(Paragraph(f"{settings.FACTORY_ADDRESS} | GSTIN: <b>{settings.FACTORY_GSTIN}</b> | State: {settings.FACTORY_STATE} ({settings.FACTORY_STATE_CODE})", styles["Normal"]))
    elements.append(Spacer(1, 6 * mm))
    elements.append(Paragraph("<b>TAX INVOICE</b>", styles["Heading2"]))

    meta_data = [
        ["Invoice No:", invoice["invoiceNumber"], "Date:", invoice["createdAt"][:10]],
        ["Order Ref:", invoice["orderNumber"], "Supply Type:", invoice["supplyType"]],
        ["Billed To:", invoice["customerName"], "Customer GSTIN:", invoice.get("customerGstin") or "Unregistered"],
        ["Place of Supply:", f"{invoice['customerState']} ({invoice['customerStateCode']})", "Payment Status:", invoice["paymentStatus"].upper()],
    ]
    meta_table = Table(meta_data, colWidths=[32 * mm, 60 * mm, 35 * mm, 53 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 6 * mm))

    headers = ["Product", "HSN", "Qty", "Rate (Rs)", "Taxable (Rs)", "GST %", "CGST", "SGST", "IGST", "Total (Rs)"]
    rows = [headers]
    for item in invoice["items"]:
        rows.append(
            [
                item["productName"],
                item["hsnCode"],
                str(item["quantity"]),
                f"{item['unitPriceRupees']:.2f}",
                f"{item['lineTotalRupees']:.2f}",
                f"{item['gstRatePct']:.1f}%",
                f"{item['cgstRupees']:.2f}",
                f"{item['sgstRupees']:.2f}",
                f"{item['igstRupees']:.2f}",
                f"{item['totalRupees']:.2f}",
            ]
        )

    rows.append(
        [
            "TOTAL",
            "",
            "",
            "",
            f"{invoice['taxableRupees']:.2f}",
            "",
            f"{invoice['cgstRupees']:.2f}",
            f"{invoice['sgstRupees']:.2f}",
            f"{invoice['igstRupees']:.2f}",
            f"{invoice['totalRupees']:.2f}",
        ]
    )

    t = Table(rows, colWidths=[34 * mm, 18 * mm, 12 * mm, 18 * mm, 21 * mm, 13 * mm, 15 * mm, 15 * mm, 15 * mm, 21 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f1f5f9")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(t)
    elements.append(Spacer(1, 6 * mm))

    summary_text = (
        f"<b>Paid:</b> Rs. {invoice['paidRupees']:.2f} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Outstanding Balance:</b> Rs. {invoice['outstandingRupees']:.2f}"
    )
    elements.append(Paragraph(summary_text, styles["Normal"]))
    if invoice.get("creditNoteNumber"):
        elements.append(Spacer(1, 3 * mm))
        elements.append(Paragraph(f"<b>CANCELLED BY CREDIT NOTE: {invoice['creditNoteNumber']}</b> ({invoice.get('cancellationReason', '')})", styles["Normal"]))

    doc.build(elements)
    return buf.getvalue()


def generate_excel_bytes(title: str, headers: list[str], rows: list[list[Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]

    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(headers)

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for r in rows:
        ws.append(r)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def generate_report_pdf(title: str, headers: list[str], rows: list[list[Any]], subtitle: str = "") -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    styles = getSampleStyleSheet()
    elements = [Paragraph(f"<b>{title}</b>", styles["Title"])]
    if subtitle:
        elements.append(Paragraph(subtitle, styles["Normal"]))
    elements.append(Spacer(1, 5 * mm))

    table_data = [headers] + [[str(c) for c in r] for r in rows]
    t = Table(table_data, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(t)
    doc.build(elements)
    return buf.getvalue()
