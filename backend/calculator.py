"""Carica il modello salvato in memoria, calcola la percentuale per ogni frase ed estrae le "parole spia" che hanno attivato il sarcasmo."""

import os

import joblib

from train import MODEL_PATH, pulisci_testo

# il modello lo carichiamo una volta sola e poi lo teniamo qui,
# altrimenti a ogni messaggio dovremmo rileggere il file da disco
_modello = None


def carica_modello():
    global _modello
    if _modello is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Modello non trovato. Prima addestralo con: python backend/train.py"
            )
        _modello = joblib.load(MODEL_PATH)
    return _modello


def percentuale_sarcasmo(frase):
    """Restituisce la probabilità che la frase sia sarcastica, da 0 a 100."""
    modello = carica_modello()
    # predict_proba restituisce [prob. non sarcastico, prob. sarcastico]
    prob = modello.predict_proba([pulisci_testo(frase)])[0][1]
    return round(prob * 100, 1)


def parole_spia(frase, quante=3):
    """Trova le parole che hanno spinto di più il modello verso il sarcasmo.

    Con la regressione logistica è abbastanza semplice: ogni parola ha un
    peso (positivo = fa pensare al sarcasmo, negativo = al contrario).
    Moltiplichiamo il peso per il valore TF-IDF che la parola ha in questa
    frase e teniamo quelle con il contributo positivo più alto.
    """
    modello = carica_modello()
    tfidf = modello.named_steps["tfidf"]
    logreg = modello.named_steps["logreg"]

    vettore = tfidf.transform([pulisci_testo(frase)])
    nomi = tfidf.get_feature_names_out()
    pesi = logreg.coef_[0]

    contributi = []
    # nonzero() ci dà solo le colonne delle parole presenti nella frase
    for i in vettore.nonzero()[1]:
        contributo = vettore[0, i] * pesi[i]
        if contributo > 0:
            contributi.append((nomi[i], contributo))

    contributi.sort(key=lambda c: c[1], reverse=True)

    # TODO: togliere i token inutili tipo "URL", "MENZIONE" o la sola punteggiatura
    # TODO: se compaiono sia "come" che "come no" tenere solo il bigramma
    return [parola for parola, _ in contributi[:quante]]


def analizza_frase(frase):
    """Mette insieme percentuale e parole spia di una frase."""
    return {
        "frase": frase,
        "percentuale": percentuale_sarcasmo(frase),
        "parole_spia": parole_spia(frase),
    }
