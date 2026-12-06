"""Estrae il testo dai PDF, divide il documento in singole frasi rispettando la punteggiatura e applica il filtro della soglia."""

from analisi.frasi import dividi_in_frasi
from analisi.pdf import estrai_testo_pdf
from modello.calculator import analizza_frase, soglia


def analizza_testo(testo):
    """Analizza ogni frase e tiene solo quelle sopra la soglia."""
    frasi = dividi_in_frasi(testo)
    sarcastiche = []
    for frase in frasi:
        risultato = analizza_frase(frase)
        if risultato["sarcastica"]:
            sarcastiche.append(risultato)

    # le più sarcastiche per prime
    sarcastiche.sort(key=lambda r: r["percentuale"], reverse=True)
    return {
        "frasi_totali": len(frasi),
        "frasi_sarcastiche": sarcastiche,
        "soglia": soglia(),
    }


def analizza_pdf(dati):
    """dati = il contenuto del file PDF in byte."""
    testo = estrai_testo_pdf(dati)
    return analizza_testo(testo)
