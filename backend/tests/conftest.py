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

from modello.calculator import modello_pronto  # noqa: E402

# i test che usano il modello vengono saltati se non è stato addestrato
serve_modello = pytest.mark.skipif(
    not modello_pronto(), reason="modello non addestrato (python backend/addestra.py)"
)
