# SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 — Design Report

**Date:** 2026-12-23  
**Type:** Read-only design study — no code changes  
**Branch:** `a4-arena` (tip `bebf2db4d50b72d3fd945ffa11dee467d4ce77cc`)  
**Agent:** Kiro  
**Mission:** Define the simplest, most reliable, and most secure way for Sentinel Monitor to use `sudo` for its network discovery.

---

## 1. Current State of Discovery Behavior

### 1.1 The discovery call

`sentinel/monitor.py::check_network()` calls `_get_active_hosts(target_network, should_stop)` as its first step. That function (lines ~185–197) imports and calls `_run_nmap_ping` and `_parse_active_hosts` from `recon/device_fingerprint.py`.

```python
# sentinel/monitor.py — _get_active_hosts (lines ~185–197)
def _get_active_hosts(
    target_network: str,
    should_stop: Optional[Callable[[], bool]] = None,
) -> Optional[List[str]]:
    try:
        from recon.device_fingerprint import _run_nmap_ping, _parse_active_hosts
        xml = _run_nmap_ping(target_network, should_stop=should_stop)
        if xml is None:
            return None
        return _parse_active_hosts(xml)
    except Exception:
        return None
```

### 1.2 The ping scan command

`recon/device_fingerprint.py::_run_nmap_ping()` (lines ~487–510) builds:

```
["nmap", "-sn", "-oX", "-", target]
```

This command is passed **without `privileged=True`** to `build_nmap_command()` via `_run_nmap()` → `run_process()`. It is **never prefixed with `sudo`**. On Linux as a normal user, nmap falls back to unprivileged host discovery (ICMP echo + TCP SYN to port 443 + TCP ACK to port 80), which omits ARP discovery entirely and misses many local hosts.

The module docstring itself documents: "The ping scan needs no raw-packet privilege: it is never run through sudo."

### 1.3 MAC address recovery: ARP fallback path

After `_get_active_hosts()` returns its list (ping-discovered hosts only), `check_network()` (lines ~95–125) performs individual Scapy ARP probes:

- For each IP in `baseline` or `known_hosts` that **did not appear** in the ping result, `arp_probe(ip)` is called (via `sentinel/arp_probe.py`).
- If `arp_probe` returns `ArpProbeStatus.PRESENT`, that IP is added to `recovered` and therefore to `current_hosts`.
- Scapy's `srp()` sends a raw ARP frame via `Ether/ARP(pdst=…)`, which **also requires raw-packet privileges** (a network socket). On systems where the user has no `CAP_NET_RAW`, this returns `ArpProbeStatus.ERROR`.

For the `mac_change` check (lines ~135–160), after the ARP fallback: if a host was in `arp_results`, the MAC is taken from `result.mac`. Otherwise `_get_arp_mac(ip)` is called, which reads the system ARP cache (`arp -n` / `ip -4 neigh`) — **no network traffic, no privileges needed**.

### 1.4 Role of `recon/device_fingerprint.py` for the monitor

`device_fingerprint.py` has two functions the monitor reuses:

| Function | Used by monitor | Does what |
|---|---|---|
| `_run_nmap_ping(target, should_stop)` | Yes (via `_get_active_hosts`) | Runs `nmap -sn -oX - <target>`, unprivileged, returns XML string |
| `_parse_active_hosts(xml)` | Yes (via `_get_active_hosts`) | Extracts IPs of hosts with `status state="up"` and `addrtype="ipv4"` |
| `_extract_mac_hostname(ip, xml)` | Not used by monitor | Extracts `<address addrtype="mac">` from ping XML |

`_parse_active_hosts` only extracts IPv4 addresses — it deliberately ignores `<address addrtype="mac">` elements. No existing path hands MAC addresses from the ping XML into the monitor.

### 1.5 `sentinel/arp_probe.py`

`arp_probe.py` sends one Scapy ARP request for one IPv4 address. It returns `ArpProbeStatus.PRESENT` with a MAC, `NOT_OBSERVED` (host did not answer), or `ERROR` (Scapy missing, permission denied, or unexpected error). It is called:
- In `check_network()` for every baseline/known host not seen by ping (ARP recovery path).
- In `_get_arp_mac(ip)` for the mac_change check fallback.

