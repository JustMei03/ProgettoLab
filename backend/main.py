from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from calculator import analizza_frase, carica_modello
from pipeline import SOGLIA, analizza_pdf

app = FastAPI(title="Rilevatore di sarcasmo")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

# Permette al frontend di chiamare il backend anche se è aperto da un altro
# server locale (es. Live Server su :5500). Con http://localhost:8000 non serve.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# Formato dei dati scambiati con il frontend
class ChatRequest(BaseModel):
    message: str
    context: str | None = None  # messaggio a cui l'utente risponde (facoltativo)


class ChatResponse(BaseModel):
    response: str
    sarcastico: bool | None = None
    probabilita: float | None = None   # da 0 a 1
    parole_spia: list[str] = []


def modello_pronto():
    """Controlla che il modello esista, altrimenti risponde con un errore chiaro."""
    try:
        carica_modello()
    except FileNotFoundError as e:
        # 503 = il servizio c'è ma non è ancora pronto
        raise HTTPException(status_code=503, detail=str(e))


def risposta_bot(percentuale, parole):
    """Costruisce la frase che il bot scrive nella chat."""
    # TODO: rendere le risposte un po' più varie (magari più frasi a caso)
    if percentuale > SOGLIA:
        testo = f"Secondo me è sarcastico ({percentuale:.0f}%)."
        if parole:
            testo += " Mi ha fatto pensare: " + ", ".join(parole)
        return testo
    return f"Non mi sembra sarcastico ({percentuale:.0f}%)."


def analizza(message: str, context: str | None) -> ChatResponse:
    modello_pronto()
    # TODO: il contesto per ora non lo usiamo, il modello è addestrato solo
    # sui tweet singoli. Si potrebbe provare ad attaccarlo davanti al messaggio
    risultato = analizza_frase(message)
    percentuale = risultato["percentuale"]
    return ChatResponse(
        response=risposta_bot(percentuale, risultato["parole_spia"]),
        sarcastico=percentuale > SOGLIA,
        probabilita=percentuale / 100,
        parole_spia=risultato["parole_spia"],
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        return ChatResponse(response="Scrivi un messaggio e ti dico se è sarcastico.")
    return analizza(message, request.context)


@app.post("/api/pdf")
def pdf(file: UploadFile = File(...)):
    """Riceve un PDF e restituisce le frasi che superano la soglia."""
    modello_pronto()
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Il file deve essere un PDF.")
    # TODO: mettere un limite alla dimensione del file

    try:
        risultato = analizza_pdf(file.file)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        # pypdf alza errori diversi se il file è rovinato
        raise HTTPException(status_code=400, detail="Non riesco a leggere questo PDF.")

    risultato["nome_file"] = file.filename
    risultato["soglia"] = SOGLIA
    return risultato


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
