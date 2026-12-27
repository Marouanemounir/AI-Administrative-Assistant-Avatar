"""API : le dossier (routes.py), et la voix de l'avatar (une phrase entre, un comportement complet sort)."""
import asyncio
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from . import budget, levres, voix
from .contrats import Comportement, Demande
from .dossiers import RESERVE, Trop
from . import connaissances
from .agent import dialogue
from .perception import champs, modele, ocr
from .routes import routes


@asynccontextmanager
async def vie(_: FastAPI):
    """Efface les dossiers expirés chaque minute, même si personne n'utilise l'application."""
    asyncio.get_running_loop().run_in_executor(None, ocr.prechauffer)
    asyncio.get_running_loop().run_in_executor(None, lambda: (modele.pret(), champs.pret(), connaissances.prechauffer()))

    async def purge():
        while True:
            await asyncio.sleep(60)
            await asyncio.to_thread(RESERVE.purger)
    tache = asyncio.create_task(purge())
    yield
    tache.cancel()


app = FastAPI(title="Avatar administratif", lifespan=vie)
app.include_router(routes)


@app.exception_handler(Trop)
def trop(_: Request, e: Trop):
    return JSONResponse({"detail": str(e)}, 410)
SONS: OrderedDict[str, bytes] = OrderedDict()  # en mémoire seulement, jamais sur le disque
MAX_SONS = 40


@app.get("/api/sante")
def sante():
    r = voix.reglages()
    return {"mistral": bool(r.get("MISTRAL_API_KEY")), "depense_usd": budget.depense(), "plafond_usd": budget.plafond(r),
            "voix_locale": voix.PIPER.exists(), "rhubarb": bool(levres.executable()),
            "classification": "image et texte" if modele.pret() else "titres", "dialogue": dialogue.service(r) if r.get(f"{dialogue.service(r).upper()}_API_KEY") else "fiche",
            "ecoute": "groq" if r.get("GROQ_API_KEY") else "clavier",
            "recherche": "sens" if connaissances.vecteurs.pret() else "mots",
            "champs": "modèle et libellés" if champs.pret() else "libellés"}


@app.post("/api/parler", response_model=Comportement)
def parler(d: Demande):
    try:
        wav, source, avertissement = voix.dire(d.texte, d.expression, d.reutilisable)
    except voix.VoixIndisponible as e:
        raise HTTPException(503, str(e)) from None
    visemes = levres.analyser(wav)
    cle = uuid.uuid4().hex
    SONS[cle] = wav
    while len(SONS) > MAX_SONS:
        SONS.popitem(last=False)
    return Comportement(**d.model_dump(), id=cle, audio_url=f"/api/audio/{cle}.wav", voix=source,
                        synchro="rhubarb" if visemes else "volume", visemes=visemes, avertissement=avertissement,
                        depense_usd=budget.depense(), plafond_usd=budget.plafond(voix.reglages()))


@app.get("/api/audio/{cle}.wav")
def audio(cle: str):
    if cle not in SONS:
        raise HTTPException(404, "Ce son n'est plus disponible.")
    return Response(SONS[cle], media_type="audio/wav", headers={"Cache-Control": "no-store"})
