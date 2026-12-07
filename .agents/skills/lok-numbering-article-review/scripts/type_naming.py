"""Länderabhängige Schreibweise von ``model.type`` (docs/model-type-naming.md).

AT (ÖBB, BBÖ, kkStB, Südbahn): ``Rh 1116``. NL: ``Serie 1700``. Andere Länder
bleiben unverändert (``Rh`` wird nie in ``Reihe`` umgeschrieben).
"""

from __future__ import annotations

import re

AT_OPERATORS = frozenset({"ÖBB", "BBÖ", "kkStB", "Südbahn"})
LAENDERBAHNEN = frozenset({"K.Bay.Sts.B.", "K.W.St.E.", "KPEV", "G.Bad.Sts.B."})


def canon_by_country(t: str, country: str | None, operator: str | None) -> str:
    if country == "AT" and operator in AT_OPERATORS:
        m = re.fullmatch(r"(?:Reihe|BR) (\d[\d.\-]*)", t)
        if m:
            return f"Rh {m.group(1)}"
    if country == "NL":
        m = re.fullmatch(r"(?:Rh|Reihe) (\d+(?:/\d+)?)", t)
        if m:
            return f"Serie {m.group(1)}"
    if country == "CH":
        m = re.fullmatch(r"Serie (.+)", t)
        if m:
            return m.group(1)
    if country == "FR":
        m = re.fullmatch(r"Serie (?!\d{5,}$|BB 4)(.+)", t)
        if m:
            return m.group(1)
    if country == "DE" and operator in LAENDERBAHNEN:
        m = re.fullmatch(r"(?:Reihe|Serie) ([A-Z].*)", t)
        if m:
            return m.group(1)
    if country in ("SE", "NO", "DK"):
        m = re.fullmatch(r"Reihe (?!\d+ bis )(.+)", t)
        if m:
            return m.group(1)
    return t
