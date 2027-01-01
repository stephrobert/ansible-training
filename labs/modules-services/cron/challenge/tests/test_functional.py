"""Tests pytest+testinfra pour le challenge module cron.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.

Départ posé par setup.yaml : crond arrêté et désactivé, et
/etc/cron.d/maintenance-db qui ne porte que l'ancien job « Purge exports ».
"""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"
CRON_FILE = "/etc/cron.d/maintenance-db"

PURGE = "find /var/tmp/exports -type f -mtime +7 -delete"
RELEVE = "/usr/bin/df -h /var"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _lines(host):
    f = host.file(CRON_FILE)
    assert f.exists, message(
        en=f"{CRON_FILE} is missing.",
        fr=f"{CRON_FILE} est absent.",
    )
    return [line.strip() for line in f.content_string.splitlines()]


def test_crond_running_and_enabled(host):
    svc = host.service("crond")
    assert svc.is_running, message(
        en="crond is not running: no job of any crontab will start.",
        fr="crond ne tourne pas : aucun job d'aucune crontab ne partira.",
    )
    assert svc.is_enabled, message(
        en="crond is running but not enabled at boot: the jobs stop at the "
           "next reboot.",
        fr="crond tourne mais n'est pas activé au démarrage : les jobs "
           "s'arrêtent au prochain redémarrage.",
    )


def test_mailto(host):
    lines = _lines(host)
    assert 'MAILTO="dba@example.com"' in lines, message(
        en="The file does not carry the line « MAILTO=\"dba@example.com\" ». "
           "A variable is written by the cron module itself, with env: true.",
        fr="Le fichier ne porte pas la ligne « MAILTO=\"dba@example.com\" ». "
           "Une variable s'écrit avec le module cron lui-même, et env: true.",
    )


def test_purge_job(host):
    lines = _lines(host)
    expected = f"30 3 * * * root {PURGE}"
    assert expected in lines, message(
        en=f"The line « {expected} » is missing.",
        fr=f"La ligne « {expected} » manque.",
    )
    assert "#Ansible: Purge des exports" in lines, message(
        en="The « #Ansible: Purge des exports » marker is missing: it is the "
           "name: option of the module that writes it.",
        fr="Le marqueur « #Ansible: Purge des exports » manque : c'est "
           "l'option name: du module qui l'écrit.",
    )


def test_old_purge_job_is_gone(host):
    lines = _lines(host)
    purges = [line for line in lines if line.endswith(PURGE)]
    assert len(purges) == 1, message(
        en=f"{len(purges)} lines run the purge, one expected: {purges}. A new "
           f"name: adds a second job, it does not rename the first one. The "
           f"old name must be removed with state: absent.",
        fr=f"{len(purges)} lignes lancent la purge, une attendue : {purges}. "
           f"Un nouveau name: ajoute un second job, il ne renomme pas le "
           f"premier. L'ancien nom se retire avec state: absent.",
    )
    assert "#Ansible: Purge exports" not in lines, message(
        en="The « #Ansible: Purge exports » marker is still there.",
        fr="Le marqueur « #Ansible: Purge exports » est toujours là.",
    )


def test_releve_job(host):
    lines = _lines(host)
    expected = f"*/15 * * * * root {RELEVE}"
    assert expected in lines, message(
        en=f"The line « {expected} » is missing. Every 15 minutes is "
           f"minute: \"*/15\", the other fields stay at their default *.",
        fr=f"La ligne « {expected} » manque. Toutes les 15 minutes, c'est "
           f"minute: \"*/15\", les autres champs restent à leur défaut *.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
