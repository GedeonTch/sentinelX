#!/usr/bin/env python3
"""sx-facts-engine.py — state, decision and report engine for SX-FACTS.

Invoked by sx-facts.sh (never directly by an orchestrator).
Inputs: environment variables (SXF_*) + raw fact files in SXF_TMP.
Effects: writes report + state.json under SXF_STATE_DIR, removes pending marker.
Exits: 0 report / 10 no-op / 5 prior interrupted run / 4 state archived / 1 error.
Python 3 stdlib only.
"""
import json, os, sys, hashlib, datetime

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

E = os.environ
TMP = E["SXF_TMP"]

def read(name, default=""):
    try:
        with open(os.path.join(TMP, name), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return default

def atomic_write(path, data):
    d = os.path.dirname(path)
    tmp = os.path.join(d, ".tmp-" + os.path.basename(path) + "-" + E["SXF_RUN_ID"])
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)

prev = None
try:
    with open(E["SXF_STATE_FILE"], encoding="utf-8") as f:
        prev = json.load(f)
except FileNotFoundError:
    prev = None
except Exception:
    prev = None

state_archived = E.get("SXF_STATE_ARCHIVED", "")
prev_interrupted = E.get("SXF_PREV_INTERRUPTED") == "1"
branch = E["SXF_BRANCH"]
head = read("head").strip()
commits = [l for l in read("commits_all").splitlines() if l.strip()]
diffcheck = read("diffcheck")
porcelain = read("porcelain")
porcelain_after = read("porcelain_after")

dirty = {}
for line in (l for l in read("dirhashes").splitlines() if l.strip()):
    code, h, path = line.split("|", 2)
    dirty[path] = {"status": code.strip(), "diff_sha256": h}
dirty_canon = json.dumps(dict(sorted(dirty.items())), sort_keys=True)
dirty_sha256 = hashlib.sha256(dirty_canon.encode()).hexdigest()

last_head = (prev or {}).get("last_success", {}).get("head", "")
prev_dirty = (prev or {}).get("dirty", {}) or {}

new_commits = []
if last_head:
    for c in commits:
        sha = c.split(" ", 1)[0]
        if sha == last_head:
            break
        new_commits.append(c)
last_head_lost = bool(last_head) and not any(c.split(" ", 1)[0] == last_head for c in commits)

p5 = {
    "print_calls": [l for l in read("p5_print").splitlines() if l],
    "sqlite3_imports": [l for l in read("p5_sqlite").splitlines() if l],
    "risk_score_assignments": [l for l in read("p5_risk").splitlines() if l],
    "dead_doc_refs": [l for l in read("p5_deadrefs").splitlines() if l][:100],
    "whitespace": [l for l in diffcheck.splitlines() if l][:50],
}
tracking_lines = [l for l in read("tracking_exists").splitlines() if l]
tracking_missing = [l.split()[1] for l in tracking_lines if l.startswith("MISSING")]
tracking_present = [l.split()[0] for l in tracking_lines
                    if l and not l.startswith("MISSING") and l != "TRACKING_FILE_ABSENT"]
tracking_absent = any(l == "TRACKING_FILE_ABSENT" for l in tracking_lines)
head_in_tracking = head in tracking_present

candidates_fp = hashlib.sha256(
    json.dumps(p5, sort_keys=True).encode()
    + json.dumps(tracking_missing, sort_keys=True).encode()
    + json.dumps(head_in_tracking).encode()
    + dirty_sha256.encode() + head.encode()
).hexdigest()

prev_candidates_fp = (prev or {}).get("candidates_fp", "")
prev_success_at = (prev or {}).get("last_success", {}).get("at", "")
prev_report = (prev or {}).get("last_success", {}).get("report", "")

# Classification of worktree modifications vs last known state
classification = {"known": [], "new": [], "unknown_flag": False}
for path, info in sorted(dirty.items()):
    old = prev_dirty.get(path)
    if old and old.get("diff_sha256") == info["diff_sha256"] and old.get("status") == info["status"]:
        classification["known"].append(path)
    else:
        classification["new"].append(path)
for path in sorted(prev_dirty):
    if path not in dirty:
        classification["new"].append(path + " [disparu]")
if new_commits and not head_in_tracking and prev:
    classification["unknown_flag"] = True

changed = (
    state_archived != "" or prev is None
    or head != last_head
    or dirty_sha256 != (prev or {}).get("last_success", {}).get("dirty_sha256", "")
    or candidates_fp != prev_candidates_fp
    or last_head_lost
)

concurrent_modification = porcelain != porcelain_after

def fmt_coverage():
    if prev_success_at:
        return prev_success_at, now()
    return "unknown (première collecte)", now()

