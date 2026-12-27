"""Une image entre, un document lu sort : qualité, OCR, type, champs avec positions."""
from ..contrats import Document
from . import champs as champs_modele, classer, extraire, image, modele, ocr

LIBELLES = {"cnie": "Carte d'identité", "formulaire": "Formulaire", "timbre": "Timbre électronique", "photo_identite": "Photo d'identité",
            "passeport": "Ancien passeport", "declaration_perte": "Déclaration de perte ou de vol", "autre": "Document non reconnu",
            "inconnu": "Document à identifier"}
CHOIX = {k: v for k, v in LIBELLES.items() if k not in ("autre", "inconnu")} | {"autre": "Autre document"}
# Types que le modèle connaît, mais que la démarche passeport ne demande pas
HORS_DEMARCHE = {"permis": "Permis de conduire", "acte_naissance": "Acte de naissance", "certificat_medical": "Certificat médical",
                 "certificat_residence": "Certificat de résidence"}


def analyser(im: image.Image, id_: str, choix: str | None = None) -> Document:
    """`choix` : type donné par une personne. Il remplace l'avis de la machine."""
    base = {"id": id_, "largeur": im.width, "hauteur": im.height}
    if choix is None and image.nettete(im) < image.SEUIL_NETTETE:
        return Document(**base, type="autre", libelle="Image trop floue", confiance=0, lisible=False,
                        message="Reprenez la photo : posez le document à plat, dans un endroit clair.")
    lignes = ocr.lire(im)
    if choix is None and modele.pret():
        type_, confiance, avis = modele.decider(im, " ".join(x.texte for x in lignes))
        if type_ is None:
            suggestions = list(dict.fromkeys(a if a in CHOIX else "autre" for a in avis))
            return Document(**base, type="inconnu", libelle=LIBELLES["inconnu"], confiance=round(confiance, 3), suggestions=suggestions,
                            message="Dites quel est ce document pour que je puisse le lire.")
    elif choix is None:
        type_, confiance = classer.classer(lignes, im)
    else:
        type_, confiance = choix, 1
    libelle = HORS_DEMARCHE.get(type_) or LIBELLES[type_]
    type_ = type_ if type_ in LIBELLES else "autre"
    champs = extraire.extraire(type_, lignes, im, id_)
    if champs and champs_modele.pret():
        champs = champs_modele.fusionner(type_, champs, lignes, im.width, im.height)
    if choix is None and not modele.pret():
        if champs:  # un titre seul ne suffit pas : les champs attendus doivent être là
            confiance *= .5 + .5 * sum(c.valeur is not None for c in champs) / len(champs)
        if confiance < classer.SEUIL_TYPE:
            type_, libelle, champs = "autre", LIBELLES["autre"], []
    message = "Ce document ne fait pas partie des pièces du passeport." if type_ == "autre" else None
    return Document(**base, type=type_, libelle=CHOIX["autre"] if choix == "autre" else libelle, confiance=round(confiance, 3), message=message,
                    champs=champs, choisi=choix is not None)
