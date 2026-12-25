"""Tests pytest+testinfra pour le challenge variables-base."""

import pytest
import yaml

from conftest import assert_idempotent, lab_host, lab_solution_text, message

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/challenge-vars.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_result_file_exists(host):
    f = host.file(RESULT_FILE)
    assert f.exists, message(
        en=f"{RESULT_FILE} must have been created by solution.yml",
        fr=f"{RESULT_FILE} doit avoir été créé par solution.yml",
    )


def test_extra_vars_overrides_play_vars(host):
    """--extra-vars (niveau 22) écrase vars: du play."""
    f = host.file(RESULT_FILE)
    assert "service_name=production-api" in f.content_string, message(
        en="service_name must be 'production-api' (--extra-vars). If you see "
        "'default-service', --extra-vars was not passed.",
        fr="service_name doit valoir 'production-api' (--extra-vars). "
        "Si vous voyez 'default-service', --extra-vars n'a pas été passé.",
    )


def test_play_vars_kept_when_not_overridden(host):
    """vars: du play s'applique en l'absence d'override."""
    f = host.file(RESULT_FILE)
    assert "service_port=8000" in f.content_string, message(
        en="service_port must be 8000 (the play's vars:, with no override).",
        fr="service_port doit valoir 8000 (vars: du play, pas d'override).",
    )


def test_vars_files_loaded(host):
    """vars_files: charge bien db.yml."""
    f = host.file(RESULT_FILE)
    assert "db_engine=postgresql" in f.content_string, message(
        en="db_engine must be 'postgresql' (vars_files: vars/db.yml).",
        fr="db_engine doit valoir 'postgresql' (vars_files: vars/db.yml).",
    )


def test_extra_vars_overrides_vars_files(host):
    """--extra-vars écrase aussi vars_files:."""
    f = host.file(RESULT_FILE)
    assert "db_max_connections=500" in f.content_string, message(
        en="db_max_connections must be 500 (--extra-vars), not 100 (vars_files:).",
        fr="db_max_connections doit valoir 500 (--extra-vars), "
        "pas 100 (vars_files:).",
    )


def _play_qui_charge_un_fichier():
    """Le play de solution.yml qui porte un `vars_files:`, ou None."""
    plays = yaml.safe_load(lab_solution_text(__file__)) or []
    for play in plays:
        if isinstance(play, dict) and play.get("vars_files"):
            return play
    return None


def test_reglages_de_base_dans_le_fichier():
    """challenge/vars/db.yml porte les deux réglages de base, à leur valeur de départ."""
    reglages = yaml.safe_load(lab_solution_text(__file__, "vars/db.yml")) or {}
    attendu = {"db_engine": "postgresql", "db_max_connections": 100}
    recu = {cle: reglages.get(cle) for cle in attendu}
    assert recu == attendu, message(
        en="challenge/vars/db.yml must define db_engine: postgresql and "
        f"db_max_connections: 100. Received: {recu}",
        fr="challenge/vars/db.yml doit définir db_engine: postgresql et "
        f"db_max_connections: 100. Reçu : {recu}",
    )


def test_le_play_charge_le_fichier_et_garde_l_identite():
    """Les réglages de base viennent de vars_files:, l'identité des vars: du play.

    Sans ce test, un play qui écrit les quatre valeurs dans ses `vars:` passe
    tous les autres : --extra-vars écrase aussi bien un `vars:` qu'un fichier.
    """
    play = _play_qui_charge_un_fichier()
    assert play is not None, message(
        en="No play of solution.yml has a `vars_files:` block. The database "
        "settings must be loaded from vars/db.yml.",
        fr="Aucun play de solution.yml ne porte de bloc `vars_files:`. Les "
        "réglages de base doivent être chargés depuis vars/db.yml.",
    )
    fichiers = [str(f) for f in play["vars_files"]]
    assert any(f.endswith("db.yml") for f in fichiers), message(
        en=f"The play's `vars_files:` must load vars/db.yml. Received: {fichiers}",
        fr=f"Le `vars_files:` du play doit charger vars/db.yml. Reçu : {fichiers}",
    )
    variables = play.get("vars") or {}
    identite = {cle: variables.get(cle) for cle in ("service_name", "service_port")}
    assert identite == {"service_name": "default-service", "service_port": 8000}, message(
        en="The play's `vars:` must define service_name: default-service and "
        f"service_port: 8000. Received: {identite}",
        fr="Les `vars:` du play doivent définir service_name: default-service "
        f"et service_port: 8000. Reçu : {identite}",
    )
    doublons = sorted({"db_engine", "db_max_connections"} & set(variables))
    assert not doublons, message(
        en=f"{doublons} must live in vars/db.yml only, not in the play's `vars:`.",
        fr=f"{doublons} doivent vivre dans vars/db.yml seulement, pas dans les "
        "`vars:` du play.",
    )

def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
