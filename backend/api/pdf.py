"""POST /api/pdf: riceve un PDF e restituisce le frasi sarcastiche."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from analisi.pdf import ErrorePdf
from analisi.pipeline import analizza_pdf
from api.dipendenze import richiedi_modello
from api.schemi import PdfResponse
from config import MAX_MB_PDF

router = APIRouter(prefix="/api")

MAX_BYTE = MAX_MB_PDF * 1024 * 1024


@router.post("/pdf", response_model=PdfResponse, dependencies=[Depends(richiedi_modello)])
def pdf(file: UploadFile = File(...)):
    nome = file.filename or "documento.pdf"
    if not nome.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Il file deve essere un PDF.")

    # leggiamo un byte in più del limite: se ci arriviamo, il file è troppo grande
    dati = file.file.read(MAX_BYTE + 1)
    if len(dati) > MAX_BYTE:
        # 413 = contenuto troppo grande
        raise HTTPException(status_code=413, detail=f"Il PDF supera i {MAX_MB_PDF} MB.")

    try:
        risultato = analizza_pdf(dati)
    except ErrorePdf as e:
        # 422 = il file è arrivato ma non si può elaborare
        raise HTTPException(status_code=422, detail=str(e))

    return PdfResponse(nome_file=nome, **risultato)
