"""Impostazioni comuni dei test.

Si lanciano dalla cartella del progetto con:
    python -m pytest backend/tests
"""

import sys
from pathlib import Path

import pytest

# aggiungiamo backend/ al path, cosi i test possono fare "import config",
# "from modello..." ecc. come fa main.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from huggingface_hub import try_to_load_from_cache  # noqa: E402

from config import NOME_MODELLO  # noqa: E402

# i test che usano il modello vengono saltati se non è ancora stato scaricato
# (basta avviare il server una volta con internet)
_scaricato = isinstance(try_to_load_from_cache(NOME_MODELLO, "config.json"), str)
serve_modello = pytest.mark.skipif(not _scaricato, reason="modello non ancora scaricato")


@pytest.fixture(scope="session", autouse=True)
def modello_caricato():
    # carichiamo il modello prima dei test, invece che in sottofondo
    if _scaricato:
        from modello.calculator import carica_modello
        carica_modello()
