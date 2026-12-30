"""Oddělení identit EET. Žádné produkční údaje, připojení ani přístup ke klíči."""

from __future__ import annotations

import json
from contextlib import closing
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest

from lib.Config import Config, EetProfile
from lib.FiscalStore import attempt_history, finish_attempt, outbox_item, start_attempt
from lib.RegisterIdentity import RegisterIdentity
from lib.SeasonDatabase import SeasonDatabaseError, connect, create_season, next_number

if TYPE_CHECKING:
    import tkinter as tk

    from lib.Receipt import Receipt

PLAYGROUND = RegisterIdentity("playground", "CZ8551015704", "202", "HORKA-PG-01")
PRODUCTION_STUB = RegisterIdentity("production", "CZ12345678", "7", "TEST-ONLY")


@pytest.mark.parametrize(
    "eic", ["8551015704", "CZ1234567", "CZ12345678901", "CZ１２３４５６７８"]
)
def test_g01_requires_eic_from_certificate(eic: str) -> None:
    with pytest.raises(ValueError, match="EIČ"):
        replace(PLAYGROUND, eic_popl=eic)


@pytest.mark.parametrize("unit", ["0", "0202", "1000000000", "-1"])
def test_g01_rejects_invalid_unit(unit: str) -> None:
    with pytest.raises(ValueError, match="jednotky"):
        replace(PLAYGROUND, id_jednotky=unit)


@pytest.mark.parametrize("name", ["   ", "pokladna@1", "x" * 21])
def test_g01_rejects_invalid_register_name(name: str) -> None:
    with pytest.raises(ValueError, match="pokladny"):
        replace(PLAYGROUND, id_pokl=name)


def profile_for(register: RegisterIdentity) -> dict[str, object]:
    return {
        "eicPopl": register.eic_popl,
        "idJednotky": register.id_jednotky,
        "idPokl": register.id_pokl,
        "certificateRef": "test-register",
        "registerCaRef": "test-ca",
        "responseCaRef": "test-response-ca",
        "responseTimeoutMs": 2000,
    }


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    return tmp_path / "config.json"


def write_settings(path: Path, **eet: object) -> None:
    settings = {
        "mainDbFile": "data.db",
        "mainDataFile": "data.ods",
        "backupFolder": "backup",
        "exportFolder": "export",
        "pdfTemplateLocation": str(
            Path(__file__).resolve().parents[1] / "template" / "receiptTemplate.html"
        ),
        "pdfOutputFolderSingleDocs": "single",
        "pdfOutputFolderWeeklyBundles": "weekly",
        "archivePdfPath": "archive",
        "exportPasswordHash": "",
        **eet,
    }
    path.write_text(json.dumps(settings), encoding="utf-8")


def select_profile(path: Path, register: RegisterIdentity, mode: str) -> None:
    write_settings(
        path,
        eetEnvironment=register.environment,
        eetMode=mode,
        eetProfiles={register.environment: profile_for(register)},
    )


def create_both_seasons(path: Path) -> tuple[Path, Path]:
    write_settings(path)
    counter = path.parent / "config" / "receipt_nr_counter.cfg"
    counter.parent.mkdir()
    counter.write_text("166", encoding="utf-8")
    production = create_season()
    select_profile(path, PLAYGROUND, "normal")
    seed = path.parent / "eet-playground" / "config" / "receipt_nr_counter.cfg"
    seed.parent.mkdir(parents=True)
    seed.write_text("007", encoding="utf-8")
    return production, create_season()


@pytest.mark.parametrize("environment", ["playground", "production"])
@pytest.mark.parametrize("mode", ["verification", "normal"])
def test_g02_only_active_profile_is_required_and_server_does_not_set_mode(
    config_file: Path, environment: str, mode: str
) -> None:
    register = PLAYGROUND if environment == "playground" else PRODUCTION_STUB
    select_profile(config_file, register, mode)
    active = Config().eet
    assert active is not None and active.register == register
    prefix = "pg." if environment == "playground" else ""
    assert (
        active.endpoint
        == f"https://{prefix}trzbyeet.gov.cz/eet/services/EETServiceSOAP/v4"
    )
    assert active.overeni == ("true" if mode == "verification" else None)


