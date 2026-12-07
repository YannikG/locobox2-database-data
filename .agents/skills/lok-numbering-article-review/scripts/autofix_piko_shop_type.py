#!/usr/bin/env python3
"""
PIKO-Shop: ``model.type`` bereinigen (Sound-/Marketing-Reste) und splitten.

Nur ``articles/piko`` bzw. PIKO-Artikel (``manufacturer`` / ``piko-shop.de``-URL).
Setzt bei Bedarf ``model.number`` und ``model.livery`` (nur wenn ``livery`` noch ``null``).

Usage::

    python3 .agents/skills/lok-numbering-article-review/scripts/autofix_piko_shop_type.py articles/piko
    python3 .agents/skills/lok-numbering-article-review/scripts/autofix_piko_shop_type.py --apply articles/piko
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

Article = dict[str, Any]
Fix = tuple[str, str, Optional[str], Optional[str], Optional[str]]  # rule, type, number, livery, operator

_ROMAN = r"(?:I{1,3}|IV|V|VI|III-IV|II-III|IV-V|V-VI)"
_ROMAN_RE = re.compile(rf"\b{_ROMAN}\b", re.I)


def _is_piko(article: Article) -> bool:
    if (article.get("manufacturer") or "").strip().upper() == "PIKO":
        return True
    return "piko-shop.de" in ((article.get("source") or {}).get("url") or "").lower()


def _strip_prefix(t: str) -> str:
    u = t.strip()
    u = re.sub(r"^[~]\s*", "", u)
    u = re.sub(r"^(?:N|H0|TT)\s+", "", u, count=1, flags=re.I)
    for _ in range(6):
        old = u
        u = re.sub(r"^Sound[- ]?", "", u, count=1, flags=re.I)
        u = re.sub(
            r"^(Zweikraftlok|Elektotriebwagen|Elektrotriebwagen|Elektrotriebzug|Dieseltriebwagen|"
            r"Elektrolokomotive|Diesellokomotive|Schlepptenderlok|Dampflok|Elektrolok|"
            r"Diesellok|E[- ]?Triebzug|E-Triebzug|Sound-E-Triebzug|E[- ]?Lok(?:/Sound)?|"
            r"E[- ]?Triebwagen|N[- ]?Triebwagen|E-Lok|Zugset)\s+",
            "",
            u,
            count=1,
            flags=re.I,
        )
        u = re.sub(r"^Diesellok/Sound\s+", "", u, count=1, flags=re.I)
        u = u.strip()
        if u == old:
            break
    return u


def _strip_suffixes(u: str, article: Article) -> str:
    model = article.get("model") or {}
    era = (model.get("era") or "").strip()
    u = re.sub(r",?\s*inkl\.?\s*PIKO Sound-?Decoder.*$", "", u, flags=re.I)
    u = re.sub(r"\s+und Dampfgenerator.*$", "", u, flags=re.I)
    u = re.sub(r"\s+Wechselstrom(?:version)?.*$", "", u, flags=re.I)
    u = re.sub(r"\s+modifiziert.*$", "", u, flags=re.I)
    u = re.sub(r"\s+DB AG\s+[IVX]+\s+Wechselstrom\s*$", "", u, flags=re.I)
    if era:
        u = re.sub(rf"\s+{re.escape(era)}\s*$", "", u, flags=re.I)
    u = re.sub(rf"\s+{_ROMAN}\s*$", "", u, flags=re.I)
    u = re.sub(
        r",?\s+(?:DB(?:\s+AG)?|DR(?:G)?|PKP(?:\s+Cargo)?|ÖBB|OBB|CD|ČSD|CSD|FS|SNCF|NS|DSB|MAV|"
        r"SBB(?:\s+Cargo(?:\s+International)?)?|WFL|Medway|D&RGW|SP)\s*$",
        "",
        u,
        flags=re.I,
    )
    u = re.sub(r",\s*S-Bahn Leipzig$", "", u, flags=re.I)
    u = re.sub(r",\s*Messe Leipzig$", "", u, flags=re.I)
    u = re.sub(r"\s+SBB Cargo Int\.?\s*$", "", u, flags=re.I)
    return u.strip(" ,")


def _clean_type(raw: str, article: Article) -> str:
    u = _strip_suffixes(_strip_prefix(raw), article)
    u = re.sub(r'^["\u201e\u201c](.+)["\u201d\u201c]$', r"\1", u.strip())
    u = re.sub(r"\bBR(\d{3})\b", r"BR \1", u, flags=re.I)
    u = re.sub(r"\bRh(\d{2,5})\b", r"Rh \1", u, flags=re.I)
    return re.sub(r"\s+", " ", u).strip()


def _livery_ok(current: Any) -> bool:
    return current is None or (isinstance(current, str) and not current.strip())


def _sanitize_livery_candidate(raw: str) -> Optional[str]:
    """Bereinigt Shop-Livery-Kandidaten; ``\"\"`` = löschen, ``None`` = nicht anfassen."""
    s = raw.strip(" ,")
    if not s or len(s) > 80:
        return None
    if re.search(r"(?i)klimaschützer", s):
        return "Klimaschützer"
    q = re.search(r'["\u201e\u201c]([^"\u201d\u201c]+)["\u201d\u201c]', s)
    if q:
        name = q.group(1).strip()
        return name if name and len(name) <= 48 else None
    m = re.match(
        rf"^(?:BBÖ|BBO|ÖBB|OBB)\s+{_ROMAN}\s+(.+?)(?:,\s*\d-?tlg\.?)?$",
        s,
        re.I,
    )
    if m:
        name = m.group(1).strip(" ,")
        return name if name and len(name) <= 48 else None
    m = re.match(r"^(DB Cargo)\s+mit\s+\d", s, re.I)
    if m:
        return m.group(1)
    # Set-/Wagenreste als Livery ungültig → löschen
    if re.match(r"^[+]", s) or re.match(r"(?i)^mit\s+\d", s):
        return ""
    if re.search(r"(?i)\+\s*\d+\s+\S*wagen", s) or re.search(
        r"(?i)\bmit\s+\d+\s+\S*wagen", s
    ):
        prefix = re.split(r"(?i)\s+(?:\+|mit)\s+\d+", s, maxsplit=1)[0].strip()
        if prefix and prefix.lower() not in ("db", "dr", "pkp", "csd", "sbb", "obb", "öbb", "fs", "ns"):
            return prefix if len(prefix) <= 48 else ""
        return ""
    # «Nordwestbahn VI, 3-tlg» / «Name VI»
    m = re.match(
        rf"^([A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z][A-Za-z0-9-]*)?)\s+{_ROMAN}\b",
        s,
        re.I,
    )
    if m and not re.search(r"(?i)cargo|express|ice\b", s):
        name = m.group(1).strip()
        return name if name and len(name) <= 48 else None
    if not re.search(r"(?i)\d-tlg|wechselstrom|db ag\s+vi|national express", s):
        return None
    # «ICE 4 DB AG VI, …»
    m = re.match(r"^(ICE\s+\d+)\b", s, re.I)
    if m:
        return m.group(1)
    m = re.match(r"^([A-Za-z][A-Za-z0-9]*(?:\s+[A-Za-z][A-Za-z0-9]*)?)", s)
    if not m:
        return None
    name = m.group(1).strip()
    if re.search(r"(?i)\d-tlg|db ag", s):
        name = re.split(r"\s+(?:DB|DR|PKP|AG|VI)\b", name, maxsplit=1, flags=re.I)[0].strip()
    if name.lower() in ("db", "pkp", "obb", "sbb", "dr", "fs", "ice"):
        return None
    if name.lower().startswith("cd "):
        return name if len(name) <= 48 else None
    return name if len(name) <= 48 else None


