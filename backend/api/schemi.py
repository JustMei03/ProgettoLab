"""Formato dei dati che backend e frontend si scambiano.

FastAPI usa queste classi per controllare le richieste (se manca un campo
risponde da solo con errore 422) e per la documentazione su /docs.
"""

from pydantic import BaseModel, Field

from config import MAX_CARATTERI_MESSAGGIO, MAX_CARATTERI_TESTO


class ChatRequest(BaseModel):
    message: str = Field(..., max_length=MAX_CARATTERI_MESSAGGIO)
    # messaggio a cui l'utente risponde (facoltativo)
    context: str | None = Field(None, max_length=MAX_CARATTERI_MESSAGGIO)


class ChatResponse(BaseModel):
    response: str                      # il testo che il bot scrive in chat
    sarcastico: bool | None = None
    probabilita: float | None = None   # da 0 a 1
    parole_spia: list[str] = []


class RisultatoFrase(BaseModel):
    frase: str
    percentuale: float                 # da 0 a 100
    sarcastica: bool
    parole_spia: list[str]


class TestoRequest(BaseModel):
    testo: str = Field(..., max_length=MAX_CARATTERI_TESTO)


class TestoResponse(BaseModel):
    frasi_totali: int
    frasi_sarcastiche: list[RisultatoFrase]
    soglia: float


class PdfResponse(TestoResponse):
    # uguale all'analisi del testo, in più il nome del file
    nome_file: str
