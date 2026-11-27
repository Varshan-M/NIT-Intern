from __future__ import annotations

from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.core.db import get_db
from app.core.security import CurrentUser, get_current_user
from app.services.reports import (
    get_auditor_dashboard_summary,
    get_gst_summary,
    get_payments_and_ageing,
    get_production_report,
    get_purchase_register,
    get_sales_register,
)
from app.utils.exports import generate_csv_bytes, generate_excel_bytes, generate_report_pdf

router = APIRouter(prefix="/reports", tags=["Reports & Auditor Dashboard"])


@router.get("/dashboard")
def auditor_dashboard(user: CurrentUser = Depends(get_current_user)):
    return get_auditor_dashboard_summary()


@router.get("/sales-register")
def sales_register(startDate: Optional[str] = None, endDate: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    return get_sales_register(startDate, endDate)


@router.get("/gst-summary")
def gst_summary(startDate: Optional[str] = None, endDate: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    return get_gst_summary(startDate, endDate)


@router.get("/purchase-register")
def purchase_register(startDate: Optional[str] = None, endDate: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    return get_purchase_register(startDate, endDate)


@router.get("/production")
def production_report(startDate: Optional[str] = None, endDate: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    return get_production_report(startDate, endDate)


@router.get("/payments-ageing")
def payments_ageing(startDate: Optional[str] = None, endDate: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    return get_payments_and_ageing(startDate, endDate)


@router.get("/export/{report_type}")
def export_report(
    report_type: Literal["sales", "gst", "purchases", "stock", "production", "ageing"],
    format: Literal["xlsx", "csv", "pdf"] = "xlsx",
    startDate: Optional[str] = None,
    endDate: Optional[str] = None,
    user: CurrentUser = Depends(get_current_user),
):
    db = get_db()
    if report_type == "sales":
        data = get_sales_register(startDate, endDate)["rows"]
        title = "Sales Register"
        headers = ["Invoice No", "Date", "Customer", "Supply", "Taxable (Rs)", "CGST", "SGST", "IGST", "Total (Rs)", "Paid", "Outstanding", "Status"]
        rows = [
            [r["invoiceNumber"], r["createdAt"][:10], r["customerName"], r["supplyType"], r["taxableRupees"], r["cgstRupees"], r["sgstRupees"], r["igstRupees"], r["totalRupees"], r["paidRupees"], r["outstandingRupees"], r["status"]]
            for r in data
        ]
    elif report_type == "gst":
        data = get_gst_summary(startDate, endDate)["gstr1Invoices"]
        title = "GST Outward Supplies Summary (GSTR-1)"
        headers = ["Invoice No", "Customer", "GSTIN", "State", "Supply Type", "Taxable (Rs)", "CGST", "SGST", "IGST", "Total (Rs)"]
        rows = [
            [r["invoiceNumber"], r["customerName"], r.get("customerGstin") or "URD", r["customerState"], r["supplyType"], r["taxableRupees"], r["cgstRupees"], r["sgstRupees"], r["igstRupees"], r["totalRupees"]]
            for r in data
        ]
    elif report_type == "purchases":
        data = get_purchase_register(startDate, endDate)["rows"]
        title = "Purchase Register"
        headers = ["Date", "Supplier", "Material", "Qty", "Unit", "Rate (Rs)", "Total (Rs)", "Invoice Ref"]
        rows = [
            [r["timestamp"][:10], r["supplierName"], r["materialName"], r["quantity"], r["unit"], r["rateRupees"], r["totalRupees"], r.get("invoiceRef", "")]
            for r in data
        ]
    elif report_type == "stock":
        data = [d.to_dict() for d in db.collection("stockBalances").stream()]
        title = "Stock Balance Summary"
        headers = ["Item", "Type", "Unit", "Closing Balance", "Updated At"]
        rows = [[r["itemName"], r["itemType"], r["unit"], r["quantity"], r.get("updatedAt", "")[:19]] for r in data]
    elif report_type == "production":
        data = get_production_report(startDate, endDate)["rows"]
        title = "Production & Variance Report"
        headers = ["Batch", "Product", "Expected", "Good", "Damaged", "Yield Var %", "Mat Cost", "Overhead", "Cost/Pkt (Rs)"]
        rows = [
            [r["batchNumber"], r["productName"], r["expectedPackets"], r["goodPackets"], r["damagedPouches"], r["yieldVariancePct"], r["materialCostRupees"], round(r["labourCostRupees"] + r["gasPowerCostRupees"], 2), r["costPerPacketRupees"]]
            for r in data
        ]
    elif report_type == "ageing":
        data = get_payments_and_ageing(startDate, endDate)["outstandingAgeing"]
        title = "Receivables & Ageing Report"
        headers = ["Invoice No", "Customer", "Total (Rs)", "Paid (Rs)", "Outstanding (Rs)", "Age (Days)", "Bucket"]
        rows = [
            [r["invoiceNumber"], r["customerName"], r["totalRupees"], r["paidRupees"], r["outstandingRupees"], r["ageDays"], r["bucket"]]
            for r in data
        ]
    else:
        raise HTTPException(status_code=400, detail="Unsupported report type")

    if format == "xlsx":
        content = generate_excel_bytes(title, headers, rows)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ext = "xlsx"
    elif format == "csv":
        content = generate_csv_bytes(headers, rows)
        media = "text/csv"
        ext = "csv"
    else:
        content = generate_report_pdf(title, headers, rows, subtitle=f"Generated by {user.name}")
        media = "application/pdf"
        ext = "pdf"

    return Response(
        content=content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{report_type}-report.{ext}"'},
    )