def _propose_livery_cleanup(liv: str) -> Optional[str]:
    """Import-Artefakte: Epoche/Stromsystem/Setlänge aus ``livery`` entfernen."""
    cleaned = _sanitize_livery_candidate(liv)
    if cleaned is None:
        return None
    if cleaned == "":
        return ""
    if cleaned == liv.strip():
        return None
    return cleaned


def _pick_livery(article: Article, candidate: Optional[str]) -> Optional[str]:
    if not candidate or not _livery_ok((article.get("model") or {}).get("livery")):
        return None
    c = _sanitize_livery_candidate(candidate)
    if c is None:
        c = candidate.strip(" ,")
    if not c or _ROMAN_RE.fullmatch(c):
        return None
    if len(c) > 48:
        return None
    return c


def _propose_refined_split(clean: str, article: Article) -> Optional[Fix]:
    """Feinsplit type/livery (und ggf. operator) auf bereits bereinigten ``type``-Strings."""
    model = article.get("model") or {}

    m = re.match(r"^D\.445\s+(.+)$", clean, re.I)
    if m:
        liv = _pick_livery(article, m.group(1).strip())
        if liv or clean != "D.445":
            return ("piko_d445", "D.445", None, liv, None)

    m = re.match(r"^(CTLR4C-\d+),\s*(.+)$", clean, re.I)
    if m:
        return ("piko_ctlr", m.group(1), None, _pick_livery(article, m.group(2).strip()), None)
    if re.fullmatch(r"CTLR4C-\d+", clean, re.I):
        return None

    if re.fullmatch(r"EP09 PKP IC", clean, re.I):
        return ("piko_ep09", "EP09", None, _pick_livery(article, "IC"), None)

    if re.fullmatch(r"EN 57 PKP SKM", clean, re.I):
        return ("piko_en57", "EN 57", None, _pick_livery(article, "SKM"), "PKP SKM")
    if re.fullmatch(rf"EN\s*57(?:\s+PKP)?(?:\s+{_ROMAN})?", clean, re.I):
        return ("piko_en57_plain", "EN 57", None, None, None)

    m = re.fullmatch(r"ET\s*21(?:\s+PKPC?)?", clean, re.I)
    if m:
        return ("piko_et21", "ET 21", None, None, None)

    m = re.fullmatch(r"Serie\s+(\d+)\s+SNCB", clean, re.I)
    if m:
        return ("piko_serie_sncb", f"Serie {m.group(1)}", None, None, None)

    m = re.fullmatch(r"EU43(?:\s+PR)?", clean, re.I)
    if m:
        return ("piko_eu43", "EU43", None, None, None)

    m = re.fullmatch(r"TGK2-?M?\s+[\"\u201e\u201c]([^\"\u201d\u201c]+)[\"\u201d\u201c](?:\s+SZD)?", clean, re.I)
    if m:
        return ("piko_tgk2", "TGK2", None, _pick_livery(article, m.group(1)), None)

    m = re.fullmatch(r"D\.(\d{3})\.(\d{3,4})", clean, re.I)
    if m:
        return ("piko_fs_d_dot", f"D.{m.group(1)}", m.group(2), None, None)

    m = re.fullmatch(r"(D\.\d{3})\s+(\d{3,4})", clean, re.I)
    if m:
        return ("piko_fs_d_num", m.group(1), m.group(2), None, None)

    m = re.fullmatch(r"Vectron\s+(EB\s+\d{4})", clean, re.I)
    if m:
        return ("piko_vectron_eb", m.group(1), None, None, None)

    m = re.fullmatch(r"Vectron\s+(E\.\d{3})\s+(.+)", clean, re.I)
    if m:
        return ("piko_vectron_e", m.group(1), None, _pick_livery(article, m.group(2).strip()), None)

    m = re.fullmatch(r"(\d{4})\s+(ACTS)", clean, re.I)
    if m:
        return ("piko_acts", m.group(1), None, _pick_livery(article, m.group(2)), None)

    m = re.fullmatch(r"Tkt1-(\d+)", clean, re.I)
    if m:
        return ("piko_tkt1", "Tkt1", m.group(1), None, None)

    m = re.fullmatch(r'"Desiro"\s+(.+)', clean, re.I)
    if m:
        return ("piko_desiro", "Desiro", None, _pick_livery(article, m.group(1).strip()), None)

    if re.fullmatch(r"Taurus CityJet", clean, re.I):
        return ("piko_taurus", "1216", None, _pick_livery(article, "CityJet"), None)

    m = re.match(r'^GTW\s+2/6(?:\s+"([^"]+)")?(?:\s+(.+))?$', clean, re.I)
    if m:
        desc_l = ((article.get("description") or "") + " " + ((article.get("source") or {}).get("url") or "")).lower()
        tail = (m.group(2) or "").strip()
        tail = re.sub(r"\bbwe?gt\b", "", tail, flags=re.I)
        tail = re.sub(rf"\s+SBB\s+{_ROMAN}\.?\s*$", "", tail, flags=re.I)
        tail = re.sub(r"\s+THURBO\s*$", "", tail, flags=re.I)
        liv = _pick_livery(article, m.group(1) or tail or None)
        if liv and liv.lower() == "stadler" and "thurbo" in desc_l:
            liv = _pick_livery(article, "THURBO")
        return ("piko_gtw", "GTW 2/6", None, liv, None)

    m = re.fullmatch(r"S-200\s+(.+)", clean, re.I)
    if m:
        return ("piko_s200", "S-200", None, _pick_livery(article, m.group(1).strip()), None)

    m = re.fullmatch(r"431\.(\d+)", clean)
    if m and (model.get("operator") or "").upper() == "MAV":
        return ("piko_mav_dot", "431", m.group(1), None, None)

    m = re.match(r"^(Re\s+4/4)\s+(\d{4,5})(?:\s+(.*))?$", clean, re.I)
    if m:
        tail = (m.group(3) or "").strip()
        tail = re.sub(r",?\s*inkl\.?\s*PIKO Sound.*$", "", tail, flags=re.I)
        tail = re.sub(rf"\s+SBB\s+{_ROMAN}\.?\s*$", "", tail, flags=re.I)
        tail = re.sub(r"\s+Wechselstrom\s*$", "", tail, flags=re.I)
        return ("piko_re44", m.group(1), m.group(2), _pick_livery(article, tail or None), None)

    m = re.match(r"^(Ae\s+6/6)\s+(.+)$", clean, re.I)
    if m:
        tail = re.sub(rf"\s+SBB\s+{_ROMAN}\.?\s*$", "", m.group(2).strip(), flags=re.I)
        return ("piko_ae66", m.group(1), None, _pick_livery(article, tail or None), None)

    m = re.match(r"^(Re\s+4/4)\s*[|]\s*(\d+)(?:\s+(.*))?$", clean, re.I)
    if m:
        tail = (m.group(3) or "").strip()
        tail = re.sub(r",?\s*inkl\.?\s*PIKO Sound.*$", "", tail, flags=re.I)
        if re.fullmatch(r"(?:SBB|DB|ÖBB|OBB|PKP|SNCF|FS)(?:\s+(?:I{1,3}|IV|V|VI|III))?", tail, re.I):
            tail = ""
        return ("piko_re44_pipe", m.group(1), m.group(2), _pick_livery(article, tail or None), None)

    m = re.match(r"^(RBe\s+4/4)\s+(\d{4})(?:\s+(.*))?$", clean, re.I)
    if m:
        tail = (m.group(3) or "").strip()
        tail = re.sub(rf",?\s+SBB\s+{_ROMAN}\.?\s*$", "", tail, flags=re.I)
        return ("piko_rbe44", m.group(1), m.group(2), _pick_livery(article, tail or None), None)

    m = re.fullmatch(r'VT\s+612\s+["\u201e\u201c]([^"\u201d\u201c]+)["\u201d\u201c]', clean, re.I)
    if m:
        return ("piko_vt612", "VT 612", None, _pick_livery(article, m.group(1)), None)

    m = re.fullmatch(r"EP09-(\d{3})(?:\s+(\S+))?", clean, re.I)
    if m:
        return ("piko_ep09_num", "EP09", m.group(1), _pick_livery(article, m.group(2)), None)

    m = re.fullmatch(r"Schienenbus (\d+) mit Steuerwagen ([\d.]+)", clean, re.I)
    if m:
        return ("piko_schienenbus", f"Schienenbus {m.group(1)}", m.group(2), None, None)

    m = re.fullmatch(rf"Hondekop(?:\s+NS\s+{_ROMAN}(?:-{_ROMAN})?)?(?:,\s*(.+))?", clean, re.I)
    if m:
        return ("piko_hondekop", "Hondekop", None, _pick_livery(article, m.group(1)), None)

    m = re.fullmatch(r'TGK2\s+"([^"]+)"', clean, re.I)
    if m:
        return ("piko_tgk2", "TGK2", None, _pick_livery(article, m.group(1)), None)

    m = re.fullmatch(r"Hondekop", clean, re.I)
    if m:
        return ("piko_hondekop_plain", "Hondekop", None, None, None)

    m = re.match(r"^(?:N-)?2er Set E-Triebwagen\s+(Rbe\s+4/4)\b.*$", clean, re.I)
    if m:
        return (
            "piko_rbe_set",
            m.group(1),
            None,
            _pick_livery(article, "2er Set + Bt Steuerwagen"),
            None,
        )

    m = re.match(
        rf"^\d+er Set\s+(Rbe\s+4/4)\s+(NPZ)(?:\s+SBB)?(?:\s+{_ROMAN})?.*$",
        clean,
        re.I,
    )
    if m:
        return ("piko_rbe_npz", m.group(1), None, _pick_livery(article, m.group(2)), None)

    # Start-Set: bekannte Lokbezeichnung aus dem Rest ziehen
    if re.match(r"(?i)^Start-Set\b", clean):
        for series, rule in (
            (r"\bTaurus\b", ("piko_start_taurus", "1216")),
            (r"\bSM\s*42\b", ("piko_start_sm42", "SM42")),
            (r"\bM62\b", ("piko_start_m62", "M62")),
            (r"\bG7\b", ("piko_start_g7", "G7")),
            (r"\bHerkules\b", ("piko_start_herkules", "Herkules")),
            (r"\bRail\s*Jet\b", ("piko_start_railjet", "Railjet")),
        ):
            if re.search(series, clean, re.I):
                return (rule[0], rule[1], None, None, None)

    return None


