"""
core/target_validation.py — Single target grammar for every scanner entry point

SCAN-01 D-12: a target is validated at the CLI boundary before any argv is
built. nmap treats every command-line token that is not an option argument as a
target, so a value beginning with "-" is an option injection, never a host.

Accepted forms:
  - IPv4 address, IPv4 CIDR, IPv6 address, IPv6 CIDR
  - IPv4 last-octet range (192.168.1.10-20)
  - IPv4 full range (192.168.1.10-192.168.1.20)
  - RFC 1123 hostname (letters, digits, hyphens; no leading/trailing hyphen)

Everything else is rejected with TargetValidationError. The nmap "--"
terminator is deliberately not used: its behaviour is not established by the
G08 laboratory test yet.

No I/O, no network resolution, no DNS: the function only inspects the string.
"""

from __future__ import annotations

import ipaddress
import re

# RFC 1123 label: 1-63 chars, alphanumeric, internal hyphens only.
_HOST_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")

# Maximum length of a DNS name in presentation form (RFC 1123 §2.1).
_MAX_HOSTNAME_LENGTH = 253


class TargetValidationError(ValueError):
    """Raised when a target is not one of the admitted grammars."""


def _format_error(value: str, reason: str) -> TargetValidationError:
    return TargetValidationError(f"invalid target {value!r}: {reason}")


def _validated_ipv4_range(value: str, original: str) -> str | None:
    """Return a canonical IPv4 range, or None when the form does not match."""
    if "-" not in value:
        return None
    first, sep, second = value.partition("-")
    if not sep or not first or not second:
        return None

    # Full-address range: 192.168.1.10-192.168.1.20
    try:
        low = ipaddress.IPv4Address(first)
        high = ipaddress.IPv4Address(second)
    except ValueError:
        low = high = None
    if low is not None and high is not None:
        if int(low) > int(high):
            raise _format_error(original, "range start is greater than range end")
        return f"{low}-{high}"

    # Last-octet range: 192.168.1.10-20
    try:
        base = ipaddress.IPv4Address(first)
    except ValueError:
        return None
    if not second.isascii() or not second.isdigit():
        return None
    end = int(second)
    if end > 255:
        raise _format_error(original, "range end is not a valid IPv4 octet")
    start = int(str(base).rsplit(".", 1)[1])
    if start > end:
        raise _format_error(original, "range start is greater than range end")
    prefix = str(base).rsplit(".", 1)[0]
    return f"{prefix}.{start}-{end}"


def _validated_hostname(value: str, original: str) -> str | None:
    """Return a hostname when it is RFC 1123 compliant, else None."""
    if len(value) > _MAX_HOSTNAME_LENGTH:
        return None
    labels = value.split(".")
    if any(not label for label in labels):
        return None
    if any(_HOST_LABEL_RE.fullmatch(label) is None for label in labels):
        return None
    # An all-numeric dotted token is a malformed IP address, not a hostname.
    if all(label.isdigit() for label in labels):
        raise _format_error(original, "malformed IP address")
    return value


def validate_target(value: object) -> str:
    """Validate one target and return its canonical string form.

    Args:
        value: Raw target supplied by the user or an internal caller.

    Returns:
        The canonical IPv4/IPv6/CIDR/range string, or the hostname unchanged.

    Raises:
        TargetValidationError: The value is empty, begins with "-", contains
            whitespace or control characters, or matches no admitted grammar.
    """
    if type(value) is not str:
        raise TargetValidationError(
            f"invalid target type: expected str, got {type(value).__name__}"
        )

    target = value.strip()
    if not target:
        raise _format_error(value, "target is empty")
    if value != target:
        raise _format_error(value, "target must not have surrounding whitespace")
    if target.startswith("-"):
        raise _format_error(value, "target must not begin with '-'")
    if any(char.isspace() for char in target):
        raise _format_error(value, "target must not contain whitespace")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in target):
        raise _format_error(value, "target must not contain control characters")

    # Address or network first: this also covers every IPv6 form.
    try:
        return str(ipaddress.ip_address(target))
    except ValueError:
        pass
    try:
        return str(ipaddress.ip_network(target, strict=False))
    except ValueError:
        pass

    # IPv4 ranges only; a hostname hyphen is handled by the hostname grammar.
    if target[0].isdigit():
        range_target = _validated_ipv4_range(target, value)
        if range_target is not None:
            return range_target

    hostname = _validated_hostname(target, value)
    if hostname is not None:
        return hostname

    raise _format_error(
        value,
        "expected an IPv4/IPv6 address, a CIDR network, an IPv4 range "
        "or an RFC 1123 hostname",
    )
