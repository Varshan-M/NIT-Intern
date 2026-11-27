"""Unit normalization and conversion for food manufacturing (kg/g, L/mL, piece/packet/carton)."""

from decimal import Decimal, ROUND_HALF_UP

UNIT_ALIASES = {
    "kg": "kg",
    "kgs": "kg",
    "kilogram": "kg",
    "g": "g",
    "gm": "g",
    "gram": "g",
    "grams": "g",
    "l": "L",
    "litre": "L",
    "litres": "L",
    "liter": "L",
    "liters": "L",
    "ml": "mL",
    "piece": "piece",
    "pieces": "piece",
    "pcs": "piece",
    "pc": "piece",
    "packet": "packet",
    "packets": "packet",
    "pkt": "packet",
    "pkts": "packet",
    "carton": "carton",
    "cartons": "carton",
}


def normalize_unit(unit: str) -> str:
    key = unit.strip().lower()
    if key not in UNIT_ALIASES:
        raise ValueError(f"Unsupported unit: '{unit}'")
    return UNIT_ALIASES[key]


def convert_quantity(
    qty: Decimal | int | float | str,
    from_unit: str,
    to_unit: str,
    packets_per_carton: int = 20,
) -> Decimal:
    """Convert quantity between compatible manufacturing units using exact Decimal math."""
    d_qty = Decimal(str(qty))
    u_from = normalize_unit(from_unit)
    u_to = normalize_unit(to_unit)

    if u_from == u_to:
        return d_qty.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    # Mass conversions
    if u_from == "g" and u_to == "kg":
        return (d_qty / Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if u_from == "kg" and u_to == "g":
        return (d_qty * Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    # Volume conversions
    if u_from == "mL" and u_to == "L":
        return (d_qty / Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if u_from == "L" and u_to == "mL":
        return (d_qty * Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    # Packaging / Carton conversions
    if u_from == "carton" and u_to == "packet":
        return (d_qty * Decimal(packets_per_carton)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if u_from == "packet" and u_to == "carton":
        return (d_qty / Decimal(packets_per_carton)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if u_from == "packet" and u_to == "piece":
        return d_qty.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if u_from == "piece" and u_to == "packet":
        return d_qty.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    raise ValueError(f"Incompatible unit conversion: '{from_unit}' -> '{to_unit}'")
