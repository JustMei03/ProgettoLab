"""POST /api/testo: come il PDF, ma con un testo lungo incollato direttamente."""

from fastapi import APIRouter, Depends

from analisi.pipeline import analizza_testo
from api.dipendenze import richiedi_modello
from api.schemi import TestoRequest, TestoResponse

router = APIRouter(prefix="/api")


@router.post("/testo", response_model=TestoResponse, dependencies=[Depends(richiedi_modello)])
def testo(request: TestoRequest):
    # se il testo è vuoto o fatto solo di frasi cortissime, frasi_totali
    # sarà 0: non è un errore, il frontend può dire "nessuna frase trovata"
    return TestoResponse(**analizza_testo(request.testo))
