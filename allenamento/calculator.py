"""Carica il modello BERT addestrato e calcola la probabilità di sarcasmo per frase e per singola parola."""

import os
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from train import BEST_MODEL_DIR, pulisci_testo

_tokenizer = None
_model = None
_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def carica_modello():
    """Carica BERT e il tokenizer in memoria una sola volta."""
    global _tokenizer, _model
    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    if not os.path.exists(BEST_MODEL_DIR):
        raise FileNotFoundError(
            "Modello BERT non trovato. Prima addestralo con: python allenamento/train.py"
        )

    _tokenizer = AutoTokenizer.from_pretrained(BEST_MODEL_DIR)
    _model = AutoModelForSequenceClassification.from_pretrained(BEST_MODEL_DIR)
    _model.to(_device)
    _model.eval()
    return _tokenizer, _model


def _probabilita_sarcasmo(frasi: list[str]) -> list[float]:
    """Restituisce la probabilità (0-100) che ciascuna frase sia sarcastica."""
    tokenizer, model = carica_modello()
    inputs = tokenizer(
        frasi,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=128,
    ).to(_device)

    with torch.no_grad():
        logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)[:, 1]  # Colonna 1 = classe "sarcastico"

    return (probs * 100).tolist()


def analizza_frase(testo: str) -> dict:
    """Analizza l'intera frase e misura il contributo di ogni singola parola via [MASK]."""
    tokenizer, _ = carica_modello()
    testo_pulito = pulisci_testo(testo)
    parole = testo_pulito.split()

    if not parole:
        return {"percentuale": 0.0, "parole_spia": [], "dettaglio_parole": []}

    # 1. Calcola la probabilità della frase intera + tutte le varianti con una parola nascosta
    frasi_da_valutare = [testo_pulito]
    for i in range(len(parole)):
        frase_mascherata = parole[:i] + [tokenizer.mask_token] + parole[i + 1 :]
        frasi_da_valutare.append(" ".join(frase_mascherata))

    probabilita = _probabilita_sarcasmo(frasi_da_valutare)
    prob_base = probabilita[0]

    # 2. Confronta: se togliendo una parola il sarcasmo cala, quella parola è determinante
    dettaglio_parole = []
    parole_spia = []

    for parola, prob_senza in zip(parole, probabilita[1:]):
        impatto = round(prob_base - prob_senza, 1)
        dettaglio_parole.append({
            "parola": parola,
            "impatto_percentuale": impatto,  # Positivo = aumenta il sarcasmo
        })
        if impatto >= 5.0:  # La parola alza la probabilità di almeno il 5%
            parole_spia.append(f"{parola} (+{impatto}%)")

    return {
        "percentuale": round(prob_base, 2),
        "parole_spia": parole_spia,
        "dettaglio_parole": dettaglio_parole,
    }
