"""Carica il modello salvato in memoria, calcola la percentuale per ogni frase ed estrae le "parole spia" che hanno attivato il sarcasmo."""

import joblib

from config import MODEL_PATH, NUM_PAROLE_SPIA, SOGLIA_DEFAULT, USA_CONTESTO
from modello.pulizia import pulisci_testo

# parole troppo comuni per essere "spia" di qualcosa
STOPWORDS = {
    "il", "lo", "la", "i", "gli", "le", "un", "uno", "una", "di", "a", "da",
    "in", "con", "su", "per", "tra", "fra", "e", "o", "ma", "che", "chi",
    "del", "dello", "della", "dei", "degli", "delle", "al", "allo", "alla",
    "ai", "agli", "alle", "dal", "dalla", "dai", "nel", "nella", "nei",
    "sul", "sulla", "sui", "è", "c", "l", "d", "un", "si", "ci", "mi", "ti",
    "vi", "ne", "se", "non", "ho", "ha", "hanno", "sono", "questo", "questa",
    "url", "menzione",
}

# il modello lo carichiamo una volta sola e poi lo teniamo qui,
# altrimenti a ogni messaggio dovremmo rileggere il file da disco
_modello = None


def carica_modello():
    global _modello
    if _modello is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Modello non trovato. Prima addestralo con: python backend/addestra.py"
            )
        salvato = joblib.load(MODEL_PATH)
        # la versione vecchia di train.py salvava solo la pipeline
        if not isinstance(salvato, dict):
            salvato = {"pipeline": salvato, "soglia": SOGLIA_DEFAULT}
        _modello = salvato
    return _modello


def modello_pronto():
    try:
        carica_modello()
        return True
    except FileNotFoundError:
        return False


def soglia():
    """La soglia in percentuale (es. 52.0) sopra cui una frase è sarcastica."""
    return carica_modello().get("soglia", SOGLIA_DEFAULT)


def percentuale_sarcasmo(testo):
    """Restituisce la probabilità che il testo sia sarcastico, da 0 a 100."""
    pipeline = carica_modello()["pipeline"]
    # predict_proba restituisce [prob. non sarcastico, prob. sarcastico]
    prob = pipeline.predict_proba([pulisci_testo(testo)])[0][1]
    return round(prob * 100, 1)


def _parola_utile(ngramma):
    """Scarta punteggiatura, pezzi di parola e parole troppo comuni."""
    parti = ngramma.split()
    # "c '" o "!" non hanno senso mostrati all'utente
    if any(not p.isalpha() for p in parti):
        return False
    # "è la", "dei", "alle"... se sono tutte stopword non ci interessa
    if all(p in STOPWORDS for p in parti):
        return False
    return True


def parole_spia(frase, quante=NUM_PAROLE_SPIA):
    """Trova le parole che hanno spinto di più il modello verso il sarcasmo.

    Con la regressione logistica è abbastanza semplice: ogni parola ha un
    peso (positivo = fa pensare al sarcasmo, negativo = al contrario).
    Moltiplichiamo il peso per il valore TF-IDF che la parola ha in questa
    frase e teniamo quelle con il contributo positivo più alto.
    """
    pipeline = carica_modello()["pipeline"]
    tfidf = pipeline.named_steps["tfidf"]
    logreg = pipeline.named_steps["logreg"]

    vettore = tfidf.transform([pulisci_testo(frase)])
    nomi = tfidf.get_feature_names_out()
    pesi = logreg.coef_[0]

    contributi = []
    # nonzero() ci dà solo le colonne delle parole presenti nella frase
    for i in vettore.nonzero()[1]:
        contributo = vettore[0, i] * pesi[i]
        if contributo > 0 and _parola_utile(nomi[i]):
            contributi.append((nomi[i], contributo))

    contributi.sort(key=lambda c: c[1], reverse=True)

    # evitiamo doppioni tipo "come" e "come no": se una parola è gia
    # dentro una spia scelta prima, la saltiamo
    scelte, gia_usate = [], set()
    for ngramma, _ in contributi:
        parti = set(ngramma.split())
        if parti & gia_usate:
            continue
        scelte.append(ngramma)
        gia_usate |= parti
        if len(scelte) == quante:
            break
    return scelte


def analizza_frase(frase, contesto=None):
    """Mette insieme percentuale e parole spia di una frase."""
    testo = frase
    if USA_CONTESTO and contesto:
        testo = contesto + " " + frase
    percentuale = percentuale_sarcasmo(testo)
    return {
        "frase": frase,
        "percentuale": percentuale,
        "sarcastica": percentuale >= soglia(),
        # le parole spia le cerchiamo solo nella frase, non nel contesto
        "parole_spia": parole_spia(frase),
    }
