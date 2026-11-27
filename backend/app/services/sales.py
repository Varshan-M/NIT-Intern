"""Sales Order, Admin Verification, GST Tax Invoice, Dispatch, Payment, and Credit Note Services."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import HTTPException

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.db import get_db
from app.core.money import mul_qty_rate_paise, paise_to_float, rupees_to_paise
from app.core.security import CurrentUser
from app.services.inventory import get_stock_balance, record_stock_movement
from app.utils.gst import compute_gst_breakdown, current_financial_year


def _build_order_lines(db: Any, raw_items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int, bool]:
    lines: list[dict[str, Any]] = []
    subtotal_paise = 0
    has_shortage = False

    for item in raw_items:
        pid = item["productId"]
        qty = int(item["quantity"])
        prod_snap = db.collection("products").document(pid).get()
        if not prod_snap.exists:
            raise HTTPException(status_code=404, detail=f"Product '{pid}' not found")
        prod = prod_snap.to_dict()

        unit_price_paise = (
            rupees_to_paise(item["unitPriceRupees"])
            if item.get("unitPriceRupees") is not None
            else int(prod["sellingPricePaise"])
        )
        line_total_paise = mul_qty_rate_paise(qty, unit_price_paise)
        subtotal_paise += line_total_paise

        avail_qty = int(get_stock_balance(pid))
        shortage_qty = max(0, qty - avail_qty)
        if shortage_qty > 0:
            has_shortage = True

        lines.append(
            {
                "productId": pid,
                "sku": prod["sku"],
                "productName": prod["name"],
                "hsnCode": prod.get("hsnCode", "21069099"),
                "gstRatePct": float(prod.get("gstRatePct", 5.0)),
                "quantity": qty,
                "unitPricePaise": unit_price_paise,
                "unitPriceRupees": paise_to_float(unit_price_paise),
                "lineTotalPaise": line_total_paise,
                "lineTotalRupees": paise_to_float(line_total_paise),
                "availableStock": avail_qty,
                "shortageQty": shortage_qty,
            }
        )
    return lines, subtotal_paise, has_shortage


def create_order(
    *,
    customer_id: str,
    items: list[dict[str, Any]],
    notes: str,
    client_offline_id: Optional[str],
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    settings = get_settings()

    if client_offline_id:
        existing = list(
            db.collection("orders").where("clientOfflineId", "==", client_offline_id).limit(1).stream()
        )
        if existing:
            return existing[0].to_dict()

    cust_snap = db.collection("customers").document(customer_id).get()
    if not cust_snap.exists:
        # Fallback: if this is a registered app user/customer in users/, auto-provision their customer record
        user_snap = db.collection("users").document(customer_id).get()
        if user_snap.exists:
            u = user_snap.to_dict() or {}
            cust = {
                "id": customer_id,
                "name": u.get("name") or u.get("email", "Customer"),
                "customerType": u.get("customerType", "retailer"),
                "state": u.get("state", "Tamil Nadu"),
                "stateCode": u.get("stateCode", "33"),
                "gstin": u.get("gstin", ""),
                "phone": u.get("phone", ""),
                "address": u.get("address", ""),
                "isActive": True,
            }
            db.collection("customers").document(customer_id).set(cust)
        else:
            raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")
    else:
        cust = cust_snap.to_dict()

    lines, subtotal_paise, has_shortage = _build_order_lines(db, items)
    gst = compute_gst_breakdown(
        taxable_paise=subtotal_paise,
        gst_rate_pct=lines[0]["gstRatePct"] if lines else 5.0,
        customer_state_code=cust.get("stateCode", settings.FACTORY_STATE_CODE),
        factory_state_code=settings.FACTORY_STATE_CODE,
    )

    existing_orders = list(db.collection("orders").stream())
    order_seq = len(existing_orders) + 1
    order_ref = db.collection("orders").document()
    now = datetime.now(timezone.utc).isoformat()

    order_doc = {
        "id": order_ref.id,
        "orderNumber": f"ORD-{order_seq:04d}",
        "customerId": customer_id,
        "customerName": cust["name"],
        "customerState": cust.get("state", "Tamil Nadu"),
        "customerStateCode": cust.get("stateCode", "33"),
        "customerGstin": cust.get("gstin", ""),
        "salesmanId": user.uid,
        "salesmanName": user.name,
        "items": lines,
        "hasStockShortage": has_shortage,
        "supplyType": gst["supplyType"],
        "taxablePaise": gst["taxablePaise"],
        "taxableRupees": paise_to_float(gst["taxablePaise"]),
        "cgstPaise": gst["cgstPaise"],
        "cgstRupees": paise_to_float(gst["cgstPaise"]),
        "sgstPaise": gst["sgstPaise"],
        "sgstRupees": paise_to_float(gst["sgstPaise"]),
        "igstPaise": gst["igstPaise"],
        "igstRupees": paise_to_float(gst["igstPaise"]),
        "estimatedTotalPaise": gst["totalPaise"],
        "estimatedTotalRupees": paise_to_float(gst["totalPaise"]),
        "status": "submitted",
        "notes": notes,
        "clientOfflineId": client_offline_id,
        "invoiceId": None,
        "invoiceNumber": None,
        "createdAt": now,
        "updatedAt": now,
    }
    order_ref.set(order_doc)

    record_audit_log(
        user=user,
        action="ORDER_CREATED",
        entity_type="order",
        entity_id=order_ref.id,
        summary=f"Order {order_doc['orderNumber']} for {cust['name']} (₹{order_doc['estimatedTotalRupees']})",
        details={"hasStockShortage": has_shortage},
    )
    return order_doc


def approve_order_and_invoice(
    *,
    order_id: str,
    override_items: Optional[list[dict[str, Any]]],
    notes: str,
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    settings = get_settings()

    order_ref = db.collection("orders").document(order_id)
    order_snap = order_ref.get()
    if not order_snap.exists:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found")
    order = order_snap.to_dict()

    if order["status"] not in ("submitted",):
        raise HTTPException(status_code=400, detail=f"Order in status '{order['status']}' cannot be approved")

    raw_items = override_items if override_items is not None else order["items"]
    lines, subtotal_paise, has_shortage = _build_order_lines(db, raw_items)

    if has_shortage:
        shortage_msgs = [
            f"{l['productName']}: shortage of {l['shortageQty']} packets (available {l['availableStock']}, requested {l['quantity']})"
            for l in lines
            if l["shortageQty"] > 0
        ]
        order_ref.update({"items": lines, "hasStockShortage": True, "updatedAt": datetime.now(timezone.utc).isoformat()})
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient finished goods stock: {'; '.join(shortage_msgs)}",
        )

    # Calculate GST per line and aggregate
    total_cgst = 0
    total_sgst = 0
    total_igst = 0
    invoice_lines = []
    for l in lines:
        g = compute_gst_breakdown(
            taxable_paise=l["lineTotalPaise"],
            gst_rate_pct=l["gstRatePct"],
            customer_state_code=order["customerStateCode"],
            factory_state_code=settings.FACTORY_STATE_CODE,
        )
        total_cgst += g["cgstPaise"]
        total_sgst += g["sgstPaise"]
        total_igst += g["igstPaise"]
        invoice_lines.append(
            {
                **l,
                "cgstPaise": g["cgstPaise"],
                "cgstRupees": paise_to_float(g["cgstPaise"]),
                "sgstPaise": g["sgstPaise"],
                "sgstRupees": paise_to_float(g["sgstPaise"]),
                "igstPaise": g["igstPaise"],
                "igstRupees": paise_to_float(g["igstPaise"]),
                "totalPaise": g["totalPaise"],
                "totalRupees": paise_to_float(g["totalPaise"]),
            }
        )

    grand_total_paise = subtotal_paise + total_cgst + total_sgst + total_igst
    fy = current_financial_year()
    inv_seq = len(list(db.collection("invoices").stream())) + 1
    inv_number = f"INV/{fy}/{inv_seq:04d}"
    inv_ref = db.collection("invoices").document()
    now = datetime.now(timezone.utc).isoformat()

    invoice_doc = {
        "id": inv_ref.id,
        "invoiceNumber": inv_number,
        "financialYear": fy,
        "orderId": order_id,
        "orderNumber": order["orderNumber"],
        "customerId": order["customerId"],
        "customerName": order["customerName"],
        "customerState": order["customerState"],
        "customerStateCode": order["customerStateCode"],
        "customerGstin": order["customerGstin"],
        "salesmanId": order["salesmanId"],
        "salesmanName": order["salesmanName"],
        "supplyType": "INTRA_STATE" if order["customerStateCode"] == settings.FACTORY_STATE_CODE else "INTER_STATE",
        "items": invoice_lines,
        "taxablePaise": subtotal_paise,
        "taxableRupees": paise_to_float(subtotal_paise),
        "cgstPaise": total_cgst,
        "cgstRupees": paise_to_float(total_cgst),
        "sgstPaise": total_sgst,
        "sgstRupees": paise_to_float(total_sgst),
        "igstPaise": total_igst,
        "igstRupees": paise_to_float(total_igst),
        "totalPaise": grand_total_paise,
        "totalRupees": paise_to_float(grand_total_paise),
        "paidPaise": 0,
        "paidRupees": 0.0,
        "outstandingPaise": grand_total_paise,
        "outstandingRupees": paise_to_float(grand_total_paise),
        "paymentStatus": "unpaid",
        "dispatchStatus": "pending",
        "status": "posted",
        "creditNoteNumber": None,
        "createdAt": now,
        "createdBy": user.uid,
    }
    inv_ref.set(invoice_doc)

    order_ref.update(
        {
            "items": lines,
            "hasStockShortage": False,
            "status": "invoiced",
            "invoiceId": inv_ref.id,
            "invoiceNumber": inv_number,
            "notes": notes or order.get("notes", ""),
            "updatedAt": now,
        }
    )

    record_audit_log(
        user=user,
        action="ORDER_APPROVED_INVOICED",
        entity_type="invoice",
        entity_id=inv_ref.id,
        summary=f"Approved {order['orderNumber']} -> Invoice {inv_number} (₹{invoice_doc['totalRupees']})",
    )
    return invoice_doc


def reject_order(*, order_id: str, reason: str, user: CurrentUser) -> dict[str, Any]:
    db = get_db()
    order_ref = db.collection("orders").document(order_id)
    snap = order_ref.get()
    if not snap.exists:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found")
    order = snap.to_dict()
    if order["status"] != "submitted":
        raise HTTPException(status_code=400, detail="Only submitted orders can be rejected")

    now = datetime.now(timezone.utc).isoformat()
    order_ref.update({"status": "rejected", "rejectionReason": reason, "updatedAt": now})
    record_audit_log(
        user=user,
        action="ORDER_REJECTED",
        entity_type="order",
        entity_id=order_id,
        summary=f"Rejected {order['orderNumber']}: {reason}",
    )
    return order_ref.get().to_dict()


def dispatch_invoice(*, invoice_id: str, user: CurrentUser) -> dict[str, Any]:
    db = get_db()
    inv_ref = db.collection("invoices").document(invoice_id)
    inv_snap = inv_ref.get()
    if not inv_snap.exists:
        raise HTTPException(status_code=404, detail=f"Invoice '{invoice_id}' not found")
    inv = inv_snap.to_dict()

    if inv["status"] != "posted":
        raise HTTPException(status_code=400, detail="Cannot dispatch a cancelled invoice")
    if inv["dispatchStatus"] == "dispatched":
        raise HTTPException(status_code=400, detail="Invoice already dispatched")

    for line in inv["items"]:
        record_stock_movement(
            item_id=line["productId"],
            item_type="finished",
            movement_type="SALES_DISPATCH",
            signed_qty=-int(line["quantity"]),
            unit="packet",
            source_doc_type="invoice",
            source_doc_id=invoice_id,
            user=user,
            reason=f"Dispatched {inv['invoiceNumber']} to {inv['customerName']}",
        )

    now = datetime.now(timezone.utc).isoformat()
    disp_ref = db.collection("dispatches").document()
    disp_doc = {
        "id": disp_ref.id,
        "invoiceId": invoice_id,
        "invoiceNumber": inv["invoiceNumber"],
        "orderId": inv["orderId"],
        "customerId": inv["customerId"],
        "customerName": inv["customerName"],
        "items": inv["items"],
        "dispatchedAt": now,
        "dispatchedBy": user.uid,
    }
    disp_ref.set(disp_doc)

    inv_ref.update({"dispatchStatus": "dispatched", "dispatchedAt": now})
    db.collection("orders").document(inv["orderId"]).update({"status": "dispatched", "updatedAt": now})

    record_audit_log(
        user=user,
        action="INVOICE_DISPATCHED",
        entity_type="dispatch",
        entity_id=disp_ref.id,
        summary=f"Dispatched {inv['invoiceNumber']} to {inv['customerName']}",
    )
    return disp_doc


def record_payment(
    *,
    invoice_id: str,
    amount_rupees: float,
    method: str,
    reference_no: str,
    notes: str,
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    inv_ref = db.collection("invoices").document(invoice_id)
    inv_snap = inv_ref.get()
    if not inv_snap.exists:
        raise HTTPException(status_code=404, detail=f"Invoice '{invoice_id}' not found")
    inv = inv_snap.to_dict()

    if inv["status"] != "posted":
        raise HTTPException(status_code=400, detail="Cannot record payment on cancelled invoice")

    amount_paise = rupees_to_paise(amount_rupees)
    outstanding_paise = int(inv["outstandingPaise"])
    if amount_paise > outstanding_paise:
        raise HTTPException(
            status_code=400,
            detail=f"Payment ₹{amount_rupees} exceeds outstanding ₹{paise_to_float(outstanding_paise)}",
        )

    new_paid_paise = int(inv["paidPaise"]) + amount_paise
    new_outstanding_paise = int(inv["totalPaise"]) - new_paid_paise
    payment_status = "paid" if new_outstanding_paise == 0 else "partial"

    now = datetime.now(timezone.utc).isoformat()
    pay_ref = db.collection("payments").document()
    pay_doc = {
        "id": pay_ref.id,
        "invoiceId": invoice_id,
        "invoiceNumber": inv["invoiceNumber"],
        "customerId": inv["customerId"],
        "customerName": inv["customerName"],
        "amountPaise": amount_paise,
        "amountRupees": paise_to_float(amount_paise),
        "method": method,
        "referenceNo": reference_no,
        "notes": notes,
        "timestamp": now,
        "recordedBy": user.uid,
    }
    pay_ref.set(pay_doc)

    inv_ref.update(
        {
            "paidPaise": new_paid_paise,
            "paidRupees": paise_to_float(new_paid_paise),
            "outstandingPaise": new_outstanding_paise,
            "outstandingRupees": paise_to_float(new_outstanding_paise),
            "paymentStatus": payment_status,
        }
    )

    record_audit_log(
        user=user,
        action="PAYMENT_RECORDED",
        entity_type="payment",
        entity_id=pay_ref.id,
        summary=f"Received ₹{pay_doc['amountRupees']} against {inv['invoiceNumber']} (Outstanding: ₹{paise_to_float(new_outstanding_paise)})",
    )
    return pay_doc


def cancel_invoice_with_credit_note(*, invoice_id: str, reason: str, user: CurrentUser) -> dict[str, Any]:
    db = get_db()
    inv_ref = db.collection("invoices").document(invoice_id)
    inv_snap = inv_ref.get()
    if not inv_snap.exists:
        raise HTTPException(status_code=404, detail=f"Invoice '{invoice_id}' not found")
    inv = inv_snap.to_dict()

    if inv["status"] == "cancelled":
        raise HTTPException(status_code=400, detail="Invoice is already cancelled")

    # Reverse stock if already dispatched
    if inv["dispatchStatus"] == "dispatched":
        for line in inv["items"]:
            record_stock_movement(
                item_id=line["productId"],
                item_type="finished",
                movement_type="SALES_RETURN",
                signed_qty=int(line["quantity"]),
                unit="packet",
                source_doc_type="creditNote",
                source_doc_id=invoice_id,
                user=user,
                reason=f"Credit Note reversal for {inv['invoiceNumber']}: {reason}",
            )

    cn_number = inv["invoiceNumber"].replace("INV/", "CN/")
    now = datetime.now(timezone.utc).isoformat()
    inv_ref.update(
        {
            "status": "cancelled",
            "creditNoteNumber": cn_number,
            "cancellationReason": reason,
            "cancelledAt": now,
            "outstandingPaise": 0,
            "outstandingRupees": 0.0,
        }
    )
    record_audit_log(
        user=user,
        action="INVOICE_CANCELLED_CREDIT_NOTE",
        entity_type="invoice",
        entity_id=invoice_id,
        summary=f"Cancelled {inv['invoiceNumber']} with Credit Note {cn_number}: {reason}",
    )
    return inv_ref.get().to_dict()
