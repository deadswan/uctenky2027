import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .RegisterIdentity import RegisterIdentity


_ENDPOINTS = {
    "playground": "https://pg.trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4",
    "production": "https://trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4",
}
_PLAYGROUND_EICS = {"CZ00000019", "CZ683555118", "CZ8551015704"}
PLAYGROUND_ROOT = Path("eet-playground")
RECEIPT_COUNTER_FILE = Path("config", "receipt_nr_counter.cfg")
_PROFILE_KEYS = {
    "eicPopl",
    "idJednotky",
    "idPokl",
    "certificateRef",
    "registerCaRef",
    "responseCaRef",
    "responseTimeoutMs",
}


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicitní pole v config.json: {name}.")
        result[name] = value
    return result


def _text(profile: dict[str, object], key: str) -> str:
    value = profile.get(key)
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"V profilu EET chybí platný textový údaj {key}.")
    return value


@dataclass(frozen=True, slots=True)
class EetProfile:
    """Aktivní profil při startu. V konfiguraci jsou jen odkazy, nikoli klíče."""

    register: RegisterIdentity
    mode: Literal["verification", "normal"]
    certificate_ref: str
    register_ca_ref: str
    response_ca_ref: str
    response_timeout_ms: int

    @property
    def endpoint(self) -> str:
        return _ENDPOINTS[self.register.environment]

    @property
    def overeni(self) -> Literal["true"] | None:
        """V běžném módu se nepovinný atribut hlavičky vynechá."""
        return "true" if self.mode == "verification" else None

    def operational_register(self) -> RegisterIdentity:
        """Technická zkouška nepřebírá pokladnu ani její čekající tržby."""
        if self.mode != "normal":
            raise ValueError(
                "Režim verification je jen pro samostatnou zkoušku spojení, "
                "nikoli pro práci s doklady, platbami nebo frontou."
            )
        if self.register.environment == "production":
            raise ValueError(
                "Ostrá evidence není uvolněna. Vyžaduje přechod podle L04."
            )
        return self.register

    @classmethod
    def from_settings(cls, settings: dict[str, object]) -> "EetProfile | None":
        keys = {k for k in settings if k.lower().startswith("eet")}
        if not keys:
            return None
        if keys != {"eetEnvironment", "eetMode", "eetProfiles"}:
            raise ValueError(
                "EET vyžaduje přesně eetEnvironment, eetMode a eetProfiles."
            )
        environment = settings["eetEnvironment"]
        mode = settings["eetMode"]
        if environment not in ("playground", "production"):
            raise ValueError("eetEnvironment musí být playground nebo production.")
        if mode not in ("verification", "normal"):
            raise ValueError("eetMode musí být verification nebo normal.")
        profiles = settings["eetProfiles"]
        if not isinstance(profiles, dict) or profiles.keys() - _ENDPOINTS.keys():
            raise ValueError(
                "eetProfiles smí obsahovat jen profily playground a production."
            )
        profile = profiles.get(environment)
        if not isinstance(profile, dict):
            raise ValueError(f"Chybí zvolený profil eetProfiles.{environment}.")
        if profile.keys() - _PROFILE_KEYS:
            raise ValueError(
                "Nepovolená položka profilu EET. Neuvádějte adresy ani hesla."
            )
        register = RegisterIdentity(
            environment,
            _text(profile, "eicPopl"),
            _text(profile, "idJednotky"),
            _text(profile, "idPokl"),
        )
        if (register.eic_popl in _PLAYGROUND_EICS) != (environment == "playground"):
            raise ValueError("EIČ neodpovídá vybranému prostředí EET.")
        timeout = profile.get("responseTimeoutMs")
        if type(timeout) is not int or timeout < 2_000:
            raise ValueError("responseTimeoutMs musí být celé číslo nejméně 2000 ms.")
        return cls(
            register=register,
            mode=mode,
            certificate_ref=_text(profile, "certificateRef"),
            register_ca_ref=_text(profile, "registerCaRef"),
            response_ca_ref=_text(profile, "responseCaRef"),
            response_timeout_ms=timeout,
        )


class Config:
    def __init__(self):
        config_path = "config.json"
        with open(config_path, "r", encoding="utf-8-sig") as config_file:
            config_json_object = json.load(
                config_file, object_pairs_hook=_unique_fields
            )
            if not isinstance(config_json_object, dict):
                raise ValueError("V config.json musí být objekt nastavení.")
            self.eet = EetProfile.from_settings(config_json_object)

            self.main_data_file = config_json_object["mainDataFile"]
            self.main_db_file = config_json_object.get("mainDbFile")
            self.backup_folder = config_json_object["backupFolder"]
            self.export_folder = config_json_object["exportFolder"]
            self.pdf_template_location = config_json_object["pdfTemplateLocation"]
            self.pdf_output_folder_single_docs = config_json_object[
                "pdfOutputFolderSingleDocs"
            ]
            self.pdf_output_folder_weekly_bundles = config_json_object[
                "pdfOutputFolderWeeklyBundles"
            ]
            self.archive_pdf_path = config_json_object["archivePdfPath"]
            self.export_password_hash = config_json_object["exportPasswordHash"]
        self.database_environment = (
            self.eet.register.environment if self.eet else "production"
        )
        self.receipt_counter_file = RECEIPT_COUNTER_FILE
        if self.eet is not None:
            self._isolate_paths()

    def _isolate_paths(self) -> None:
        """Produkční cesty zůstávají původní, Playground má vlastní pevný kořen."""
        root = PLAYGROUND_ROOT.resolve()
        paths = {
            "main_db_file": "uctenky.db",
            "main_data_file": "uctenky.ods",
            "backup_folder": "zalohy",
            "export_folder": "export",
            "pdf_output_folder_single_docs": "jednotlive",
            "pdf_output_folder_weekly_bundles": "tydny",
            "archive_pdf_path": "archiv",
            "receipt_counter_file": RECEIPT_COUNTER_FILE,
        }
        for name, suffix in paths.items():
            configured = getattr(self, name)
            target = (root / suffix).resolve()
            if not target.is_relative_to(root):
                raise ValueError("Cesta Playgroundu vede mimo oddělenou složku.")
            if configured:
                production = Path(configured).resolve()
                if (
                    production.is_relative_to(root)
                    or root.is_relative_to(production)
                    or (
                        production.exists()
                        and target.exists()
                        and target.samefile(production)
                    )
                ):
                    raise ValueError(
                        "Playground a produkce nesmějí sdílet data ani výstupy."
                    )
            if self.database_environment == "playground":
                setattr(self, name, target)

    def get(self, key, default=None):
        """Get a configuration value by key, returning default if not found."""
        return getattr(self, key, default)
