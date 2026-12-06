"""Legge il dataset CSV, pulisce i testi, addestra il modello sul sarcasmo e salva il file"""

import os
import re

import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report

# 1. Configurazione dei percorsi
# li calcoliamo partendo da questo file, cosi lo script funziona sia se lo
# lanci da backend/ sia dalla cartella principale del progetto
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BACKEND_DIR, "..", "data", "ironita")
TRAIN_PATH = os.path.join(DATA_DIR, "train.tsv")
TEST_PATH = os.path.join(DATA_DIR, "test.tsv")
MODEL_DIR = os.path.join(BACKEND_DIR, "models")
MODEL_PATH = os.path.join(MODEL_DIR, "logistic_sarcasm.joblib")


def pulisci_testo(testo):
    """Pulizia minima del testo.

    La usa anche calculator.py sulle frasi dell'utente: il testo deve
    arrivare al modello pulito nello stesso modo in cui era nel training.
    """
    testo = str(testo)
    # nei tweet di IronITA i link sono gia sostituiti con <URL>,
    # facciamo lo stesso con quelli scritti dall'utente
    testo = re.sub(r"https?://\S+|www\.\S+", " URL ", testo)
    testo = testo.replace("<URL>", " URL ")
    # le menzioni (@nome) non dicono niente sul sarcasmo
    testo = re.sub(r"@\w+", " MENZIONE ", testo)
    # spazi doppi, a capo ecc.
    testo = re.sub(r"\s+", " ", testo).strip()
    return testo


def carica_ironita(percorso):
    """Legge un file di IronITA e restituisce frasi ed etichette."""
    df = pd.read_csv(percorso, sep="\t")
    df = df.dropna(subset=["text", "sarcasm"])

    X = df["text"].apply(pulisci_testo)  # Le frasi (Input)
    # IronITA ha due colonne: irony e sarcasm. A noi serve il sarcasmo
    y = df["sarcasm"].astype(int)  # 1 = sarcastico, 0 = non sarcastico (Output)
    return X, y


def build_and_train_model():
    # --- FASE 1: Caricamento del dataset ---
    for percorso in (TRAIN_PATH, TEST_PATH):
        if not os.path.exists(percorso):
            raise FileNotFoundError(
                f"Dataset non trovato in '{percorso}'. "
                "Controlla che data/ironita/ contenga train.tsv e test.tsv."
            )

    X_train, y_train = carica_ironita(TRAIN_PATH)
    X_test, y_test = carica_ironita(TEST_PATH)
    print(f"Frasi di training: {len(X_train)} (sarcastiche: {y_train.sum()})")
    print(f"Frasi di test: {len(X_test)} (sarcastiche: {y_test.sum()})")

    # --- FASE 2: Struttura dell'algoritmo (TF-IDF + Logistic Regression) ---
    pipeline = Pipeline([
        # Blocco A: Trasforma il testo in vettori numerici
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),                 # Analizza parole singole e coppie di parole
            max_features=15000,                 # Mantiene le 15.000 espressioni più rilevanti
            sublinear_tf=True,                  # Riduce il peso delle parole troppo ripetute
            token_pattern=r"(?u)\b\w+\b|[!?\"']" # Mantiene anche ! ? e virgolette
        )),
        # Blocco B: L'algoritmo di Logistic Regression vero e proprio
        ("logreg", LogisticRegression(
            C=1.0,                              # Forza di regolarizzazione (evita overfitting)
            max_iter=1000,                      # Numero massimo di passaggi per trovare i pesi ottimali
            class_weight="balanced",            # Bilancia automaticamente se ci sono più 0 che 1
            random_state=42
        ))
    ])

    # --- FASE 3: Test di verifica ---
    # IronITA ha gia la sua divisione train/test (quella usata a EVALITA),
    # quindi usiamo quella invece di dividere a caso 80/20: cosi i risultati
    # si possono confrontare con quelli della competizione
    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)
    print(f"Accuratezza rilevata sul test set: {accuracy_score(y_test, predictions):.2%}")
    print("\nDettaglio metriche (Precision / Recall):\n")
    print(classification_report(y_test, predictions,
                                target_names=["non sarcastico", "sarcastico"]))
    # TODO: provare anche a cambiare C e max_features e vedere se migliora

    # --- FASE 4: Addestramento finale su TUTTI i dati e salvataggio ---
    print("Addestramento finale sull'intero dataset in corso...")
    pipeline.fit(pd.concat([X_train, X_test]), pd.concat([y_train, y_test]))

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    print(f"Fatto! Modello salvato in '{MODEL_PATH}'.")


if __name__ == "__main__":
    build_and_train_model()
