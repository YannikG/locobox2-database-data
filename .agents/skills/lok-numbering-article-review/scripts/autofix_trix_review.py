#!/usr/bin/env python3
"""
Review-Autofix für Trix-/Märklin-Produktdatenbank-Importe (nur ``model.type``, Allowlist).

Läuft **nach** ``autofix_trix_shop_import.py`` und ``autofix_maerklin_shop_import.py``:

- Zusatz nach Komma/Design: «BR 185 im Design für den Film», «Köf II, zugelassen bei der DB» → Kern.
- Klassenwort vor Bauart/Gattung: «Nassdampflokomotive Gattung D XI» → «D XI»,
  «Kleinlokomotive Bauart Köf II.» → «Köf II», «Dampftriebwagen Bauart Kittel CidT» → «Kittel CidT».
- ``BR`` vor Länderbahn-/Sondergattungen entfernen (``BR EP 3/6`` → ``EP 3/6``, ``BR SVT 04`` → ``SVT 04``,
  ``BR Köf II`` → ``Köf II``).
- ``Bauart``/``Reihe``/``Serie``/``Gattung`` vor Buchstaben-Bezeichnungen entfernen
  (``Reihe RAm TEE I 501`` → ``RAm TEE I``, ``Serie RAe TEE II`` → ``RAe TEE II``); rein numerische
  Reihen («Reihe 2016», «Serie 1200») bleiben in ``clean_type`` stehen; danach setzt ``type_naming``
  sie nach Land (AT ``Rh 2016``, NL ``Serie 1200``).
- Klammerzusatz «(ex Baureihe 52)», «(frühere BR 94.5-17)» im Typ entfernen.
- Typ «BR 01 150» / «BR V 140 001» mit ``number`` null → Typ «BR 01» / «BR V 140», Nummer «150» / «001».
- «Reihe/BR 1116» (AT, ÖBB) → «Rh 1116»; «Rh/Reihe 1700» (NL) → «Serie 1700»; «Be 6/8III» → «Be 6/8 III»; «BR VT»/«BR ICM» → ohne BR.
- «bis» in Nummernbereichen → Bindestrich («DE 1001 bis 1003» → «DE 1001-1003»).

Usage::

    python3 .agents/skills/lok-numbering-article-review/scripts/autofix_trix_review.py [--apply] articles/trix/*.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from type_naming import canon_by_country


def clean_type(t: str) -> str:
    s = t.strip()
    s = re.sub(r",?\s+(?:im\s+Design|zugelassen\s+bei)\b.*$", "", s)
    s = re.sub(r"\s+und\s+\d+$", "", s)
    s = re.sub(r"\s*\(Serie\s+\d+\)", "", s)
    s = re.sub(r"^Type\s+(?=[A-Z])", "", s)
    s = re.sub(r"\s*\((?:ex|ehem\w*\.?|frühere?|spätere?)\b[^)]*\)", "", s)
    s = re.sub(r"^preussische\s+(?=[A-Z])", "", s)
    s = re.sub(r"(\d) x (\d)", r"\1x\2", s)
    s = re.sub(r"^(?:Schienenbus|Dieseltriebzug|Elektrotriebzug|Turmtriebwagen)\s+(?=[A-Z][A-Za-z]{1,3}\s[A-Z]|[A-Z]{2,4}\b)", "", s)
    s = re.sub(r"^(VT \d+(?:\.\d+)?)\s+mit\s+.*$", r"\1", s)
    s = re.sub(
        r"^[A-Za-zÄÖÜäöüß\-]*(?:lokomotive|lok|triebwagen)\.?\s+(?:Bauart|Gattung|Reihe|Serie|Typ)\s+",
        "",
        s,
    )
    s = re.sub(r"^(?:Bauart|Gattung)\s+(?=[A-Z])", "", s)
    s = re.sub(r"^(?:Reihe|Serie)\s+(?=[A-Z][A-Za-z]{0,3}(?:\s|\d|$))", "", s)
    s = re.sub(r"^BR\s+(?=(?:EP|SVT|Köf|ET|ES|VT|ICM|F\s?\d+)\b)", "", s)
    s = re.sub(r"^BR\s+(?=[A-Z][A-Za-z]{0,2}\s\d+/\d)", "", s)
    s = re.sub(r"^BR\s+(?=[A-Z]{2,3}\s\d)", "", s)
    s = re.sub(r"^(BR [A-Z])(\d)", r"\1 \2", s)
    s = re.sub(r"(\d/\d)([IVX]+)$", r"\1 \2", s)
    s = re.sub(r"^(\D+?\s\d+)\s+bis\s+(\d+)$", r"\1-\2", s)
    return s.rstrip(". ").strip() or t


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("paths", nargs="+", type=Path)
    args = ap.parse_args(argv)
    changed = 0
    for p in args.paths:
        d = json.loads(p.read_text(encoding="utf-8"))
        m = d.get("model", {})
        t = m.get("type") or ""
        nt = clean_type(t)
        nt = canon_by_country(nt, m.get("country"), m.get("operator"))
        sm = re.fullmatch(r"((?:BR|Reihe|Rh|Serie) (?:[A-Z] )?\d{2,3}) (\d{3})", nt)
        if sm and not m.get("number"):
            nt = sm.group(1)
            print(f"{p}\tnumber None -> {sm.group(2)!r}")
            if args.apply:
                m["number"] = sm.group(2)
        if nt != t:
            print(f"{p}\ttype {t!r} -> {nt!r}")
            changed += 1
            if args.apply:
                m["type"] = nt
                p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{'Updated' if args.apply else 'Would update'} {changed} file(s).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
