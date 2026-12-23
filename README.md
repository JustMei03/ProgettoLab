# Rilevatore di sarcasmo

Frontend in HTML e JavaScript puro collegato a un backend Python/FastAPI.
Il backend usa un modello BERT italiano già pronto,
[aequa-tech/irony-it](https://huggingface.co/aequa-tech/irony-it) (AlBERTo
specializzato sull'ironia, licenza Apache 2.0), per dire se una frase è
sarcastica. Non addestriamo niente: il modello si scarica da Hugging Face e si
usa così com'è. Può analizzare un messaggio della chat oppure un PDF intero,
frase per frase.

Progetto per il corso di Laboratorio di interfacce linguistiche, di Stefan,
Elisa Beltrame e Ayesha.

## Struttura

```text
ProgettoLab/
├── backend/
│   ├── main.py              # crea l'app e collega le API e il frontend
│   ├── config.py            # nome del modello, soglia, limiti
│   ├── api/
│   │   ├── schemi.py        # formato di richieste e risposte
│   │   ├── dipendenze.py    # controllo "modello pronto" comune agli endpoint
│   │   ├── stato.py         # GET /health
│   │   ├── chat.py          # POST /api/chat
│   │   ├── testo.py         # POST /api/testo
│   │   └── pdf.py           # POST /api/pdf
│   ├── modello/
│   │   ├── scarica.py       # scarica il modello in modello_bert/ (la prima volta)
│   │   └── calculator.py    # carica il modello, percentuale di sarcasmo e parole spia
│   ├── modello_bert/        # il modello scaricato (~750 MB, non su git)
│   ├── analisi/
│   │   ├── frasi.py         # divisione del testo in frasi
│   │   ├── pdf.py           # estrazione del testo dai PDF
│   │   ├── pipeline.py      # testo -> frasi -> modello -> filtro soglia
│   │   └── risposte.py      # frasi che il bot scrive in chat
│   ├── tests/               # test con pytest
│   ├── requirements.txt
│   └── requirements-dev.txt # in più: pytest e httpx per i test
├── data/ironita/            # dataset IronITA 2018, per riferimento
└── frontend/
    ├── index.html           # pagina con le tre schede: chat, testo, PDF
    ├── style.css            # grafica
    ├── api.js               # collegamento con il backend (fetch)
    └── app.js               # schede, chat e risultati di testo e PDF
```

## Avvio

Apri un terminale dalla cartella `ProgettoLab`.

Nel terminale, crea e attiva un ambiente Python, installa le dipendenze e
avvia il backend:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r backend/requirements.txt
python -m uvicorn main:app --reload --app-dir backend --port 8000
```

La prima riga di `pip` installa PyTorch nella versione solo CPU, molto più
leggera di quella con la scheda video (che qui non serve).

Su Windows, attiva l'ambiente con:

```powershell
.venv\Scripts\Activate.ps1
```

La prima volta che avviate il server il modello viene scaricato da solo in
`backend/modello_bert/` (circa 750 MB, serve internet); dalle volte dopo si
carica da lì in pochi secondi, anche offline. Se volete scaricarlo prima,
per esempio a casa prima dell'esame:

```bash
python backend/modello/scarica.py
```

Il modello non è su git perché GitHub non accetta file così grandi. Finché non è pronto, `/health` risponde
`"modello": "in caricamento"` e la chat risponde con un errore 503.

Lascia il backend in esecuzione e apri http://localhost:8000 nel browser.
La stessa app serve sia la pagina sia l'API; per controllare il backend,
visita http://localhost:8000/health. Su http://localhost:8000/docs FastAPI
mostra tutte le API e permette di provarle.

## Test

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

I test che usano il modello vengono saltati se non è ancora stato scaricato.

## Connessione frontend ↔ backend

- `GET /health` → `{"status": "ok", "modello": "pronto" | "in caricamento" | "errore", "soglia": 77.0}`
- `POST /api/chat` con `{"message": "...", "context": "..." | null}`
  → `{"response": "...", "sarcastico": true | false, "probabilita": 0.0-1.0, "parole_spia": ["..."]}`
- `POST /api/testo` con `{"testo": "..."}` (testo lungo incollato)
  → `{"frasi_totali", "frasi_sarcastiche": [...], "soglia"}`, come il PDF
- `POST /api/pdf` con un file PDF (form-data, campo `file`)
  → `{"nome_file", "frasi_totali", "frasi_sarcastiche": [{"frase", "percentuale", "sarcastica", "parole_spia"}], "soglia"}`

Le chiamate partono tutte da `frontend/api.js` (`statoBackend()`,
`inviaMessaggio()`, `analizzaTesto()` e `inviaPdf()`); `app.js` le usa per le
tre schede della pagina.

`context` è il messaggio a cui l'utente risponde (facoltativo). Il backend lo
usa solo se in `config.py` mettete `USA_CONTESTO = True`.

Errori: 400 file non PDF, 413 PDF troppo grande, 422 PDF illeggibile o
messaggio troppo lungo, 503 modello ancora in caricamento (o non scaricabile). Il motivo è sempre nel
campo `detail` della risposta.

Limiti (in `config.py`): messaggi fino a 2000 caratteri, testi
incollati fino a 50000, PDF fino a 10 MB e
50 pagine. I PDF scansionati (solo immagini) non sono supportati.

## Risultati e limiti del modello

Misurati sul test ufficiale di IronITA 2018 (872 tweet):

| Compito | Soglia | F1 macro |
|---|---|---|
| Ironia (quello per cui è nato il modello) | 50% | 0.79 |
| Sarcasmo (quello che facciamo noi) | 77% | 0.68 |

- Il modello riconosce l'ironia in generale. Per avvicinarci al sarcasmo
  teniamo solo i casi più netti, alzando la soglia al 77% (in `config.py`).
- La soglia è stata scelta guardando questo stesso test, quindi lo 0.68 è un
  po' ottimistico rispetto a frasi nuove.
- È allenato su tweet italiani: va meglio su frasi brevi e temi da social
  (politica, attualità) che su testi lunghi o formali.
- Sbaglia spesso sul sarcasmo quotidiano. Per esempio «Che bello, piove proprio
  il giorno della gita. Adoro.» prende solo il 18%.
