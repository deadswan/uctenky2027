"""Kontrola nového inkasa na recepci nezávislá na údajích dokladu a GUI."""

from datetime import datetime


def whole_czk(value: object, *, currency: str = "CZK") -> int:
    """Ověří peněžní hodnotu bez převodu, zaokrouhlení nebo ztráty znaménka."""
    if currency != "CZK":
        raise ValueError("Podporovaná měna je pouze CZK.")
    if type(value) is not int:
        raise ValueError("Peněžní částka musí být v celých Kč.")
    return value


def validate_timestamp(value: object) -> None:
    """Čas platby i pokusu musí být jednoznačný také při změně času."""
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Časový údaj musí obsahovat datum, čas a časové pásmo.")


def validate_payment(
    *, amount_czk: object, method: str, paid_at: object, currency: str = "CZK"
) -> None:
    """Ověří vstupy pro přijetí platby, nikoli vystavení dokladu ani vratku."""
    if whole_czk(amount_czk, currency=currency) <= 0:
        raise ValueError("Přijímaná částka musí být kladná v celých Kč.")
    if method not in ("cash", "qr"):
        raise ValueError("Zvolte hotovost nebo QR platbu na recepci.")
    validate_timestamp(paid_at)
