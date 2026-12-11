document.getElementById("analyzeBtn").addEventListener("click", async () => {
    const text = document.getElementById("textInput").value.trim();
    const statusDiv = document.getElementById("status");
    const resultsDiv = document.getElementById("results");

    if (!text) {
        statusDiv.textContent = "Inserisci prima un testo da analizzare.";
        return;
    }

    statusDiv.textContent = "Analisi in corso...";
    resultsDiv.innerHTML = "";

    try {
        const data = await analyzeTextAPI(text);
        statusDiv.textContent = "";

        const percentuale = (data.probabilita * 100).toFixed(1);
        const card = document.createElement("div");
        card.className = `card ${data.sarcastico ? "sarcastico" : "normale"}`;

        const triggers = data.parole_spia && data.parole_spia.length > 0
            ? `<br><small>Parole spia: <b>${data.parole_spia.join(", ")}</b></small>`
            : "";

        card.innerHTML = `
            <div><strong>${data.response}</strong></div>
            <div style="margin-top: 6px;">
                Probabilità calcolata: <span class="badge">${percentuale}%</span>
                ${triggers}
            </div>
        `;
        resultsDiv.appendChild(card);
    } catch (err) {
        statusDiv.textContent = `Errore: ${err.message}`;
    }
});