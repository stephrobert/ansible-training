"""Tests pytest+testinfra pour le challenge failed-when-changed-when.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

import json
import os
import subprocess

import pytest

from conftest import REPO_ROOT, lab_host, lab_playbook, message

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/failed-when-result.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_file_exists(host):
    """Le fichier existe = la 1ère tâche n'a pas planté (failed_when override)."""
    f = host.file(RESULT_FILE)
    assert f.exists, message(
        en=f"{RESULT_FILE} does not exist. The first task was marked failed, "
           f"and the play stopped there: with failed_when, an rc=1 can be "
           f"declared acceptable.",
        fr=f"{RESULT_FILE} n'existe pas. La première tâche a été marquée "
           f"failed, et le play s'est arrêté là : avec failed_when, un rc=1 "
           f"peut être déclaré acceptable.",
    )


def test_rc_captured(host):
    content = host.file(RESULT_FILE).content_string
    assert "rc=1" in content, message(
        en="The file does not carry rc=1. Register the result and render its "
           "rc: that is the proof the command really did fail, and that "
           "failed_when caught it rather than hid it.",
        fr="Le fichier ne porte pas rc=1. Enregistre le résultat et rends son "
           "rc : c'est la preuve que la commande a bien échoué, et que "
           "failed_when l'a rattrapée plutôt que masquée.",
    )


def _verdicts_rc1():
    """Joue la solution avec le callback json et rend les verdicts des tâches rc=1.

    Le texte « ok=changed » du marqueur est écrit par l'apprenant : il ne
    prouve rien. Le verdict qu'Ansible a réellement rendu, lui, se lit dans la
    sortie json du play.
    """
    playbook, vault_args = lab_playbook(__file__)
    env = {**os.environ, "ANSIBLE_STDOUT_CALLBACK": "ansible.posix.json",
           "ANSIBLE_NOCOLOR": "1"}
    run = subprocess.run(
        ["ansible-playbook", *vault_args, str(playbook)],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=False,
    )
    # Les callbacks profile_tasks et timer du catalogue écrivent après le json.
    sortie, _ = json.JSONDecoder().raw_decode(run.stdout[run.stdout.index("{"):])
    verdicts = [
        resultat
        for play in sortie["plays"]
        for tache in play["tasks"]
        for hote, resultat in tache["hosts"].items()
        if hote == TARGET_HOST and resultat.get("rc") == 1
    ]
    return run, verdicts


def test_rc1_is_changed_not_failed():
    """La tâche qui sort en rc=1 est réellement changed, et pas en échec."""
    run, verdicts = _verdicts_rc1()
    assert run.returncode == 0 and verdicts, message(
        en=f"The play did not succeed, or no task on {TARGET_HOST} returned "
           f"rc=1. Run your playbook and read its recap: the command must exit "
           f"with rc=1 and the play must end with failed=0.",
        fr=f"Le play n'a pas réussi, ou aucune tâche sur {TARGET_HOST} n'a "
           f"rendu rc=1. Lance ton playbook et lis son récapitulatif : la "
           f"commande doit sortir en rc=1, et le play finir avec failed=0.",
    )
    for verdict in verdicts:
        assert not verdict.get("failed") and verdict.get("changed"), message(
            en="The rc=1 task did not end as changed: Ansible reported "
               f"changed={verdict.get('changed')} failed={verdict.get('failed')}. "
               "failed_when decides whether rc=1 is a failure, changed_when "
               "whether it is a change: rc=1 must be accepted by the first and "
               "recognised by the second.",
            fr="La tâche en rc=1 n'a pas fini changed : Ansible a rendu "
               f"changed={verdict.get('changed')} failed={verdict.get('failed')}. "
               "failed_when décide si rc=1 est un échec, changed_when si c'est "
               "un changement : rc=1 doit être accepté par le premier et "
               "reconnu par le second.",
        )

# Pas de test d'idempotence ici, volontairement.
# Ce lab exige une commande qui retourne rc=1 et qui soit marquée `changed`
# (`changed_when: result.rc == 1`) : elle l'est donc à CHAQUE passage, par
# construction. C'est le sujet du lab, pas un défaut. Exiger changed=0 ici
# contredirait ce qu'il enseigne.
