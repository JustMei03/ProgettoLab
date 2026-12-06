"""Lettura del testo dai file PDF."""

import io

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from config import MAX_PAGINE_PDF


class ErrorePdf(Exception):
    """Errore con un messaggio che si può mostrare direttamente all'utente."""


def estrai_testo_pdf(dati):
    """Riceve i byte del PDF e restituisce il testo di tutte le pagine."""
    try:
        reader = PdfReader(io.BytesIO(dati))
    except (PdfReadError, ValueError, OSError):
        raise ErrorePdf("Non riesco a leggere questo PDF, forse è rovinato.")

    if reader.is_encrypted:
        raise ErrorePdf("Il PDF è protetto da password.")

    if len(reader.pages) > MAX_PAGINE_PDF:
        raise ErrorePdf(f"Il PDF ha troppe pagine (massimo {MAX_PAGINE_PDF}).")

    pagine = []
    for pagina in reader.pages:
        # extract_text() può restituire None se la pagina è solo un'immagine
        pagine.append(pagina.extract_text() or "")
    testo = "\n".join(pagine)

    if not testo.strip():
        # succede con i PDF scansionati: il testo è dentro un'immagine.
        # Servirebbe un OCR (es. pytesseract), ma richiede di installare
        # Tesseract a parte, quindi per ora diamo solo un messaggio chiaro
        raise ErrorePdf("Nel PDF non c'è testo leggibile (forse è una scansione?).")
    return testo
