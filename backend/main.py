"""Punto di partenza del backend.

Qui si crea l'app e si attaccano i vari pezzi; la logica vera sta nelle
cartelle:
    api/      gli endpoint (cosa riceve e cosa risponde il server)
    modello/  il modello BERT già pronto che dà la percentuale di sarcasmo
    analisi/  divisione in frasi, lettura dei PDF, risposte del bot

Avvio, dalla cartella del progetto:
    python -m uvicorn main:app --reload --app-dir backend --port 8000
"""

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api import chat, pdf, stato, testo
from config import FRONTEND_DIR
from modello.calculator import carica_modello


def _carica_in_sottofondo():
    try:
        carica_modello()
    except Exception:
        pass  # l'errore resta salvato e lo vede chi chiama /health o /api/chat


@asynccontextmanager
async def avvio(app):
    # il modello pesa parecchio: lo carichiamo in un thread a parte, cosi il
    # server parte subito e intanto la pagina si apre già
    threading.Thread(target=_carica_in_sottofondo, daemon=True).start()
    yield


app = FastAPI(title="Rilevatore di sarcasmo", lifespan=avvio)

# Permette al frontend di chiamare il backend anche se è aperto da un altro
# server locale (es. Live Server su :5500). Con http://localhost:8000 non serve.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(stato.router)
app.include_router(chat.router)
app.include_router(pdf.router)
app.include_router(testo.router)

# va montato per ultimo: "/" prende tutto quello che non è un endpoint sopra
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
