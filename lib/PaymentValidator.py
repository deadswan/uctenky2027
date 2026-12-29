"""Kontrola nového inkasa na recepci nezávislá na údajích dokladu a GUI."""

from datetime import datetime


def validate_payment(*, amount_czk: object, method: str, paid_at: object) -> None:
    """Ověří vstupy pro přijetí platby, nikoli vystavení dokladu ani vratku."""
    if (
        not isinstance(amount_czk, int)
        or isinstance(amount_czk, bool)
        or amount_czk <= 0
    ):
        raise ValueError("Přijímaná částka musí být kladná v celých Kč.")
    if method not in ("cash", "qr"):
        raise ValueError("Zvolte hotovost nebo QR platbu na recepci.")
    if not isinstance(paid_at, datetime) or paid_at.utcoffset() is None:
        raise ValueError("Okamžik platby musí obsahovat datum, čas a časové pásmo.")
