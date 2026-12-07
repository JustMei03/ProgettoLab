"""Scarica il modello già pronto da Hugging Face dentro backend/modello_bert/.

Lo fa da solo il server al primo avvio, ma si può anche lanciare a mano
(per esempio a casa, prima di andare all'esame senza internet):
    python backend/modello/scarica.py
"""

import sys
from pathlib import Path

# cosi funziona anche lanciato direttamente, non solo importato da main.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from huggingface_hub import snapshot_download  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402

from config import CARTELLA_MODELLO, NOME_MODELLO, NOME_TOKENIZER  # noqa: E402


def modello_scaricato():
    """True se nella cartella c'è già tutto quello che serve."""
    return (CARTELLA_MODELLO / "model.safetensors").exists() and (
        CARTELLA_MODELLO / "tokenizer_config.json"
    ).exists()


def scarica_modello():
    if modello_scaricato():
        return
    print(f"Scarico il modello in {CARTELLA_MODELLO} (circa 750 MB, solo la prima volta)...")

    # il tokenizer (piccolo) lo prendiamo da AlBERTo, perché aequa-tech non
    # lo mette nel suo repository, e lo salviamo nella stessa cartella
    if not (CARTELLA_MODELLO / "tokenizer_config.json").exists():
        AutoTokenizer.from_pretrained(NOME_TOKENIZER).save_pretrained(CARTELLA_MODELLO)

    # del repository di aequa-tech ci servono solo questi due file: gli altri
    # (optimizer.pt ecc.) servivano a loro per l'addestramento e pesano parecchio
    if not (CARTELLA_MODELLO / "model.safetensors").exists():
        snapshot_download(
            NOME_MODELLO,
            allow_patterns=["config.json", "model.safetensors"],
            local_dir=CARTELLA_MODELLO,
        )
    print("Modello scaricato.")


if __name__ == "__main__":
    scarica_modello()
