"""API du dossier. Les blocages importants (validation, export) sont ici et dans l'agent, jamais seulement dans une consigne."""
import json
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile

from . import agent, ecoute, export
from .contrats import ChoixMotif, ChoixType, Correction, DossierVue, NouveauDossier, Question, Tour, Transcription, Validation
from .dossiers import MAX_DOCUMENTS, RESERVE, Dossier, Trop, corrigeable
from .perception import extraire, image
from .regles import SEUIL

routes = APIRouter(prefix="/api/dossiers", tags=["dossiers"])
OCTETS_MAX = 8 * 1024 * 1024


def dossier(id_: str) -> Dossier:
    d = RESERVE.lire(id_)
    if not d:
        raise HTTPException(404, "Ce dossier n'existe plus. Les données sont effacées après une heure.")
    return d


DossierDep = Annotated[Dossier, Depends(dossier)]


@routes.post("", status_code=201)
def creer(n: NouveauDossier | None = None) -> Tour:
    try:
        d = RESERVE.creer(n.demarche if n else "passeport")
    except Trop as e:
        raise HTTPException(429, str(e)) from None
    return agent.commencer(d)


@routes.get("/{id_}")
def lire(d: DossierDep) -> DossierVue:
    with d.en_main():
        return d.vue()


@routes.delete("/{id_}", status_code=204)
def supprimer(d: DossierDep) -> None:
    RESERVE.supprimer(d.id)


@routes.post("/{id_}/motif")
def choisir_motif(d: DossierDep, c: ChoixMotif) -> Tour:
    if c.motif not in d.fiche.motifs:
        raise HTTPException(422, "Ce choix n'existe pas pour cette démarche.")
    with d.en_main():
        if c.motif != d.motif:
            d.motif = c.motif
            d.change()
        return agent.agir(d, {"type": "motif"})


@routes.post("/{id_}/documents", max_body_size=MAX_DOCUMENTS * OCTETS_MAX)
def deposer(d: DossierDep, fichiers: list[UploadFile]) -> Tour:
    """Une ou plusieurs images JPG ou PNG. Tout est refusé si un fichier est refusé : pas de dépôt à moitié fait."""
    if len(fichiers) > MAX_DOCUMENTS:
        raise HTTPException(413, f"{MAX_DOCUMENTS} fichiers au maximum par envoi.")
    images = []
    for i, f in enumerate(fichiers, 1):
        octets = f.file.read(OCTETS_MAX + 1)
        if len(octets) > OCTETS_MAX:
            raise HTTPException(413, f"Fichier {i} : trop lourd. Maximum 8 Mo.")
        try:
            images.append((uuid.uuid4().hex[:12], image.ouvrir(octets), None))
        except image.ImageRefusee as e:
            raise HTTPException(422, f"Fichier {i} : {e}") from None
    with d.en_main():
        if sum(x.type == "inconnu" for x in d.documents) + len(images) > MAX_DOCUMENTS:
            raise HTTPException(409, "Dites d'abord quels sont les documents à identifier.")
        d.recues = images
        return agent.agir(d, {"type": "documents"})


@routes.get("/{id_}/documents/{doc}/image")
def voir(d: DossierDep, doc: str) -> Response:
    if doc not in d.images:
        raise HTTPException(404, "Document absent du dossier.")
    return Response(d.images[doc], media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@routes.patch("/{id_}/documents/{doc}")
def identifier(d: DossierDep, doc: str, c: ChoixType) -> Tour:
    """Une personne dit quel est le document : il est relu avec les champs de ce type."""
    if c.type != "autre" and c.type not in d.fiche.types:
        raise HTTPException(422, "Ce type de document n'est pas demandé pour cette démarche.")
    with d.en_main():
        x = next((x for x in d.documents if x.id == doc), None)
        if not x:
            raise HTTPException(404, "Document absent du dossier.")
        if not x.lisible:
            raise HTTPException(409, "Cette photo est trop floue. Reprenez-la.")
        d.recues = [(x.id, image.ouvrir(d.images[x.id]), c.type)]
        return agent.agir(d, {"type": "identification"})


@routes.patch("/{id_}/champs/{champ_id}")
def corriger(d: DossierDep, champ_id: str, c: Correction) -> Tour:
    """Corriger une valeur, ou confirmer celle qui a été lue en la renvoyant telle quelle."""
    with d.en_main():
        trouve = d.champ(champ_id)
        if not trouve:
            raise HTTPException(404, "Champ absent du dossier.")
        doc, x = trouve
        if not corrigeable(doc, x, SEUIL):
            raise HTTPException(409, "Une signature ne se saisit pas au clavier. Déposez un formulaire signé.")
        valeur = c.valeur.strip()
        if not extraire.valide(extraire.genre(doc.type, x.nom), valeur):
            raise HTTPException(422, "Valeur refusée. Écrivez une date comme 04/09/1998, un numéro comme AB123456, un montant comme 500 DH.")
        if not x.corrige:
            x.valeur_lue = x.valeur
        x.valeur, x.confiance, x.corrige = valeur, 1, True
        d.change()
        return agent.agir(d, {"type": "correction"})


@routes.post("/{id_}/ecoute", max_body_size=ecoute.OCTETS_MAX + 4096)
def ecouter(d: DossierDep, son: UploadFile) -> Transcription:
    """Écrit la question dite au micro. Rien n'est demandé à l'avatar : la personne relit puis envoie."""
    octets = son.file.read(ecoute.OCTETS_MAX + 1)
    if len(octets) > ecoute.OCTETS_MAX:
        raise HTTPException(413, "Enregistrement trop long. Posez une question plus courte.")
    try:
        return Transcription(texte=ecoute.transcrire(octets))
    except ecoute.SonRefuse as e:
        raise HTTPException(422, str(e)) from None
    except ecoute.RienEntendu:
        raise HTTPException(422, "Je n'ai pas entendu de question. Rapprochez-vous du micro, puis réessayez.") from None
    except ecoute.EcouteIndisponible as e:
        raise HTTPException(503, f"Le micro ne marche pas pour l'instant ({e}). Écrivez votre question.") from None


@routes.post("/{id_}/questions")
def demander(d: DossierDep, q: Question) -> Tour:
    with d.en_main():
        return agent.agir(d, {"type": "question", "texte": q.texte, "document": q.document})


@routes.post("/{id_}/validation")
def valider(d: DossierDep, v: Validation) -> Tour:
    with d.en_main():
        if v.version != d.version:
            raise HTTPException(409, "Le dossier a changé depuis votre lecture. Relisez-le avant de valider.")
        if d.resultat().verdict != "COMPLET" or d.etape != "validation":
            raise HTTPException(409, "Le dossier n'est pas prêt à être validé.")
        if len(v.confirmations) != len(d.confirmations()):
            raise HTTPException(422, "Confirmez chaque point avant de valider.")
        return agent.agir(d, {"type": "validation", "version": v.version})


@routes.get("/{id_}/export")
def exporter(d: DossierDep, format: Literal["pdf", "json"] = "pdf") -> Response:
    with d.en_main():
        if not d.valide or not d.pdf:
            raise HTTPException(409, "Une personne doit valider le dossier avant l'export.")
        if format == "json":
            return Response(json.dumps(export.en_json(d), ensure_ascii=False, indent=1), media_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="dossier-{d.demarche}.json"', "Cache-Control": "no-store"})
        return Response(d.pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="dossier-{d.demarche}.pdf"', "Cache-Control": "no-store"})
