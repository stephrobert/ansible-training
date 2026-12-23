"""
Tests pytest+testinfra pour le challenge "Tags" (tags always/configuration/never).
"""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"
ALWAYS_FILE = "/tmp/challenge-tag-always.txt"
CONFIG_FILE = "/tmp/challenge-tag-configuration.txt"
RESET_FILE = "/tmp/challenge-tag-reset.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_always_file_exists(host):
    """La tâche taguée 'always' doit s'exécuter même avec --tags configuration."""
    _garde_reset_file_does_not_exist(host)
    f = host.file(ALWAYS_FILE)
    assert f.exists, message(
        en=f"{ALWAYS_FILE} does not exist. The task tagged 'always' must run "
        f"whatever --tags says.",
        fr=f"{ALWAYS_FILE} n'existe pas. La tâche taguée 'always' doit "
        f"s'exécuter quel que soit --tags.",
    )


def test_configuration_file_exists(host):
    """La tâche taguée 'configuration' a tourné via --tags configuration."""
    _garde_reset_file_does_not_exist(host)
    f = host.file(CONFIG_FILE)
    assert f.exists, message(
        en=f"{CONFIG_FILE} does not exist. The task tagged 'configuration' must "
        f"run with --tags configuration.",
        fr=f"{CONFIG_FILE} n'existe pas. La tâche taguée 'configuration' "
        f"doit s'exécuter avec --tags configuration.",
    )


# Garde-fou : vrai avant tout travail, il ne se compte pas seul. Il est
# joué au début de chaque test d'objectif, si bien qu'un objectif atteint
# en cassant ce que la garde protège ne passe pas.
def _garde_reset_file_does_not_exist(host):
    """La tâche taguée 'never' ne doit PAS s'exécuter sans --tags reset."""
    f = host.file(RESET_FILE)
    assert not f.exists, message(
        en=f"{RESET_FILE} exists: the 'never' task ran although it should not "
        f"have. Check the tags.",
        fr=f"{RESET_FILE} existe — la tâche 'never' s'est exécutée alors "
        f"qu'elle ne devrait pas. Vérifier les tags.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
