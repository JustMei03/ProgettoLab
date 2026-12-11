// Collegamento con il backend: tutte le chiamate HTTP passano da qui.

// Se la pagina è servita dal backend (localhost:8000) basta l'URL relativo,
// altrimenti (es. Live Server) si punta al backend su :8000.
async function analyzeTextAPI(text) {
    const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: text })
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Errore HTTP ${response.status}`);
    }

    return await response.json();
}