import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from xhtml2pdf import pisa
from xhtml2pdf.config.resources import ResourceAccessPolicy


class ReceiptPdfRenderer:
    """Vytváří PDF podobu dokladu z HTML šablony (Jinja2) pomocí xhtml2pdf."""

    def __init__(self, template_path: str | Path):
        self.template_path = Path(template_path)
        self.fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"

    def render_html(self, context: dict) -> str:
        """Vyplní HTML šablonu daty dokladu a vrátí výsledné HTML."""
        if not self.template_path.exists():
            raise FileNotFoundError(f"Template file not found: {self.template_path}")

        environment = Environment(
            loader=FileSystemLoader(str(self.template_path.parent)),
            autoescape=True,
            # Překlep v názvu proměnné v šabloně skončí chybou, ne prázdnou buňkou
            undefined=StrictUndefined,
            finalize=lambda value: "" if value is None else value,
        )
        template = environment.get_template(self.template_path.name)
        return template.render(context, fonts_dir=self.fonts_dir.as_posix())

    def render_pdf(self, context: dict, output_file: str | Path) -> Path:
        """Vytvoří PDF dokladu do output_file; při chybě převodu soubor smaže."""
        output_file = Path(output_file)
        html = self.render_html(context)

        # xhtml2pdf smí číst jen soubory ze složky šablony a systémové fonty
        policy = ResourceAccessPolicy(
            base_dir=self.template_path.parent.resolve(),
            extra_roots=(self.fonts_dir,),
        )
        with open(output_file, "wb") as pdf_file:
            result = pisa.CreatePDF(html, dest=pdf_file, encoding="utf-8", resource_policy=policy)

        if result.err:
            output_file.unlink(missing_ok=True)
            raise RuntimeError(
                f"Nepodařilo se převést HTML šablonu {self.template_path} do PDF "
                f"(počet chyb: {result.err})."
            )
        return output_file