coverage_from, coverage_end = fmt_coverage()
gap_days = ""
if prev_success_at:
    try:
        t0 = datetime.datetime.strptime(prev_success_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        gap_days = (datetime.datetime.now(datetime.timezone.utc) - t0).total_seconds() / 86400
    except ValueError:
        gap_days = ""

unrecoverable = []
if gap_days != "" and gap_days > 2:
    unrecoverable.append("Aucune exécution entre %s et %s : états intermédiaires du worktree non observés." % (prev_success_at, now()))
if last_head_lost:
    unrecoverable.append("Le dernier HEAD connu (%s) est absent de l'historique récent : re-baseline complet." % last_head[:12])
if concurrent_modification:
    unrecoverable.append("Le statut Git a changé PENDANT la collecte (travail concurrent) : modifications non attribuables enregistrées, jamais attribuées à l'automatisation.")

def state_dict(candidates_fp):
    return {
        "version": 2,
        "run_id": E["SXF_RUN_ID"],
        "last_attempt": now(),
        "last_success": {
            "at": now(),
            "head": head,
            "dirty_sha256": dirty_sha256,
            "report": prev_report if (not changed and prev_report) else report_path,
            "coverage_from": coverage_from,
        },
        "dirty": dirty,
        "candidates_fp": candidates_fp,
        "last_digest_hash": (prev or {}).get("last_digest_hash", None),
        "pending": None,
    }

report_name = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d-%H%M%S") + "-sx-facts.md"
report_path = os.path.join(E["SXF_REPORTS_DIR"], report_name)

if changed:
    lines = []
    a = lines.append
    a("# SX-FACTS report %s" % E["SXF_RUN_ID"])
    a("")
    a("- run_id: %s" % E["SXF_RUN_ID"])
    a("- started: %s / finished: %s" % (E["SXF_STARTED_AT"], now()))
    a("- exit: 0 (collecte reussie, changements observes)")
    a("")
    a("## GIT")
    a("- branch: %s" % branch)
    a("- head: %s" % head)
    a("- nouveaux commits depuis le dernier HEAD examine: %d" % len(new_commits))
    for c in new_commits[:50]:
        a("  - %s" % c)
    a("- HEAD liste comme verifie dans IMPLEMENTATION-TRACKING: %s" % ("oui" if head_in_tracking else "non"))
    a("- SHA du tracking absents du depot: %s" % (", ".join(x[:12] for x in tracking_missing) or "aucun"))
    if tracking_absent:
        a("- fichier docs/IMPLEMENTATION-TRACKING.md ABSENT (controle non effectuable)")
    a("")
    a("## CHANGES (worktree)")
    a("- modifications preexistantes connues: %d" % len(classification["known"]))
    a("- modifications nouvelles ou changees: %d" % len(classification["new"]))
    for p in classification["new"][:80]:
        a("  - %s" % p)
    a("- indication INCONNU (HEAD avance sans mise a jour tracking): %s" % ("oui" if classification["unknown_flag"] else "non"))
    a("")
    a("## P5_CANDIDATES (jamais des violations qualifies)")
    a("- print() en appel: %d" % len(p5["print_calls"]))
    for l in p5["print_calls"][:30]: a("  - %s" % l)
    a("- imports sqlite3 hors core/database.py: %d" % len(p5["sqlite3_imports"]))
    for l in p5["sqlite3_imports"][:30]: a("  - %s" % l)
    a("- affectations risk_score hors risk_scorer: %d" % len(p5["risk_score_assignments"]))
    for l in p5["risk_score_assignments"][:30]: a("  - %s" % l)
    a("- references docs vers fichiers inexistants: %d" % len(p5["dead_doc_refs"]))
    for l in p5["dead_doc_refs"][:50]: a("  - %s" % l)
    a("- anomalies espaces (git diff --check): %d" % len(p5["whitespace"]))
    for l in p5["whitespace"][:20]: a("  - %s" % l)
    a("")
    a("## COVERAGE")
    a("- periode couverte: %s -> %s" % (coverage_from, coverage_end))
    a("- dernier controle reussi anterieur: %s" % (prev_success_at or "aucun (premiere collecte)"))
    if gap_days != "":
        a("- jours depuis le dernier succes: %.2f" % gap_days)
    a("")
    a("## UNRECOVERABLE")
    for u in unrecoverable: a("- %s" % u)
    if not unrecoverable: a("- aucune")
    a("")
    a("## ERRORS")
    errs = [n + ": " + read(n + ".err") for n in ("branch", "head", "porcelain", "commits_all", "diffcheck") if "FAILED" in read(n + ".err")]
    for e2 in errs: a("- %s" % e2)
    if not errs: a("- aucune")
    a("")
    a("## SELF_CHECK")
    a("- statut Git identique avant/apres (aucune ecriture du wrapper): %s" % ("OUI" if not concurrent_modification else "NON - voir UNRECOVERABLE"))
    a("- etat anterieur archive: %s" % (state_archived or "non"))
    a("- run precedent interrompu consigne: %s" % (("OUI - jamais compte comme reussite") if prev_interrupted else "non"))
    a("")
    a("## OUTCOME")
    a("collecte complete, %d nouveaux commits, %d modifications nouvelles, %d candidates P5"
      % (len(new_commits), len(classification["new"]), sum(len(v) for v in p5.values())))
    atomic_write(report_path, "\n".join(lines) + "\n")
    atomic_write(E["SXF_STATE_FILE"], json.dumps(state_dict(candidates_fp), ensure_ascii=False, indent=1))
    try: os.remove(E["SXF_PENDING"])
    except OSError: pass
    sys.exit(5 if prev_interrupted else (4 if state_archived else 0))
else:
    # no-op: successful run without any observable change — never confused with a never-run collect
    st = prev
    st["run_id"] = E["SXF_RUN_ID"]
    st["last_attempt"] = now()
    st["last_success"] = dict(st.get("last_success", {}))
    st["last_success"]["at"] = now()
    st["last_success"]["coverage_from"] = coverage_from
    st["pending"] = None
    atomic_write(E["SXF_STATE_FILE"], json.dumps(st, ensure_ascii=False, indent=1))
    try: os.remove(E["SXF_PENDING"])
    except OSError: pass
    sys.exit(5 if prev_interrupted else 10)
