"""POST /api/chat: analizza un singolo messaggio della chat."""

from fastapi import APIRouter, Depends

from analisi.risposte import risposta_bot
from api.dipendenze import richiedi_modello
from api.schemi import ChatRequest, ChatResponse
from modello.calculator import analizza_frase, soglia

router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(richiedi_modello)])
def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        return ChatResponse(response="Scrivi un messaggio e ti dico se è sarcastico.")

    contesto = (request.context or "").strip() or None
    risultato = analizza_frase(message, contesto)
    percentuale = risultato["percentuale"]

    return ChatResponse(
        response=risposta_bot(percentuale, soglia(), risultato["parole_spia"]),
        sarcastico=risultato["sarcastica"],
        probabilita=percentuale / 100,
        parole_spia=risultato["parole_spia"],
    )
