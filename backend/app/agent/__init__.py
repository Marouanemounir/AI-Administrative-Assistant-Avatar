"""Agent d'accueil : un graphe d'états explicites. Chaque état n'a droit qu'à ses outils.

Un LLM (Groq ou Mistral) comprend les questions libres et répond avec les passages trouvés dans les fiches officielles. Les tournures évidentes sont reconnues sans lui, donc gratuites.
Il ne décide ni du verdict, ni de la validation, ni de l'export. S'il manque, la recherche locale répond.
"""
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, StateGraph
from langgraph.types import Command, interrupt

from ..connaissances import peut_annoncer
from ..contrats import Demande, Tour
from ..dossiers import RESERVE, Dossier
from ..perception import image
from . import dialogue, intentions, outils

ETAPES_MAX = 12


class Etat(TypedDict):
    dossier_id: str
    evenement: dict
    phrases: list[dict]
    citations: list[dict]
    historique: list[dict]  # derniers échanges, questions masquées
    avertissement: str | None


def _dire(e: Etat, *phrases: Demande) -> list[dict]:
    return e["phrases"] + [p.model_dump() for p in phrases]


def _phrase(texte: str, expression="neutre", geste="expliquer") -> Demande:
    return Demande(texte=texte, expression=expression, geste=geste, reutilisable=True)


def _outils(e: Etat, etat: str) -> outils.Boite:
    return outils.Boite(RESERVE.tous[e["dossier_id"]], etat)


def _suite(ev: dict) -> str:
    return {"documents": "analyse", "identification": "analyse", "question": "reponse", "validation": "export"}.get(ev["type"], "verification")


# --- États ---

def accueil(e: Etat) -> Command[Literal["collecte"]]:
    f = RESERVE.tous[e["dossier_id"]].fiche
    return Command(goto="collecte", update={"phrases": _dire(e, _phrase(f.accueil, "souriante", "saluer"), _phrase(f.question_motif, "interrogative"))})


def collecte(e: Etat) -> Command[Literal["analyse", "reponse", "verification"]]:
    """Attend la personne. Le graphe s'arrête ici et reprend avec son action."""
    ev = interrupt("collecte")
    if ev["type"] == "validation":  # impossible depuis cet état, même si l'API se trompait
        raise outils.OutilInterdit("validation demandée hors de l'état ValidationHumaine")
    return Command(goto=_suite(ev), update={"evenement": ev, "phrases": [], "citations": [], "avertissement": None})


def analyse(e: Etat) -> Command[Literal["precision", "verification"]]:
    b, rates, lus = _outils(e, "analyse"), [], 0
    if e["evenement"]["type"] == "documents":
        b.dossier.oublier_rates()
    while b.dossier.recues:
        d = b.appeler("analyser_document")
        if d is not None and d.type == "autre":
            rates.append(d)
        elif d is not None and d.type != "inconnu":
            lus += 1
    e = {**e, "evenement": {"type": "analyse", "rates": [{"id": d.id, "lisible": d.lisible} for d in rates], "lus": lus}}
    return Command(goto="precision" if rates or _inconnu(b.dossier) else "verification", update={"evenement": e["evenement"]})


def _inconnu(d: Dossier) -> str | None:
    return next((x.id for x in d.documents if x.type == "inconnu"), None)


def precision(e: Etat) -> Command[Literal["collecte", "verification"]]:
    """Une question à la fois : on vérifie le dossier seulement quand chaque document est identifié."""
    b = _outils(e, "precision")
    phrases = [b.appeler("demander_precision", document_id=x["id"], lisible=x["lisible"]) for x in e["evenement"]["rates"][:2]]
    if inconnu := _inconnu(b.dossier):
        b.dossier.etape = "collecte"
        return Command(goto="collecte", update={"phrases": _dire(e, *phrases, b.appeler("demander_type", document_id=inconnu))})
    return Command(goto="verification" if e["evenement"]["lus"] or any(x.type != "autre" for x in b.dossier.documents) else "collecte", update={"phrases": _dire(e, *phrases)})


