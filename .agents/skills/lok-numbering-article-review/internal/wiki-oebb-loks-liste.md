# Auszug: Liste der Lokomotiven und Triebwagen der ÖBB

## Zweck des Artikels

Übersicht über **Baureihen (RH)** der Österreichischen Bundesbahnen: in Betrieb, zukünftig, ausgemustert, Bahndienst; tabellarisch mit Spitznamen, Einsatz, Antrieb, vmax, Stromsystem.

## Aussprache / Schreibweise

**Vierstellige Reihen** werden in Österreich oft **paarweise** gesprochen (Beispiel aus dem Artikel: „1044“ = „Zehn-Vierundvierzig“).

## In Betrieb (Beispiel-Reihen, kein Anspruch auf Vollständigkeit)

**Elektroloks (Auszug):** 1016, 1063, 1064, 1116 (Taurus-Familie), 1144, 1163, 1216, 1293 (Vectron), …

**Elektrotriebwagen (Auszug):** 4010/4110 KISS, 4020/4023/4024/4124 Talent, 4744/4746/4748 Desiro ML, …

**Dieselloks (Auszug):** 2016 Hercules, 2067/2068, 2070 Hector, 2080/2180 Schneeschleuder, 2143, …

**Dieseltriebwagen (Auszug):** 5022 Desiro, 5047, …

## Zukünftig / Ausgemustert

Separate Tabellen für geplante Reihen (z. B. Coradia Stream, KISS-Varianten, Mireo, …) und ausgemusterte Baureihen mit Verkauf, Umbau, Museumsbestand.

## Review-Hinweis

- **Rh** ist die Abkürzung von **Reihe**; echte Quellen schreiben «Reihe 1216». Locobox-Konvention: `model.type` = **`Rh 1216`** (Präfix + Reihennummer, siehe [Namenskonvention](../../../../docs/model-type-naming.md)); `Reihe 1216` und `BR 1216` sind Findings, auch bei ÖBB-Klassen im Ausland (ČD, PKP), `model.number` = Laufnummer/Prüfziffer (z. B. `017-4`) oder `null`.
- **Falsch:** `type` nur `Rh` und Reihe in `number` (häufiger PIKO-Import); oder nackte `1216` ohne `Rh`.
- Shop-Titel «1116 195-9» ohne Rh → trotzdem `type` **`Rh 1116`**, `number` **`195-9`**, wenn Operator ÖBB/AT klar ist.
- Keine Baureihe erzwingen: wenn Nummer unbekannt, **unklar**.

### Schmalspur (nicht ÖBB-Rh)

**StLB** (`VL 22` / `VL 23`) und **ZB** (`D 10`): Hausbezeichnungen, `number` oft `null`, Spur **760 mm** → Modell `H0e`. Details: [wiki-rhb-mgb-schmalspur-naming.md](wiki-rhb-mgb-schmalspur-naming.md).

## Locobox-Validierung (Kurz)

| Feld | Erwartung |
|------|-----------|
| `country` | **AT** (Ausnahmen nur mit Text, z. B. Railjet in DE/CH) |
| `operator` | **ÖBB**, **ÖBB Nightjet**, **Rail Cargo Austria**; Nightjet-Wagen ≠ Lok |
| `electricSystem` | **15 kV 16,7 Hz** üblich; Mehrsystem (**1216**, **1293**, …) laut Vorbild |

## Provenienz

Kompakt aus der deutschsprachigen Wikipedia-Liste «Liste der Lokomotiven und Triebwagen der ÖBB».