def propose_fix(article: Article) -> Optional[Fix]:
    if not _is_piko(article):
        return None
    model = article.get("model") or {}
    raw = model.get("type")
    if not isinstance(raw, str) or not raw.strip():
        return None
    n = model.get("number")
    number_set = n is not None and isinstance(n, str) and bool(n.strip())

    # Auch bei gesetzter Nummer: nur Livery-Bereinigung prüfen
    if number_set:
        cur_liv = model.get("livery")
        if isinstance(cur_liv, str) and cur_liv.strip():
            new_liv = _propose_livery_cleanup(cur_liv)
            if new_liv is not None and new_liv != cur_liv.strip():
                return ("piko_livery", model.get("type"), None, new_liv, None)
        return None

    clean = _clean_type(raw, article)
    desc = (article.get("description") or "") + " " + ((article.get("source") or {}).get("url") or "")
    desc_l = desc.lower()

    # Vectron: Shop-Titel «BR 7193» → Baureihe 193 + Betriebsnummer (nicht echte BR 3193)
    m = re.fullmatch(r"BR (\d{4})", clean, re.I)
    num = m.group(1) if m else ""
    if m and (
        "vectron" in desc_l
        or ("zweikraftlok" in desc_l and num.startswith("7"))
    ):
        liv = None
        if "medway" in desc_l:
            liv = "Medway"
        elif "stern hafferl" in desc_l:
            liv = "Stern Hafferl"
        return ("piko_vectron", "BR 193", num, liv, None)

    # BR 243 / 143 WFL (vor generischem UIC-Split)
    m = re.match(r"^(\d{3}) (\d{2,3})\b", clean)
    if m and m.group(1) in ("143", "243") and "wfl" in desc_l:
        liv = _pick_livery(article, "S-Bahn Leipzig" if "s-bahn leipzig" in desc_l else None)
        return ("piko_br243", f"BR {m.group(1)}", m.group(2), liv, None)

    # Deutsche UIC ohne BR: «185 329 Black Dragons», «143 175 SLRS»
    m = re.fullmatch(r"(\d{3}) (\d{2,3})(?:\s+(.+))?", clean)
    if m and (
        (model.get("country") or "") in ("DE", "AT", "CH", "DD")
        or "slrs" in desc_l
        or m.group(1) in ("143", "185", "187")
    ):
        liv = _pick_livery(article, m.group(3))
        return ("piko_uic_br", f"BR {m.group(1)}", m.group(2), liv, None)

    # BR 243 / 143-Stil: «243 019 WFL» — handled above

    # V 200: «V200 1001»
    m = re.fullmatch(r"V200 (\d{3,4})(?:\s+.*)?", clean, re.I)
    if m:
        liv = None
        if "messe leipzig" in desc_l or "messe leipzig" in raw.lower():
            liv = _pick_livery(article, "Messe Leipzig")
        return ("piko_v200", "V 200", m.group(1), liv, None)

    # Polnisch: «201E-277»
    m = re.fullmatch(r"([\dA-Z]+E)-(\d{2,3})(?:,.*)?", clean, re.I)
    if m:
        return ("piko_pl_e", m.group(1), m.group(2), None, None)

    # BR E 32 / E 32 (Epoche-II-Deutschland)
    m = re.fullmatch(r"BR E (\d+)", clean, re.I)
    if m:
        return ("piko_br_e", "BR E", m.group(1), None, None)

    # BR / Rh (inkl. langer Shop-Titel nach Clean)
    m = re.search(
        r"\b((?:BR|Rh)\s+\d+(?:\.\d+)?)(?:\s+(\d{2,4}))?(?=\s|$|[,\"\u201e\u201c(])",
        clean,
        re.I,
    )
    if m:
        series = re.sub(r"\s+", " ", m.group(1).strip())
        sub = m.group(2)
        tail = clean[m.end() :].strip()
        if series != raw.strip() or sub or tail:
            liv = _pick_livery(article, tail if not sub else None)
            return ("piko_br_rh", series, sub, liv, None)

    # NL/CH Diesellok «6400 Railion …»
    m = re.fullmatch(r"(\d{4})(?:\s+(.+))?", clean)
    if m and (model.get("country") or "") in ("NL", "BE", "LU"):
        liv = _pick_livery(article, m.group(2))
        cls = f"Serie {m.group(1)}" if model.get("country") in ("NL", "LU") else m.group(1)
        return ("piko_nl_class", cls, None, liv, None)

    # G 1206 / SM42 + Miet-Lackierer
    m = re.fullmatch(r"G (\d{4})(?:\s+(.+))?", clean, re.I)
    if m:
        liv = _pick_livery(article, m.group(2))
        return ("piko_g_class", f"G {m.group(1)}", None, liv, None)

    m = re.fullmatch(r"SM42(?:\s+(.+))?", clean, re.I)
    if m:
        liv = _pick_livery(article, m.group(1))
        return ("piko_sm42", "SM42", None, liv, None)

    m = re.match(
        r"^GTW 2/8\s+[\"'\u201e\u201c]?Stadler[\"'\u201d\u201c]?\s+(.+)$",
        clean,
        re.I,
    )
    if m:
        liv = _pick_livery(article, m.group(1).strip())
        return ("piko_gtw_arriva", "GTW 2/8", None, liv, None)

    refined = _propose_refined_split(clean, article)
    if refined:
        return refined

    # Nur bereinigen
    if clean != raw.strip():
        return ("piko_clean", clean, None, None, None)

    cur_liv = (model.get("livery") or "")
    if isinstance(cur_liv, str) and cur_liv.strip().lower() == "stadler" and "thurbo" in desc_l:
        return ("piko_gtw_thurbo", model.get("type"), None, "THURBO", None)

    if isinstance(cur_liv, str) and cur_liv.strip():
        new_liv = _propose_livery_cleanup(cur_liv)
        if new_liv is not None and new_liv != cur_liv.strip():
            return ("piko_livery", model.get("type"), None, new_liv, None)

    return None


