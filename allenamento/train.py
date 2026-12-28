"""Legge il dataset IronITA, crea split Train/Val/Test, fa fine-tuning di BERT sul sarcasmo
con checkpointing automatico, early stopping, supporto RTX 5050 e analisi degli errori."""

import copy
import os
import random
import re

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from torch.optim import AdamW
from torch.utils.data import DataLoader, Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

# ==============================================================================
# 1. CONFIGURAZIONE E PARAMETRI
# ==============================================================================
SEED = 42
EPOCHS = 300
BATCH_SIZE = 16
EVAL_BATCH_SIZE = 32
MAX_LEN = 128
LEARNING_RATE = 2e-5
WEIGHT_DECAY = 0.01
PATIENCE = 15          # Early stopping: ferma se val_loss non migliora per 15 epoche
MIN_DELTA = 1e-4       # Miglioramento minimo richiesto per resettare la patience
PLOT_EVERY = 5         # Aggiorna e visualizza le curve ogni 5 epoche
RESUME_TRAINING = True # True = riprende dall'ultimo checkpoint se presente

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BACKEND_DIR, "..", "data", "ironita")
RAW_TRAIN_PATH = os.path.join(DATA_DIR, "train.tsv")
TRAIN_SPLIT_PATH = os.path.join(DATA_DIR, "train_split.tsv")
VAL_SPLIT_PATH = os.path.join(DATA_DIR, "val_split.tsv")
TEST_PATH = os.path.join(DATA_DIR, "test.tsv")

MODEL_DIR = os.path.join(BACKEND_DIR, "models", "bert_sarcasm")
BEST_MODEL_DIR = os.path.join(MODEL_DIR, "best_model")
LAST_MODEL_DIR = os.path.join(MODEL_DIR, "last_model")
CHECKPOINT_PATH = os.path.join(MODEL_DIR, "training_checkpoint.pt")
CURVES_PLOT_PATH = os.path.join(MODEL_DIR, "training_curves.png")
CM_PLOT_PATH = os.path.join(MODEL_DIR, "confusion_matrix.png")

MODEL_NAME = "dbmdz/bert-base-italian-cased"


