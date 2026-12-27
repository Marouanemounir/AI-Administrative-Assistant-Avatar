"""Dossier validé en PDF ou en JSON."""
import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .dossiers import Dossier
from .regles import fiche

AVERTISSEMENT = "SPÉCIMEN. Document de préparation fait avec des données fictives. Il ne remplace pas le formulaire officiel."


def en_json(d: Dossier) -> dict:
    r = d.resultat()
    return {"avertissement": AVERTISSEMENT, "demarche": fiche().titre, "verdict": r.verdict, "cree_le": datetime.now().isoformat(timespec="minutes"),
            "validation_humaine": d.confirmations(), "formulaire": d.brouillon(),
            "pieces": [{"libelle": p.libelle, "etat": p.etat, "origine": p.origine} for p in r.pieces],
            "controles": [{"libelle": c.libelle, "etat": c.etat, "origine": c.origine} for c in r.controles],
            "corrections": [{"document": x.libelle, "champ": c.libelle, "lu": c.valeur_lue, "saisi": c.valeur}
                            for x in d.documents for c in x.champs if c.corrige],
            "types_choisis": [x.libelle for x in d.documents if x.choisi and x.type != "autre"],
            "source": fiche().source.model_dump()}


def en_pdf(d: Dossier) -> bytes:
    j, s, tampon = en_json(d), getSampleStyleSheet(), io.BytesIO()
    # Les valeurs lues sont du texte : jamais des balises pour le PDF
    p = lambda t, style="BodyText": Paragraph(escape(str(t)), s[style])  # noqa: E731

    def table(lignes, largeurs):
        t = Table([[p(x) for x in ligne] for ligne in lignes], colWidths=largeurs, hAlign="LEFT")
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#9fb3b3")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t
    etat = {"ok": "Conforme", "non_evalue": "Sans objet"}
    corps = [p("Dossier de demande de passeport", "Title"), p(AVERTISSEMENT), Spacer(1, 10),
             p("Formulaire prérempli", "Heading2"), table(j["formulaire"].items(), [180, 300]),
             p("Pièces", "Heading2"), table([(x["libelle"], etat.get(x["etat"], x["etat"])) for x in j["pieces"]], [330, 150]),
             p("Contrôles", "Heading2"),
             table([(x["libelle"], "Exigence officielle" if x["origine"] == "officielle" else "Contrôle du projet", etat.get(x["etat"], x["etat"]))
                    for x in j["controles"]], [270, 120, 90])]
    if j["corrections"]:
        corps += [p("Valeurs saisies à la main", "Heading2"),
                  table([(f"{x['document']}, {x['champ']}", f"Lu : {x['lu'] or 'rien'}", f"Saisi : {x['saisi']}") for x in j["corrections"]], [200, 140, 140])]
    corps += [p("Confirmé par la personne qui a validé", "Heading2"), *[p("• " + x) for x in j["validation_humaine"]], Spacer(1, 10),
              p(f"Source : {j['source']['nom']}, consulté le {j['source']['consulte_le']}. {j['source']['url']}")]
    SimpleDocTemplate(tampon, pagesize=A4, title="Dossier de demande de passeport", leftMargin=56, rightMargin=56, topMargin=48, bottomMargin=48).build(corps)
    return tampon.getvalue()
