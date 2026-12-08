import io

from fastapi.testclient import TestClient

from conftest import serve_modello
from main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["soglia"] == 77.0


@serve_modello
def test_frase_sarcastica_e_neutra():
    from modello.calculator import percentuale_sarcasmo
    sarcastica = percentuale_sarcasmo("Bravissimi, complimenti davvero per l'ennesimo ritardo del treno!")
    neutra = percentuale_sarcasmo("Il treno per Milano parte alle otto dal binario tre.")
    assert sarcastica > neutra


@serve_modello
def test_chat_risponde():
    r = client.post("/api/chat", json={"message": "Certo, come no. Ci crediamo tutti"})
    assert r.status_code == 200
    dati = r.json()
    assert 0 <= dati["probabilita"] <= 1
    assert isinstance(dati["sarcastico"], bool)
    assert dati["response"]


@serve_modello
def test_chat_messaggio_vuoto():
    r = client.post("/api/chat", json={"message": "   "})
    assert r.status_code == 200
    assert r.json()["sarcastico"] is None


@serve_modello
def test_chat_parole_spia_pulite():
    r = client.post("/api/chat", json={"message": "Bravissimi, complimenti davvero per il ritardo!"})
    for parola in r.json()["parole_spia"]:
        # niente punteggiatura attaccata, solo parole
        assert all(p.isalpha() for p in parola.split())


@serve_modello
def test_testo_lungo():
    testo = ("Bravissimi, complimenti davvero per l'ennesimo ritardo del treno! "
             "Il treno per Milano parte alle otto dal binario tre. Ok.")
    r = client.post("/api/testo", json={"testo": testo})
    assert r.status_code == 200
    dati = r.json()
    assert dati["frasi_totali"] == 2  # "Ok." è troppo corta e viene saltata
    assert [f["frase"] for f in dati["frasi_sarcastiche"]] == [
        "Bravissimi, complimenti davvero per l'ennesimo ritardo del treno!"
    ]


@serve_modello
def test_testo_vuoto():
    r = client.post("/api/testo", json={"testo": ""})
    assert r.status_code == 200
    assert r.json()["frasi_totali"] == 0


def test_modello_non_pronto(monkeypatch):
    # finché il modello si carica, gli endpoint rispondono 503 e non si bloccano
    import api.dipendenze
    monkeypatch.setattr(api.dipendenze, "stato_modello", lambda: "in caricamento")
    r = client.post("/api/chat", json={"message": "ciao a tutti quanti"})
    assert r.status_code == 503
    assert "caricando" in r.json()["detail"]


def test_chat_messaggio_troppo_lungo():
    r = client.post("/api/chat", json={"message": "a" * 5000})
    assert r.status_code == 422


@serve_modello
def test_pdf_rifiuta_altri_file():
    r = client.post("/api/pdf", files={"file": ("note.txt", b"ciao", "text/plain")})
    assert r.status_code == 400


@serve_modello
def test_pdf_rovinato():
    r = client.post("/api/pdf", files={"file": ("rotto.pdf", b"non sono un pdf", "application/pdf")})
    assert r.status_code == 422


@serve_modello
def test_pdf_valido():
    r = client.post("/api/pdf", files={"file": ("prova.pdf", io.BytesIO(crea_pdf()), "application/pdf")})
    assert r.status_code == 200
    dati = r.json()
    assert dati["nome_file"] == "prova.pdf"
    assert dati["frasi_totali"] == 3
    for frase in dati["frasi_sarcastiche"]:
        assert frase["percentuale"] >= dati["soglia"]


def crea_pdf():
    """Crea al volo un PDF minimo con tre frasi, per non dover tenere file di prova."""
    righe = [
        "Certo, come no. Il governo abbassa le tasse e io sono il papa.",
        "Il documento contiene i dati del secondo trimestre.",
    ]
    testo = "BT /F1 11 Tf 40 780 Td 14 TL " + " ".join(f"({r}) '" for r in righe) + " ET"
    oggetti = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(testo)} >>\nstream\n{testo}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = b"%PDF-1.4\n"
    posizioni = []
    for i, ogg in enumerate(oggetti, 1):
        posizioni.append(len(pdf))
        pdf += f"{i} 0 obj\n{ogg}\nendobj\n".encode("latin-1")
    xref = len(pdf)
    pdf += f"xref\n0 {len(oggetti) + 1}\n0000000000 65535 f \n".encode()
    pdf += b"".join(f"{p:010d} 00000 n \n".encode() for p in posizioni)
    pdf += f"trailer\n<< /Size {len(oggetti) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return pdf