# ==============================================================================
# 2. DETERMINISMO E GESTIONE HARDWARE (INCLUSA NVIDIA RTX 5050)
# ==============================================================================
def set_seed(seed=SEED):
    """Imposta i seed su Python, NumPy e PyTorch (CPU + GPU) per risultati deterministici."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def get_device():
    """Rileva la GPU (verificando la compatibilità Blackwell sm_120 per RTX 5050)."""
    if torch.cuda.is_available():
        device = torch.device("cuda")
        gpu_name = torch.cuda.get_device_name(0)
        major, minor = torch.cuda.get_device_capability(0)
        print(f"GPU rilevata: {gpu_name} (Compute Capability sm_{major}{minor})")

        # Smoke test per verificare che PyTorch supporti l'architettura della GPU (es. RTX 5050 = sm_120)
        try:
            _ = torch.zeros(1, device=device) + 1
            return device
        except RuntimeError as err:
            print(
                f"\n[ATTENZIONE] La GPU {gpu_name} (sm_{major}{minor}) non è supportata "
                f"dalla versione attuale di PyTorch ({torch.__version__}).\n"
                "Per usare la NVIDIA RTX 5050 installa PyTorch >= 2.7 con CUDA 12.8:\n"
                "  pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu128\n"
                f"Dettaglio errore: {err}\n"
                "Passo temporaneamente alla CPU...\n"
            )
            return torch.device("cpu")

    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


# ==============================================================================
# 3. PREPARAZIONE DATASET (TRAIN / VALIDATION / TEST)
# ==============================================================================
def pulisci_testo(testo):
    """Pulizia minima del testo, identica tra training e inferenza."""
    testo = str(testo)
    testo = re.sub(r"https?://\S+|www\.\S+", " URL ", testo)
    testo = testo.replace("<URL>", " URL ")
    testo = re.sub(r"@\w+", " MENZIONE ", testo)
    testo = re.sub(r"\s+", " ", testo).strip()
    return testo


def prepara_split_ironita():
    """Garantisce la presenza di Train, Validation e Test set salvandoli su disco."""
    if not os.path.exists(TEST_PATH):
        raise FileNotFoundError(f"Test set non trovato in '{TEST_PATH}'.")

    if not (os.path.exists(TRAIN_SPLIT_PATH) and os.path.exists(VAL_SPLIT_PATH)):
        if not os.path.exists(RAW_TRAIN_PATH):
            raise FileNotFoundError(f"Dataset originale non trovato in '{RAW_TRAIN_PATH}'.")

        print("Creazione split stratificato Train (85%) / Validation (15%) da train.tsv...")
        df_full = pd.read_csv(RAW_TRAIN_PATH, sep="\t").dropna(subset=["text", "sarcasm"])
        df_full["sarcasm"] = df_full["sarcasm"].astype(int)

        df_train, df_val = train_test_split(
            df_full,
            test_size=0.15,
            stratify=df_full["sarcasm"],
            random_state=SEED,
        )
        df_train.to_csv(TRAIN_SPLIT_PATH, sep="\t", index=False)
        df_val.to_csv(VAL_SPLIT_PATH, sep="\t", index=False)
        print(f"Split salvati in '{TRAIN_SPLIT_PATH}' e '{VAL_SPLIT_PATH}'.")


def carica_ironita(percorso):
    """Legge un file TSV di IronITA e restituisce frasi pulite ed etichette."""
    df = pd.read_csv(percorso, sep="\t").dropna(subset=["text", "sarcasm"])
    X = df["text"].apply(pulisci_testo).tolist()
    y = df["sarcasm"].astype(int).tolist()
    return X, y


class IronitaDataset(Dataset):
    """Converte le frasi in tensori PyTorch comprensibili da BERT."""

    def __init__(self, testi, etichette, tokenizer, max_len=MAX_LEN):
        self.encodings = tokenizer(
            testi,
            truncation=True,
            padding=True,
            max_length=max_len,
        )
        self.labels = etichette

    def __getitem__(self, idx):
        item = {k: torch.tensor(v[idx]) for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item

    def __len__(self):
        return len(self.labels)


# ==============================================================================
# 4. VISUALIZZAZIONE CURVE E VALUTAZIONE
# ==============================================================================
def aggiorna_grafici_curve(history, save_path=CURVES_PLOT_PATH, show_live=True):
    """Disegna e salva le curve di Training e Validation (Loss e F1/Accuracy)."""
    if not history["epoch"]:
        return

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Grafico 1: Loss
    axes[0].plot(history["epoch"], history["train_loss"], label="Train Loss", marker="o", linewidth=2)
    axes[0].plot(history["epoch"], history["val_loss"], label="Validation Loss", marker="s", linewidth=2)
    axes[0].set_title("Andamento Loss (Train vs Validation)")
    axes[0].set_xlabel("Epoca")
    axes[0].set_ylabel("Loss")
    axes[0].grid(True, linestyle="--", alpha=0.5)
    axes[0].legend()

    # Grafico 2: Accuracy & F1
    axes[1].plot(history["epoch"], history["train_acc"], label="Train Accuracy", linestyle="--", alpha=0.8)
    axes[1].plot(history["epoch"], history["val_acc"], label="Validation Accuracy", marker="o", linewidth=2)
    axes[1].plot(history["epoch"], history["val_f1"], label="Validation F1", marker="^", linewidth=2)
    axes[1].set_title("Metriche (Accuracy & F1)")
    axes[1].set_xlabel("Epoca")
    axes[1].set_ylabel("Punteggio")
    axes[1].set_ylim(0, 1.05)
    axes[1].grid(True, linestyle="--", alpha=0.5)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)

    if show_live and matplotlib.get_backend().lower() != "agg":
        plt.draw()
        plt.pause(0.1)
    plt.close(fig)


def valuta_modello(model, loader, device, use_bf16=False):
    """Calcola loss media, predizioni ed etichette reali su un DataLoader."""
    model.eval()
    total_loss = 0.0
    all_preds = []
    all_labels = []

    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(device, non_blocking=True)
            attention_mask = batch["attention_mask"].to(device, non_blocking=True)
            labels = batch["labels"].to(device, non_blocking=True)

            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
                loss = outputs.loss
                logits = outputs.logits

            total_loss += loss.item() * labels.size(0)
            preds = torch.argmax(logits, dim=-1).cpu().tolist()
            all_preds.extend(preds)
            all_labels.extend(labels.cpu().tolist())

    avg_loss = total_loss / len(all_labels)
    acc = accuracy_score(all_labels, all_preds)
    f1 = f1_score(all_labels, all_preds, average="macro")
    return avg_loss, acc, f1, all_labels, all_preds


def stampa_e_salva_confusion_matrix(y_true, y_pred, save_path=CM_PLOT_PATH):
    """Stampa la Confusion Matrix dettagliata in console e salva l'immagine."""
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()

    print("\n" + "=" * 60)
    print("CONFUSION MATRIX (TEST SET)")
    print("=" * 60)
    print(f"{'':22} | Pred: NON Sarcastico | Pred: SARCASTICO")
    print("-" * 60)
    print(f"{'Reale: NON Sarcastico':22} | {tn:20d} | {fp:16d}")
    print(f"{'Reale: SARCASTICO':22} | {fn:20d} | {tp:16d}")
    print("=" * 60)
    print("Analisi degli errori:")
    print(f"  - True Negatives  (TN): {tn} -> Non sarcastici riconosciuti bene")
    print(f"  - False Positives (FP): {fp} -> Non sarcastici scambiati per sarcastici (falsi allarmi)")
    print(f"  - False Negatives (FN): {fn} -> Sarcastici NON riconosciuti (sarcasmo mancato)")
    print(f"  - True Positives  (TP): {tp} -> Sarcastici riconosciuti bene\n")

    # Salvataggio grafico della Confusion Matrix
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)
    classi = ["Non Sarcastico (0)", "Sarcastico (1)"]
    ax.set(
        xticks=[0, 1],
        yticks=[0, 1],
        xticklabels=classi,
        yticklabels=classi,
        title="Confusion Matrix - IronITA Sarcasm",
        ylabel="Etichetta Reale",
        xlabel="Predizione Modello",
    )

    thresh = cm.max() / 2.0
    for i in range(2):
        for j in range(2):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=14,
                fontweight="bold",
            )

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close(fig)
    print(f"Grafico Confusion Matrix salvato in '{save_path}'.")


