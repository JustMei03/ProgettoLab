"""Sceglie la soglia del sarcasmo per il modello usato dall'app (aequa-tech/irony-it).

Il modello dà una percentuale di ironia. Qui proviamo tutte le soglie dal 50%
al 95% sulle frasi di train.tsv, teniamo quella con l'F1 macro migliore e solo
alla fine la misuriamo su test.tsv, che per la scelta non viene mai usato.

Uso, dalla cartella ProgettoLab:  python allenamento/soglia.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "backend"))

from config import SOGLIA  # noqa: E402
from modello.calculator import _probabilita  # noqa: E402  (lo stesso calcolo che fa l'app)

DATI = QUI.parent / "data" / "ironita"
TABELLA = QUI / "soglia_risultati.csv"


def percentuali(testi):
    """Percentuale di ironia per ogni frase, a gruppi di 32."""
    # prima le frasi corte: in ogni gruppo le lunghezze si somigliano e va più veloce
    ordine = sorted(range(len(testi)), key=lambda i: len(testi[i]))
    risultati = np.zeros(len(testi))
    for inizio in range(0, len(ordine), 32):
        gruppo = ordine[inizio:inizio + 32]
        risultati[gruppo] = _probabilita([testi[i] for i in gruppo])
    return risultati * 100


def misura(vere, perc, soglia):
    previste = perc >= soglia
    return {
        "f1_macro": f1_score(vere, previste, average="macro"),
        "precisione": precision_score(vere, previste, zero_division=0),
        "recall": recall_score(vere, previste, zero_division=0),
    }


def main():
    train = pd.read_csv(DATI / "train.tsv", sep="\t")
    test = pd.read_csv(DATI / "test.tsv", sep="\t")

    print(f"Calcolo le percentuali su {len(train)} frasi di train...")
    perc_train = percentuali(train["text"].tolist())
    print(f"Calcolo le percentuali su {len(test)} frasi di test...")
    perc_test = percentuali(test["text"].tolist())

    tabella = pd.DataFrame(
        [{"soglia": s, **misura(train["sarcasm"], perc_train, s)} for s in range(50, 96)]
    )
    tabella.round(4).to_csv(TABELLA, index=False)
    migliore = int(tabella.loc[tabella["f1_macro"].idxmax(), "soglia"])

    print(f"\nSoglia migliore su train: {migliore}%  (nell'app adesso: {SOGLIA:g}%)")
    print("\nMisura finale su test (sarcasmo):")
    for s in sorted({50, migliore, SOGLIA}):
        m = misura(test["sarcasm"], perc_test, s)
        print(f"  soglia {s:g}%: F1 macro {m['f1_macro']:.3f}, "
              f"precisione {m['precisione']:.3f}, recall {m['recall']:.3f}")
    ironia = misura(test["irony"], perc_test, 50)
    print(f"\nIronia, soglia 50%: F1 macro {ironia['f1_macro']:.3f}")
    print(f"Tabella con tutte le soglie: {TABELLA}")


if __name__ == "__main__":
    main()
