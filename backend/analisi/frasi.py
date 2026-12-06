"""Divisione di un testo lungo in frasi singole."""

import re

from config import MIN_PAROLE

# abbreviazioni che finiscono con il punto ma non chiudono la frase
ABBREVIAZIONI = {
    "ecc", "etc", "sig", "sigg", "sig.ra", "dott", "dott.ssa", "prof",
    "prof.ssa", "ing", "avv", "arch", "geom", "pag", "pagg", "p", "pp",
    "es", "cfr", "vol", "n", "nr", "art", "cap", "fig", "tab", "tel",
    "ca", "sec", "s.p.a", "s.r.l", "c.so", "v.le", "gen", "feb", "mar",
    "apr", "giu", "lug", "ago", "set", "ott", "nov", "dic",
}


def _finisce_con_abbreviazione(pezzo):
    """True se il pezzo finisce con "ecc.", "Sig." o un'iniziale tipo "M."."""
    if not pezzo.endswith("."):
        return False
    ultima = pezzo.split()[-1].rstrip(".").lower()
    if ultima in ABBREVIAZIONI:
        return True
    # iniziali dei nomi (es. "M. Rossi")
    # i numeri tipo "1." invece no: "Capitolo 1." di solito è un titolo a sé
    return len(ultima) == 1 and ultima.isalpha()


def dividi_in_frasi(testo):
    """Divide il testo in frasi usando la punteggiatura di fine frase."""
    # nei PDF le parole a fine riga a volte sono spezzate col trattino: "bel-\nlo"
    testo = re.sub(r"(\w)-\n(\w)", r"\1\2", testo)
    # poi togliamo gli a capo, che nei PDF arrivano a metà frase
    testo = re.sub(r"\s+", " ", testo)

    # dividiamo dopo . ! ? oppure … quando segue uno spazio
    pezzi = re.split(r"(?<=[.!?…])\s+", testo)

    # rimettiamo insieme i pezzi tagliati per colpa di un'abbreviazione
    frasi = []
    for pezzo in pezzi:
        pezzo = pezzo.strip()
        if not pezzo:
            continue
        if frasi and _finisce_con_abbreviazione(frasi[-1]):
            frasi[-1] += " " + pezzo
        else:
            frasi.append(pezzo)

    return [f for f in frasi if len(f.split()) >= MIN_PAROLE]
