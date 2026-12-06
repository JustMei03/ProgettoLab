"""Impostazioni del backend, tutte in un posto solo.

Se dovete cambiare un percorso, la soglia o un limite, cambiatelo qui e non
nei singoli file.
"""

from pathlib import Path

# --- Percorsi ---
# tutti calcolati partendo da questo file, cosi funzionano da qualsiasi
# cartella si lanci il programma
BACKEND_DIR = Path(__file__).resolve().parent
PROGETTO_DIR = BACKEND_DIR.parent

DATA_DIR = PROGETTO_DIR / "data" / "ironita"
TRAIN_PATH = DATA_DIR / "train.tsv"
TEST_PATH = DATA_DIR / "test.tsv"

MODEL_DIR = BACKEND_DIR / "models"
MODEL_PATH = MODEL_DIR / "logistic_sarcasm.joblib"

FRONTEND_DIR = PROGETTO_DIR / "frontend"

# --- Soglia ---
# train.py sceglie da solo la soglia migliore sul test e la salva insieme
# al modello. Questa si usa solo se il file del modello non ce l'ha
# (per esempio un modello salvato con la versione vecchia di train.py)
SOGLIA_DEFAULT = 40.0

# --- Analisi del testo ---
MIN_PAROLE = 3          # frasi più corte le saltiamo (titoli, numeri di pagina...)
NUM_PAROLE_SPIA = 3     # quante parole spia mostrare per ogni frase

# Il modello è addestrato su tweet singoli, senza il messaggio a cui
# rispondono. Attaccare il contesto davanti al messaggio a volte aiuta e a
# volte peggiora, quindi per ora è spento. Mettete True per provarlo
USA_CONTESTO = False

# --- Limiti, per non far bloccare il server con input enormi ---
MAX_CARATTERI_MESSAGGIO = 2000
MAX_MB_PDF = 10
MAX_PAGINE_PDF = 50
