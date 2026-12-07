"""Carica il modello già pronto, calcola la percentuale per ogni frase ed estrae le "parole spia" che hanno attivato il sarcasmo."""

import threading

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import CARTELLA_MODELLO, MAX_TOKEN, NUM_PAROLE_SPIA, SOGLIA, USA_CONTESTO
from modello.scarica import scarica_modello

# parole troppo comuni per essere "spia" di qualcosa
STOPWORDS = {
    "il", "lo", "la", "i", "gli", "le", "un", "uno", "una", "di", "a", "da",
    "in", "con", "su", "per", "tra", "fra", "e", "o", "ma", "che", "chi",
    "del", "dello", "della", "dei", "degli", "delle", "al", "allo", "alla",
    "ai", "agli", "alle", "dal", "dalla", "dai", "nel", "nella", "nei",
    "sul", "sulla", "sui", "è", "si", "ci", "mi", "ti", "vi", "ne", "se",
    "non", "ho", "ha", "hanno", "sono", "questo", "questa", "io", "tu",
}

# il modello lo carichiamo una volta sola e poi lo teniamo qui,
# altrimenti a ogni messaggio dovremmo rileggerlo da disco
_tokenizer = None
_modello = None
_errore = None
_lucchetto = threading.Lock()  # se arrivano due richieste insieme, carica una volta sola


def carica_modello():
    """Scarica (solo la prima volta, ~750 MB) e carica il modello.

    I file finiscono in backend/modello_bert/, quindi dalla seconda volta
    in poi si carica da lì in pochi secondi, anche senza internet.
    """
    global _tokenizer, _modello, _errore
    with _lucchetto:
        if _modello is not None:
            return
        try:
            scarica_modello()  # se c'è già non fa niente
            _tokenizer = AutoTokenizer.from_pretrained(CARTELLA_MODELLO)
            _modello = AutoModelForSequenceClassification.from_pretrained(CARTELLA_MODELLO)
            _modello.eval()  # lo usiamo e basta, niente addestramento
            _errore = None
        except Exception as e:
            # di solito è la connessione: lo segnaliamo e il server resta su
            _errore = f"Non riesco a caricare il modello ({type(e).__name__}). Serve internet la prima volta."
            raise


def stato_modello():
    """'pronto', 'errore' oppure 'in caricamento'."""
    if _modello is not None:
        return "pronto"
    return "errore" if _errore else "in caricamento"


def errore_modello():
    return _errore


def soglia():
    """La soglia in percentuale sopra cui una frase è sarcastica."""
    return SOGLIA


def _probabilita(testi):
    """Probabilità (da 0 a 1) per una lista di testi, tutti insieme."""
    carica_modello()
    entrate = _tokenizer(testi, padding=True, truncation=True,
                         max_length=MAX_TOKEN, return_tensors="pt")
    with torch.no_grad():  # non serve calcolare i gradienti, risparmia memoria
        logits = _modello(**entrate).logits
    # il modello dà due numeri per frase: [non ironico, ironico].
    # softmax li trasforma in probabilità, a noi serve la seconda
    return torch.softmax(logits, dim=-1)[:, 1].tolist()


def percentuale_sarcasmo(testo):
    """Restituisce la probabilità che il testo sia sarcastico, da 0 a 100."""
    return round(_probabilita([testo])[0] * 100, 1)


def parole_spia(frase, partenza=None, quante=NUM_PAROLE_SPIA):
    """Trova le parole che hanno spinto di più il modello verso il sarcasmo.

    Con BERT non c'è un "peso" per ogni parola come nei modelli più semplici,
    quindi facciamo così: togliamo una parola alla volta e guardiamo quanto
    scende la percentuale. Più scende, più quella parola contava.
    """
    parole = frase.split()
    # puliamo la punteggiatura attaccata ("davvero!" -> "davvero")
    candidate = []
    for i, p in enumerate(parole):
        pulita = p.strip(".,;:!?\"'()«»…").lower()
        if pulita.isalpha() and pulita not in STOPWORDS and pulita not in [c[1] for c in candidate]:
            candidate.append((i, pulita))
    if not candidate:
        return []

    if partenza is None:
        partenza = _probabilita([frase])[0]

    # una frase per ogni parola tolta, e le mandiamo al modello tutte insieme
    varianti = [" ".join(parole[:i] + parole[i + 1:]) for i, _ in candidate]
    nuove = _probabilita(varianti)

    cali = [(parola, partenza - p) for (_, parola), p in zip(candidate, nuove)]
    cali = [c for c in cali if c[1] > 0]
    cali.sort(key=lambda c: c[1], reverse=True)
    return [parola for parola, _ in cali[:quante]]


def analizza_frasi(frasi):
    """Percentuale per tante frasi in un colpo solo (serve per i PDF)."""
    risultati = []
    # a gruppi di 16, così anche un PDF lungo non riempie la memoria
    for inizio in range(0, len(frasi), 16):
        gruppo = frasi[inizio:inizio + 16]
        for frase, prob in zip(gruppo, _probabilita(gruppo)):
            percentuale = round(prob * 100, 1)
            sarcastica = percentuale >= SOGLIA
            risultati.append({
                "frase": frase,
                "percentuale": percentuale,
                "sarcastica": sarcastica,
                # le parole spia costano un po' di calcoli: solo per le sarcastiche
                "parole_spia": parole_spia(frase, prob) if sarcastica else [],
            })
    return risultati


def analizza_frase(frase, contesto=None):
    """Mette insieme percentuale e parole spia di una frase."""
    testo = frase
    if USA_CONTESTO and contesto:
        testo = contesto + " " + frase
    prob = _probabilita([testo])[0]
    percentuale = round(prob * 100, 1)
    sarcastica = percentuale >= SOGLIA
    return {
        "frase": frase,
        "percentuale": percentuale,
        "sarcastica": sarcastica,
        # le parole spia le cerchiamo solo nella frase, non nel contesto
        # (se non c'è contesto la probabilità di partenza ce l'abbiamo già)
        "parole_spia": parole_spia(frase, prob if testo == frase else None) if sarcastica else [],
    }
