import { inviaMessaggio, analizzaTesto, inviaPdf } from "./api.js";

// ---------- schede (chat / testo / pdf) ----------

const schede = document.querySelectorAll(".mode-button");

schede.forEach((scheda) => {
  scheda.addEventListener("click", () => {
    // si vede solo la sezione della scheda cliccata
    schede.forEach((altra) => {
      const attiva = altra === scheda;
      altra.classList.toggle("active", attiva);
      altra.setAttribute("aria-selected", attiva);
      document.querySelector(`#${altra.dataset.mode}-section`).hidden = !attiva;
    });
  });
});

function testoErrore(error) {
  // fetch lancia un TypeError quando il backend è spento
  if (error instanceof TypeError) return "Il backend non risponde: controlla che sia acceso.";
  return error instanceof Error ? error.message : "Errore imprevisto.";
}

// ---------- chat ----------

const chat = document.querySelector("#chat");
const form = document.querySelector("#composer");
const input = document.querySelector("#message");
const sendButton = document.querySelector("#send");

const PREFISSI = { user: "Tu", bot: "Bot", error: "Errore" };

function addMessage(role, text) {
  document.querySelector("#empty-state")?.remove();
  const message = document.createElement("p");
  message.className = `message ${role}-message`;
  message.textContent = `${PREFISSI[role]}: ${text}`;
  chat.append(message);
  chat.scrollTop = chat.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || sendButton.disabled) return;

  addMessage("user", message);
  input.value = "";
  sendButton.disabled = true;

  try {
    const data = await inviaMessaggio(message);
    addMessage("bot", data.response);
  } catch (error) {
    addMessage("error", testoErrore(error));
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
});

// ---------- analisi di testo e pdf ----------

// crea un elemento con dentro del testo (textContent, così l'HTML
// eventualmente presente nel testo dell'utente non viene eseguito)
function crea(tag, testo, classe = "") {
  const elemento = document.createElement(tag);
  elemento.textContent = testo;
  elemento.className = classe;
  return elemento;
}

function mostraRisultati(contenitore, dati) {
  const trovate = dati.frasi_sarcastiche;
  contenitore.replaceChildren(
    crea("p", `Frasi analizzate: ${dati.frasi_totali}, sarcastiche: ${trovate.length}.`)
  );

  if (trovate.length === 0) {
    contenitore.append(crea("p", "Nessuna frase supera la soglia del sarcasmo."));
    return;
  }

  for (const risultato of trovate) {
    const card = crea("div", "", "result-card");
    card.append(
      crea("h3", risultato.frase),
      crea("p", `${Math.round(risultato.percentuale)}%`, "result-percentage")
    );
    if (risultato.parole_spia.length > 0) {
      card.append(crea("p", `Parole spia: ${risultato.parole_spia.join(", ")}`));
    }
    contenitore.append(card);
  }
}

// testo e pdf funzionano allo stesso modo, cambia solo la chiamata al backend
async function analizza(pulsante, contenitore, chiamata) {
  if (pulsante.disabled) return;
  pulsante.disabled = true;
  contenitore.replaceChildren(crea("p", "Analisi in corso..."));
  try {
    mostraRisultati(contenitore, await chiamata());
  } catch (error) {
    contenitore.replaceChildren(crea("p", `Errore: ${testoErrore(error)}`, "error-message"));
  } finally {
    pulsante.disabled = false;
  }
}

document.querySelector("#text-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const testo = document.querySelector("#text-input").value.trim();
  const contenitore = document.querySelector("#text-results");
  if (!testo) {
    contenitore.replaceChildren(crea("p", "Scrivi prima un testo da analizzare."));
    return;
  }
  analizza(document.querySelector("#analyze-text"), contenitore, () => analizzaTesto(testo));
});

document.querySelector("#pdf-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const file = document.querySelector("#pdf-input").files[0];
  if (!file) return;
  analizza(
    document.querySelector("#analyze-pdf"),
    document.querySelector("#pdf-results"),
    () => inviaPdf(file)
  );
});
