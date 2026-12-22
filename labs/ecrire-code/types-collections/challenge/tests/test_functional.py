"""Tests pytest+testinfra pour le challenge types-collections (selectattr).

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/services-production.txt"

# Les trois services du tier production, dans l'ordre du catalogue.
EXPECTED_LINES = ["gateway:8443", "billing:8081", "queue:5672"]

# Les services des autres tiers, qui ne doivent jamais atteindre le fichier.
EXCLUDED = ["search:9200", "metrics:9090"]


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _content(host):
    fichier = host.file(RESULT_FILE)
    assert fichier.exists, message(
        en=f"{RESULT_FILE} is missing on {TARGET_HOST}. One copy task writes "
           f"it, with content: built from the services list.",
        fr=f"{RESULT_FILE} est absent de {TARGET_HOST}. Une tâche copy "
           f"l'écrit, avec un content: construit depuis la liste services.",
    )
    return fichier.content_string


def test_result_file_exists(host):
    _content(host)


def test_excludes_other_tiers(host):
    content = _content(host)
    presents = [ligne for ligne in EXCLUDED if ligne in content]
    assert not presents, message(
        en=f"{', '.join(presents)} must not appear: these services are not in "
           f"the production tier. Filter the list on the tier field before "
           f"writing it.",
        fr=f"{', '.join(presents)} ne doit pas apparaître : ces services ne "
           f"sont pas du tier production. Filtrez la liste sur le champ tier "
           f"avant de l'écrire.",
    )


def test_exact_lines(host):
    lignes = _content(host).splitlines()
    assert lignes == EXPECTED_LINES, message(
        en=f"The file holds {lignes}, {EXPECTED_LINES} was expected: one "
           f"<name>:<port> line per production service, in the list order, "
           f"and nothing else.",
        fr=f"Le fichier contient {lignes}, {EXPECTED_LINES} était attendu : "
           f"une ligne <nom>:<port> par service de production, dans l'ordre "
           f"de la liste, et rien d'autre.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer.

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
