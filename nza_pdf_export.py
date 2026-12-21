"""PDF-Zusammenfassung der Ankunftsfrage (fpdf2, Kernschrift Helvetica: nur Zeichen aus Latin-1, also kein Gedankenstrich und kein Eurozeichen)."""

from fpdf import FPDF

import nza_constants as C
from nza_evaluation import Analyse, Settings, praxis_hinweis, uhr, verdict_nah, zahl


def pdf_bytes(s: Settings, a: Analyse) -> bytes:
    pdf = FPDF()
    pdf.add_page()

    def zeile(text, groesse=11, fett=False):
        pdf.set_font("Helvetica", "B" if fett else "", groesse)
        pdf.multi_cell(0, 7 if groesse <= 11 else 10, text, new_x="LMARGIN", new_y="NEXT")

    zeile("Nachtzug: Wann soll er ankommen?", 16, True)
    zeile("Alle Zahlen sind Modellrechnungen mit angenommenen Parametern, keine Messwerte.")
    zeile(f"Anschluss alle {s.takt} min, Abfahrt bei Minute {s.c}; {s.puenkt} % pünktliche Fahrten, sonst im Mittel {s.mu} min Verspätung.")
    zeile(f"Gewichte: Reserveminute {zahl(s.g, 2)}, früh vor 6:00 {zahl(s.frueh)}, Schlaf bis {uhr(s.schlafende)} {zahl(s.schlaf, 2)}, "
          f"Termin {uhr(C.TERMIN)} {zahl(s.termingew)} (in Warteminuten je Minute).")
    zeile("Ergebnis (erwartete Kosten in Warteminuten je Fahrgast)", 13, True)
    zeile(f"Praxisregel: Ankunft {uhr(a.praxis.p)}, Reserve 0 min, Kosten {zahl(a.praxis.kosten)}")
    zeile(f"Nur Ankunft optimiert: Ankunft {uhr(a.nur.p)}, Reserve 0 min, Kosten {zahl(a.nur.kosten)}")
    zeile(f"Ankunft und Reserve optimiert: Ankunft {uhr(a.gemeinsam.p)}, Reserve {a.gemeinsam.rho} min, Kosten {zahl(a.gemeinsam.kosten)}")
    hinweis = praxis_hinweis(s.szenario(), a.praxis, a.gemeinsam)
    if hinweis:
        zeile(hinweis)
    if a.gemeinsam.rand_rho:
        zeile(f"Randlage: Die Reserve liegt am Ende des Rasters ({C.RHO_MAX} min); das ist kein Optimum im Inneren.")
    if a.gemeinsam.rand_p:
        zeile("Randlage: Die Ankunft liegt am Rand des Planungsfensters.")
    if a.nah is not None:
        zeile(verdict_nah(a.gemeinsam, a.nah).replace("**", ""))
    return bytes(pdf.output())
