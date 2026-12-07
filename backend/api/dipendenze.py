"""Controlli comuni a più endpoint."""

from fastapi import HTTPException

from modello.calculator import errore_modello, stato_modello


def richiedi_modello():
    """Da usare con Depends(): se il modello non è pronto ferma la richiesta.

    503 vuol dire "il servizio c'è ma non è ancora pronto": succede appena
    acceso il server, mentre il modello si scarica o si carica.
    """
    stato = stato_modello()
    if stato == "errore":
        raise HTTPException(status_code=503, detail=errore_modello())
    if stato == "in caricamento":
        raise HTTPException(
            status_code=503,
            detail="Il modello si sta ancora caricando, riprova tra poco.",
        )
