# Rilevatore di sarcasmo

Frontend in HTML e JavaScript puro collegato a un backend Python/FastAPI.
Il backend usa un modello TF-IDF + regressione logistica addestrato su
IronITA 2018 per dire se una frase è sarcastica. Può analizzare un messaggio
della chat oppure un PDF intero, frase per frase.

## Struttura

```text
ProgettoLab/
├── backend/
│   ├── main.py              # crea l'app e collega le API e il frontend
│   ├── config.py            # percorsi, soglia di default, limiti
│   ├── addestra.py          # lancia l'addestramento del modello
│   ├── api/
│   │   ├── schemi.py        # formato di richieste e risposte
│   │   ├── dipendenze.py    # controllo "modello pronto" comune agli endpoint
│   │   ├── stato.py         # GET /health
│   │   ├── chat.py          # POST /api/chat
│   │   └── pdf.py           # POST /api/pdf
│   ├── modello/
│   │   ├── pulizia.py       # pulizia del testo (uguale per training e uso)
│   │   ├── dataset.py       # lettura di IronITA
│   │   ├── train.py         # addestramento, scelta della soglia, salvataggio
│   │   └── calculator.py    # percentuale di sarcasmo e parole spia
│   ├── analisi/
│   │   ├── frasi.py         # divisione del testo in frasi
│   │   ├── pdf.py           # estrazione del testo dai PDF
│   │   ├── pipeline.py      # testo -> frasi -> modello -> filtro soglia
│   │   └── risposte.py      # frasi che il bot scrive in chat
│   ├── tests/               # test con pytest
│   ├── models/              # modello addestrato (creato da addestra.py, non su git)
│   ├── requirements.txt
│   └── requirements-dev.txt # in più: pytest e httpx per i test
├── data/ironita/            # dataset IronITA 2018 (train e test)
└── frontend/
    ├── index.html           # pagina
    ├── api.js               # collegamento con il backend (fetch)
    └── app.js               # gestione della chat
```

## Avvio

Apri un terminale dalla cartella `ProgettoLab`.

Nel terminale, crea e attiva un ambiente Python, installa le dipendenze,
addestra il modello e avvia il backend:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/addestra.py
python -m uvicorn main:app --reload --app-dir backend --port 8000
```

Su Windows, attiva l'ambiente con:

```powershell
.venv\Scripts\Activate.ps1
```

`addestra.py` va lanciato una volta sola (il modello non è su git), poi solo
se cambiate il dataset o i parametri. Stampa le metriche sul test di IronITA
e sceglie da solo la soglia migliore, che salva insieme al modello.

Lascia il backend in esecuzione e apri http://localhost:8000 nel browser.
La stessa app serve sia la pagina sia l'API; per controllare il backend,
visita http://localhost:8000/health. Su http://localhost:8000/docs FastAPI
mostra tutte le API e permette di provarle.

## Test

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

I test che usano il modello vengono saltati se non è stato addestrato.

## Connessione frontend ↔ backend

- `GET /health` → `{"status": "ok", "modello": "pronto" | "non addestrato", "soglia": 60.0}`
- `POST /api/chat` con `{"message": "...", "context": "..." | null}`
  → `{"response": "...", "sarcastico": true | false, "probabilita": 0.0-1.0, "parole_spia": ["..."]}`
- `POST /api/pdf` con un file PDF (form-data, campo `file`)
  → `{"nome_file", "frasi_totali", "frasi_sarcastiche": [{"frase", "percentuale", "sarcastica", "parole_spia"}], "soglia"}`

In `frontend/api.js` ci sono già le funzioni `statoBackend()`,
`inviaMessaggio()` e `inviaPdf()`.

`context` è il messaggio a cui l'utente risponde (facoltativo). Il backend lo
usa solo se in `config.py` mettete `USA_CONTESTO = True`.

Errori: 400 file non PDF, 413 PDF troppo grande, 422 PDF illeggibile o
messaggio troppo lungo, 503 modello non addestrato. Il motivo è sempre nel
campo `detail` della risposta.

Limiti (in `config.py`): messaggi fino a 2000 caratteri, PDF fino a 10 MB e
50 pagine. I PDF scansionati (solo immagini) non sono supportati.