It has no network-range capability, no XML output, and no sudo mechanism.

---

## 2. The Existing sudo Mechanism and Its Limits

### 2.1 What `core/nmap_privileges.py` does

`build_nmap_command(cmd, privileged=True)` prepends `sudo_path` to the nmap argv when **all three** conditions hold: platform is Linux, effective UID is non-zero, and `privileged=True` was passed. It uses `shutil.which("sudo")` to locate sudo. If sudo is not found, it raises `SudoUnavailable`.

**Subprocess handling:**
- Commands are always lists (`shell=False`, never `shell=True`).
- `stdin`, `stdout`, `stderr` are **not** redirected inside `build_nmap_command` — that is the caller's responsibility.
- In the interruptible path (`core/process_control._run_interruptible`), stdout/stderr go to `tempfile.TemporaryFile()`. **stdin is not redirected**, which means the child (and therefore sudo) inherits the parent's stdin, i.e., the terminal when one is present.
- In the non-interruptible path (`subprocess.run(..., capture_output=True)`), stdin is implicitly `/dev/null` (Python default for `capture_output=True`), which causes sudo to exit non-interactively with an authentication error.
- `sudo -E` is explicitly excluded. `sudo -S` is explicitly excluded. No password is passed.

**Security controls in place:**
1. Only nmap executables are accepted — `ValueError` for anything else.
2. No `shell=True` anywhere.
3. No `-E` (environment forwarding).
4. No `-S` (stdin password).
5. No credential storage.
6. Root process (UID 0) is returned the original command unchanged — no double-sudo.
7. Windows / non-Linux returns the command unchanged.

### 2.2 Existing callers

| Module | Function | Privileged flag | Why |
|---|---|---|---|
| `recon/device_fingerprint.py` | `_run_nmap_os(ip)` | `privileged=True` | OS detection (`-O`) needs raw packets |
| `detect/tcp_scan.py` | (stealth profile) | `privileged=True` | TCP SYN scan (`-sS`) |
| `detect/udp_scan.py` | `_run_nmap_udp(...)` | `privileged=True` | UDP scan (`-sU`) |
| `recon/device_fingerprint.py` | `_run_nmap_ping(target)` | `privileged=False` | Ping scan stays unprivileged by design |

### 2.3 Limits for Sentinel Monitor's discovery use case

The existing mechanism was designed for the **audit scan pipeline** (`netlab scan`), where:
- The user is seated at a terminal, has already seen the privilege notice (`PRIVILEGED_NMAP_NOTICE`), and manually confirmed the scan.
- Sudo asks once and the cache covers the remaining OS/TCP/UDP calls within the same session (a few minutes total).

For **Sentinel Monitor** (long-running loop, `netlab sentinel start`), the limits are:

1. **The discovery call is not privileged.** `_get_active_hosts` calls `_run_nmap_ping` without `privileged=True`, so ARP-based discovery never happens. Local hosts that only respond to ARP (many embedded devices, sleeping machines) are invisible.

2. **No MAC from the ping scan.** `_parse_active_hosts` discards `<address addrtype="mac">` entries. Even if sudo were added, the monitor has no code path to extract MACs from ping XML and use them for `mac_change` detection.

3. **Scapy ARP probes fail without privileges.** `arp_probe()` calls Scapy `srp()` which needs `CAP_NET_RAW`. On a normal user without that capability, every probe returns `ERROR`. The recovery path and the mac_change path are both blind.

4. **sudo cache expiry in a long-running monitor.** The default sudo cache TTL is 15 minutes (`timestamp_timeout=15`). A monitor running for hours will face repeated authentication prompts. If no terminal is present (cron, service launch), authentication fails silently and the discovery degrades.

5. **`subprocess.run(capture_output=True)` path closes stdin.** When `should_stop` is `None` (which it currently is in the non-interruptible path), `subprocess.run` with `capture_output=True` redirects stdin to `subprocess.DEVNULL`, which causes sudo to fail with "no terminal available" on first call. The fix: use the interruptible path (`run_process` with a `should_stop` predicate, which uses `subprocess.Popen` without stdin redirection), or explicitly pass `should_stop` from the monitor.

