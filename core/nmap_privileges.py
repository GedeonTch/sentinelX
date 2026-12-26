"""Linux-only privilege handling for the Nmap subprocesses SentinelX runs.

SentinelX and its data always run as the invoking user. Only the Nmap
processes that need raw packet privileges are launched through ``sudo``:

- UDP scan (``-sU``);
- OS detection (``-O``);
- TCP SYN scan (``-sS``), when the selected profile uses it;
- ARP discovery (``-PR``) on an IPv4 network directly connected to a local
  interface, so Nmap can read the MAC addresses from ARP responses.

Every other Nmap invocation, and every other operation (Python, SQLite,
reports, credential vault), keeps the normal user. This module never launches
anything itself: it only decides whether ``sudo`` must prefix an Nmap argv and
refuses to build a command that is not Nmap.

Rules enforced here:
- ZERO shell: commands stay lists, never ``shell=True``;
- ZERO ``sudo -E``: the user environment is not forwarded;
- no custom password prompt: plain ``sudo`` keeps its own interactive terminal
  handling when a terminal is available;
- Linux only: other platforms keep their previous behaviour unchanged.
"""
from __future__ import annotations

import os
import shutil
import sys
from typing import Iterable, List, Optional, Sequence, Tuple

# Displayed once at the start of ``netlab scan`` on Linux when the process is
# not root. Kept here so the CLI and the scanners share exactly one wording.
PRIVILEGED_NMAP_NOTICE: str = (
    "Certaines étapes du scan nécessitent des privilèges administrateur : "
    "UDP (-sU), détection OS (-O), TCP SYN (-sS) et découverte ARP (-PR) "
    "sur réseau local IPv4 selon le profil ou la cible utilisés. "
    "SentinelX utilisera sudo uniquement pour les processus Nmap concernés. "
    "Une demande d'authentification peut apparaître. "
    "SentinelX et ses données continueront de fonctionner sous votre utilisateur. "
    "Ne lancez pas sudo netlab scan."
)

# Nmap options that require raw-packet privileges.
PRIVILEGED_NMAP_FLAGS: Tuple[str, ...] = ("-sS", "-sU", "-O", "-PR")

SUDO_UNAVAILABLE_MESSAGE: str = (
    "Opération Nmap privilégiée impossible : sudo est introuvable. "
    "L'opération concernée est signalée comme échouée ou incomplète."
)


class SudoUnavailable(RuntimeError):
    """A privileged Nmap operation needs sudo, but sudo cannot be used."""


def is_linux() -> bool:
    """Return whether the current platform is Linux."""
    return sys.platform.startswith("linux")


def effective_uid() -> Optional[int]:
    """Return the effective UID, or None when it cannot be determined.

    An unknown identity is treated as "no sudo here": the Nmap process then
    runs unprivileged and fails explicitly if privileges are required, which is
    safer than guessing an escalation.
    """
    geteuid = getattr(os, "geteuid", None)
    if not callable(geteuid):
        return None
    try:
        return geteuid()
    except (OSError, TypeError, ValueError):
        return None


def runs_unprivileged() -> bool:
    """Return whether the process has a non-root effective UID.

    A platform without POSIX IDs returns False: it never uses sudo here.
    """
    uid = effective_uid()
    return uid is not None and uid != 0


def privilege_notice_required() -> bool:
    """Return whether ``netlab scan`` should warn about targeted sudo usage."""
    return is_linux() and runs_unprivileged()


def flags_require_privileges(flags: Iterable[str]) -> bool:
    """Return whether any Nmap flag requires raw-packet privileges."""
    return any(flag in PRIVILEGED_NMAP_FLAGS for flag in flags)


def build_nmap_command(
    cmd: Sequence[str],
    *,
    privileged: bool,
) -> List[str]:
    """Return the argv to execute, prefixed with ``sudo`` when required.

    ``sudo`` is only prepended on Linux, only for a non-root process, and only
    when ``privileged`` is true. Otherwise the command is returned unchanged.

    Args:
        cmd:        Full Nmap argv (``cmd[0]`` must be the nmap executable).
        privileged: True only for a command that really needs privileges.

    Raises:
        ValueError:        if ``cmd`` is not an Nmap command.
        SudoUnavailable:   if sudo is required but cannot be found.
    """
    command = list(cmd)
    if not command:
        raise ValueError("empty command")

    executable = os.path.basename(command[0]).lower()
    if executable not in ("nmap", "nmap.exe"):
        raise ValueError(
            "build_nmap_command only accepts an nmap command; "
            "SentinelX never runs another process through sudo"
        )

    if not (privileged and is_linux() and runs_unprivileged()):
        return command

    sudo_path = shutil.which("sudo")
    if not sudo_path:
        raise SudoUnavailable(SUDO_UNAVAILABLE_MESSAGE)

    # Plain sudo: no -E, no -S, no crafted password prompt. When a terminal is
    # available sudo asks on it; without one it exits with an explicit error,
    # which callers already turn into a failed/partial scan.
    return [sudo_path] + command
