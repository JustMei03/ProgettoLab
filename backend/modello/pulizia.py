"""Pulizia del testo prima di darlo al modello.

La usano sia il training (sui tweet) sia il calculator (sulle frasi
dell'utente): il testo deve arrivare al modello pulito sempre nello stesso
modo, altrimenti le parole non corrispondono.
"""

import re


def pulisci_testo(testo):
    testo = str(testo)
    # nei tweet di IronITA i link sono gia sostituiti con <URL>,
    # facciamo lo stesso con quelli scritti dall'utente
    testo = re.sub(r"https?://\S+|www\.\S+", " URL ", testo)
    testo = testo.replace("<URL>", " URL ")
    # le menzioni (@nome) non dicono niente sul sarcasmo
    testo = re.sub(r"@\w+", " MENZIONE ", testo)
    # apostrofi "curvi" dei PDF e di Word -> apostrofo normale
    testo = testo.replace("’", "'").replace("‘", "'")
    # spazi doppi, a capo ecc.
    testo = re.sub(r"\s+", " ", testo).strip()
    return testo