---

## 3. The Recommended Minimal Solution

### 3.1 Principle

Replace the current unprivileged discovery call in `_get_active_hosts()` with a privileged Nmap ARP discovery using the **existing** `build_nmap_command(cmd, privileged=True)` mechanism from `core/nmap_privileges.py`. Add a small MAC-extraction function in `sentinel/monitor.py` or extend `_parse_active_hosts` to also return MACs.

**No new architecture, no new privilege mechanism, no new abstraction layer.**

### 3.2 The new discovery command

```
nmap -sn -PR -n -oX - <cidr>
```

Explanation:
- `-sn`: host discovery only, no port scan.
- `-PR`: ARP ping — the technique that works on local networks and reveals every IPv4 host, plus their MAC addresses, in a single pass.
- `-n`: disable DNS resolution (faster, avoids DNS dependency).
- `-oX -`: XML output to stdout.

On Linux as a normal user, nmap requires raw-packet access to send ARP frames. With `privileged=True`, `build_nmap_command` prepends `sudo`.

### 3.3 What replaces what

| Current | Replacement |
|---|---|
| `_get_active_hosts` → `_run_nmap_ping` → unprivileged `nmap -sn` | `_get_active_hosts` → new privileged `nmap -sn -PR -n`, via `build_nmap_command(privileged=True)` |
| Scapy ARP probes for known hosts that did not respond to ping | Removed: a single privileged Nmap ARP pass covers all hosts, including those that only answer ARP |
| `_get_arp_mac` for mac_change (passive ARP cache read) | Replaced with MAC addresses extracted from the privileged Nmap XML |

### 3.4 The privilege scope

Only the discovery subprocess is elevated. Everything else — Python process, SQLite reads/writes, event persistence, baseline management, TCP scan — stays at the normal user UID. This matches the DEC-05 principle and the architecture of `nmap_privileges.py`.

---

## 4. Exact Flow of a Discovery Cycle with sudo

A single Sentinel Monitor cycle, with sudo added to discovery:

**Step 1 — Build the privileged discovery command**
```python
base_cmd = ["nmap", "-sn", "-PR", "-n", "-oX", "-", target_network]
cmd = build_nmap_command(base_cmd, privileged=True)
# → ["/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", "192.168.1.0/24"]
# on Linux non-root; unchanged on Windows or if already root
```

**Step 2 — Run via `run_process(cmd, timeout, should_stop)`**  
`should_stop` from the monitor is passed. This routes through `_run_interruptible`, which uses `subprocess.Popen(cmd, stdout=tempfile, stderr=tempfile)` **without redirecting stdin**, so sudo can display its password prompt on the inherited terminal.

**Step 3 — sudo authentication prompt (first cycle or after cache expiry)**  
sudo displays `[sudo] password for <user>:` on the terminal. The user types their password. sudo caches the credential for 15 minutes (default). The nmap process runs and sends ARP frames.

**Step 4 — Parse XML output**  
The XML contains `<host>` elements with both `<address addrtype="ipv4">` and `<address addrtype="mac">` entries. Two results are extracted:
- `active_ips: List[str]` — existing `_parse_active_hosts(xml)`, unchanged.
- `host_macs: Dict[str, str]` — new extraction via `_extract_mac_hostname` logic (already exists in `device_fingerprint.py`), called once per returned IP, or via a new `_parse_active_hosts_with_macs(xml)` function.

**Step 5 — `_get_active_hosts` returns `List[str]` (all ARP-visible hosts)**  
The monitor's `ping_hosts` list now includes hosts that previously only responded to ARP. The `recovered` list from individual Scapy probes is now empty (all hosts are found in the single pass).

**Step 6 — MAC-based `mac_change` detection**  
Instead of calling `_get_arp_mac(ip)` (passive ARP cache read) or `arp_probe(ip)` (Scapy), the monitor reads MACs directly from the privileged Nmap XML result of Step 4. No additional network traffic.

**Step 7 — TCP scan and event pipeline**  
Unchanged from current behavior.

