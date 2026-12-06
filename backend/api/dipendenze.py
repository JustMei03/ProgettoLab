"""Controlli comuni a più endpoint."""

from fastapi import HTTPException

from modello.calculator import modello_pronto


def richiedi_modello():
    """Da usare con Depends(): se il modello non c'è ferma la richiesta.

    503 vuol dire "il servizio c'è ma non è ancora pronto", che è proprio il
    caso di quando qualcuno avvia il server senza aver addestrato il modello.
    """
    if not modello_pronto():
        raise HTTPException(
            status_code=503,
            detail="Modello non trovato. Prima addestralo con: python backend/addestra.py",
        )
