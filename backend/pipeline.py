"""Estrae il testo dai PDF, divide il documento in singole frasi rispettando la punteggiatura e applica il filtro della soglia > 40%."""

import re

from pypdf import PdfReader

from calculator import analizza_frase

# sopra questa percentuale consideriamo la frase sarcastica
# TODO: tarare la soglia. Con class_weight="balanced" le percentuali stanno
# quasi tutte intorno al 50%, e a 40 passano anche frasi neutre.
# Provare 50-55 e guardare precision/recall sul test di IronITA
SOGLIA = 40.0

# frasi più corte di cosi le saltiamo, di solito sono titoli o numeri di pagina
MIN_PAROLE = 3


def estrai_testo_pdf(file_pdf):
    """Legge tutte le pagine del PDF e restituisce il testo in un'unica stringa."""
    reader = PdfReader(file_pdf)
    pagine = []
    for pagina in reader.pages:
        # extract_text() può restituire None se la pagina è solo un'immagine
        pagine.append(pagina.extract_text() or "")
    return "\n".join(pagine)


def dividi_in_frasi(testo):
    """Divide il testo in frasi usando la punteggiatura di fine frase."""
    # nei PDF le righe vanno a capo a metà frase, quindi prima togliamo gli a capo
    testo = re.sub(r"\s+", " ", testo)

    # dividiamo dopo . ! ? oppure … quando segue uno spazio
    pezzi = re.split(r"(?<=[.!?…])\s+", testo)

    # TODO: abbreviazioni come "ecc.", "Sig.", "pag." spezzano la frase a metà
    frasi = []
    for pezzo in pezzi:
        pezzo = pezzo.strip()
        if len(pezzo.split()) >= MIN_PAROLE:
            frasi.append(pezzo)
    return frasi


def analizza_testo(testo, soglia=SOGLIA):
    """Analizza ogni frase e tiene solo quelle sopra la soglia."""
    frasi = dividi_in_frasi(testo)
    sarcastiche = []
    for frase in frasi:
        risultato = analizza_frase(frase)
        if risultato["percentuale"] > soglia:
            sarcastiche.append(risultato)

    # le più sarcastiche per prime
    sarcastiche.sort(key=lambda r: r["percentuale"], reverse=True)
    return {
        "frasi_totali": len(frasi),
        "frasi_sarcastiche": sarcastiche,
    }


def analizza_pdf(file_pdf, soglia=SOGLIA):
    testo = estrai_testo_pdf(file_pdf)
    if not testo.strip():
        # succede con i PDF scansionati: il testo è dentro un'immagine
        # TODO: in quel caso servirebbe un OCR (es. pytesseract)
        raise ValueError("Nel PDF non c'è testo leggibile (forse è una scansione?)")
    return analizza_testo(testo, soglia)
