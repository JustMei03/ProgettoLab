from analisi.frasi import dividi_in_frasi
from modello.pulizia import pulisci_testo


def test_divide_sulla_punteggiatura():
    testo = "Oggi piove tantissimo. Che bella giornata! Usciamo lo stesso?"
    assert dividi_in_frasi(testo) == [
        "Oggi piove tantissimo.",
        "Che bella giornata!",
        "Usciamo lo stesso?",
    ]


def test_non_spezza_sulle_abbreviazioni():
    testo = "Ho comprato pane, latte ecc. per tutta la settimana. Poi sono tornato a casa."
    frasi = dividi_in_frasi(testo)
    assert len(frasi) == 2
    assert frasi[0].startswith("Ho comprato")


def test_non_spezza_sulle_iniziali():
    testo = "Ne ha parlato il prof. M. Rossi durante la lezione di ieri."
    assert len(dividi_in_frasi(testo)) == 1


def test_unisce_le_righe_del_pdf():
    testo = "Questa frase va a\ncapo a metà come nei PDF. E questa è un'al-\ntra frase intera."
    frasi = dividi_in_frasi(testo)
    assert frasi[0] == "Questa frase va a capo a metà come nei PDF."
    assert "un'altra" in frasi[1]


def test_salta_le_frasi_troppo_corte():
    # "Capitolo 1." ha solo due parole, è un titolo
    assert dividi_in_frasi("Capitolo 1. Qui comincia il racconto vero.") == [
        "Qui comincia il racconto vero."
    ]


def test_pulizia_link_e_menzioni():
    pulito = pulisci_testo("Guarda   @mario https://esempio.it  che roba")
    assert pulito == "Guarda MENZIONE URL che roba"