def test_g02_old_config_is_document_only_but_partial_or_duplicate_config_fails(
    config_file: Path,
) -> None:
    write_settings(config_file)
    assert Config().eet is None
    write_settings(config_file, eetEnvironment="production")
    with pytest.raises(ValueError, match="eetMode"):
        Config()
    config_file.write_text(
        '{"eetMode":"verification","eetMode":"normal"}', encoding="utf-8"
    )
    with pytest.raises(ValueError, match="Duplicitní"):
        Config()


@pytest.mark.parametrize(
    ("updates", "message"),
    [
        ({"eetMode": "live"}, "eetMode"),
        ({"eetEnvironment": "test"}, "eetEnvironment"),
        ({"eetEnvironment": "production"}, "Chybí zvolený"),
        ({"eetProfiles": {"playground": {"eicPopl": "CZ12345678"}}}, "idJednotky"),
    ],
)
def test_g02_no_automatic_fallback(updates: dict[str, object], message: str) -> None:
    settings = {
        "eetMode": "verification",
        "eetEnvironment": "playground",
        "eetProfiles": {"playground": profile_for(PLAYGROUND)},
        **updates,
    }
    with pytest.raises(ValueError, match=message):
        EetProfile.from_settings(settings)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("responseTimeoutMs", 1999, "2000"),
        ("responseTimeoutMs", 2000.5, "2000"),
        ("certificateRef", " ", "certificateRef"),
        ("eicPopl", "CZ12345678", "prostředí"),
        ("endpoint", "https://example.invalid", "Nepovolená"),
        ("password", "not-a-secret", "Nepovolená"),
    ],
)
def test_g02_rejects_invalid_profile(key: str, value: object, message: str) -> None:
    fields = profile_for(PLAYGROUND)
    fields[key] = value
    with pytest.raises(ValueError, match=message):
        EetProfile.from_settings(
            {
                "eetMode": "normal",
                "eetEnvironment": "playground",
                "eetProfiles": {"playground": fields},
            }
        )


