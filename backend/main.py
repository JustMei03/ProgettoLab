"""Punto di partenza del backend.

Qui si crea l'app e si attaccano i vari pezzi; la logica vera sta nelle
cartelle:
    api/      gli endpoint (cosa riceve e cosa risponde il server)
    modello/  addestramento e uso del modello di sarcasmo
    analisi/  divisione in frasi, lettura dei PDF, risposte del bot

Avvio, dalla cartella del progetto:
    python -m uvicorn main:app --reload --app-dir backend --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api import chat, pdf, stato
from config import FRONTEND_DIR

app = FastAPI(title="Rilevatore di sarcasmo")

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

# va montato per ultimo: "/" prende tutto quello che non è un endpoint sopra
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
