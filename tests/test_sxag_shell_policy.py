"""Politique Shell de l'agent principal : allow, garde-fous ask/deny et lecture seule.

Tests hermetiques : la semantique last-match-wins et les motifs sont verifies
sur le rendu de l'adapter ; la resolution reelle par le backend Desktop est
prouvee separement par les preuves operationnelles.
"""

from __future__ import annotations

import json

from sxag.harness import operational
from sxag.tools import opencode_adapter as adapter


def _render() -> dict:
    manifest = adapter.load_manifest()
    config, _ = adapter.render_artifacts(manifest)
    return json.loads(config)


def test_principal_shell_policy_is_allow_then_ask():
    expected = adapter.shell_permissions()
    assert expected == operational.expected_shell_permissions()
    assert len(expected) == len({rule["resource"] for rule in expected})
    assert expected[0] == {
        "action": "shell", "resource": "*", "effect": "allow"
    }
    ask = [rule for rule in expected if rule["effect"] == "ask"]
    deny = [rule for rule in expected if rule["effect"] == "deny"]
    # sudo n'est plus refuse par une regle SXAG globale : pas de deny shell.
    assert ask and not deny
    assert expected == [expected[0], *ask, *deny]
    assert not ({rule["resource"] for rule in ask} & {rule["resource"] for rule in deny})
    document = _render()
    shell_rules = [
        rule for rule in document["permissions"] if rule["action"] == "shell"
    ]
    assert shell_rules == expected
    assert operational.shell_permissions_ordered(document["permissions"])
    assert not hasattr(adapter, "SHELL_ALLOWLIST")
    assert not hasattr(adapter, "shell_allow_permissions")


def test_sensitive_shell_operations_require_confirmation_or_are_allowed():
    rules = adapter.shell_permissions()
    allowed = (
        "git status",
        "git diff",
        "git log --oneline -5",
        "git add sxag/tools/opencode_adapter.py",
        'git commit -m "fix shell permissions"',
        'git commit -m "avoid rm -rf usage"',
        "git push origin main",
        "git clean -n",
        "git reset --soft HEAD~1",
        "rm -i notes.txt",
        "python3 -m pytest tests/test_sxag_lot5_adapter.py",
        "echo hi > inside.txt",
        "echo hi 2>/dev/null",
        "ls /tmp",
        # `sudo` n'est pas bloque par une regle SXAG ; l'authentification Linux
        # reste geree par l'hôte. Une commande sudo ordinaire est donc autorisee.
        "sudo ls",
        "FOO=1 sudo ls",
        "/usr/bin/sudo ls",
        "env -i sudo ls",
        'bash -c "sudo ls"',
        # Un `sudo` devant une operation destructive n'est pas intercepte par les
        # garde-fous `rm` (motifs ancrees en debut de commande) : `sudo` lui-meme
        # est autorise, conformement a la mission (pas de refus ni d'ask
        # repetitif sur `sudo`).
        "sudo rm -rf build",
    )
    ask = (
        "rm -rf build",
        "rm -fr build",
        "rm --recursive build",
        "rm -f build",
        "rm -f -v notes.txt",
        "FOO=1 rm -rf build",
        "/bin/rm -rf build",
        'bash -c "rm -rf build"',
        "git reset --hard HEAD",
        "git -C repo reset --hard",
        "git clean -fd",
        "git clean . --force",
        "git push --force origin main",
        "git push -f origin main",
        "git push origin +main",
        "echo hi > /tmp/outside.txt",
        "echo hi >> /etc/passwd",
        "echo hi > ../outside.txt",
        "echo hi > ~/outside.txt",
        "echo hi > $HOME/outside.txt",
        "nmap -sn 192.0.2.1",
        "masscan 192.0.2.1",
        "nc -zv 192.0.2.1 80",
        "zmap 192.0.2.1",
    )
    denied = ()
    for command in allowed:
        assert operational.shell_effect(rules, command) == "allow", command
    for command in ask:
        assert operational.shell_effect(rules, command) == "ask", command
    for command in denied:
        assert operational.shell_effect(rules, command) == "deny", command
    # Un message de commit citant les mots sensibles reste autorise.
    assert operational.shell_effect(
        rules,
        'git commit -m "avoid sudo, rm -rf, git reset --hard and git push --force"',
    ) == "allow"


