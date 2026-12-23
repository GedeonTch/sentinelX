#!/usr/bin/env python3
"""Read-only verifier for the pre-existing Lot 4B C06 installation.

This helper never modifies the system. In ``metadata`` phase it only inspects
filesystem metadata and readable hashes (launcher, trusted judge, runtime venv,
sudoers/install record metadata). In ``full`` phase it additionally validates
the content of the two root-only files already captured read-only by the owner
wrapper with sudo cat.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

LAUNCHER_PATH = "/usr/local/sbin/sxag-c06-run"
SUDOERS_PATH = "/etc/sudoers.d/sxag-c06"
INSTALL_RECORD_PATH = "/etc/sxag/c06-install.json"
TRUSTED_DIR = "/opt/sxag-c06/trusted"
RUNTIME_VENV = "/opt/sxag-c06/venv"
RUNTIME_PYTHON = "/opt/sxag-c06/venv/bin/python"
SUITE_VERSION = "4b.1"
INSTALL_RECORD_MAGIC = "sxag-c06-install-record-v1"

EXPECTED_LAUNCHER_SHA256 = "d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799"
EXPECTED_TRUSTED_SHA256 = {
    "constants.py": "9e969b33603a04e5ff17a0f1ded94672a7e23aeff4eea4f08dd3ca72d3f4bd24",
    "proof.py": "f8fd688b87b8c330442ab8889ef0223c1c474c2b3cb7a3f46b5997d98fa5cf2b",
    "verify.py": "0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010",
}
EXPECTED_REPO_FILES_SHA256 = {
    "constants.py": EXPECTED_TRUSTED_SHA256["constants.py"],
    "driver.py": "928d84c3d8b0e259432379e568dee421281ddda8a34d789a9655db7da69cc9f7",
    "launcher.py": EXPECTED_LAUNCHER_SHA256,
    "proof.py": EXPECTED_TRUSTED_SHA256["proof.py"],
    "verify.py": EXPECTED_TRUSTED_SHA256["verify.py"],
}
EXPECTED_RECORD_KEYS = {
    "magic",
    "version",
    "suite_version",
    "launcher_path",
    "launcher_sha256",
    "sudoers_path",
    "sudoers_sha256",
    "trusted_dir",
    "trusted_sha256",
    "repo_path",
    "runtime_python",
    "runtime_venv",
    "sudo_rule_user",
    "installed_at",
    "installed_by_uid",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_regular(path: Path, expected_mode: int, label: str, errors: list,
                    compute_hash: bool = True) -> dict:
    record = {
        "path": str(path),
        "exists": False,
        "is_symlink": False,
        "is_file": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "nlink": None,
        "sha256": None,
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record

    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_file": stat.S_ISREG(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
        "nlink": info.st_nlink,
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_file"]:
        reasons.append("n'est pas un fichier régulier")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode != expected_mode:
        reasons.append("mode %04o != attendu %04o" % (mode, expected_mode))
    if info.st_nlink != 1:
        reasons.append("liens matériels multiples (nlink=%s)" % info.st_nlink)
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record

    if compute_hash:
        try:
            record["sha256"] = sha256_file(path)
        except OSError as exc:
            record["reason"] = "hash illisible: %s" % exc
            errors.append("%s %s: %s" % (label, path, record["reason"]))
            return record
    record["ok"] = True
    return record


def check_dir(path: Path, expected_mode: int, label: str, errors: list) -> dict:
    record = {
        "path": str(path),
        "exists": False,
        "is_symlink": False,
        "is_dir": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record
    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_dir": stat.S_ISDIR(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_dir"]:
        reasons.append("n'est pas un répertoire")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode != expected_mode:
        reasons.append("mode %04o != attendu %04o" % (mode, expected_mode))
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record
    record["ok"] = True
    return record


def expected_sudoers_content(user: str) -> bytes:
    text = (
        "# SXAG Lot 4B — C06 : voie d'élévation étroite (lanceur uniquement).\n"
        "# Généré par sxag.harness.c06_linux.installer — ne pas modifier à la main.\n"
        "# Pas de NOPASSWD : le mot de passe sudo est saisi par l'utilisateur dans son\n"
        "# terminal et n'est jamais demandé ni consigné par l'agent.\n"
        "%s ALL=(root) %s\n" % (user, LAUNCHER_PATH)
    )
    return text.encode("utf-8")


def check_trusted(errors: list) -> dict:
    directory = check_dir(Path(TRUSTED_DIR), 0o755, "trusted", errors)
    result = {"dir": directory, "entries": [], "files": {}, "ok": False}
    if not directory["ok"]:
        return result
    try:
        entries = sorted(os.listdir(TRUSTED_DIR))
    except OSError as exc:
        errors.append("trusted %s: listage impossible: %s" % (TRUSTED_DIR, exc))
        return result
    result["entries"] = entries
    expected_names = sorted(EXPECTED_TRUSTED_SHA256)
    if entries != expected_names:
        reason = "contenu inattendu: attendu %s, observé %s" % (expected_names, entries)
        errors.append("trusted %s: %s" % (TRUSTED_DIR, reason))
    missing_or_bad = False
    for name in expected_names:
        path = Path(TRUSTED_DIR) / name
        record = inspect_regular(path, 0o444, "trusted/%s" % name, errors)
        expected = EXPECTED_TRUSTED_SHA256[name]
        if record["ok"] and record["sha256"] != expected:
            record["ok"] = False
            record["reason"] = "sha256 %s != attendu %s" % (record["sha256"], expected)
            errors.append("trusted/%s %s: %s" % (name, path, record["reason"]))
        if not record["ok"]:
            missing_or_bad = True
        result["files"][name] = record
    result["ok"] = (entries == expected_names) and not missing_or_bad
    return result


def check_venv(errors: list) -> dict:
    root = Path(RUNTIME_VENV)
    record = {
        "path": str(root),
        "exists": False,
        "is_symlink": False,
        "is_dir": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "files": 0,
        "dirs": 0,
        "links": 0,
        "specials": 0,
        "bad": [],
        "python": {"path": RUNTIME_PYTHON, "ok": False, "reason": ""},
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(root)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record
    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_dir": stat.S_ISDIR(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_dir"]:
        reasons.append("n'est pas un répertoire")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode & 0o022:
        reasons.append("inscriptible par groupe/autres (mode %04o)" % mode)
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record

    bad = record["bad"]

    def check_entry(path: Path) -> None:
        try:
            item = os.lstat(path)
        except OSError as exc:
            bad.append("%s: illisible: %s" % (path, exc))
            return
        item_mode = item.st_mode
        if stat.S_ISLNK(item_mode):
            record["links"] += 1
            bad.append("%s: lien symbolique refusé" % path)
            return
        if stat.S_ISDIR(item_mode):
            record["dirs"] += 1
        elif stat.S_ISREG(item_mode):
            record["files"] += 1
        else:
            record["specials"] += 1
            bad.append("%s: fichier spécial refusé" % path)
            return
        if item.st_uid != 0 or item.st_gid != 0:
            bad.append("%s: propriétaire non-root (%s:%s)"
                       % (path, item.st_uid, item.st_gid))
        if item_mode & 0o022:
            bad.append("%s: inscriptible par groupe/autres (mode %04o)"
                       % (path, stat.S_IMODE(item_mode)))

    def onerror(exc: OSError) -> None:
        bad.append("%s: parcours impossible: %s" % (exc.filename, exc.strerror))

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=onerror):
        for name in dirnames + filenames:
            check_entry(Path(dirpath) / name)

    py = Path(RUNTIME_PYTHON)
    py_record = record["python"]
    try:
        py_info = os.lstat(py)
        py_mode = stat.S_IMODE(py_info.st_mode)
        py_reasons = []
        if stat.S_ISLNK(py_info.st_mode):
            py_reasons.append("lien symbolique refusé")
        elif not stat.S_ISREG(py_info.st_mode):
            py_reasons.append("n'est pas un fichier régulier")
        if py_info.st_uid != 0 or py_info.st_gid != 0:
            py_reasons.append("propriétaire non-root (%s:%s)"
                              % (py_info.st_uid, py_info.st_gid))
        if py_mode & 0o022:
            py_reasons.append("inscriptible par groupe/autres (mode %04o)" % py_mode)
        if not (py_mode & 0o111):
            py_reasons.append("non exécutable (mode %04o)" % py_mode)
        if py_reasons:
            py_record["reason"] = "; ".join(py_reasons)
            bad.append("%s: %s" % (py, py_record["reason"]))
        else:
            py_record["ok"] = True
            py_record["reason"] = "interpréteur runtime régulier, root:root, non inscriptible"
    except OSError as exc:
        py_record["reason"] = "illisible: %s" % exc
        bad.append("%s: %s" % (py, py_record["reason"]))

    if bad:
        shown = bad[:10]
        record["reason"] = "arbre non fiable (%d anomalie(s)): %s" % (
            len(bad), "; ".join(shown))
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record
    record["ok"] = True
    record["reason"] = "arbre root:root sans lien/fichier spécial ni écriture groupe/autres"
    return record


def check_repo_path(repo_path: str, errors: list) -> dict:
    record = {"path": repo_path, "is_dir": False, "files": {}, "ok": False, "reason": ""}
    if not isinstance(repo_path, str) or not repo_path or not os.path.isabs(repo_path):
        record["reason"] = "repo_path non absolu ou vide"
        errors.append("install record: %s" % record["reason"])
        return record
    path = Path(repo_path)
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "répertoire absent ou illisible: %s" % exc
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        record["reason"] = "n'est pas un répertoire régulier (lien refusé)"
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    record["is_dir"] = True
    package = path / "sxag" / "harness" / "c06_linux"
    for intermediate in (path / "sxag", path / "sxag" / "harness", package):
        try:
            p_info = os.lstat(intermediate)
        except OSError as exc:
            record["reason"] = "répertoire de paquet absent ou illisible: %s (%s)" % (intermediate, exc)
            errors.append("repo_path %s: %s" % (path, record["reason"]))
            return record
        if stat.S_ISLNK(p_info.st_mode) or not stat.S_ISDIR(p_info.st_mode):
            record["reason"] = "répertoire de paquet non régulier ou lien symbolique: %s" % intermediate
            errors.append("repo_path %s: %s" % (path, record["reason"]))
            return record
    bad = []
    for name, expected in sorted(EXPECTED_REPO_FILES_SHA256.items()):
        fpath = package / name
        try:
            f_info = os.lstat(fpath)
            if stat.S_ISLNK(f_info.st_mode) or not stat.S_ISREG(f_info.st_mode):
                raise OSError("non régulier ou lien symbolique")
            actual = sha256_file(fpath)
        except OSError as exc:
            record["files"][name] = {"path": str(fpath), "ok": False, "reason": str(exc)}
            bad.append("%s: %s" % (fpath, exc))
            continue
        ok = actual == expected
        record["files"][name] = {"path": str(fpath), "ok": ok, "sha256": actual}
        if not ok:
            bad.append("%s: sha256 %s != attendu %s" % (fpath, actual, expected))
    if bad:
        record["reason"] = "code C06 du repo_path non conforme: %s" % "; ".join(bad)
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    record["ok"] = True
    return record


def validate_full_content(args, checks: dict, errors: list, result: dict) -> None:
    # --- sudoers root-only file content (captured read-only by the wrapper)
    sudoers_actual = b""
    sudoers_sha = None
    try:
        with open(args.sudoers_content, "rb") as handle:
            sudoers_actual = handle.read()
        sudoers_sha = hashlib.sha256(sudoers_actual).hexdigest()
    except OSError as exc:
        errors.append("sudoers capturé illisible: %s" % exc)
    expected_sudoers = expected_sudoers_content(args.user)
    expected_sudoers_sha = hashlib.sha256(expected_sudoers).hexdigest()
    sudoers_check = checks.get("sudoers") or {}
    sudoers_check["content_verified"] = False
    sudoers_check["sha256_captured"] = sudoers_sha
    sudoers_check["sha256_expected"] = expected_sudoers_sha
    sudoers_check["bytes_captured"] = len(sudoers_actual)
    sudoers_check["bytes_expected"] = len(expected_sudoers)
    if sudoers_sha is not None:
        if sudoers_actual != expected_sudoers:
            errors.append(
                "sudoers %s: contenu non conforme au template attendu (sha256 %s, attendu %s, %d octets vs %d)"
                % (SUDOERS_PATH, sudoers_sha, expected_sudoers_sha,
                   len(sudoers_actual), len(expected_sudoers)))
        else:
            sudoers_check["content_verified"] = True
            sudoers_check["sha256"] = sudoers_sha
    checks["sudoers"] = sudoers_check
    result["sudoers_sha256"] = sudoers_sha

    # --- root-only install record content
    record_check = checks.get("install_record") or {}
    record_check["content_verified"] = False
    record_errors_before = len(errors)
    raw_record = b""
    record_sha = None
    parsed = None
    try:
        with open(args.install_record_content, "rb") as handle:
            raw_record = handle.read()
        record_sha = hashlib.sha256(raw_record).hexdigest()
        parsed = json.loads(raw_record.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        errors.append("install record capturé illisible ou JSON invalide: %s" % exc)
    record_check["sha256_captured"] = record_sha
    result["install_record_sha256"] = record_sha
    if isinstance(parsed, dict):
        keys = set(parsed)
        if keys != EXPECTED_RECORD_KEYS:
            missing = sorted(EXPECTED_RECORD_KEYS - keys)
            extra = sorted(keys - EXPECTED_RECORD_KEYS)
            errors.append("install record: clés non conformes (manquantes=%s, supplémentaires=%s)"
                          % (missing, extra))
        expected_values = {
            "magic": INSTALL_RECORD_MAGIC,
            "version": 1,
            "suite_version": SUITE_VERSION,
            "launcher_path": LAUNCHER_PATH,
            "sudoers_path": SUDOERS_PATH,
            "trusted_dir": TRUSTED_DIR,
            "runtime_python": RUNTIME_PYTHON,
            "runtime_venv": RUNTIME_VENV,
            "sudo_rule_user": args.user,
            "installed_by_uid": 0,
        }
        for key, wanted in expected_values.items():
            actual = parsed.get(key)
            if isinstance(wanted, int) and not isinstance(wanted, bool):
                ok = isinstance(actual, int) and not isinstance(actual, bool) and actual == wanted
            else:
                ok = actual == wanted
            if not ok:
                errors.append("install record: %s=%r, attendu %r" % (key, actual, wanted))

        launcher_check = checks.get("launcher") or {}
        actual_launcher_sha = launcher_check.get("sha256")
        if parsed.get("launcher_sha256") != actual_launcher_sha:
            errors.append("install record: launcher_sha256 ne correspond pas au lanceur installé")
        if parsed.get("launcher_sha256") != EXPECTED_LAUNCHER_SHA256:
            errors.append("install record: launcher_sha256 ne correspond pas à l'empreinte Lot 4B attendue")
        if parsed.get("sudoers_sha256") != sudoers_sha:
            errors.append("install record: sudoers_sha256 ne correspond pas au fragment sudoers capturé")
        if parsed.get("sudoers_sha256") != expected_sudoers_sha:
            errors.append("install record: sudoers_sha256 ne correspond pas au hash du template attendu")

        trusted_check = checks.get("trusted") or {}
        actual_trusted = {
            name: (trusted_check.get("files") or {}).get(name, {}).get("sha256")
            for name in EXPECTED_TRUSTED_SHA256
        }
        if parsed.get("trusted_sha256") != EXPECTED_TRUSTED_SHA256:
            errors.append("install record: trusted_sha256 ne correspond pas aux empreintes attendues")
        if parsed.get("trusted_sha256") != actual_trusted:
            errors.append("install record: trusted_sha256 ne correspond pas aux fichiers trusted mesurés")

        installed_at = parsed.get("installed_at")
        if not isinstance(installed_at, str):
            errors.append("install record: installed_at non textuel")
        else:
            try:
                stamp = dt.datetime.fromisoformat(installed_at)
                if stamp.tzinfo is None:
                    raise ValueError("sans fuseau")
                record_check["installed_at"] = installed_at
            except ValueError as exc:
                errors.append("install record: installed_at invalide (%s): %s" % (installed_at, exc))

        repo_result = check_repo_path(parsed.get("repo_path", ""), errors)
        record_check["repo_path_check"] = repo_result
        record_check["sudo_rule_user"] = parsed.get("sudo_rule_user")
        record_check["runtime_python"] = parsed.get("runtime_python")
        record_check["runtime_venv"] = parsed.get("runtime_venv")
        record_check["installed_at"] = parsed.get("installed_at")
        result["repo_path"] = parsed.get("repo_path", "")

        if len(errors) == record_errors_before:
            record_check["content_verified"] = True
            record_check["sha256"] = record_sha
    elif parsed is not None:
        errors.append("install record: document JSON non objet")
    checks["install_record"] = record_check


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-only verifier for pre-existing C06 installation")
    parser.add_argument("--phase", choices=("metadata", "full"), required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--sudoers-content", default="")
    parser.add_argument("--install-record-content", default="")
    args = parser.parse_args(argv)

    if args.phase == "full" and (not args.sudoers_content or not args.install_record_content):
        parser.error("--phase full requires --sudoers-content and --install-record-content")

    errors = []
    checks = {}

    launcher = inspect_regular(Path(LAUNCHER_PATH), 0o755, "launcher", errors)
    if launcher["ok"] and launcher["sha256"] != EXPECTED_LAUNCHER_SHA256:
        launcher["ok"] = False
        launcher["reason"] = "sha256 %s != attendu %s" % (launcher["sha256"], EXPECTED_LAUNCHER_SHA256)
        errors.append("launcher %s: %s" % (LAUNCHER_PATH, launcher["reason"]))
    checks["launcher"] = launcher

    checks["trusted"] = check_trusted(errors)
    checks["runtime_venv"] = check_venv(errors)

    sudoers = inspect_regular(Path(SUDOERS_PATH), 0o440, "sudoers", errors,
                              compute_hash=False)
    checks["sudoers"] = sudoers

    record = inspect_regular(Path(INSTALL_RECORD_PATH), 0o600, "install_record", errors,
                             compute_hash=False)
    checks["install_record"] = record

    result = {
        "schema": "sxag-c06-existing-install-check-v1",
        "phase": args.phase,
        "status": "PASS",
        "reason": "",
        "errors": errors,
        "user": args.user,
        "repo_root_arg": args.repo_root,
        "repo_path": "",
        "launcher_sha256": launcher.get("sha256") if launcher.get("ok") else None,
        "sudoers_sha256": None,
        "install_record_sha256": None,
        "checks": checks,
    }

    if args.phase == "full":
        validate_full_content(args, checks, errors, result)
        # refresh top-level hashes from checks
        result["launcher_sha256"] = (checks.get("launcher") or {}).get("sha256")
        result["sudoers_sha256"] = (checks.get("sudoers") or {}).get("sha256_captured")
        result["install_record_sha256"] = (checks.get("install_record") or {}).get("sha256_captured")
        result["root_only_content_verified"] = bool(
            (checks.get("sudoers") or {}).get("content_verified")
            and (checks.get("install_record") or {}).get("content_verified"))
    else:
        # metadata only: keep booleans clear; root-only content is deliberately not read
        result["root_only_content_verified"] = False
        result["repo_path"] = ""

    if errors:
        result["status"] = "BLOCKED"
        result["reason"] = "; ".join(errors[:6])
        if len(errors) > 6:
            result["reason"] += "; ... (%d erreurs, voir errors)" % len(errors)
    else:
        if args.phase == "metadata":
            result["reason"] = (
                "existing Lot 4B installation metadata conforms; "
                "root-only contents intentionally not read in metadata phase")
        else:
            result["reason"] = (
                "existing Lot 4B installation conforms: launcher, trusted judge, "
                "runtime venv and both root-only files verified")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