**Step 8 — Subsequent cycles (within sudo cache TTL)**  
`sudo nmap -sn -PR -n ...` runs without a password prompt. The cycle is fully automated.

**Step 9 — `should_stop` checked before and during discovery**  
`_checkpoint(should_stop)` is called between probes. During the nmap process itself, `_run_interruptible` polls `should_stop` every `POLL_INTERVAL` (0.1 s) and calls `proc.terminate()` → `proc.kill()` if a stop is requested. `ScanInterrupted` propagates as a `BaseException`, bypassing all `except Exception` handlers. The cycle is abandoned cleanly.

---

## 5. Expected sudo Prompt and Cache Behavior — Seven Scenarios

### Scenario 1 — User starts Sentinel Monitor from a terminal

The first cycle calls `sudo nmap -sn -PR -n -oX - 192.168.1.0/24`. sudo displays its password prompt on the terminal. The user types their password. nmap runs and returns ARP results. Cycle completes.

**Requirement:** The user must have `sudo` permission for `nmap` (either general sudo, or a specific sudoers entry like `<user> ALL=(ALL) NOPASSWD: /usr/bin/nmap`). The monitor should display an informational message before first discovery explaining that sudo will be requested for the discovery process (analogous to `PRIVILEGED_NMAP_NOTICE` in the scan pipeline).

### Scenario 2 — nmap requests the sudo password

This occurs on the first cycle, or after cache expiry (see Scenario 4). The password prompt goes to the terminal inherited from the monitor. No password is captured by Python. The `subprocess.Popen` call does not redirect stdin, so the user interacts directly with sudo. After successful authentication, the nmap process runs normally.

### Scenario 3 — Multiple discovery cycles within cache TTL (default 15 min)

Subsequent calls to `sudo nmap -sn -PR -n ...` run **without prompting**. sudo reads the cached credential from its timestamp file (typically under `/run/sudo/ts/` or `/var/run/sudo/ts/`). The user experiences no interruption.

### Scenario 4 — sudo cache expires during continued monitoring

After the cache TTL elapses, the next cycle's discovery call causes sudo to prompt again. If a terminal is still available (interactive session), the user is prompted. The cycle waits for input.

**Risk:** This is a blocking wait inside `_get_active_hosts`. The monitor appears to stall. With `should_stop` passed, `_run_interruptible` polls every 0.1 s — but `proc.wait(timeout=0.1)` returns `TimeoutExpired`, the loop continues checking `should_stop`, and the nmap process keeps running. The wait-for-password behavior is entirely within sudo/nmap, not in Python. The monitor does not hang in an uninterruptible state.

**Mitigation:** A sudoers entry with `NOPASSWD` for nmap eliminates re-authentication entirely (see Section 7, Risk 1). This is the standard production recommendation.

### Scenario 5 — No interactive terminal available (service, cron, background launch)

When there is no TTY, `sudo` exits immediately with:
```
sudo: a terminal is required to read the password
```
(or `sudo: no tty present and no askpass program specified`)

nmap is never launched. The process exits with a non-zero return code. The `run_process` / `_run_interruptible` call returns a `CompletedProcess` with `returncode != 0`. `_run_nmap` logs a warning and returns `None`. `_get_active_hosts` returns `None`. `ping_failed = True`. The monitor follows the `ScanFailedError` or `ScanDegradedError` path depending on whether ARP probes (now merged into the discovery) provide alternatives.

**This is an explicit, controlled failure — not a silent empty result.** The existing `ScanFailedError` / `ScanDegradedError` contract is preserved.

**Mitigation:** A `NOPASSWD` sudoers entry for nmap is the standard solution for headless deployments.

### Scenario 6 — User refuses authentication or authentication fails

sudo exits with a non-zero return code and stderr such as `sudo: authentication failed`. nmap is not launched. The behavior is identical to Scenario 5: `returncode != 0` → `_run_nmap` returns `None` → `_get_active_hosts` returns `None` → `ping_failed = True`. The monitor enters the degraded/failed path and does **not** treat this as an empty network.

This matches the existing behavior documented in `test_scan_sudo.py::TestPrivilegeFailures::test_udp_auth_failure_is_not_an_empty_success`.

### Scenario 7 — User interrupts monitoring during discovery

