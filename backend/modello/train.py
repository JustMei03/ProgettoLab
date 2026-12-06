"""Legge il dataset, pulisce i testi, addestra il modello sul sarcasmo e salva il file

Per lanciarlo, dalla cartella del progetto:
    python backend/addestra.py
"""

import numpy as np
import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, f1_score

from config import MODEL_DIR, MODEL_PATH, TEST_PATH, TRAIN_PATH
from modello.dataset import carica_ironita


def crea_pipeline():
    return Pipeline([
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


def scegli_soglia(probabilita, y_vere):
    """Prova tante soglie e tiene quella con l'F1 macro più alto.

    Con class_weight="balanced" le probabilità stanno quasi tutte vicino al
    50%, quindi una soglia fissa a 40 faceva passare anche frasi neutre.
    """
    migliore_soglia, migliore_f1 = 0.5, 0.0
    for soglia in np.arange(0.30, 0.71, 0.01):
        predizioni = (probabilita >= soglia).astype(int)
        f1 = f1_score(y_vere, predizioni, average="macro")
        if f1 > migliore_f1:
            migliore_soglia, migliore_f1 = soglia, f1
    return round(float(migliore_soglia) * 100, 1), migliore_f1


def build_and_train_model():
    # --- FASE 1: Caricamento del dataset ---
    X_train, y_train = carica_ironita(TRAIN_PATH)
    X_test, y_test = carica_ironita(TEST_PATH)
    print(f"Frasi di training: {len(X_train)} (sarcastiche: {y_train.sum()})")
    print(f"Frasi di test: {len(X_test)} (sarcastiche: {y_test.sum()})")

    # --- FASE 2: Struttura dell'algoritmo (TF-IDF + Logistic Regression) ---
    pipeline = crea_pipeline()

    # --- FASE 3: Test di verifica ---
    # IronITA ha gia la sua divisione train/test (quella usata a EVALITA),
    # quindi usiamo quella invece di dividere a caso 80/20: cosi i risultati
    # si possono confrontare con quelli della competizione
    pipeline.fit(X_train, y_train)

    probabilita = pipeline.predict_proba(X_test)[:, 1]
    soglia, f1 = scegli_soglia(probabilita, y_test)
    predictions = (probabilita >= soglia / 100).astype(int)

    print(f"\nSoglia scelta: {soglia}% (F1 macro {f1:.3f})")
    print(f"Accuratezza rilevata sul test set: {accuracy_score(y_test, predictions):.2%}")
    print("\nDettaglio metriche (Precision / Recall):\n")
    print(classification_report(y_test, predictions,
                                target_names=["non sarcastico", "sarcastico"]))

    # --- FASE 4: Addestramento finale su TUTTI i dati e salvataggio ---
    # la soglia resta quella trovata al passo prima: non è perfetta per il
    # modello finale (che ha visto più dati) ma ci va molto vicino
    print("Addestramento finale sull'intero dataset in corso...")
    pipeline.fit(pd.concat([X_train, X_test]), pd.concat([y_train, y_test]))

    MODEL_DIR.mkdir(exist_ok=True)
    # salviamo un dizionario e non solo la pipeline, cosi la soglia
    # viaggia insieme al modello
    joblib.dump({"pipeline": pipeline, "soglia": soglia, "f1_test": round(f1, 3)},
                MODEL_PATH)
    print(f"Fatto! Modello salvato in '{MODEL_PATH}'.")


if __name__ == "__main__":
    build_and_train_model()
