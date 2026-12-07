"""GET /health: serve al frontend (e a noi) per vedere se il backend è vivo."""

from fastapi import APIRouter

from modello.calculator import soglia, stato_modello

router = APIRouter()


@router.get("/health")
def health():
    return {
        "status": "ok",
        "modello": stato_modello(),  # "pronto", "in caricamento" o "errore"
        "soglia": soglia(),
    }