`should_stop` is set to return `True`. The polling loop in `_run_interruptible` detects this, calls `proc.terminate()` on the nmap/sudo subprocess, waits `STOP_GRACE` (5 s), then `proc.kill()`. `ScanInterrupted` (a `BaseException`) is raised. `_get_active_hosts` does not catch `BaseException` — `ScanInterrupted` propagates through `check_network()` to the monitor manager, which shuts down cleanly. No partial observation is recorded.

---

## 6. Files and Functions to Modify at Implementation Time

### 6.1 `sentinel/monitor.py` — primary change location

| Function | Change | Rationale |
|---|---|---|
| `_get_active_hosts(target_network, should_stop)` | Replace call to `_run_nmap_ping` with a new privileged `nmap -sn -PR -n` call via `build_nmap_command(privileged=True)` | Enables ARP-based discovery as a normal user |
| New: `_parse_active_hosts_with_macs(xml)` or inline | Extract `(ip, mac)` pairs from the privileged ping XML | Provides MAC data without a second network call |
| `check_network()` — ARP probe loop | Remove individual Scapy probes for known hosts (or keep as fallback, see Section 7, Risk 3) | Privileged Nmap ARP pass already covers all hosts |
| `check_network()` — mac_change block | Use MAC from Nmap XML instead of `_get_arp_mac(ip)` | Single pass, consistent data source |

Imports to add: `from core.nmap_privileges import build_nmap_command, SudoUnavailable`

### 6.2 `recon/device_fingerprint.py` — optional reuse

| Function | Change | Rationale |
|---|---|---|
| `_extract_mac_hostname(ip, xml)` | None required — already handles `<address addrtype="mac">` | Can be reused directly by the monitor |

If the monitor imports `_extract_mac_hostname`, it gains MAC extraction without code duplication. This is a simple import addition.

Alternatively, `_parse_active_hosts` can be extended to return a `Dict[str, str]` (IP → MAC) alongside the IP list, but this changes the function signature used by existing callers. The cleaner option is a **new function** `_parse_active_hosts_with_macs(xml) -> Tuple[List[str], Dict[str, str]]` in `device_fingerprint.py`, called only by the monitor.

### 6.3 `core/nmap_privileges.py` — no change required

The existing `build_nmap_command(cmd, privileged=True)` mechanism handles the new call without modification. No new flag, no new function.

### 6.4 Privilege notice for the monitor

A new constant analogous to `PRIVILEGED_NMAP_NOTICE` should be added, specific to Sentinel Monitor, to be displayed at `sentinel start` time. This can be placed in `core/nmap_privileges.py` or in `sentinel/monitor.py`. It should explain that the discovery subprocess will use sudo, and recommend the `NOPASSWD` sudoers entry for headless operation.

---

## 7. Identified Risks and Their Treatment

### Risk 1 — Repeated sudo prompts in long-running sessions

**Risk:** The 15-minute default sudo cache TTL causes repeated interactive prompts in a multi-hour monitoring session.

**Treatment:** Document the recommended sudoers entry:
```
<user> ALL=(ALL) NOPASSWD: /usr/bin/nmap
```
or more restrictive:
```
<user> ALL=(ALL) NOPASSWD: /usr/bin/nmap -sn -PR -n -oX - *
```
This is standard practice for monitoring tools. It is not a secret — it is an explicit authorization decision by the system administrator. SentinelX must document it in the monitor README and in the `netlab doctor` output for Sentinel-specific checks.

**Absolute prohibition:** No `sudo -S`, no password in any variable, file, config, or log. Never implemented. The user types their password directly into sudo's terminal prompt.

### Risk 2 — No terminal available (headless deployment)

**Risk:** Without a TTY, sudo fails immediately, every discovery cycle fails, and the monitor runs in a permanently degraded state.

**Treatment:** The failure is explicit (`ping_failed=True`, `ScanDegradedError` or `ScanFailedError`). It is never silent or misread as an empty network. The `NOPASSWD` sudoers entry resolves this entirely. `netlab doctor` should check: (a) whether sudo is available, (b) whether `sudo -n nmap --version` succeeds (i.e., whether NOPASSWD is configured), and report the result clearly.

