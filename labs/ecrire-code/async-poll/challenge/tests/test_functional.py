"""Tests pytest+testinfra pour le challenge async-poll.

Le marqueur prouve que la commande a tourné, pas qu'elle a tourné en
arrière-plan : un playbook synchrone le pose aussi. Le dernier test rejoue donc
la solution avec le callback json et lit ce qu'Ansible a réellement fait.
"""

import json
import os
import subprocess

import pytest

from conftest import REPO_ROOT, lab_host, lab_playbook, message

TARGET_HOST = "db1.lab"
ASYNC_FILE = "/tmp/async-done.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_async_file_exists(host):
    f = host.file(ASYNC_FILE)
    assert f.exists, message(
        en=f"{ASYNC_FILE} does not exist. The async job may have been killed by "
        f"the timeout, or async_status did not wait for it to finish.",
        fr=f"{ASYNC_FILE} n'existe pas. Le job async a peut-être été tué "
        f"par le timeout, ou async_status n'a pas attendu sa fin.",
    )


def test_async_file_content(host):
    f = host.file(ASYNC_FILE)
    assert "Async OK" in f.content_string, message(
        en=f"{ASYNC_FILE} does not contain 'Async OK'.",
        fr=f"{ASYNC_FILE} ne contient pas 'Async OK'.",
    )


def _resultats_db1():
    """Joue la solution avec le callback json ; rend le code retour et les
    résultats des tâches sur db1.lab, dans l'ordre."""
    playbook, vault_args = lab_playbook(__file__)
    env = {**os.environ, "ANSIBLE_STDOUT_CALLBACK": "ansible.posix.json",
           "ANSIBLE_NOCOLOR": "1"}
    run = subprocess.run(
        ["ansible-playbook", *vault_args, str(playbook)],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=False,
    )
    # Les callbacks profile_tasks et timer du catalogue écrivent après le json.
    sortie, _ = json.JSONDecoder().raw_decode(run.stdout[run.stdout.index("{"):])
    resultats = [
        resultat
        for play in sortie["plays"]
        for tache in play["tasks"]
        for hote, resultat in tache["hosts"].items()
        if hote == TARGET_HOST
    ]
    return run, resultats


def test_job_detached_then_awaited():
    """Le job est lancé sans attendre (poll: 0), puis attendu par async_status."""
    run, resultats = _resultats_db1()
    assert run.returncode == 0, message(
        en="Your playbook did not succeed: run it and read its recap.",
        fr="Ton playbook n'a pas réussi : lance-le et lis son récapitulatif.",
    )
    lances = [r for r in resultats
              if r.get("ansible_job_id") and r.get("started") and not r.get("finished")
              and r.get("action") != "ansible.builtin.async_status"]
    assert lances, message(
        en="No task was detached: the job must start in the background and give "
           "the hand back at once. That is async: with a duration, plus poll: 0.",
        fr="Aucune tâche n'a été détachée : le job doit partir en arrière-plan et "
           "rendre la main tout de suite. C'est async: avec une durée, plus poll: 0.",
    )
    attentes = [r for r in resultats
                if r.get("action") in ("ansible.builtin.async_status", "async_status")
                and r.get("finished") and not r.get("failed")]
    assert attentes, message(
        en="The detached job was never awaited: without async_status on its job "
           "id, its failure would go unnoticed.",
        fr="Le job détaché n'a jamais été attendu : sans async_status sur son "
           "identifiant de job, son échec passerait inaperçu.",
    )

# Pas de test d'idempotence ici, volontairement.
# Ce lab lance une tâche asynchrone via `shell:`, non idempotent par nature
# (son README l'assume et impose `changed_when: true`). Exiger changed=0 ici
# contredirait ce que le lab enseigne.