def verification(e: Etat) -> Command[Literal["collecte", "preparation", "precision"]]:
    b = _outils(e, "verification")
    if _inconnu(b.dossier) and b.dossier.motif:
        return Command(goto="precision", update={"evenement": {"type": "analyse", "rates": [], "lus": 0}})
    r = b.appeler("verifier_dossier")
    b.dossier.etape = "collecte"
    if r.verdict is None:
        return Command(goto="collecte", update={"phrases": _dire(e, _phrase(b.dossier.fiche.rappel_motif, "interrogative"))})
    if r.verdict == "COMPLET":
        return Command(goto="preparation")
    vide = not any(p.document_id for p in r.pieces)
    if vide:
        return Command(goto="collecte", update={"phrases": _dire(
            e, _phrase("D'accord. Voici les pièces à fournir."), b.appeler("montrer_champ", demande=None),
            _phrase("Déposez vos documents, je les lirai avec vous.", "souriante"))})
    # Le plus bloquant d'abord, trois points au plus : la liste à l'écran montre le reste
    ordre = {"a_corriger": 0, "manquante": 1, "a_verifier": 2}
    demandes = [d for p in sorted(r.pieces, key=lambda p: ordre.get(p.etat, 9)) for d in p.demandes]
    intro = _phrase("Votre dossier est incomplet.", "preoccupee") if r.verdict == "INCOMPLET" else _phrase("Tout est là, mais j'ai un doute.", "interrogative")
    montrees = [b.appeler("montrer_champ", demande=d) for d in demandes[:4 if len(demandes) == 4 else 3]]
    fin = _phrase("Corrigez ces points, puis déposez les nouveaux documents.") if r.verdict == "INCOMPLET" else _phrase("Dès que c'est confirmé, je prépare votre dossier.")
    return Command(goto="collecte", update={"phrases": _dire(e, intro, *montrees, fin)})


def preparation(e: Etat) -> Command[Literal["validation_humaine"]]:
    b = _outils(e, "preparation")
    b.appeler("preremplir_formulaire")
    return Command(goto="validation_humaine", update={"phrases": _dire(
        e, _phrase(b.dossier.fiche.phrase_complet, "souriante"),
        _phrase("Relisez-le, puis validez-le vous-même. Rien ne part sans votre accord."))})


def validation_humaine(e: Etat) -> Command[Literal["analyse", "reponse", "verification", "export"]]:
    RESERVE.tous[e["dossier_id"]].etape = "validation"
    ev = interrupt("validation_humaine")
    return Command(goto=_suite(ev), update={"evenement": ev, "phrases": [], "citations": [], "avertissement": None})


def export(e: Etat) -> Command[Literal["collecte"]]:
    b = _outils(e, "export")
    b.dossier.version_validee = e["evenement"]["version"]
    b.appeler("exporter_dossier")
    b.dossier.etape = "export"
    return Command(goto="collecte", update={"phrases": _dire(e, _phrase("Merci. Votre dossier est validé, vous pouvez le télécharger.", "souriante"))})


INCONNU = "Je ne sais pas. Les fiches officielles que je consulte n'en parlent pas."


