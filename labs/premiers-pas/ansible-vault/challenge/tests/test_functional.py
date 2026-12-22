"""Tests pytest+testinfra pour le challenge premiers pas ansible-vault (04b).

Valide que le challenge a bien :
- chiffré le fichier de secrets (présence du header $ANSIBLE_VAULT)
- protégé le mot de passe vault (mode 0600)
- déposé /tmp/db1-app.conf sur db1.lab avec les 3 secrets attendus.
"""

import os
import stat
from pathlib import Path

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_artifact, lab_host, message

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/db1-app.conf"

LAB_ROOT = Path(__file__).resolve().parents[2]
CHALLENGE_DIR = LAB_ROOT / "challenge"


def _vault_password_file():
    """Le fichier de mot de passe qui a réellement servi.

    Celui que l'énoncé demande de créer dans challenge/, s'il existe. Sinon,
    le `.vault-pass` du dépôt, qui a servi à rejouer la référence. L'apprenant
    ne l'a jamais, et `valider-labs.py` l'écarte pour son premier check :
    il ne fait donc jamais passer un travail qui n'existe pas.
    """
    learner = CHALLENGE_DIR / ".vault_password"
    depot = REPO_ROOT / ".vault-pass"
    if learner.exists() or not depot.exists():
        return learner
    return depot


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_vault_password_file_exists():
    password_file = _vault_password_file()
    assert password_file.exists(), message(
        en=f"{password_file} missing: the vault password lives in this "
        "file, in the challenge/ folder of the lab.",
        fr=f"{password_file} absent : le mot de passe vault vit dans ce "
        "fichier, dans le dossier challenge/ du lab.",
    )


def test_vault_password_file_mode_0600():
    """Le fichier de mot de passe vault doit avoir mode 0600 (sécurité)."""
    password_file = _vault_password_file()
    assert password_file.exists(), message(
        en=f"{password_file} missing: nothing to check.",
        fr=f"{password_file} absent : rien à vérifier.",
    )
    mode = stat.S_IMODE(os.stat(password_file).st_mode)
    assert mode == 0o600, message(
        en=f"{password_file} must be readable by you only (0600), seen: {oct(mode)}.",
        fr=f"{password_file} doit n'être lisible que par vous (0600), vu : {oct(mode)}.",
    )


def test_secrets_file_is_encrypted():
    """Le fichier de secrets réellement en jeu doit être chiffré.

    En mode apprenant, seul challenge/files/app_secrets.yml compte. En mode
    formateur, la référence rejouée.
    """
    secrets = lab_artifact(__file__, "files/app_secrets.yml")
    assert secrets.exists(), message(
        en=f"{secrets} missing: the three secrets live in this YAML file, "
        "encrypted with ansible-vault.",
        fr=f"{secrets} absent : les trois secrets vivent dans ce fichier "
        "YAML, chiffré avec ansible-vault.",
    )
    text = secrets.read_text()
    head = text.splitlines()[0] if text else ""
    assert head.startswith("$ANSIBLE_VAULT"), message(
        en=f"{secrets} is not encrypted: its first line must be the "
        "$ANSIBLE_VAULT header.",
        fr=f"{secrets} n'est pas chiffré : sa première ligne doit être "
        "l'en-tête $ANSIBLE_VAULT.",
    )


def test_db1_app_conf_exists(host):
    f = host.file(RESULT_FILE)
    assert f.exists, message(
        en=f"{RESULT_FILE} missing on {TARGET_HOST}: did solution.yml run?",
        fr=f"{RESULT_FILE} absent sur {TARGET_HOST} — solution.yml a-t-elle tourné ?",
    )


def test_db1_app_conf_mode_0600(host):
    f = host.file(RESULT_FILE)
    assert f.mode == 0o600, message(
        en=f"{RESULT_FILE} must be mode 0600 (it holds secrets), seen: {oct(f.mode)}",
        fr=f"{RESULT_FILE} doit avoir mode 0600 (secrets), vu : {oct(f.mode)}",
    )


def test_db1_app_conf_owned_by_root(host):
    f = host.file(RESULT_FILE)
    assert f.user == "root", message(
        en=f"{RESULT_FILE} must belong to root, seen: {f.user}",
        fr=f"{RESULT_FILE} doit appartenir à root, vu : {f.user}",
    )


def test_db1_app_conf_contains_three_secrets(host):
    """Le fichier doit contenir les 3 variables après déchiffrement."""
    content = host.file(RESULT_FILE).content_string
    for marker in ("db_password=", "jwt_secret=", "redis_token="):
        assert marker in content, message(
            en=f"Marker '{marker}' absent from {RESULT_FILE}. "
            f"Received: {content[:200]}",
            fr=f"Marqueur '{marker}' absent de {RESULT_FILE}. "
            f"Reçu : {content[:200]}",
        )


def test_db1_app_conf_secrets_not_empty(host):
    """Les valeurs ne doivent pas être vides après déchiffrement."""
    content = host.file(RESULT_FILE).content_string
    for line in content.splitlines():
        if "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            assert value.strip(), message(
                en=f"The value of '{key}' is empty in {RESULT_FILE}. "
                f"Did the decryption really work?",
                fr=f"La valeur de '{key}' est vide dans {RESULT_FILE}. "
                f"Le déchiffrement a-t-il bien fonctionné ?",
            )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
