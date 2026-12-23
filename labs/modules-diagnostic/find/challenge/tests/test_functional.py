"""Tests pytest+testinfra pour le challenge module find."""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_dossier_existe(host):
    f = host.file("/tmp/lab-find-cleanup")
    assert f.is_directory, message(
        en="The directory to scan does not exist: it is laid down by the "
           "lab's setup, replay it through dsoxlab if needed.",
        fr="Le répertoire à parcourir n'existe pas : il est posé par le "
           "setup du lab, relance-le via dsoxlab si besoin.",
    )


@pytest.mark.parametrize("name", ["small1.log", "small2.log"])
def test_petits_logs_conserves(host, name):
    f = host.file(f"/tmp/lab-find-cleanup/{name}")
    assert f.exists, message(
        en=f"{name} must be kept (size below 5 MB)",
        fr=f"{name} doit etre conserve (taille < 5Mo)",
    )


@pytest.mark.parametrize("name", ["big1.log", "big2.log", "big3.log"])
def test_gros_logs_supprimes(host, name):
    # Un log absent d'un répertoire qui n'existe pas n'a été supprimé par
    # personne : sans le terrain de la mission, ce test était vert avant tout
    # travail. La suppression ne se juge que là où les petits logs survivent.
    for petit in ("small1.log", "small2.log"):
        assert host.file(f"/tmp/lab-find-cleanup/{petit}").exists, message(
            en=f"{petit} is missing from /tmp/lab-find-cleanup: lay down the "
            "directory and its logs first (step 1), then delete only the big ones.",
            fr=f"{petit} manque dans /tmp/lab-find-cleanup : posez d'abord le "
            "répertoire et ses logs (étape 1), puis supprimez seulement les gros.",
        )
    f = host.file(f"/tmp/lab-find-cleanup/{name}")
    assert not f.exists, message(
        en=f"{name} must be deleted (size above 5 MB)",
        fr=f"{name} doit etre supprime (taille > 5Mo)",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