def reponse(e: Etat) -> Command[Literal["analyse", "collecte", "validation_humaine", "verification"]]:
    b, q = _outils(e, "reponse"), e["evenement"]["texte"]
    retour = "validation_humaine" if b.dossier.etape == "validation" else "collecte"
    # L'avatar vient de demander quel est ce document : la réponse peut être dite, comme dans la liste à l'écran
    montre = e["evenement"].get("document")
    doute = next((x for x in b.dossier.documents if x.type == "inconnu" and x.lisible and montre in (None, x.id)), None)
    if doute and (type_ := intentions.repondre_type(q, b.dossier.fiche.types)):
        b.dossier.recues = [(doute.id, image.ouvrir(b.dossier.images[doute.id]), type_)]
        return Command(goto="analyse", update={"evenement": {"type": "identification"}})
    but, motif = intentions.comprendre(q, b.dossier.demarche)
    if but == "question" and b.dossier.motif is None and (motif := intentions.repondre_motif(q, b.dossier.demarche)):
        but = "motif"
    if but == "motif":
        b.dossier.motif = motif
        b.dossier.change()
        return Command(goto="verification")
    if but == "statut":
        return Command(goto="verification")

    def dire(d: Demande, sources=(), avertissement=None) -> Command:
        echange = {"question": q, "reponse": d.texte}
        return Command(goto=retour, update={"phrases": _dire(e, d), "citations": [p.citation().model_dump() for p in sources],
                                            "historique": [*e["historique"], echange][-dialogue.MEMOIRE:], "avertissement": avertissement})

    q = dialogue.masquer(q, b.dossier.valeurs_personnelles())
    passages = b.appeler("chercher_procedure", question=q, avant=e["historique"][-1]["question"] if e["historique"] else None)
    try:
        r = b.appeler("dialoguer", passages=passages, question=q, historique=e["historique"])
    except dialogue.Indisponible as panne:
        p = b.appeler("chercher_par_mots", question=q)
        return dire(_phrase(p.texte) if p else _phrase(INCONNU, "preoccupee"), [p] if p else [],
                    f"Dialogue : {panne}. Réponse prise dans la fiche.")
    if r.intention == "statut":
        return Command(goto="verification")
    if r.intention == "motif" and r.motif and peut_annoncer(q, b.dossier.demarche):
        if b.dossier.motif in (None, r.motif):
            if b.dossier.motif is None:
                b.dossier.motif = r.motif
                b.dossier.change()
            return Command(goto="verification")
        # Changer de motif annule la validation : une interprétation du LLM ne suffit pas
        return dire(_phrase("Pour changer de motif, choisissez-le dans la liste, à côté.", "interrogative"))
    if r.intention == "politesse":
        return dire(_phrase(f"Je suis là pour votre {b.dossier.fiche.nom}. Que voulez-vous savoir ?", "souriante"))
    controle = dialogue.controler(passages, r, q)
    if controle is None:
        return dire(_phrase(INCONNU, "preoccupee"))
    texte, sources, recopie = controle
    # Une phrase écrite par le LLM n'est jamais gardée en réserve
    return dire(Demande(texte=texte, geste="expliquer", reutilisable=recopie), sources)


_g = StateGraph(Etat)
for _n in (accueil, collecte, analyse, precision, verification, preparation, validation_humaine, export, reponse):
    _g.add_node(_n.__name__, _n)
_g.add_conditional_edges(START, lambda e: "accueil" if e["evenement"]["type"] == "accueil" else "collecte", ["accueil", "collecte"])
_memoire = InMemorySaver()
GRAPHE = _g.compile(checkpointer=_memoire)
RESERVE.a_la_suppression = _memoire.delete_thread


def _lancer(d: Dossier, entree) -> Tour:
    etat = GRAPHE.invoke(entree, {"configurable": {"thread_id": d.id}, "recursion_limit": ETAPES_MAX})
    return Tour(dossier=d.vue(), phrases=etat["phrases"], citations=etat["citations"], avertissement=etat["avertissement"])


def _debut(d: Dossier, type_: str) -> dict:
    return {"dossier_id": d.id, "evenement": {"type": type_}, "phrases": [], "citations": [], "historique": [], "avertissement": None}


def commencer(d: Dossier) -> Tour:
    return _lancer(d, _debut(d, "accueil"))


def agir(d: Dossier, evenement: dict) -> Tour:
    """Une action de la personne, puis tout ce que l'agent fait jusqu'à la prochaine attente."""
    try:
        return _lancer(d, Command(resume=evenement))
    except Exception:
        # Une panne ne doit pas laisser le graphe au milieu d'un état : on repart de la collecte
        _memoire.delete_thread(d.id)
        d.recues.clear()
        d.etape = "collecte"
        _lancer(d, _debut(d, "reprise"))
        raise