### Risk 3 — Discovery failure treated as empty network

**Risk:** A sudo authentication failure, timeout, or crash returns `None` from `_get_active_hosts`, which sets `ping_failed=True`. This must never be misread as "no hosts present."

**Treatment:** The existing contract already handles this. `ping_failed=True` with no ARP probe results raises `ScanFailedError`. With ARP probe results (if the probe path is kept as a fallback), it raises `ScanDegradedError`. The invariant "insufficient assessment is never presented as clean" (steering §H) is preserved.

If the Scapy ARP probes are removed (see §3.3), the fallback path is gone. For the case where the privileged Nmap discovery fails but the network is known from the baseline, the monitor should still be able to signal `ScanDegradedError` with `current_hosts=[]` (and `ping_failed=True`), which is not the same as a confirmed empty network. The existing `ScanFailedError` path handles this correctly.

### Risk 4 — MAC addresses absent from Nmap XML in some conditions

**Risk:** Nmap only includes `<address addrtype="mac">` for hosts on the same LAN segment (layer 2 adjacent). For hosts reached through a router, only the router's MAC appears. This is expected behavior for ARP.

**Treatment:** If `nmap -sn -PR` returns a host IP without a MAC (the host is on a different subnet, or the MAC was not captured), the MAC field is simply empty — identical to the current behavior when `_get_arp_mac` returns `""`. No `mac_change` event is raised for a host with an empty baseline MAC or an empty observed MAC. The existing `mac_change` check in `check_network()` already handles this: `if current_mac and entry.mac and current_mac != entry.mac.lower()`.

### Risk 5 — `nmap -PR` behavior when ARP replies are slow

**Risk:** On busy networks, some ARP replies may arrive after the scan timeout. With the default timing (`-T3`), nmap uses a 300-second host timeout for ARP probes — this is effectively immediate. However, the monitor's existing `run_process` timeout (default 300 s) could truncate a slow scan.

**Treatment:** The timeout passed to `run_process` for the discovery call should be configurable or set generously (120–300 s). The existing mechanism handles timeouts cleanly: a `TimeoutExpired` exception → `_run_nmap` returns `None` → `ping_failed=True`. It is not an empty result.

### Risk 6 — Interaction with SENTINEL-NETID-01 (empty gateway MAC)

**Risk:** At startup, the gateway MAC may be temporarily unavailable, producing `gateway_mac=""` in the `NetworkIdentity`. This is an existing tracked issue (SENTINEL-NETID-01, `docs/MASTER-REFERENCE.md` §6.3). The privileged Nmap discovery does not change this behavior — it replaces ARP discovery of **observed hosts**, not gateway identity resolution.

**Treatment:** No action needed in this mission scope. SENTINEL-NETID-01 remains a separate ticket.

### Risk 7 — DEC-05 compatibility

**Risk:** DEC-05 (§5 MASTER-REFERENCE) mandates that `creds` commands refuse to run as root (UID 0). The question is whether adding sudo to Nmap discovery affects this.

**Treatment:** Only the nmap subprocess is elevated. The Python Sentinel Monitor process UID never changes. `os.geteuid()` for the Python process remains the user's UID. DEC-05 checks `os.geteuid() == 0` — this continues to work correctly. The constraint is **explicitly preserved**.

---

## 8. Test Plan and Acceptance Criteria

### 8.1 Distinction: simulated vs. real Linux + sudo tests

**Simulated (can run in CI without sudo):**
- Unit tests with monkeypatched `build_nmap_command`, `is_linux`, `effective_uid`.
- Tests that verify the command argv built for the discovery call includes `sudo` / does not include `sudo` under the right conditions.
- Tests that verify that a non-zero return code from the nmap process is never treated as an empty discovery result.
- Tests that verify MAC extraction from XML.
- Tests that verify `ScanDegradedError` / `ScanFailedError` paths.

**Real Linux + sudo (require an authorized lab environment):**
- End-to-end: `netlab sentinel start` on a real network, ARP discovery returns local hosts including those invisible to unprivileged ping.
- Actual sudo prompt appears on first cycle; subsequent cycles within TTL run without prompt.
- With NOPASSWD, no prompt appears at all.
- Sentinel Monitor process UID confirmed as non-root throughout.
- Files in `~/.netlab/sentinel/` owned by the non-root user.

