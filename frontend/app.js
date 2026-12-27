import { inviaMessaggio, analizzaTesto, inviaPdf } from "./api.js";

const feed = document.querySelector("#feed");
const feedInner = document.querySelector("#feed-inner");
const composer = document.querySelector("#composer");
const messageInput = document.querySelector("#message-input");
const pdfInput = document.querySelector("#pdf-input");
const attachLabel = document.querySelector("#attach-label");
const attachmentPreview = document.querySelector("#attachment-preview");
const attachmentName = document.querySelector("#attachment-name");
const removeAttachmentBtn = document.querySelector("#remove-attachment");
const modeIndicator = document.querySelector("#mode-indicator");
const sendButton = document.querySelector("#send-button");

let fileAllegato = null;
let inCorso = false;

// ---------- utilità ----------

// Crea un elemento assegnando il testo con textContent (evita HTML malevolo)
function crea(tag, testo = "", classe = "") {
  const elemento = document.createElement(tag);
  if (testo) elemento.textContent = testo;
  if (classe) elemento.className = classe;
  return elemento;
}

function testoErrore(error) {
  if (error instanceof TypeError) {
    return "Il backend non risponde: controlla che sia acceso.";
  }
  return error instanceof Error ? error.message : "Errore imprevisto.";
}

function scrollaInFondo() {
  feed.scrollTo({ top: feed.scrollHeight, behavior: "smooth" });
}

function rimuoviWelcome() {
  document.querySelector("#empty-state")?.remove();
}

// ---------- classificazione e rilevamento automatico ----------

function eTestoMultiFrase(testo) {
  const pulito = testo.trim();
  if (!pulito) return false;

  // Più righe non vuote -> analizza come testo completo
  const righe = pulito.split(/\r?\n/).filter((riga) => riga.trim().length > 0);
  if (righe.length > 1) return true;

  // Evita falsi positivi con abbreviazioni italiane, puntini di sospensione e numeri decimali
  const normalizzato = pulito
    .replace(/\b(sig\.ra|p\.es|c\.a)\b\.?/gi, (m) => m.replace(/\./g, ""))
    .replace(/\b(es|ecc|dott|dr|sig|prof|ing|avv|pag|fig|n|vol|cap|art|tel|ca)\./gi, "$1")
    .replace(/\.{2,}/g, "…")
    .replace(/(\d)\.(\d)/g, "$1,$2");

  const frasi = normalizzato
    .split(/[.!?]+["'»”)]*(?:\s+|$)/)
    .map((f) => f.trim())
    .filter((f) => f.length > 0);

  return frasi.length > 1;
}

function ottieniLivelloSarcasmo(percentuale) {
  if (percentuale >= 90) {
    return { etichetta: "Molto sarcastico", classe: "level-very-high" };
  }
  return { etichetta: "Sarcastico", classe: "level-high" };
}

// ---------- creazione riquadro risultato ----------

function creaCardRisultato({ frase, percentuale, parole_spia = [] }) {
  const valoreNumerico = Number(percentuale);
  const percArrotondata = Number.isFinite(valoreNumerico)
    ? Math.max(0, Math.min(100, Math.round(valoreNumerico)))
    : 0;

  const livello = ottieniLivelloSarcasmo(percArrotondata);

  const card = crea("article", "", `result-card ${livello.classe}`);

  // Sopra: etichetta piccola
  const header = crea("div", "", "result-header");
  header.append(crea("span", livello.etichetta, "sarcasm-badge"));
  card.append(header);

  // Centro: frase a sinistra, grafico a torta + percentuale a destra
  const body = crea("div", "", "result-body");
  body.append(crea("p", frase, "result-phrase"));

  const score = crea("div", "", "result-score");
  const pie = crea("div", "", "pie-chart");
  pie.style.setProperty("--percent", `${percArrotondata}%`);
  pie.setAttribute("role", "img");
  pie.setAttribute("aria-label", `${percArrotondata}% sarcasmo`);

  score.append(pie, crea("span", `${percArrotondata}%`, "result-percentage"));
  body.append(score);
  card.append(body);

  // Sotto: parole spia in piccolo
  if (Array.isArray(parole_spia) && parole_spia.length > 0) {
    const footer = crea("div", "", "result-footer");
    footer.append(crea("span", "Parole spia:", "keywords-label"));
    for (const parola of parole_spia) {
      footer.append(crea("span", String(parola), "keyword-chip"));
    }
    card.append(footer);
  }

  return card;
}

// ---------- rendering messaggi nel feed ----------

function aggiungiMessaggioUtente(testo, nomeFile = null) {
  rimuoviWelcome();
  const bubble = crea("div", "", "user-bubble");

  if (nomeFile) {
    bubble.append(crea("div", `📄 ${nomeFile}`, "user-file-tag"));
  }
  if (testo) {
    bubble.append(crea("p", testo));
  }

  feedInner.append(bubble);
  scrollaInFondo();
}

function aggiungiRispostaChat(fraseOriginale, dati) {
  const gruppo = crea("div", "", "bot-group");

  if (dati.response) {
    gruppo.append(crea("p", dati.response, "bot-text"));
  } else if (!dati.sarcastico) {
    gruppo.append(crea("p", "Nessun sarcasmo rilevato.", "bot-text"));
  }

  if (
    dati.sarcastico === true &&
    dati.probabilita !== undefined &&
    dati.probabilita !== null
  ) {
    // NOTA: se /api/chat restituisse probabilita in scala 0-1 (es. 0.85),
    // cambia la riga sotto in: const percentuale = dati.probabilita * 100;
    const percentuale = dati.probabilita;

    gruppo.append(
      creaCardRisultato({
        frase: fraseOriginale,
        percentuale,
        parole_spia: dati.parole_spia || [],
      })
    );
  }

  feedInner.append(gruppo);
  scrollaInFondo();
}

function aggiungiRisultatiMultipli(dati, etichettaOrigine = "") {
  const gruppo = crea("div", "", "bot-group");
  const trovate = Array.isArray(dati.frasi_sarcastiche)
    ? dati.frasi_sarcastiche
    : [];

  const prefisso = etichettaOrigine ? `${etichettaOrigine} — ` : "";
  gruppo.append(
    crea(
      "p",
      `${prefisso}Frasi analizzate: ${dati.frasi_totali}, riportate: ${trovate.length}.`,
      "results-summary"
    )
  );

  if (trovate.length === 0) {
    gruppo.append(
      crea("p", "Nessuna frase supera la soglia del sarcasmo.", "bot-text")
    );
  } else {
    for (const risultato of trovate) {
      gruppo.append(creaCardRisultato(risultato));
    }
  }

  feedInner.append(gruppo);
  scrollaInFondo();
}

function aggiungiErrore(messaggio) {
  feedInner.append(crea("p", `Errore: ${messaggio}`, "error-message"));
  scrollaInFondo();
}

// ---------- stato barra di inserimento ----------

function aggiornaStatoBarra() {
  const testo = messageInput.value.trim();
  const haTesto = testo.length > 0;
  const haPdf = fileAllegato !== null;

  sendButton.disabled = inCorso || (!haTesto && !haPdf);
  attachLabel.classList.toggle("disabled", inCorso);
  pdfInput.disabled = inCorso;

  const modalitaTesto = eTestoMultiFrase(testo) ? "Analizza testo" : "Chat";
  if (haPdf && haTesto) {
    modeIndicator.textContent = `Modalità: PDF + ${modalitaTesto}`;
  } else if (haPdf) {
    modeIndicator.textContent = "Modalità: Analizza PDF";
  } else {
    modeIndicator.textContent = `Modalità: ${modalitaTesto}`;
  }
}

function adattaAltezzaTextarea() {
  messageInput.style.height = "auto";
  messageInput.style.height = `${Math.min(messageInput.scrollHeight, 180)}px`;
}

function rimuoviPdf() {
  fileAllegato = null;
  pdfInput.value = "";
  attachmentPreview.hidden = true;
  attachmentName.textContent = "";
  aggiornaStatoBarra();
}

// ---------- eventi ----------

messageInput.addEventListener("input", () => {
  adattaAltezzaTextarea();
  aggiornaStatoBarra();
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!sendButton.disabled) {
      composer.requestSubmit();
    }
  }
});

