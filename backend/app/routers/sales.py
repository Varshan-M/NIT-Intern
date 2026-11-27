from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas.sales import CreditNoteCreate, OrderApproveInput, OrderCreate, OrderRejectInput, PaymentCreate
from app.services.sales import (
    approve_order_and_invoice,
    cancel_invoice_with_credit_note,
    create_order,
    dispatch_invoice,
    record_payment,
    reject_order,
)
from app.utils.exports import generate_invoice_pdf

router = APIRouter(prefix="/sales", tags=["Sales & Billing"])


@router.get("/orders")
def list_orders(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    orders = [d.to_dict() for d in db.collection("orders").stream()]
    if user.role == "salesman":
        orders = [o for o in orders if o.get("salesmanId") == user.uid]
    orders.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return orders


@router.post("/orders")
def submit_order(payload: OrderCreate, user: CurrentUser = Depends(require_roles("salesman", "admin"))):
    return create_order(
        customer_id=payload.customerId,
        items=[i.model_dump() for i in payload.items],
        notes=payload.notes,
        client_offline_id=payload.clientOfflineId,
        user=user,
    )


@router.post("/orders/{order_id}/approve")
def approve_order(order_id: str, payload: OrderApproveInput = OrderApproveInput(), user: CurrentUser = Depends(require_roles("admin"))):
    override = [i.model_dump() for i in payload.items] if payload.items else None
    return approve_order_and_invoice(order_id=order_id, override_items=override, notes=payload.notes, user=user)


@router.post("/orders/{order_id}/reject")
def reject_sales_order(order_id: str, payload: OrderRejectInput, user: CurrentUser = Depends(require_roles("admin"))):
    return reject_order(order_id=order_id, reason=payload.reason, user=user)


@router.get("/invoices")
def list_invoices(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    invoices = [d.to_dict() for d in db.collection("invoices").stream()]
    if user.role == "salesman":
        invoices = [i for i in invoices if i.get("salesmanId") == user.uid]
    invoices.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return invoices


@router.get("/invoices/{invoice_id}/pdf")
def download_invoice_pdf(invoice_id: str, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    snap = db.collection("invoices").document(invoice_id).get()
    if not snap.exists:
        raise HTTPException(status_code=404, detail="Invoice not found")
    inv = snap.to_dict()
    pdf_bytes = generate_invoice_pdf(inv, get_settings())
    safe_name = inv["invoiceNumber"].replace("/", "-")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


@router.post("/invoices/{invoice_id}/dispatch")
def dispatch_sales_invoice(invoice_id: str, user: CurrentUser = Depends(require_roles("admin", "production"))):
    return dispatch_invoice(invoice_id=invoice_id, user=user)


@router.post("/invoices/{invoice_id}/cancel")
def cancel_sales_invoice(invoice_id: str, payload: CreditNoteCreate, user: CurrentUser = Depends(require_roles("admin", "accountant"))):
    return cancel_invoice_with_credit_note(invoice_id=invoice_id, reason=payload.reason, user=user)


@router.get("/payments")
def list_payments(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    payments = [d.to_dict() for d in db.collection("payments").stream()]
    payments.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return payments


@router.post("/payments")
def create_payment(payload: PaymentCreate, user: CurrentUser = Depends(require_roles("admin", "accountant"))):
    return record_payment(
        invoice_id=payload.invoiceId,
        amount_rupees=payload.amountRupees,
        method=payload.method,
        reference_no=payload.referenceNo,
        notes=payload.notes,
        user=user,
    )
