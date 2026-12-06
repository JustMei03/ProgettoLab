"""Le frasi che il bot scrive in chat, in base al risultato del modello."""

import random

MOLTO_SARCASTICO = [
    "Qui il sarcasmo si taglia col coltello.",
    "Ok, questo è sarcasmo puro.",
    "Non ho dubbi: è sarcastico.",
]
SARCASTICO = [
    "Secondo me è sarcastico.",
    "Mi sa che lo dici con sarcasmo.",
    "Sento una punta di sarcasmo.",
]
DUBBIO = [
    "Non sono sicuro, potrebbe esserci un po' di sarcasmo.",
    "Sono indeciso: forse sarcastico, forse no.",
]
SERIO = [
    "Non mi sembra sarcastico.",
    "Lo prendo alla lettera, non ci vedo sarcasmo.",
    "Mi sembra detto sul serio.",
]


def risposta_bot(percentuale, soglia, parole_spia):
    """Sceglie una frase a caso dal gruppo giusto e aggiunge i dettagli."""
    if percentuale >= soglia + 15:
        frase = random.choice(MOLTO_SARCASTICO)
    elif percentuale >= soglia:
        frase = random.choice(SARCASTICO)
    elif percentuale >= soglia - 5:
        # appena sotto la soglia: meglio dire che non siamo sicuri
        frase = random.choice(DUBBIO)
    else:
        frase = random.choice(SERIO)

    testo = f"{frase} ({percentuale:.0f}%)"
    # le parole spia le mostriamo solo se pensiamo che sia sarcastico
    if percentuale >= soglia and parole_spia:
        testo += "\nMi ha fatto pensare: " + ", ".join(parole_spia)
    return testo
