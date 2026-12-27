"""Mots d'une ligne lue par l'OCR. Même découpage pour fabriquer le jeu d'extraction (ml/jeu_extraction.py) et pour l'application."""
import re

from .ocr import Ligne


def couper(x: Ligne) -> list[Ligne]:
    """L'OCR donne une boîte par ligne. La place de chaque mot est estimée par son rang dans le texte.

    L'OCR colle souvent les mots : « Nom:EXEMPLE », « n°ZZ123 » et « Moi,Salma » sont séparés, mais pas « 500,00 ».
    """
    k = (x.x2 - x.x1) / max(1, len(x.texte))
    return [Ligne(m[0], x.score, x.x1 + m.start() * k, x.y1, x.x1 + m.end() * k, x.y2) for m in re.finditer(r"[nN]°|:|[^\s:,]+(?:,\d[^\s:,]*)*,?", x.texte)]
