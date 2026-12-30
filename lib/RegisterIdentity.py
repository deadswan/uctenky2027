"""Identita pokladny pro konkrétní prostředí EET, bez klíčů a údajů hosta."""

import re
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class RegisterIdentity:
    environment: Literal["playground", "production"]
    eic_popl: str
    id_jednotky: str
    id_pokl: str

    def __post_init__(self) -> None:
        if self.environment not in ("playground", "production"):
            raise ValueError("Neznámé prostředí EET.")
        if not isinstance(self.eic_popl, str) or not re.fullmatch(
            r"CZ[0-9]{8,10}", self.eic_popl
        ):
            raise ValueError("EIČ musí obsahovat CZ a 8 až 10 číslic.")
        if not isinstance(self.id_jednotky, str) or not re.fullmatch(
            r"[1-9][0-9]{0,8}", self.id_jednotky
        ):
            raise ValueError(
                "Označení jednotky musí být 1 až 9 číslic bez úvodní nuly."
            )
        if (
            not isinstance(self.id_pokl, str)
            or not self.id_pokl.strip()
            or not re.fullmatch(r"[0-9a-zA-Z.,:;/#_ -]{1,20}", self.id_pokl)
        ):
            raise ValueError("Neplatné označení pokladny podle EET (1 až 20 znaků).")
