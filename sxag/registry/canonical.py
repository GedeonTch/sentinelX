#!/usr/bin/env python3
"""sxag/registry/canonical.py — Lot 3 : serialisation canonique et refus stricts.

Profil applique : proposition V2.1 §6.1.
- JSON strict UTF-8 sans BOM, aucune cle dupliquee, nombres flottants interdits.
- Cles d'objet triees par octets UTF-8, aucun espace insignifiant.
- `"` et `\\` echappes ; U+0000 a U+001F en `\\u00xx` minuscule.
- Aucune normalisation Unicode : la chaine recue est conservee telle quelle.

Ce profil n'est pas RFC 8785/JCS : il est propre au Registry et reste
reutilisable sur deux executions et deux processus.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import hashlib
import json

BOM = b"\xef\xbb\xbf"


class BlockedError(Exception):
    """Resultat `BLOCKED` : aucun reparage, aucun choix implicite."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode_string(value: str) -> str:
    out = ['"']
    for char in value:
        code = ord(char)
        if char == '"':
            out.append('\\"')
        elif char == "\\":
            out.append("\\\\")
        elif code < 0x20:
            out.append("\\u%04x" % code)
        elif 0xD800 <= code <= 0xDFFF:
            raise BlockedError("demi-codepoint UTF-16 non admis: %r" % char)
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def _encode(value: object) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise BlockedError("nombre flottant interdit dans le Registry")
    if isinstance(value, str):
        return _encode_string(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_encode(item) for item in value) + "]"
    if isinstance(value, dict):
        for key in value:
            if not isinstance(key, str):
                raise BlockedError("cle JSON non textuelle: %r" % (key,))
        keys = sorted(value, key=lambda name: name.encode("utf-8"))
        return "{" + ",".join(_encode(key) + ":" + _encode(value[key]) for key in keys) + "}"
    raise BlockedError("type non serialisable: %s" % type(value).__name__)


def canonical_json(value: object) -> bytes:
    """Octets canoniques d'une valeur JSON. Leve `BlockedError` sinon."""
    return _encode(value).encode("utf-8")


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    seen: dict[str, object] = {}
    for key, item in pairs:
        if key in seen:
            raise BlockedError("propriete JSON dupliquee: %s" % key)
        seen[key] = item
    return seen


def _refuse_number(text: str) -> object:
    raise BlockedError("nombre non entier interdit: %s" % text)


def _refuse_constant(text: str) -> object:
    raise BlockedError("constante JSON non admise: %s" % text)


def parse_json_strict(raw: bytes) -> object:
    """Lecture stricte d'une valeur JSON canonique."""
    if not isinstance(raw, (bytes, bytearray)):
        raise BlockedError("entree non binaire")
    if bytes(raw).startswith(BOM):
        raise BlockedError("BOM en tete du JSON")
    try:
        text = bytes(raw).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BlockedError("JSON non UTF-8: %s" % exc) from None
    if text.startswith("\ufeff"):
        raise BlockedError("BOM decode en tete du JSON")
    try:
        return json.loads(
            text,
            object_pairs_hook=_no_duplicate_keys,
            parse_float=_refuse_number,
            parse_constant=_refuse_constant,
        )
    except json.JSONDecodeError as exc:
        raise BlockedError("JSON invalide: %s" % exc) from None
