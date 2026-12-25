"""Tests pytest+testinfra pour le challenge register-set-fact.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.

Le contenu attendu se lit sur db1 (`hostname -s`, `uname -r`) et n'est jamais
codé : après une mise à jour du noyau, il change, et le fichier doit suivre.

Le dépôt active un cache de facts (`fact_caching = jsonfile`, 2 h). Un test
rejoue donc la solution sur un db1 sans fichier, avec un cache vide dans un
dossier à lui : le cache de l'apprenant n'est pas touché. Ce même cache dit
ensuite si la solution a collecté les facts de db1, ce que l'énoncé exclut.
"""

import json
import subprocess
import tempfile

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_host, message, run_solution

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/system-id.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def expected(host):
    """La ligne attendue, construite depuis db1 lui-même."""
    short = host.check_output("hostname -s").strip()
    kernel = host.check_output("uname -r").strip()
    return f"system_id={short}:{kernel}"


@pytest.fixture(scope="module")
def from_scratch(host):
    """Retire le fichier, rejoue la solution avec un cache vide, puis relit.

    Rend `(erreur, contenu du fichier, noms des facts de db1 en cache)`.
    `erreur` vaut None si le playbook a réussi.

    Le cache se relit par `hostvars`, depuis un ad-hoc sur localhost, et non
    en ouvrant ses fichiers : leur format est interne à ansible-core et a
    changé en 2.21 (`s1_<hôte>`, contenu sous `__payload__`).
    """
    host.run(f"sudo rm -f {RESULT_FILE}")
    with (
        tempfile.TemporaryDirectory(prefix="rsf-cache-") as cache_dir,
        pytest.MonkeyPatch.context() as mp,
    ):
        mp.setenv("ANSIBLE_CACHE_PLUGIN", "jsonfile")
        mp.setenv("ANSIBLE_CACHE_PLUGIN_CONNECTION", cache_dir)
        try:
            run_solution(__file__, "--flush-cache")
            error = None
        except RuntimeError as exc:
            error = str(exc)
        res = subprocess.run(
            ["ansible", "localhost", "-m", "ansible.builtin.debug", "-a",
             "msg={{ hostvars['db1.lab']['ansible_facts'] | default({}) | list }}"],
            capture_output=True, text=True, cwd=REPO_ROOT, check=False,
        )
    assert res.returncode == 0 and "=>" in res.stdout, message(
        en=f"Could not read the fact cache back.\n{res.stdout}{res.stderr}",
        fr=f"Impossible de relire le cache de facts.\n{res.stdout}{res.stderr}",
    )
    db1_facts = json.loads(res.stdout.split("=>", 1)[1])["msg"]
    content = host.file(RESULT_FILE).content_string if host.file(RESULT_FILE).exists else None
    return error, content, db1_facts


def test_file_exists(host):
    assert host.file(RESULT_FILE).exists, message(
        en=f"{RESULT_FILE} is missing: register captures a result, set_fact "
           f"turns it into a variable, and a last task writes it down.",
        fr=f"{RESULT_FILE} est absent : register capture un résultat, "
           f"set_fact en fait une variable, et une dernière tâche l'écrit.",
    )


def test_file_content(host, expected):
    """Une seule ligne : le nom court, deux-points, le noyau en cours."""
    content = host.file(RESULT_FILE).content_string
    assert content.strip() == expected, message(
        en=f"The file must contain exactly {expected!r}: the short host name "
           f"(hostname -s), a colon, then the running kernel (uname -r). "
           f"Received: {content!r}",
        fr=f"Le fichier doit contenir exactement {expected!r} : le nom court "
           f"de l'hôte (hostname -s), deux-points, puis le noyau en cours "
           f"(uname -r). Reçu : {content!r}",
    )


def test_solution_from_scratch(expected, from_scratch):
    """La solution marche sur un db1 sans fichier et sans cache de facts."""
    error, content, _ = from_scratch
    assert error is None, message(
        en=f"With an empty fact cache, your playbook fails. It only worked "
           f"thanks to the facts a previous run left in the cache (the "
           f"repository keeps them 2 h). Take your values from the two "
           f"commands you registered.\n{error}",
        fr=f"Avec un cache de facts vide, votre playbook échoue. Il ne "
           f"marchait que grâce aux facts qu'une exécution précédente avait "
           f"laissés en cache (le dépôt les garde 2 h). Prenez vos valeurs "
           f"dans les deux commandes que vous avez enregistrées.\n{error}",
    )
    assert content is not None and content.strip() == expected, message(
        en=f"From scratch, the file does not contain {expected!r}. "
           f"Received: {content!r}",
        fr=f"En repartant de zéro, le fichier ne contient pas {expected!r}. "
           f"Reçu : {content!r}",
    )


def test_no_fact_gathering(from_scratch):
    """L'énoncé exclut la collecte : les deux valeurs viennent des commandes."""
    error, _, db1_facts = from_scratch
    assert error is None, message(
        en="Your playbook fails with an empty fact cache: see "
           "test_solution_from_scratch first.",
        fr="Votre playbook échoue avec un cache de facts vide : voir "
           "d'abord test_solution_from_scratch.",
    )
    collected = sorted({"hostname", "kernel", "distribution"} & set(db1_facts))
    assert not collected, message(
        en=f"Your playbook gathers db1's facts ({', '.join(collected)} found "
           f"in the cache). The mission asks for none: set "
           f"gather_facts: false and take both values from your commands.",
        fr=f"Votre playbook collecte les facts de db1 ({', '.join(collected)} "
           f"trouvés dans le cache). La mission n'en demande aucun : posez "
           f"gather_facts: false et prenez les deux valeurs dans vos "
           f"commandes.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Une commande en lecture seule sans `changed_when: false` annonce `changed`
    à chaque passage : c'est ce que ce test attrape.
    """
    assert_idempotent(__file__)