### 8.2 Test areas (10 required)

**Area 1 — Discovery command argv with sudo**

*Simulated:* In `test_sentinel_monitor.py` (or a new `test_sentinel_monitor_sudo.py`), monkeypatch `is_linux` → True, `effective_uid` → 1000, `shutil.which` → returns `/usr/bin/sudo`. Call `_get_active_hosts("192.168.1.0/24")` with the new privileged path. Assert the subprocess receives `["/usr/bin/sudo", "nmap", "-sn", "-PR", "-n", "-oX", "-", "192.168.1.0/24"]`. Assert `-E` is absent. Assert `shell=False` (no `shell=True` in kwargs).

**Area 2 — Only the nmap subprocess is elevated**

*Simulated:* After the discovery call, assert `os.getuid()` / `os.geteuid()` of the Python process is unchanged. Assert the SQLite connection is opened as the normal user. Assert no `subprocess.Popen` call in `check_network` has `preexec_fn=os.setuid` or similar.

*Real:* `netlab sentinel start`; `ps aux` shows the Python process owned by the user, not root. `ls -la ~/.netlab/sentinel/` shows files owned by the user.

**Area 3 — Correct IP and MAC extraction from privileged Nmap XML**

*Simulated:* Provide synthetic Nmap XML with `<address addrtype="ipv4" addr="192.168.1.10"/>` and `<address addrtype="mac" addr="11:22:33:44:55:66"/>` for one host, and a second host with IP only (no MAC). Assert `_parse_active_hosts_with_macs(xml)` returns `(["192.168.1.10", "192.168.1.20"], {"192.168.1.10": "11:22:33:44:55:66", "192.168.1.20": ""})`.

**Area 4 — New host detection**

*Simulated:* `_get_active_hosts` returns `["192.168.1.10", "192.168.1.99"]`; baseline contains only `192.168.1.10`. Assert `candidate_changes` contains one `new_host` for `192.168.1.99`. Verify baseline and known_hosts hosts are not flagged again.

*Real (lab):* Add a new device on the monitored subnet. Verify it appears as a `new_host` event in the next cycle.

**Area 5 — MAC change detection**

*Simulated:* Privileged Nmap XML returns IP `192.168.1.10` with MAC `aa:bb:cc:dd:ee:ff`; baseline stores `11:22:33:44:55:66` for that IP. Assert `candidate_changes` contains one `mac_change` event.

*Real (lab):* Change a VM's MAC address. Verify the event appears.

**Area 6 — sudo authentication failure is not an empty network result**

*Simulated:* Mock `run_process` to return `CompletedProcess(returncode=1, stdout="", stderr="sudo: authentication failed")`. Assert `_get_active_hosts` returns `None`. Assert `check_network` raises `ScanFailedError` (or `ScanDegradedError` with `ping_failed=True`). Assert no `current_hosts = []` path produces a "network is clean" report.

*Note:* Analogous test already exists for UDP in `test_scan_sudo.py::TestPrivilegeFailures::test_udp_auth_failure_is_not_an_empty_success`.

**Area 7 — No terminal: explicit failure, never silent**

*Simulated:* Mock `run_process` to return `CompletedProcess(returncode=1, stdout="", stderr="sudo: a terminal is required to read the password")`. Assert `_get_active_hosts` returns `None`. Assert the monitor raises `ScanFailedError` or `ScanDegradedError`.

*Note:* Analogous test already exists for UDP in `test_scan_sudo.py::TestPrivilegeFailures::test_udp_without_terminal_is_not_an_empty_success`.

**Area 8 — Interruption and timeouts**

*Simulated:* `should_stop` returns `True` after first poll. Assert `ScanInterrupted` propagates from `_get_active_hosts` and is not caught by `except Exception:`. Assert nmap process is terminated.

*Simulated:* Mock `run_process` to raise `subprocess.TimeoutExpired`. Assert `_get_active_hosts` returns `None` (timeout is treated as a failed scan, not an empty network).

