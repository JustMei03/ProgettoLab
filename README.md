# Sarcasm Detector

Progetto per il corso di Laboratorio di interfacce linguistiche.
Gruppo: Stefan, Elisa Beltrame, Ayesha.

È un chatbot che dice se una frase in italiano è sarcastica. Si può scrivere
un messaggio, incollare un testo più lungo o caricare un PDF: in questi ultimi
due casi il testo viene diviso in frasi e si vedono solo quelle sarcastiche.

## Come funziona

1. La pagina manda la frase al backend (Python, con FastAPI).
2. Un modello BERT calcola quanto la frase è ironica, da 0 a 100%.
3. Se arriva almeno al 77% la consideriamo sarcastica.
4. Per trovare le "parole spia" togliamo una parola alla volta e guardiamo
   quanto scende la percentuale: se scende tanto, quella parola contava.

Il modello è [aequa-tech/irony-it](https://huggingface.co/aequa-tech/irony-it),
cioè AlBERTo (un BERT per i tweet italiani) già addestrato sull'ironia.
Non l'abbiamo addestrato noi.

## Come si avvia

Dalla cartella `ProgettoLab`, su Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r backend/requirements.txt
python -m uvicorn main:app --app-dir backend --port 8000
```

Su Mac e Linux cambiano solo le prime due righe:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Poi si apre http://localhost:8000.

Al primo avvio il programma scarica il modello (circa 750 MB), quindi serve
internet e bisogna aspettare un po'. Dopo funziona anche offline.

## Cartelle

- `frontend/`: la pagina web
- `backend/api/`: gli indirizzi a cui la pagina manda le richieste
- `backend/modello/`: scarica il modello e calcola percentuale e parole spia
- `backend/analisi/`: divide il testo in frasi, legge i PDF, scrive le risposte
- `backend/config.py`: soglia e limiti
- `backend/tests/`: i test
- `allenamento/`: i nostri esperimenti, non servono per usare il sito
- `data/ironita/`: i tweet di IronITA 2018

## API

| Indirizzo | Cosa riceve | Cosa restituisce |
|---|---|---|
| `GET /health` | niente | se il modello è pronto |
| `POST /api/chat` | `message` | risposta, probabilità (da 0 a 1), parole spia |
| `POST /api/testo` | `testo` | le frasi sarcastiche |
| `POST /api/pdf` | `file` | le frasi sarcastiche |

Con il backend acceso si possono provare da http://localhost:8000/docs.

Limiti: 2000 caratteri per un messaggio, 50000 per un testo, 10 MB e 50 pagine
per un PDF. I PDF scansionati non funzionano, perché sono solo immagini.

## Risultati

Sul test di IronITA 2018 (872 tweet):

| | Soglia | F1 macro |
|---|---|---|
| Ironia | 50% | 0.79 |
| Sarcasmo | 77% | 0.68 |

La soglia del 77% l'avevamo scelta guardando il test, che non è il modo giusto.
L'abbiamo quindi cercata di nuovo usando solo il train: viene 76% e il
risultato sul test è praticamente uguale, perciò abbiamo tenuto 77%.

Problemi che conosciamo:

- il modello riconosce l'ironia in generale, non proprio il sarcasmo;
- sbaglia spesso sulle frasi di tutti i giorni: «Che bello, piove proprio il
  giorno della gita. Adoro.» prende solo 18%;
- conosce soprattutto i tweet, quindi sui testi formali va peggio;
- è stato addestrato anche su dati di IronITA, quindi su frasi nuove potrebbe
  andare un po' peggio di così.

## Allenamento

```bash
pip install -r allenamento/requirements.txt
python allenamento/soglia.py
python allenamento/train.py
```

`soglia.py` prova le soglie dal 50% al 95% e salva i risultati in
`soglia_risultati.csv`.

`train.py`, scritto da Elisa, addestra un BERT italiano direttamente sul
sarcasmo. È un esperimento e il sito non usa il modello che ne esce. Conviene
lanciarlo con una scheda video NVIDIA.

`calculator.py`, sempre di Elisa, carica il modello uscito da `train.py` e calcola
percentuale e parole spia di una frase.

## Test

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```