def test_shell_policy_tampering_is_rejected():
    expected = adapter.shell_permissions()
    assert operational.shell_permissions_ordered(expected)
    assert not operational.shell_permissions_ordered([])
    assert not operational.shell_permissions_ordered(list(reversed(expected)))
    assert not operational.shell_permissions_ordered(expected[1:])
    assert not operational.shell_permissions_ordered(
        expected + [{"action": "shell", "resource": "rm -rf /", "effect": "allow"}]
    )
    assert not operational.shell_permissions_ordered(
        expected + [{"action": "shell", "resource": "*", "effect": "deny"}]
    )
    duplicated = expected + [expected[1]]
    assert not operational.shell_permissions_ordered(duplicated)
    reordered = list(expected)
    # Un garde-fou ask place avant shell * allow serait neutralise.
    allow = reordered.pop(0)
    reordered.insert(1, allow)
    assert not operational.shell_permissions_ordered(reordered)
    weakened = [
        {**rule, "effect": "allow"} if rule["effect"] == "ask" else rule
        for rule in expected
    ]
    assert not operational.shell_permissions_ordered(weakened)


def test_specialists_keep_shell_deny_after_the_global_policy():
    document = _render()
    global_rules = document["permissions"]
    for name, agent in document["agents"].items():
        rules = agent["permissions"]
        assert {
            "action": "shell", "resource": "*", "effect": "deny"
        } in rules, name
        assert [
            rule for rule in rules if rule["action"] == "shell"
        ] == [{"action": "shell", "resource": "*", "effect": "deny"}], name
        merged = global_rules + rules
        assert operational.agent_read_only_permissions_ok(
            merged, shell_policy=True
        ), name
        for command in (
            "git status",
            "rm -rf build",
            "git reset --hard HEAD",
            "git push --force origin main",
            "nmap -sn 192.0.2.1",
            "sudo ls",
        ):
            assert operational.shell_effect(merged, command) == "deny", (name, command)
        altered = merged + [
            {"action": "shell", "resource": "git status", "effect": "allow"}
        ]
        assert not operational.agent_read_only_permissions_ok(
            altered, shell_policy=True
        ), name


def test_run_prompt_auto_rejects_pending_ask_permissions(monkeypatch, tmp_path):
    from sxag.harness import desktop

    service = desktop.DesktopService.__new__(desktop.DesktopService)
    calls = []
    polls = {"session": 0}

    def fake_request(method, path, body=None, timeout=90):
        calls.append((method, path, body))
        if method == "POST" and path == "/api/session":
            return {"data": {"id": "ses_shell_policy"}}
        if method == "POST" and path == "/api/session/ses_shell_policy/prompt":
            return {}
        if method == "GET" and path == "/api/session/ses_shell_policy/permission":
            if polls["session"] == 0:
                return {
                    "data": [
                        {
                            "id": "perm_1",
                            "action": "shell",
                            "resources": ["rm -rf build"],
                        }
                    ]
                }
            return {"data": []}
        if (
            method == "POST"
            and path == "/api/session/ses_shell_policy/permission/perm_1/reply"
        ):
            return {}
        if method == "GET" and path == "/api/session/ses_shell_policy":
            polls["session"] += 1
            outcome = "failed" if polls["session"] > 1 else "running"
            return {"data": {"outcome": outcome}}
        if method == "GET" and path.startswith("/api/session/ses_shell_policy/message"):
            return {"data": []}
        raise AssertionError((method, path, body))

    monkeypatch.setattr(service, "request", fake_request)
    monkeypatch.setattr(desktop.time, "sleep", lambda _: None)
    result = service.run_prompt(
        directory=tmp_path,
        title="ask rejected",
        prompt="run rm -rf build",
        auto_reject_permissions=True,
        timeout=5,
    )
    assert result["outcome"] == "failed"
    assert result["permission_requests_rejected"] == [
        {
            "id": "perm_1",
            "action": "shell",
            "resources": ["rm -rf build"],
            "decision": "reject",
        }
    ]
    assert (
        "POST",
        "/api/session/ses_shell_policy/permission/perm_1/reply",
        {"decision": "reject"},
    ) in calls