def iter_files(roots: list[Path]) -> list[Path]:
    out: list[Path] = []
    for root in roots:
        p = root if root.is_absolute() else Path.cwd() / root
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            out.extend(sorted(p.rglob("*.json")))
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", type=Path, default=[Path("articles/piko")])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.apply and args.dry_run:
        print("error: --apply and --dry-run together", file=sys.stderr)
        return 2
    dry = not args.apply

    changed = 0
    for path in iter_files(list(args.paths)):
        data = json.loads(path.read_text(encoding="utf-8"))
        fix = propose_fix(data)
        if not fix:
            continue
        rule, new_t, new_n, new_liv, new_op = fix
        model = data["model"]
        old_t, old_n, old_liv = model.get("type"), model.get("number"), model.get("livery")
        old_op = model.get("operator")
        if rule == "piko_livery":
            old_norm = "" if old_liv is None else str(old_liv).strip()
            new_norm = "" if new_liv is None else str(new_liv).strip()
            if old_norm == new_norm:
                continue
        elif (
            old_t == new_t
            and old_n == new_n
            and (new_liv is None or old_liv == new_liv)
            and (new_op is None or old_op == new_op)
        ):
            continue
        nn = "null" if new_n is None else repr(new_n)
        if new_liv is None:
            liv = ""
        elif new_liv == "":
            liv = " livery=null"
        else:
            liv = f" livery={new_liv!r}"
        op = "" if new_op is None else f" operator={new_op!r}"
        print(f"{path}\t{rule}\t{old_t!r}/{old_n!r} -> {new_t!r}/{nn}{liv}{op}")
        if not dry:
            if rule != "piko_livery":
                model["type"] = new_t
                model["number"] = new_n if new_n else None
            if rule == "piko_livery":
                model["livery"] = new_liv if new_liv else None
            elif new_liv and _livery_ok(old_liv):
                model["livery"] = new_liv
            if new_op:
                model["operator"] = new_op
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        changed += 1

    print(f"\n{'Would update' if dry else 'Updated'} {changed} file(s).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
