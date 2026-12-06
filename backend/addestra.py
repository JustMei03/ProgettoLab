"""Lancia l'addestramento del modello.

Dalla cartella del progetto:
    python backend/addestra.py

Sta qui fuori dalle cartelle solo per comodità: lanciato da qui, Python
trova sia config.py sia il pacchetto modello/.
"""

from modello.train import build_and_train_model

if __name__ == "__main__":
    build_and_train_model()
