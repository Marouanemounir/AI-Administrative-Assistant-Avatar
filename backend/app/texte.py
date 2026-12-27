"""Comparaison de textes lus par OCR : sans accents, sans casse, sans ponctuation."""
import re
import unicodedata
from datetime import date


def simple(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def compact(t: str) -> str:
    return simple(t).replace(" ", "")


def en_date(t: str) -> date | None:
    m = re.fullmatch(r"\s*(\d{2})\s*[/.\-]\s*(\d{2})\s*[/.\-]\s*(\d{4})\s*", t)
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError:
        return None


def en_montant(t: str) -> float | None:
    m = re.fullmatch(r"\s*(\d[\d \u00a0]*)(?:[.,](\d{1,2}))?\s*(?:DH|MAD|dirhams?)?\s*", t, re.I)
    return float(re.sub(r"\D", "", m[1]) + "." + (m[2] or "0")) if m else None
