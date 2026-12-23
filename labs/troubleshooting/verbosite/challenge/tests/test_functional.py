"""
Tests pytest+testinfra du challenge « verbosité » : un jeton posé sur db1.lab
sans qu'aucune sortie d'Ansible ne le montre.

L'apprenant part de challenge/depart.yml, qui échoue sur une variable mal
nommée et affiche le jeton, et le corrige dans challenge/solution.yml.

Mesuré avec ansible-core 2.21.7 : le jeton fuit par trois chemins. Le
résultat d'une tâche en -v (stdout de `command`), un message (`success_msg`
d'`assert`, affiché sans option), et le diff de `copy` en --diff quand le
fichier change. `no_log: true` sur chaque tâche qui manipule le jeton les
ferme tous les trois.
"""

import pytest

from conftest import assert_idempotent, lab_host, message, run_solution

TARGET_HOST = "db1.lab"
JETON = "vbt-4f2a-9c71"
DOSSIER = "/etc/verbosite"
FICHIER = f"{DOSSIER}/jeton"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _verifier_dossier(host):
    d = host.file(DOSSIER)
    assert d.is_directory, message(
        en=f"{DOSSIER} does not exist on {TARGET_HOST}: run your playbook first. "
        "If it fails, read the Origin: line, it names the file, the line and "
        "the column at fault.",
        fr=f"{DOSSIER} n'existe pas sur {TARGET_HOST} : jouez d'abord votre "
        "playbook. S'il échoue, lisez la ligne Origin:, elle donne le fichier, "
        "la ligne et la colonne en faute.",
    )
    assert (d.user, d.group, d.mode) == ("root", "root", 0o700), message(
        en=f"{DOSSIER} must belong to root:root with mode 0700, seen: "
        f"{d.user}:{d.group} {oct(d.mode)}.",
        fr=f"{DOSSIER} doit appartenir à root:root en mode 0700, vu : "
        f"{d.user}:{d.group} {oct(d.mode)}.",
    )


def test_jeton_pose(host):
    _verifier_dossier(host)
    f = host.file(FICHIER)
    assert f.is_file, message(
        en=f"{FICHIER} does not exist on {TARGET_HOST}: your playbook stops before "
        "writing it. Read the last Origin: line of the error.",
        fr=f"{FICHIER} n'existe pas sur {TARGET_HOST} : votre playbook s'arrête "
        "avant de l'écrire. Lisez la dernière ligne Origin: de l'erreur.",
    )
    assert (f.user, f.group, f.mode) == ("root", "root", 0o600), message(
        en=f"{FICHIER} must belong to root:root with mode 0600, seen: "
        f"{f.user}:{f.group} {oct(f.mode)}.",
        fr=f"{FICHIER} doit appartenir à root:root en mode 0600, vu : "
        f"{f.user}:{f.group} {oct(f.mode)}.",
    )
    assert f.content_string.strip() == JETON, message(
        en=f"{FICHIER} does not contain the value of jeton_api. The copy task "
        "must write that variable, not another one.",
        fr=f"{FICHIER} ne contient pas la valeur de jeton_api. La tâche copy "
        "doit écrire cette variable, pas une autre.",
    )


def test_aucune_sortie_ne_montre_le_jeton(host):
    """Le jeton est retiré, puis le playbook rejoué en --diff -vvv.

    Retirer le fichier oblige `copy` à le réécrire : c'est le seul cas où
    --diff montre son contenu. La sortie n'est jamais recopiée dans un message.
    """
    host.run(f"sudo rm -f {FICHIER}")
    res = run_solution(__file__, "--diff", "-vvv", masquer_sortie=True)
    sortie = res.stdout + res.stderr
    assert JETON not in sortie, message(
        en="The token appears in the output of your playbook played with "
        "--diff -vvv. Put no_log: true on every task that handles it: the one "
        "that writes it, the one that reads it back, the one that checks it.",
        fr="Le jeton apparaît dans la sortie de votre playbook joué en "
        "--diff -vvv. Posez no_log: true sur chaque tâche qui le manipule : "
        "celle qui l'écrit, celle qui le relit, celle qui le vérifie.",
    )
    taches = sum(1 for ligne in res.stdout.splitlines() if ligne.startswith("TASK ["))
    assert taches >= 4, message(
        en=f"Your playbook ran {taches} task(s), 4 expected: keep the tasks "
        "that read the token back and check it, and hide their output instead.",
        fr=f"Votre playbook a joué {taches} tâche(s), 4 attendues : gardez les "
        "tâches qui relisent et vérifient le jeton, et masquez leur sortie.",
    )
    assert host.file(FICHIER).is_file, message(
        en=f"After the run, {FICHIER} was not written again: your playbook "
        "must still write the token.",
        fr=f"Après le passage, {FICHIER} n'a pas été réécrit : votre playbook "
        "doit toujours poser le jeton.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
