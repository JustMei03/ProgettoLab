"""GET /health: serve al frontend (e a noi) per vedere se il backend è vivo."""

from fastapi import APIRouter

from modello.calculator import modello_pronto, soglia

router = APIRouter()


@router.get("/health")
def health():
    pronto = modello_pronto()
    return {
        "status": "ok",
        "modello": "pronto" if pronto else "non addestrato",
        "soglia": soglia() if pronto else None,
    }
