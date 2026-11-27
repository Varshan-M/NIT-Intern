"""Indian GST Calculation (CGST/SGST intra-state vs IGST inter-state) using exact integer-paisa math."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.core.money import pct_of_paise


def current_financial_year(dt: datetime | None = None) -> str:
    now = dt or datetime.now(timezone.utc)
    if now.month >= 4:
        start_yr = now.year
        end_yr = (now.year + 1) % 100
    else:
        start_yr = now.year - 1
        end_yr = now.year % 100
    return f"{start_yr}-{end_yr:02d}"


def compute_gst_breakdown(
    *,
    taxable_paise: int,
    gst_rate_pct: float,
    customer_state_code: str,
    factory_state_code: str,
) -> dict[str, int | float | str]:
    rate = Decimal(str(gst_rate_pct))
    is_intra = customer_state_code.strip() == factory_state_code.strip()

    if is_intra:
        half_rate = rate / Decimal("2")
        cgst_paise = pct_of_paise(taxable_paise, half_rate)
        sgst_paise = pct_of_paise(taxable_paise, half_rate)
        igst_paise = 0
        supply_type = "INTRA_STATE"
    else:
        cgst_paise = 0
        sgst_paise = 0
        igst_paise = pct_of_paise(taxable_paise, rate)
        supply_type = "INTER_STATE"

    total_paise = taxable_paise + cgst_paise + sgst_paise + igst_paise
    return {
        "supplyType": supply_type,
        "gstRatePct": float(rate),
        "taxablePaise": taxable_paise,
        "cgstPaise": cgst_paise,
        "sgstPaise": sgst_paise,
        "igstPaise": igst_paise,
        "totalTaxPaise": cgst_paise + sgst_paise + igst_paise,
        "totalPaise": total_paise,
    }
