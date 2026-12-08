"""Impostazioni del backend, tutte in un posto solo.

Se dovete cambiare il modello, la soglia o un limite, cambiatelo qui e non
nei singoli file.
"""

from pathlib import Path

# --- Percorsi ---
# calcolati partendo da questo file, cosi funzionano da qualsiasi
# cartella si lanci il programma
BACKEND_DIR = Path(__file__).resolve().parent
PROGETTO_DIR = BACKEND_DIR.parent
FRONTEND_DIR = PROGETTO_DIR / "frontend"

# --- Modello ---
# Non lo addestriamo noi: usiamo un BERT italiano già pronto, preso da
# Hugging Face. È AlBERTo (un BERT allenato su tweet italiani) specializzato
# da aequa-tech sull'ironia, anche con i dati di IronITA.
# https://huggingface.co/aequa-tech/irony-it  (licenza Apache 2.0)
NOME_MODELLO = "aequa-tech/irony-it"
NOME_TOKENIZER = "m-polignano-uniba/bert_uncased_L-12_H-768_A-12_italian_alb3rt0"
# dove finisce il modello scaricato (non va su git: pesa circa 750 MB)
CARTELLA_MODELLO = BACKEND_DIR / "modello_bert"
MAX_TOKEN = 128  # i testi più lunghi vengono tagliati (una frase ci sta comodamente)

# --- Soglia ---
# Il modello riconosce l'ironia in generale, e il sarcasmo è il tipo di
# ironia più "cattivo". Con una soglia alta teniamo solo i casi più netti:
# provando sul test di IronITA, al 77% sbaglia meno sulle frasi sarcastiche
SOGLIA = 77.0

# --- Analisi del testo ---
MIN_PAROLE = 3          # frasi più corte le saltiamo (titoli, numeri di pagina...)
NUM_PAROLE_SPIA = 3     # quante parole spia mostrare per ogni frase

# Il modello conosce tweet singoli, senza il messaggio a cui rispondono.
# Attaccare il contesto davanti al messaggio a volte aiuta e a volte
# peggiora, quindi per ora è spento. Mettete True per provarlo
USA_CONTESTO = False

# --- Limiti, per non far bloccare il server con input enormi ---
MAX_CARATTERI_MESSAGGIO = 2000
MAX_CARATTERI_TESTO = 50000   # testo lungo incollato in /api/testo (~25 pagine)
MAX_MB_PDF = 10
MAX_PAGINE_PDF = 50