pdfInput.addEventListener("change", () => {
  const file = pdfInput.files[0];
  if (!file) return;

  const ePdf =
    file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
  if (!ePdf) {
    rimuoviWelcome();
    aggiungiErrore("Seleziona un file PDF valido.");
    rimuoviPdf();
    return;
  }

  fileAllegato = file;
  attachmentName.textContent = file.name;
  attachmentPreview.hidden = false;
  aggiornaStatoBarra();
});

removeAttachmentBtn.addEventListener("click", rimuoviPdf);

composer.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (inCorso) return;

  const testo = messageInput.value.trim();
  const pdf = fileAllegato;
  if (!testo && !pdf) return;

  aggiungiMessaggioUtente(testo, pdf ? pdf.name : null);

  messageInput.value = "";
  adattaAltezzaTextarea();
  rimuoviPdf();

  inCorso = true;
  aggiornaStatoBarra();

  const loading = crea("p", "Analisi in corso...", "loading-bubble");
  feedInner.append(loading);
  scrollaInFondo();

  try {
    if (pdf) {
      const datiPdf = await inviaPdf(pdf);
      loading.remove();
      aggiungiRisultatiMultipli(
        datiPdf,
        datiPdf.nome_file ? `PDF: ${datiPdf.nome_file}` : `PDF: ${pdf.name}`
      );
    }

    if (testo) {
      if (!feedInner.contains(loading) && pdf) {
        feedInner.append(loading);
        scrollaInFondo();
      }
      if (eTestoMultiFrase(testo)) {
        const datiTesto = await analizzaTesto(testo);
        loading.remove();
        aggiungiRisultatiMultipli(datiTesto, "Testo incollato");
      } else {
        const datiChat = await inviaMessaggio(testo);
        loading.remove();
        aggiungiRispostaChat(testo, datiChat);
      }
    }
  } catch (error) {
    loading.remove();
    aggiungiErrore(testoErrore(error));
  } finally {
    loading.remove();
    inCorso = false;
    aggiornaStatoBarra();
    messageInput.focus();
  }
});

// Stato iniziale
aggiornaStatoBarra();