**Area 9 — Failed discovery never yields a "no hosts" observation**

*Simulated:* `_get_active_hosts` returns `None` (ping_failed=True). `arp_probe` returns `ERROR` for all baseline hosts (or Scapy probes are removed and there are no fallback paths). Assert `ScanFailedError` is raised, not `CycleObservations(current_hosts=[])`.

This test is the inverse of the guard `NOT_OBSERVED ≠ ABSENT` from steering §H.

**Area 10 — Non-regression of `core/nmap_privileges.py` and existing sentinel tests**

*Simulated:* Run the full `tests/test_scan_sudo.py` suite and `tests/test_sentinel_monitor.py` suite. All tests that existed before this change must continue to pass. The ping discovery must still be unprivileged when called from `device_fingerprint.fingerprint()` (the audit path is unchanged). Assert `_run_nmap_ping` in `device_fingerprint.py` does not receive `privileged=True`.

---

## Absolute Prohibitions — Verification

The following are explicitly **absent** from the proposed solution:

| Prohibition | Status |
|---|---|
| `sudo -S` | ✗ ABSENT — `build_nmap_command` explicitly excludes it |
| Password in any variable, file, config, or log | ✗ ABSENT — user types directly into sudo's prompt |
| `shell=True` | ✗ ABSENT — commands are always lists, `run_process` never uses `shell=True` |
| `sudo -E` | ✗ ABSENT — `build_nmap_command` explicitly excludes it |
| Sentinel Monitor Python process running as root | ✗ ABSENT — only the nmap subprocess is elevated |
| Custom caching mechanism | ✗ ABSENT — sudo's native cache is used without modification |
| Scope widened to `netlab scan` | ✗ ABSENT — discovery change is confined to `_get_active_hosts` in `sentinel/monitor.py` |
| Multiple abstraction layers or separate privileged service | ✗ ABSENT — reuses existing `build_nmap_command` directly |

## Security Rules — Verification

| Security rule | Preserved |
|---|---|
| Main Sentinel Monitor process stays under normal user UID | ✓ Only the nmap subprocess is elevated via sudo |
| SQLite and persistent files owned by that user | ✓ Python process UID unchanged; `~/.netlab/sentinel/` written by Python, not by nmap |
| Only the discovery Nmap subprocess is elevated | ✓ TCP scan, ARP probe (if retained), baseline operations all stay unprivileged |
| `sudo netlab sentinel monitor start` must NOT become a workaround | ✓ The Python process itself does not need root; `sudo nmap` is handled internally |
| DEC-05 root restrictions unchanged | ✓ `os.geteuid() == 0` check for creds commands is unaffected by subprocess elevation |
| Compatibility with `core/nmap_privileges.py` security controls | ✓ The proposed change calls `build_nmap_command(cmd, privileged=True)`, which applies all existing controls |

---

## Verdict: RECOMMENDED

The approach is sound. Using `build_nmap_command(privileged=True)` with `nmap -sn -PR -n -oX -` for Sentinel Monitor discovery is the natural extension of the existing mechanism, requires modification of only one internal function (`_get_active_hosts`), and directly solves both the missing-host and missing-MAC problems in a single privileged pass.

The solution inherits all security controls already validated in `test_scan_sudo.py`. The sudo prompt and cache behavior are deterministic. Failure modes are explicit and already handled by the existing `ScanFailedError` / `ScanDegradedError` contract — a failed or refused sudo call is never treated as an empty network.

The one production consideration worth documenting prominently is the `NOPASSWD` sudoers entry for headless or long-running deployments. This is a standard, well-understood system administration step, not a security risk — it is the same approach used by other network monitoring tools (Zabbix, Nagios, etc.). It must be documented in the monitor README and checked by `netlab doctor`.

There are no blocking obstacles. The reservations above (sudo re-prompting on cache expiry, no-terminal failure mode, possible absent MAC for routed hosts) are either mitigated by the `NOPASSWD` recommendation or already handled by existing error contracts.

---

*Report generated by design study SENTINEL-MONITOR-DISCOVERY-SUDO-DESIGN-01 (read-only).*  
*No code was modified. No commits were made.*
