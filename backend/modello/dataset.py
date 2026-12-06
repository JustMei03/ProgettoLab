"""Lettura del dataset IronITA."""

import pandas as pd

from modello.pulizia import pulisci_testo


def carica_ironita(percorso):
    """Legge un file di IronITA e restituisce frasi ed etichette."""
    if not percorso.exists():
        raise FileNotFoundError(
            f"Dataset non trovato in '{percorso}'. "
            "Controlla che data/ironita/ contenga train.tsv e test.tsv."
        )

    df = pd.read_csv(percorso, sep="\t")
    df = df.dropna(subset=["text", "sarcasm"])

    X = df["text"].apply(pulisci_testo)  # Le frasi (Input)
    # IronITA ha due colonne: irony e sarcasm. A noi serve il sarcasmo
    y = df["sarcasm"].astype(int)  # 1 = sarcastico, 0 = non sarcastico (Output)
    return X, y