# ==============================================================================
# 5. PIPELINE PRINCIPALE DI TRAINING E VALUTAZIONE
# ==============================================================================
def build_and_train_model():
    set_seed(SEED)
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(BEST_MODEL_DIR, exist_ok=True)
    os.makedirs(LAST_MODEL_DIR, exist_ok=True)

    # --- FASE 1: Split Train / Validation / Test ---
    prepara_split_ironita()
    X_train, y_train = carica_ironita(TRAIN_SPLIT_PATH)
    X_val, y_val = carica_ironita(VAL_SPLIT_PATH)
    X_test, y_test = carica_ironita(TEST_PATH)

    print(f"Train set:      {len(X_train)} frasi (sarcastiche: {sum(y_train)})")
    print(f"Validation set: {len(X_val)} frasi (sarcastiche: {sum(y_val)})")
    print(f"Test set:       {len(X_test)} frasi (sarcastiche: {sum(y_test)})")

    # --- FASE 2: Hardware, Tokenizer e Modello ---
    device = get_device()
    use_cuda = device.type == "cuda"
    # La RTX 5050 (Blackwell) supporta nativamente bfloat16: dimezza la VRAM (< 8GB) e velocizza
    use_bf16 = use_cuda and torch.cuda.is_bf16_supported()
    print(f"Dispositivo attivo: {device} | Mixed Precision bfloat16: {use_bf16}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2)
    model.to(device)

    g = torch.Generator()
    g.manual_seed(SEED)

    train_loader = DataLoader(
        IronitaDataset(X_train, y_train, tokenizer),
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=g,
        pin_memory=use_cuda,
    )
    val_loader = DataLoader(
        IronitaDataset(X_val, y_val, tokenizer),
        batch_size=EVAL_BATCH_SIZE,
        shuffle=False,
        pin_memory=use_cuda,
    )
    test_loader = DataLoader(
        IronitaDataset(X_test, y_test, tokenizer),
        batch_size=EVAL_BATCH_SIZE,
        shuffle=False,
        pin_memory=use_cuda,
    )

    optimizer = AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    total_steps = len(train_loader) * EPOCHS
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(0.05 * total_steps),
        num_training_steps=total_steps,
    )

    # Stato iniziale del training (in memoria + checkpoint su disco)
    start_epoch = 0
    best_val_loss = float("inf")
    best_epoch = 0
    epochs_without_improvement = 0
    training_completed = False
    history = {
        "epoch": [],
        "train_loss": [],
        "train_acc": [],
        "val_loss": [],
        "val_acc": [],
        "val_f1": [],
    }

    best_model_weights = copy.deepcopy(model.state_dict())
    last_model_weights = copy.deepcopy(model.state_dict())

    # --- RIPRESA DA CHECKPOINT SE ESISTENTE ---
    if RESUME_TRAINING and os.path.exists(CHECKPOINT_PATH):
        print(f"\nCheckpoint trovato in '{CHECKPOINT_PATH}'. Caricamento stato...")
        ckpt = torch.load(CHECKPOINT_PATH, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["last_model_state_dict"])
        optimizer.load_state_dict(ckpt["optimizer_state_dict"])
        scheduler.load_state_dict(ckpt["scheduler_state_dict"])

        best_model_weights = ckpt["best_model_state_dict"]
        last_model_weights = ckpt["last_model_state_dict"]
        start_epoch = ckpt["epoch"] + 1
        best_val_loss = ckpt["best_val_loss"]
        best_epoch = ckpt["best_epoch"]
        epochs_without_improvement = ckpt["epochs_without_improvement"]
        history = ckpt["history"]
        training_completed = ckpt.get("training_completed", False)

        print(
            f"Ripreso dall'epoca {start_epoch}/{EPOCHS} "
            f"(Miglior Val Loss finora: {best_val_loss:.4f} all'epoca {best_epoch})."
        )

    # --- FASE 3: Training Loop (fino a 300 epoche con Early Stopping) ---
    if not training_completed and start_epoch < EPOCHS:
        print(f"\nAvvio training (max {EPOCHS} epoche, Early Stopping patience={PATIENCE})...")
        for epoch in range(start_epoch, EPOCHS):
            model.train()
            running_loss = 0.0
            train_preds = []
            train_targets = []

            for batch in train_loader:
                optimizer.zero_grad(set_to_none=True)
                input_ids = batch["input_ids"].to(device, non_blocking=True)
                attention_mask = batch["attention_mask"].to(device, non_blocking=True)
                labels = batch["labels"].to(device, non_blocking=True)

                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                    outputs = model(
                        input_ids=input_ids,
                        attention_mask=attention_mask,
                        labels=labels,
                    )
                    loss = outputs.loss
                    logits = outputs.logits

                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                optimizer.step()
                scheduler.step()

                running_loss += loss.item() * labels.size(0)
                train_preds.extend(torch.argmax(logits, dim=-1).cpu().tolist())
                train_targets.extend(labels.cpu().tolist())

            train_loss = running_loss / len(train_targets)
            train_acc = accuracy_score(train_targets, train_preds)

            # Valutazione su Validation Set
            val_loss, val_acc, val_f1, _, _ = valuta_modello(
                model, val_loader, device, use_bf16=use_bf16
            )

            current_epoch_num = epoch + 1
            history["epoch"].append(current_epoch_num)
            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_acc)
            history["val_loss"].append(val_loss)
            history["val_acc"].append(val_acc)
            history["val_f1"].append(val_f1)

            # Aggiorna sempre l'ultimo modello in memoria e su disco
            last_model_weights = copy.deepcopy(model.state_dict())
            model.save_pretrained(LAST_MODEL_DIR)
            tokenizer.save_pretrained(LAST_MODEL_DIR)

            # Controllo miglioramento sulla Validation
            status_msg = ""
            if val_loss < (best_val_loss - MIN_DELTA):
                best_val_loss = val_loss
                best_epoch = current_epoch_num
                epochs_without_improvement = 0
                best_model_weights = copy.deepcopy(model.state_dict())
                model.save_pretrained(BEST_MODEL_DIR)
                tokenizer.save_pretrained(BEST_MODEL_DIR)
                status_msg = " -> [NUOVO BEST MODEL SALVATO]"
            else:
                epochs_without_improvement += 1
                status_msg = f" -> (Stale: {epochs_without_improvement}/{PATIENCE})"

            print(
                f"Epoca {current_epoch_num:03d}/{EPOCHS} | "
                f"Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | "
                f"Val Acc: {val_acc:.2%} | Val F1: {val_f1:.4f}{status_msg}"
            )

            # Visualizza e salva le curve ogni 5 epoche
            if current_epoch_num % PLOT_EVERY == 0:
                print(f"--> Aggiornamento curve Training/Validation (Epoca {current_epoch_num})...")
                aggiorna_grafici_curve(history, show_live=True)

            # Controllo Early Stopping
            if epochs_without_improvement >= PATIENCE:
                print(
                    f"\n[EARLY STOPPING] Validation loss ferma per {PATIENCE} epoche "
                    f"consecutive. Stop anticipato all'epoca {current_epoch_num}!"
                )
                training_completed = True

            if current_epoch_num == EPOCHS:
                training_completed = True

            # Salvataggio checkpoint continuo (per non ripartire mai da zero)
            torch.save(
                {
                    "epoch": epoch,
                    "best_epoch": best_epoch,
                    "best_val_loss": best_val_loss,
                    "epochs_without_improvement": epochs_without_improvement,
                    "training_completed": training_completed,
                    "history": history,
                    "best_model_state_dict": best_model_weights,
                    "last_model_state_dict": last_model_weights,
                    "optimizer_state_dict": optimizer.state_dict(),
                    "scheduler_state_dict": scheduler.state_dict(),
                },
                CHECKPOINT_PATH,
            )

            if training_completed:
                break

        # Aggiornamento finale delle curve
        aggiorna_grafici_curve(history, show_live=False)
    else:
        print("\nTraining già completato in precedenza. Salto alla valutazione finale.")

    # --- FASE 4: Valutazione finale sul Test Set usando il BEST MODEL ---
    print(f"\nCaricamento del BEST MODEL (Epoca {best_epoch}, Val Loss: {best_val_loss:.4f}) per il Test Set...")
    model.load_state_dict(best_model_weights)

    test_loss, test_acc, test_f1, y_true_test, y_pred_test = valuta_modello(
        model, test_loader, device, use_bf16=use_bf16
    )

    print(f"\nRisultati finali sul Test Set:")
    print(f"  - Test Loss:     {test_loss:.4f}")
    print(f"  - Test Accuracy: {test_acc:.2%}")
    print(f"  - Test Macro F1: {test_f1:.4f}")
    print("\nReport dettagliato (Precision / Recall / F1):\n")
    print(classification_report(y_true_test, y_pred_test, target_names=["non sarcastico", "sarcastico"]))

    # Stampa e salvataggio della Confusion Matrix
    stampa_e_salva_confusion_matrix(y_true_test, y_pred_test)

    if use_cuda:
        torch.cuda.empty_cache()

    print(f"Modello migliore salvato in: '{BEST_MODEL_DIR}'")
    print(f"Ultimo modello salvato in:   '{LAST_MODEL_DIR}'")
    print(f"Curve di training salvate in: '{CURVES_PLOT_PATH}'")


if __name__ == "__main__":
    build_and_train_model()