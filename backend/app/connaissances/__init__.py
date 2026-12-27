"""Recherche BM25 dans la fiche. Répond avec sa source, ou ne répond pas."""
import math
import re
from collections import Counter

from ..regles import Fiche, Passage
from ..texte import simple

K1, B = 1.4, .6
SEUIL_COUVERTURE = .5  # part de la question, pondérée par la rareté des mots, que le passage choisi connaît
VIDES = set(simple("""a ai as au aux avec avoir ce ces cette comment d dans de des dois doit du elle en est et etre faire fait faut il ils
 j je l la le les leur lui m ma mais me mes mon n ne nous on ou par pas pour peut peux plus puis qu quand que quel quelle quelles quels qui
 quoi s sa se ses si son sont sur t te tu un une vos votre vous y c ca cela est ce marche grave sera peuvent passeport demande""").split())


def mots(t: str) -> list[str]:
    """Racine approximative : assez pour « déposer / dépose » ou « documents / document »."""
    r = []
    t = re.sub(r"\boù\b", "lieu", t, flags=re.I)  # sans accent, « où » se confondrait avec « ou »
    for m in simple(t).split():
        if m in VIDES:
            continue
        for fin in ("ements", "ement", "ations", "ation", "aient", "erait", "ees", "ee", "er", "ez", "es", "e", "s"):
            if m.endswith(fin) and len(m) - len(fin) >= 4:
                m = m[: -len(fin)]
                break
        r.append(m)
    return r


def chercher(f: Fiche, question: str) -> Passage | None:
    q = mots(question)
    if not q:
        return None
    docs = [Counter(mots(f"{p.titre} {p.titre} {p.mots} {p.texte}")) for p in f.passages]
    moy = sum(d.total() for d in docs) / len(docs)

    def poids(m):
        n = sum(m in d for d in docs)
        return math.log(1 + (len(docs) - n + .5) / (n + .5))

    def score(d):
        return sum(poids(m) * d[m] * (K1 + 1) / (d[m] + K1 * (1 - B + B * d.total() / moy)) for m in q)
    i = max(range(len(docs)), key=lambda k: score(docs[k]))
    # Un mot inconnu de toute la fiche est le plus rare : « permis » ou « demain » pèsent lourd contre la réponse
    couverture = sum(poids(m) for m in q if m in docs[i]) / sum(map(poids, q))
    return f.passages[i] if score(docs[i]) > 0 and couverture >= SEUIL_COUVERTURE else None
