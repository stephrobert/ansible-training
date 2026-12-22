"""Tests pytest+testinfra pour le challenge premiers pas ansible-vault.

Valide que le challenge a bien :
- chiffré le fichier de secrets (présence du header $ANSIBLE_VAULT)
- protégé le mot de passe vault (mode 0600)
- déposé /tmp/db1-app.conf sur db1.lab avec les 3 secrets attendus.
"""

import os
import re
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

from conftest import (
    REPO_ROOT,
    assert_idempotent,
    lab_artifact,
    lab_host,
    lab_solution_text,
    message,
    run_solution,
)

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/db1-app.conf"
# Marqueur du fichier produit -> variable imposée du coffre.
VAULT_VARS = {
    "db_password": "app_db_password",
    "jwt_secret": "app_jwt_secret",
    "redis_token": "app_redis_token",
}
# Valeur injectée par le test no_log : jamais un vrai secret.
TEMOIN = "temoin-no-log-4c1e9a"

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
        # Booléen calculé à part : sur un échec, pytest afficherait les deux
        # opérandes, donc le contenu du fichier et ses secrets.
        present = marker in content
        assert present, message(
            en=f"Marker '{marker}' absent from {RESULT_FILE}.",
            fr=f"Marqueur '{marker}' absent de {RESULT_FILE}.",
        )


def test_secrets_come_from_the_vault(host):
    """Les secrets déposés sont ceux du coffre, et nulle part ailleurs en clair.

    Des valeurs posées dans `vars:` à côté d'un coffre inutilisé passeraient
    tous les autres tests. Deux preuves : chaque valeur de /tmp/db1-app.conf
    est celle de la variable correspondante du coffre déchiffré, et aucune
    valeur du coffre n'apparaît dans un fichier en clair de challenge/ ni dans
    le playbook joué. Aucun message n'affiche de valeur.
    """
    secrets = lab_artifact(__file__, "files/app_secrets.yml")
    assert secrets.exists(), message(
        en=f"{secrets} missing: nothing to compare with.",
        fr=f"{secrets} absent : rien à comparer.",
    )
    lecture = subprocess.run(
        ["ansible-vault", "view", "--vault-password-file",
         str(_vault_password_file()), str(secrets)],
        capture_output=True, text=True, check=False,
    )
    assert lecture.returncode == 0, message(
        en=f"ansible-vault view cannot decrypt {secrets} with "
        f"{_vault_password_file()}: is the file encrypted with this password?",
        fr=f"ansible-vault view ne déchiffre pas {secrets} avec "
        f"{_vault_password_file()} : le fichier est-il chiffré avec ce mot "
        "de passe ?",
    )
    coffre = yaml.safe_load(lecture.stdout) or {}
    manquantes = [nom for nom in VAULT_VARS.values() if nom not in coffre]
    assert not manquantes, message(
        en=f"Variables missing from the vault {secrets}: "
        f"{', '.join(manquantes)}. Their names are imposed by the challenge.",
        fr=f"Variables absentes du coffre {secrets} : "
        f"{', '.join(manquantes)}. Leurs noms sont imposés par l'énoncé.",
    )

    deposees = {}
    for line in host.file(RESULT_FILE).content_string.splitlines():
        cle, sep, valeur = line.partition("=")
        if sep:
            deposees[cle.strip()] = valeur.strip()
    for marqueur, nom in VAULT_VARS.items():
        identique = deposees.get(marqueur) == str(coffre[nom])
        assert identique, message(
            en=f"The {marqueur} value in {RESULT_FILE} is not the {nom} of "
            "the vault: the playbook must read its secrets from the vault, "
            "through vars_files.",
            fr=f"La valeur de {marqueur} dans {RESULT_FILE} n'est pas le {nom} "
            "du coffre : le playbook doit lire ses secrets dans le coffre, "
            "par vars_files.",
        )

    # Une valeur se cherche comme un mot entier : `password` ne doit pas être
    # trouvé dans `app_db_password`. Les énoncés et les indices sont écartés,
    # ils font partie du lab et pas du travail de l'apprenant.
    motifs = [
        re.compile(rf"(?<![\w-]){re.escape(str(coffre[nom]))}(?![\w-])")
        for nom in VAULT_VARS.values()
    ]
    textes = {"solution.yml": lab_solution_text(__file__)}
    for fichier in CHALLENGE_DIR.rglob("*"):
        if (not fichier.is_file() or "tests" in fichier.parts
                or fichier.name == ".vault_password"
                or fichier.name.startswith("README")
                or fichier.name == "hints.yaml"):
            continue
        texte = fichier.read_text(encoding="utf-8", errors="replace")
        if not texte.startswith("$ANSIBLE_VAULT"):
            textes[str(fichier.relative_to(CHALLENGE_DIR))] = texte
    en_clair = sorted(nom for nom, texte in textes.items()
                      if any(m.search(texte) for m in motifs))
    assert not en_clair, message(
        en=f"A vault value is written in clear text in: {', '.join(en_clair)}. "
        "Secrets live only in the encrypted vault.",
        fr=f"Une valeur du coffre est écrite en clair dans : "
        f"{', '.join(en_clair)}. Les secrets ne vivent que dans le coffre "
        "chiffré.",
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


def test_secrets_hidden_from_output():
    """Aucune valeur de secret ne remonte dans la sortie d'ansible-playbook.

    `-v` ne montre pas le contenu écrit par `copy` ou `template` : seul
    `--diff` le montre, et seul `no_log: true` sur la tâche le masque
    (mesuré en ansible-core 2.21.7). On rejoue donc le playbook en
    `--check --diff`, sans rien modifier sur db1.lab, avec une valeur témoin
    pour `app_db_password` : les extra vars passent au-dessus de
    `vars_files`, le contenu change, et le diff l'afficherait.
    """
    # Sortie masquée : en cas d'échec du playbook, le diff des tâches déjà
    # jouées porterait les secrets.
    res = run_solution(
        __file__, "--check", "--diff", "-e", f"app_db_password={TEMOIN}",
        masquer_sortie=True,
    )
    # Sans changement, aucun diff n'est produit et le contrôle ne prouve
    # rien : c'est le cas d'un playbook qui ne lit pas app_db_password.
    changes = sum(
        int(m.group(1))
        for m in re.finditer(r"\bchanged=(\d+)", res.stdout)
    )
    assert changes > 0, message(
        en="The run `--check --diff -e app_db_password=...` changed nothing: "
        f"{RESULT_FILE} must be written from the variables app_db_password, "
        "app_jwt_secret and app_redis_token, names imposed by the challenge.",
        fr="Le passage `--check --diff -e app_db_password=...` n'a rien "
        f"changé : {RESULT_FILE} doit être écrit à partir des variables "
        "app_db_password, app_jwt_secret et app_redis_token, noms imposés "
        "par l'énoncé.",
    )
    # Booléen calculé à part : sur un échec, pytest afficherait les deux
    # opérandes, donc la sortie du diff et les autres secrets de l'apprenant.
    secret_visible = TEMOIN in res.stdout + res.stderr
    assert not secret_visible, message(
        en="A secret value appears in the output of "
        "`ansible-playbook --check --diff`: the task that writes "
        f"{RESULT_FILE} must hide its result.",
        fr="Une valeur de secret apparaît dans la sortie de "
        "`ansible-playbook --check --diff` : la tâche qui écrit "
        f"{RESULT_FILE} doit masquer son résultat.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
