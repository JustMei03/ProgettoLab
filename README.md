# Rilevatore di sarcasmo

Frontend in HTML e JavaScript puro collegato a un backend Python/FastAPI.
Il backend usa un modello TF-IDF + regressione logistica addestrato su
IronITA 2018 per dire se una frase è sarcastica. Può analizzare un messaggio
della chat oppure un PDF intero, frase per frase.

## Struttura

```text
ProgettoLab/
├── backend/
│   ├── main.py            # API: /health, /api/chat, /api/pdf
│   ├── train.py           # addestra il modello e lo salva in backend/models/
│   ├── calculator.py      # percentuale di sarcasmo e parole spia di una frase
│   ├── pipeline.py        # PDF -> testo -> frasi -> filtro con la soglia
│   └── requirements.txt
├── data/ironita/          # dataset IronITA 2018 (train e test)
└── frontend/
    ├── index.html         # pagina
    ├── api.js             # collegamento con il backend (fetch)
    └── app.js             # gestione della chat
```

## Avvio

Apri un terminale dalla cartella `ProgettoLab`.

Nel terminale, crea e attiva un ambiente Python, installa le dipendenze e avvia
il backend:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/train.py
python -m uvicorn main:app --reload --app-dir backend --port 8000
```

Su Windows, attiva l'ambiente con:

```powershell
.venv\Scripts\Activate.ps1
```

`train.py` va lanciato una volta sola (il modello non è su git), poi solo se
cambiate il dataset o i parametri.

Lascia il backend in esecuzione e apri http://localhost:8000 nel browser.
La stessa app serve sia la pagina sia l'API; per controllare il backend,
visita http://localhost:8000/health.

## Connessione frontend ↔ backend

- `GET /health` → `{"status": "ok"}`
- `POST /api/chat` con `{"message": "...", "context": "..." | null}`
  → `{"response": "...", "sarcastico": true | false, "probabilita": 0.0-1.0, "parole_spia": ["..."]}`
- `POST /api/pdf` con un file PDF (form-data, campo `file`)
  → `{"frasi_totali": 12, "frasi_sarcastiche": [{"frase", "percentuale", "parole_spia"}], "nome_file", "soglia"}`

`context` è il messaggio a cui l'utente risponde (facoltativo, per ora il
backend non lo usa). Se il modello non è stato addestrato le API rispondono
con errore 503.
