"""Tests du challenge prise-en-main-cli : un secret chiffré par ansible-vault.

Lab local, sans VM. Les tests vérifient des états du répertoire de travail
`challenge/work/` (que `dsoxlab clean` vide), jamais le texte d'un script :
un fichier de mot de passe en 0600, un fichier chiffré par Vault, et un
contenu que ce mot de passe déchiffre.
"""

import subprocess
from pathlib import Path

import yaml

from conftest import message

WORK = Path(__file__).resolve().parents[1] / "work"
SECRET = WORK / "vault-secret.yml"
VAULT_PASS = WORK / ".vault-pass"

ATTENDU = {"api_key": "cle-api-7f3a", "db_password": "base-prod-42"}


def test_vault_pass_is_private():
    """Le mot de passe vit dans un fichier lisible par son seul propriétaire."""
    assert VAULT_PASS.is_file(), message(
        en=f"{VAULT_PASS} is missing: write the vault password in it",
        fr=f"{VAULT_PASS} est absent : écrivez-y le mot de passe Vault",
    )
    assert VAULT_PASS.read_text().strip(), message(
        en=f"{VAULT_PASS} is empty: it must hold the password",
        fr=f"{VAULT_PASS} est vide : il doit contenir le mot de passe",
    )
    mode = VAULT_PASS.stat().st_mode & 0o777
    assert mode == 0o600, message(
        en=f"{VAULT_PASS} has mode {mode:04o}, 0600 expected "
        "(readable and writable by you only)",
        fr=f"{VAULT_PASS} a les droits {mode:04o}, 0600 attendus "
        "(lecture et écriture pour vous seul)",
    )


def test_secret_is_encrypted_on_disk():
    """Sur le disque, vault-secret.yml ne montre que l'en-tête Vault et du chiffré."""
    assert SECRET.is_file(), message(
        en=f"{SECRET} is missing",
        fr=f"{SECRET} est absent",
    )
    contenu = SECRET.read_text()
    premiere = contenu.splitlines()[0] if contenu else ""
    # 1.1 sans étiquette, 1.2 avec une étiquette posée par --vault-id.
    entete = premiere.split(";")
    assert entete[0] == "$ANSIBLE_VAULT" and entete[2:3] == ["AES256"], message(
        en=f"{SECRET} is not encrypted by ansible-vault. First line: {premiere!r}",
        fr=f"{SECRET} n'est pas chiffré par ansible-vault. Première ligne : {premiere!r}",
    )
    for valeur in ATTENDU.values():
        assert valeur not in contenu, message(
            en=f"The value {valeur!r} is readable in {SECRET}",
            fr=f"La valeur {valeur!r} se lit en clair dans {SECRET}",
        )


def test_secret_opens_with_password_file():
    """Le fichier se déchiffre avec .vault-pass et porte exactement les deux clés."""
    resultat = subprocess.run(
        ["ansible-vault", "view", "--vault-password-file", ".vault-pass", "vault-secret.yml"],
        cwd=WORK,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert resultat.returncode == 0, message(
        en="ansible-vault view --vault-password-file .vault-pass vault-secret.yml "
        f"failed:\n{resultat.stderr}",
        fr="ansible-vault view --vault-password-file .vault-pass vault-secret.yml "
        f"a échoué :\n{resultat.stderr}",
    )
    contenu = yaml.safe_load(resultat.stdout)
    assert contenu == ATTENDU, message(
        en=f"Decrypted content: {contenu!r}, expected {ATTENDU!r}",
        fr=f"Contenu déchiffré : {contenu!r}, attendu {ATTENDU!r}",
    )


def test_no_plaintext_copy_left():
    """Aucune copie en clair du secret ne traîne à côté du fichier chiffré."""
    assert WORK.is_dir(), message(
        en=f"{WORK} is missing: run dsoxlab run decouvrir-prise-en-main-cli",
        fr=f"{WORK} est absent : lancez dsoxlab run decouvrir-prise-en-main-cli",
    )
    assert SECRET.is_file(), message(
        en=f"{SECRET} is missing",
        fr=f"{SECRET} est absent",
    )
    for fichier in sorted(p for p in WORK.rglob("*") if p.is_file()):
        texte = fichier.read_text(errors="replace")
        for valeur in ATTENDU.values():
            assert valeur not in texte, message(
                en=f"{fichier.name} holds {valeur!r} in plain text: delete it",
                fr=f"{fichier.name} contient {valeur!r} en clair : supprimez-le",
            )
