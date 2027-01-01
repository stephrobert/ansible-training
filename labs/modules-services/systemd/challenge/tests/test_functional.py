"""Tests pytest+testinfra pour le challenge module systemd_service.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.

Départ posé par setup.yaml : chrony absent, lab-marker en version 1 active et
activée, rpcbind actif. Aucun test ne passe avant le travail de l'apprenant.
"""

import pytest

from conftest import assert_idempotent, lab_host, message, reboot_and_wait

TARGET_HOST = "web1.lab"

UNIT = "/etc/systemd/system/lab-marker.service"
FLAG = "/run/lab-marker.flag"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _show(host, unit, prop):
    return host.run(f"systemctl show {unit} -p {prop} --value").stdout.strip()


# === chronyd ===

def test_chrony_installed(host):
    assert host.package("chrony").is_installed, message(
        en="The chrony package is not installed. A service cannot be started "
           "before its package is there.",
        fr="Le paquet chrony n'est pas installé. Un service ne se démarre pas "
           "avant que son paquet soit là.",
    )


def test_chronyd_running_and_enabled(host):
    svc = host.service("chronyd")
    assert svc.is_running, message(
        en="chronyd is not running. state: started starts it now.",
        fr="chronyd ne tourne pas. state: started le démarre maintenant.",
    )
    assert svc.is_enabled, message(
        en="chronyd is running but not enabled at boot. These are two "
           "distinct options: state: started for now, enabled: true for the "
           "next boot.",
        fr="chronyd tourne mais n'est pas activé au démarrage. Ce sont deux "
           "options distinctes : state: started pour maintenant, "
           "enabled: true pour le prochain démarrage.",
    )


# === lab-marker, version 2 ===

def test_lab_marker_unit_file_is_version_2(host):
    f = host.file(UNIT)
    assert f.exists, message(
        en=f"{UNIT} is missing.",
        fr=f"{UNIT} est absent.",
    )
    lines = [line.strip() for line in f.content_string.splitlines()]
    assert "Description=Lab Marker Service" in lines, message(
        en="The unit file does not carry the line "
           "« Description=Lab Marker Service »: it is still version 1.",
        fr="Le fichier d'unité ne porte pas la ligne "
           "« Description=Lab Marker Service » : c'est encore la version 1.",
    )
    assert f"ExecStart=/bin/touch {FLAG}" in lines, message(
        en=f"The unit file does not run « /bin/touch {FLAG} ».",
        fr=f"Le fichier d'unité ne lance pas « /bin/touch {FLAG} ».",
    )


def test_lab_marker_version_2_really_runs(host):
    """Le fichier ne suffit pas : systemd doit l'avoir relu, et la v2 avoir tourné."""
    assert _show(host, "lab-marker", "LoadState") == "loaded", message(
        en="systemd does not know any lab-marker unit.",
        fr="systemd ne connaît aucune unité lab-marker.",
    )
    assert _show(host, "lab-marker", "NeedDaemonReload") == "no", message(
        en="The unit file changed on disk, but systemd still holds the old "
           "version (NeedDaemonReload=yes). It rereads unit files with "
           "daemon_reload: true.",
        fr="Le fichier d'unité a changé sur le disque, mais systemd garde "
           "l'ancienne version (NeedDaemonReload=yes). Il relit les fichiers "
           "d'unité avec daemon_reload: true.",
    )
    assert _show(host, "lab-marker", "Description") == "Lab Marker Service", message(
        en="systemd still runs lab-marker version 1.",
        fr="systemd fait encore tourner lab-marker en version 1.",
    )
    assert host.file(FLAG).exists, message(
        en=f"{FLAG} does not exist: version 2 never ran. A oneshot unit that "
           f"is already active is not run again by state: started. Only a "
           f"restart runs the new version.",
        fr=f"{FLAG} n'existe pas : la version 2 n'a jamais tourné. Une unité "
           f"oneshot déjà active n'est pas relancée par state: started. Seul "
           f"un redémarrage du service lance la nouvelle version.",
    )
    svc = host.service("lab-marker")
    assert svc.is_running and svc.is_enabled, message(
        en="lab-marker must stay active and be enabled at boot.",
        fr="lab-marker doit rester actif et être activé au démarrage.",
    )


# === rpcbind ===

def test_rpcbind_masked(host):
    enabled = host.run("systemctl is-enabled rpcbind").stdout.strip()
    assert enabled == "masked", message(
        en=f"rpcbind must be masked, seen: « {enabled} ». disabled only "
           f"removes the boot link: anyone can still start it.",
        fr=f"rpcbind doit être masqué, vu : « {enabled} ». disabled ne fait "
           f"que retirer le lien de démarrage : n'importe qui peut encore le "
           f"lancer.",
    )
    active = host.run("systemctl is-active rpcbind").stdout.strip()
    assert active != "active", message(
        en="rpcbind is masked but still running: masking does not stop a "
           "running service. Ask for the stopped state too.",
        fr="rpcbind est masqué mais tourne encore : le masquage n'arrête pas "
           "un service en marche. Demandez aussi l'état arrêté.",
    )


@pytest.mark.slow
def test_state_survives_reboot():
    """Prouve l'activation en REDÉMARRANT web1, au lieu de lire is-enabled.

    /run est vidé au démarrage : le drapeau ne revient que si lab-marker est
    réellement lancé au boot. Marqué `slow` (redémarrage ~90 s).
    """
    host = reboot_and_wait(TARGET_HOST)
    assert host.service("chronyd").is_running, message(
        en="After reboot, chronyd is not running: it was started, not enabled.",
        fr="Après redémarrage, chronyd ne tourne pas : il était démarré, pas "
           "activé.",
    )
    assert host.file(FLAG).exists, message(
        en=f"After reboot, {FLAG} is missing: lab-marker version 2 did not run "
           f"at boot.",
        fr=f"Après redémarrage, {FLAG} est absent : lab-marker en version 2 "
           f"n'a pas tourné au démarrage.",
    )
    assert host.run("systemctl is-active rpcbind").stdout.strip() != "active", message(
        en="After reboot, rpcbind is running again: it was not masked.",
        fr="Après redémarrage, rpcbind tourne de nouveau : il n'était pas "
           "masqué.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
