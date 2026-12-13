"""Extraction de champs courants depuis des factures PDF ou images."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any


def _read_pdf(path: Path) -> str:
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError("Installez les dépendances avec: pip install -r requirements.txt") from exc
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _read_image(path: Path) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Installez les dépendances avec: pip install -r requirements.txt") from exc
    return pytesseract.image_to_string(Image.open(path), lang="fra+eng")


def read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = _read_pdf(path)
        if text.strip():
            return text
        raise ValueError("Aucun texte détecté dans le PDF. Pour un PDF scanné, convertissez-le en image puis utilisez OCR.")
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        return _read_image(path)
    raise ValueError(f"Format non pris en charge: {suffix or '(sans extension)'}")


def _clean_line(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" \t:;#")


def _first_match(patterns: list[str], text: str, flags: int = re.IGNORECASE | re.MULTILINE) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text, flags)
        if match:
            return _clean_line(match.group(1))
    return None


def extract_fields(text: str, filename: str) -> dict[str, Any]:
    lines = [_clean_line(line) for line in text.splitlines() if _clean_line(line)]
    supplier = _first_match([
        r"(?:fournisseur|vendeur|supplier|seller|raison sociale|émis par|emetteur)\s*[:\-]?\s*([^\n]{2,100})",
    ], text)
    if not supplier:
        # Heuristic only: first plausible heading-like line; review it before use.
        supplier = next((line for line in lines[:8] if len(line) >= 3 and not re.search(r"facture|invoice|date|\d{4}", line, re.I)), None)

    invoice_number = _first_match([
        r"(?:n[°ºo]?\s*(?:de\s*)?facture|facture\s*(?:n[°ºo]|num[eé]ro|#)|invoice\s*(?:no\.?|number|#))\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-/_.]{1,})",
        r"(?:r[eé]f[eé]rence|reference|ref\.?|num[eé]ro)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-/_.]{2,})",
    ], text)
    date = _first_match([
        r"(?:date(?:\s+de\s+facture)?|invoice date|date d['’]e[mé]ission)\s*[:\-]?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})",
        r"(?:date(?:\s+de\s+facture)?|invoice date|date d['’]e[mé]ission)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2})",
    ], text)

    amount_patterns = {
        "total_ttc": [r"(?:total\s*(?:ttc|\u00e0\s*payer)|net\s*\u00e0\s*payer|amount\s*due|grand\s*total)\s*[:\-]?\s*([\d\s.,']+\s*(?:MAD|DH|EUR|\u20ac|USD|\$)?)"],
        "total_ht": [r"(?:total\s*ht|subtotal|sous.total)\s*[:\-]?\s*([\d\s.,']+\s*(?:MAD|DH|EUR|\u20ac|USD|\$)?)"],
        "tax": [r"(?:TVA|tax(?:es)?)\s*(?:\d{1,2}(?:[.,]\d+)?\s*%)?\s*[:\-]?\s*([\d\s.,']+\s*(?:MAD|DH|EUR|\u20ac|USD|\$)?)"],
    }
    amounts = {key: _first_match(patterns, text) for key, patterns in amount_patterns.items()}
    currency_match = re.search(r"\b(MAD|DH|EUR|USD)\b|€|\$", text, re.I)
    currency = currency_match.group(0).upper() if currency_match else None
    if currency == "€":
        currency = "EUR"
    elif currency == "$":
        currency = "USD"

    warnings = []
    if not supplier:
        warnings.append("Fournisseur non détecté")
    if not invoice_number:
        warnings.append("Référence de facture non détectée")
    if not date:
        warnings.append("Date non détectée")
    if not amounts["total_ttc"]:
        warnings.append("Total TTC / montant dû non détecté")
    return {
        "fichier": filename,
        "fournisseur": supplier,
        "numero_facture": invoice_number,
        "date": date,
        **amounts,
        "devise": currency,
        "a_verifier": bool(warnings),
        "alertes": warnings,
    }


def write_results(records: list[dict[str, Any]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() == ".json":
        output.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    if output.suffix.lower() != ".csv":
        raise ValueError("Le fichier de sortie doit se terminer par .csv ou .json")
    columns = ["fichier", "fournisseur", "numero_facture", "date", "total_ht", "tax", "total_ttc", "devise", "a_verifier", "alertes"]
    with output.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for record in records:
            row = record.copy()
            row["alertes"] = " | ".join(row["alertes"])
            writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrait des champs de factures PDF et images vers CSV ou JSON.")
    parser.add_argument("fichiers", nargs="+", help="Un ou plusieurs chemins de facture")
    parser.add_argument("-o", "--output", default="factures_extraites.json", help="Fichier de sortie .json ou .csv")
    args = parser.parse_args()
    records = []
    for raw_path in args.fichiers:
        path = Path(raw_path)
        try:
            records.append(extract_fields(read_document(path), path.name))
        except Exception as exc:
            print(f"Erreur pour {path}: {exc}", file=sys.stderr)
            records.append({"fichier": path.name, "fournisseur": None, "numero_facture": None, "date": None,
                            "total_ht": None, "tax": None, "total_ttc": None, "devise": None,
                            "a_verifier": True, "alertes": [str(exc)]})
    write_results(records, Path(args.output))
    print(f"{len(records)} facture(s) traitée(s) → {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
