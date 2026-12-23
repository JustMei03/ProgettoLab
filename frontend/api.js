// Collegamento con il backend: tutte le chiamate HTTP passano da qui.

// Se la pagina è servita dal backend (localhost:8000) basta l'URL relativo,
// altrimenti (es. Live Server) si punta al backend su :8000.
const API_BASE = location.port === "8000" ? "" : "http://localhost:8000";

async function chiama(percorso, opzioni = {}) {
  const risposta = await fetch(API_BASE + percorso, opzioni);
  const dati = await risposta.json().catch(() => ({}));
  if (!risposta.ok) {
    // il backend mette il motivo dell'errore in "detail"
    // (per gli errori 422 di FastAPI è una lista in inglese, prendiamo il primo)
    let dettaglio = dati.detail;
    if (Array.isArray(dettaglio)) {
      const primo = dettaglio[0];
      dettaglio = primo?.type === "string_too_long"
        ? `Testo troppo lungo: massimo ${primo.ctx.max_length} caratteri.`
        : primo?.msg;
    }
    throw new Error(dettaglio || `Errore del backend (${risposta.status})`);
  }
  return dati;
}

// GET /health → { status: "ok", modello: "pronto" | "in caricamento" | "errore", soglia }
export function statoBackend() {
  return chiama("/health");
}

// POST /api/chat → { response, sarcastico, probabilita, parole_spia }
export function inviaMessaggio(message, context = null) {
  return chiama("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, context }),
  });
}

// POST /api/testo → { frasi_totali, frasi_sarcastiche: [...], soglia }
// per un testo lungo incollato: lo divide in frasi come il PDF
export function analizzaTesto(testo) {
  return chiama("/api/testo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ testo }),
  });
}

// POST /api/pdf → { nome_file, frasi_totali, frasi_sarcastiche: [...], soglia }
// file = l'oggetto File preso da un <input type="file">
export function inviaPdf(file) {
  const form = new FormData();
  form.append("file", file);
  // niente Content-Type qui: con FormData lo imposta il browser da solo
  return chiama("/api/pdf", { method: "POST", body: form });
}
