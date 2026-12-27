"""Tests pytest+testinfra pour le challenge rôle nginx-server."""

import os
import re
import subprocess

import pytest

from conftest import (
    REPO_ROOT,
    assert_idempotent,
    lab_host,
    lab_playbook,
    lab_solution_text,
    message,
)

TARGET_HOST = "db1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_nginx_package_installed(host):
    """Le paquet nginx est installé."""
    assert host.package("nginx").is_installed, message(
        en="nginx is not installed: the role's install task did not run.",
        fr="nginx n'est pas installé : la tâche d'installation du rôle n'a "
           "pas tourné.",
    )


def test_nginx_service_running(host):
    """Le service nginx est démarré et activé au boot."""
    svc = host.service("nginx")
    assert svc.is_running, message(
        en="nginx must be running",
        fr="nginx doit être running",
    )
    assert svc.is_enabled, message(
        en="nginx must be enabled (automatic start)",
        fr="nginx doit être enabled (démarrage auto)",
    )


def test_port_80_listening(host):
    """Le port 80 est en listening."""
    assert (
        host.socket("tcp://0.0.0.0:80").is_listening
        or host.socket("tcp://:::80").is_listening
    ), message(
        en="Nothing listens on port 80, in IPv4 or IPv6. nginx may be "
           "running with a configuration that binds elsewhere.",
        fr="Rien n'écoute sur le port 80, ni en IPv4 ni en IPv6. nginx tourne "
           "peut-être avec une configuration qui écoute ailleurs.",
    )


def test_firewalld_http_open(host):
    """Le service HTTP est ouvert dans firewalld zone publique."""
    cmd = host.run("firewall-cmd --zone=public --query-service=http")
    assert cmd.rc == 0, message(
        en=f"firewalld http not open: {cmd.stdout} {cmd.stderr}",
        fr=f"firewalld http non ouvert: {cmd.stdout} {cmd.stderr}",
    )


def test_http_returns_200(host):
    """Une requête HTTP locale retourne 200."""
    cmd = host.run("curl -s -o /dev/null -w '%{http_code}' http://localhost/")
    assert cmd.stdout.strip() == "200", message(
        en=f"Expected HTTP code 200, received: {cmd.stdout}",
        fr=f"Code HTTP attendu 200, reçu: {cmd.stdout}",
    )


def test_state_comes_from_a_role():
    """Le cœur du lab : l'état nginx doit venir d'un RÔLE, pas d'un playbook plat.

    Les tests d'état système ci-dessus (paquet, service, port 80, HTTP 200)
    passeraient avec un simple playbook de tâches. Or ce lab s'appelle « créer
    ton premier rôle » : on vérifie donc qu'un rôle `nginx-server` existe avec
    sa structure standard, et que le playbook l'invoque au lieu de dérouler les
    tâches à plat.
    """
    playbook, _ = lab_playbook(__file__)
    role_dir = playbook.parent / "roles" / "nginx-server"
    for sub in ("tasks/main.yml", "defaults/main.yml", "handlers/main.yml", "meta/main.yml"):
        assert (role_dir / sub).is_file(), message(
            en=f"The nginx-server role must contain {sub} (an Ansible role's standard "
            f"structure). Looked for in {role_dir}.",
            fr=f"Le rôle nginx-server doit contenir {sub} (structure standard d'un "
            f"rôle Ansible). Cherché dans {role_dir}.",
        )

    text = lab_solution_text(__file__)
    assert "nginx-server" in text, message(
        en="The playbook must invoke the nginx-server role, not spell the tasks "
        "out flat.",
        fr="Le playbook doit invoquer le rôle nginx-server, pas dérouler les tâches "
        "à plat.",
    )
    assert "role" in text, message(
        en="The playbook must go through a role (roles: / import_role / include_role).",
        fr="Le playbook doit passer par un rôle (roles: / import_role / include_role).",
    )


def _rejouer_en_check(*extra):
    """Rejoue la solution en mode --check, sans rien modifier sur db1."""
    playbook, vault_args = lab_playbook(__file__)
    env = os.environ.copy()
    env["ANSIBLE_NOCOLOR"] = "1"
    return subprocess.run(
        ["ansible-playbook", *vault_args, str(playbook), "--check", *extra],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _changed(sortie):
    """Total des `changed=` du PLAY RECAP pour db1."""
    trouve = re.search(r"db1\.lab\s+:\s+ok=\d+\s+changed=(\d+)", sortie)
    return int(trouve.group(1)) if trouve else -1


@pytest.fixture(scope="module")
def run_absent():
    """La solution rejouée avec nginx_state=absent, en --check."""
    return _rejouer_en_check("-e", "nginx_state=absent")


def test_nginx_state_pilote_le_paquet(run_absent):
    """`nginx_state` doit vraiment décider de l'état du paquet.

    Une copie du rôle `webserver` déclare peut-être `nginx_state` dans ses
    defaults, mais sa tâche d'installation écrit `state: present` en dur : la
    variable n'a aucun effet. On le voit sans rien casser : en --check avec
    `nginx_state=absent`, un rôle qui lit la variable annonce un changement,
    l'autre non.
    """
    assert run_absent.returncode == 0, message(
        en="The solution failed in --check mode with -e nginx_state=absent:\n"
        f"{run_absent.stdout[-1500:]}{run_absent.stderr[-500:]}",
        fr="La solution a échoué en mode --check avec -e nginx_state=absent :\n"
        f"{run_absent.stdout[-1500:]}{run_absent.stderr[-500:]}",
    )
    reference = _rejouer_en_check()
    assert _changed(run_absent.stdout) > _changed(reference.stdout), message(
        en="With -e nginx_state=absent, the role announces no change: the "
        "install task does not read nginx_state. Use "
        "`state: \"{{ nginx_state }}\"` in the dnf task.",
        fr="Avec -e nginx_state=absent, le rôle n'annonce aucun changement : la "
        "tâche d'installation ne lit pas nginx_state. Écrivez "
        "`state: \"{{ nginx_state }}\"` dans la tâche dnf.",
    )


def test_installation_notifie_restart_nginx(run_absent):
    """La tâche qui change le paquet doit notifier le handler `Restart nginx`.

    Un handler déclaré mais jamais notifié ne tourne jamais. En --check avec
    `nginx_state=absent`, la tâche d'installation change : si elle notifie
    `Restart nginx`, le handler apparaît dans la sortie.
    """
    assert re.search(r"RUNNING HANDLER \[nginx-server : Restart nginx\]", run_absent.stdout), message(
        en="The Restart nginx handler did not run when the package changed: "
        "the dnf task must carry `notify: Restart nginx`.",
        fr="Le handler Restart nginx n'a pas tourné quand le paquet a changé : "
        "la tâche dnf doit porter `notify: Restart nginx`.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