def test_g03_switch_profiles_with_pending_sale_and_separate_outputs(
    config_file: Path, tk_root: tk.Tk, dialogs: Mock
) -> None:
    import tkinter as tk

    from pypdf import PdfReader

    from archiver import ArchiverForm
    from form2 import ReceiptForm
    from lib.ReceiptDataManager import ReceiptDataManager

    production, playground = create_both_seasons(config_file)
    production_before = production.read_bytes()
    settings = Config()
    assert settings.eet is not None
    root = config_file.parent / "eet-playground"
    assert playground.parent == root
    for folder in (
        settings.export_folder,
        settings.archive_pdf_path,
        settings.backup_folder,
        settings.pdf_output_folder_single_docs,
        settings.pdf_output_folder_weekly_bundles,
    ):
        assert Path(folder).is_relative_to(root)
    settings.receipt_counter_file.write_text("010", encoding="utf-8")
    dialogs.askokcancel.return_value = True
    dialogs.askretrycancel.return_value = False
    window = tk.Toplevel(tk_root)
    window.withdraw()
    try:
        with (
            patch.object(ReceiptForm, "refocus_main_window"),
            patch("form2.messagebox", dialogs),
            patch("form2.ReceiptPrinterManager") as hardware,
            patch("form2.os.startfile") as viewer,
        ):
            form = ReceiptForm(window)
            assert form.register == PLAYGROUND
            form.create_new_receipt()
            form.client_name_entry.insert(0, "Test")
            form.client_address_entry.insert(0, "Testov")
            form.document_id_entry.insert(0, "PG-1")
            form.aux_item_text_entry.insert(0, "Gril")
            form.aux_item_amount_entry.delete(0, "end")
            form.aux_item_amount_entry.insert(0, "100")
            form.qr_option.invoke()
            form.accept_print_button.invoke()
            dialogs.showerror.assert_not_called()
            assert form.current_receipt.receipt_nr.get_value() == "010"
            hardware.assert_not_called()
            viewer.assert_not_called()
    finally:
        window.destroy()
    [pdf] = (root / "jednotlive").glob("*.pdf")
    with pdf.open("rb") as stream:
        assert "PLAYGROUND" in PdfReader(stream).pages[0].extract_text()
    assert len(list((root / "zalohy").glob("*.db"))) == 1
    with (
        patch.object(ArchiverForm, "create_form"),
        patch("archiver.messagebox", dialogs),
    ):
        archive = ArchiverForm(Mock())
        assert not archive.create_pdf(str(config_file.parent / "outside.pdf"), ["Test"])
        assert not (config_file.parent / "outside.pdf").exists()

    now = datetime.fromisoformat("2027-07-12T14:35:10+02:00")
    first = start_attempt(
        playground, "1", settings.eet, uuid_zpravy=uuid4(), dat_odesl=now
    )
    finish_attempt(playground, first.uuid_zpravy, result="retry", completed_at=now)
    before = playground.read_bytes()
    for register in (PRODUCTION_STUB, PLAYGROUND):
        select_profile(config_file, register, "verification")
        check = Config()
        assert check.eet is not None
        with pytest.raises(ValueError, match="verification"):
            ReceiptDataManager(check)
        with pytest.raises(ValueError, match="verification"):
            start_attempt(
                playground, "1", check.eet, uuid_zpravy=uuid4(), dat_odesl=now
            )
    select_profile(config_file, PRODUCTION_STUB, "normal")
    with pytest.raises(ValueError, match="L04"):
        ReceiptDataManager(Config())
    select_profile(config_file, replace(PLAYGROUND, id_pokl="OTHER"), "normal")
    other = Config()
    assert other.eet is not None
    with pytest.raises(ValueError, match="jiné pokladně"):
        ReceiptDataManager(other)
    with pytest.raises(ValueError, match="pokladně"):
        start_attempt(playground, "1", other.eet, uuid_zpravy=uuid4(), dat_odesl=now)
    assert playground.read_bytes() == before
    assert production.read_bytes() == production_before

    select_profile(config_file, PLAYGROUND, "normal")
    restored = Config()
    assert restored.eet is not None
    with closing(connect(ReceiptDataManager(restored).db_path)) as db:
        assert outbox_item(db, "1").state == "retry"
        assert len(attempt_history(db, "1")) == 1
        assert next_number(db, "receipt", reserve=False) == "011"
    again = start_attempt(
        playground, "1", restored.eet, uuid_zpravy=uuid4(), dat_odesl=now
    )
    assert again.sale == first.sale and not again.prvni_zaslani


def test_g03_rejects_shared_paths_and_wrong_database_even_when_empty(
    config_file: Path,
) -> None:
    from lib.ReceiptDataManager import ReceiptDataManager

    production, playground = create_both_seasons(config_file)
    playground.write_bytes(production.read_bytes())
    with pytest.raises(SeasonDatabaseError, match="prostředí"):
        ReceiptDataManager(Config())
    write_settings(
        config_file,
        mainDbFile=str(playground),
        eetEnvironment="playground",
        eetMode="normal",
        eetProfiles={"playground": profile_for(PLAYGROUND)},
    )
    with pytest.raises(ValueError, match="sdílet"):
        Config()


def test_g03_document_only_profile_cannot_book_a_production_payment(
    config_file: Path, synthetic_receipts: dict[str, Receipt]
) -> None:
    from lib.PaymentStore import PaymentRequest
    from lib.ReceiptDataManager import ReceiptDataManager

    production, _ = create_both_seasons(config_file)
    write_settings(config_file)
    manager = ReceiptDataManager(Config())
    request = PaymentRequest(
        operation_key=uuid4(),
        register=PRODUCTION_STUB,
        amount_czk=2_000,
        method="cash",
        paid_at=datetime.fromisoformat("2027-07-12T14:35:10+02:00"),
    )
    with pytest.raises(ValueError, match="Bez aktivní"):
        manager.save_with_payment(synthetic_receipts["regular_stay"], request)
    with closing(connect(production)) as db:
        assert next_number(db, "receipt", reserve=False) == "166"
        assert db.execute("SELECT count(*) FROM payments").fetchone()[0] == 0
