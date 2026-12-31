"""Tests lab 80 : playbook mixte, clair et vault.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

from pathlib import Path

import pytest

from conftest import assert_idempotent, lab_host, message

LAB_ROOT = Path(__file__).resolve().parents[2]

#: Les valeurs que l'énoncé fait chiffrer. Elles sont fictives et publiques
#: (l'énoncé les donne) : le test s'en sert pour vérifier qu'elles ne fuient pas.
SECRETS = ("bkp-lab80-7Hq2xZ", "tok_lab80_api_93fc", "Tls-Lab80-Pass!")

#: Le geste manquant est presque toujours le même sur les labs vault : le mot
#: de passe n'a pas été fourni, donc rien n'a pu être déchiffré.
MDP_EN = (
    "Without the vault password, the play cannot read the encrypted "
    "variables: pass --vault-password-file, or --ask-vault-pass."
)
MDP_FR = (
    "Sans le mot de passe du vault, le play ne peut pas lire les variables "
    "chiffrées : passe --vault-password-file, ou --ask-vault-pass."
)


@pytest.fixture(scope="module")
def host():
    return lab_host("web1.lab")


def test_file_exists(host):
    f = host.file("/tmp/lab80-challenge.txt")
    assert f.exists, message(
        en=f"/tmp/lab80-challenge.txt is missing. {MDP_EN}",
        fr=f"/tmp/lab80-challenge.txt est absent. {MDP_FR}",
    )


def test_clair_variables(host):
    """Variables main.yml (clair) bien lues, y compris d'un groupe à l'autre."""
    content = host.file("/tmp/lab80-challenge.txt").content_string
    assert "Role: web" in content, message(
        en="« Role: web » is missing. service_role is in the clear, in "
           "group_vars/webservers/main.yml: if it is absent, the group_vars "
           "directory was not read, or the play does not target webservers.",
        fr="« Role: web » manque. service_role est en clair, dans "
           "group_vars/webservers/main.yml : s'il est absent, le répertoire "
           "group_vars n'a pas été lu, ou le play ne vise pas webservers.",
    )
    assert "Nginx port: 80" in content, message(
        en="« Nginx port: 80 » is missing. nginx_port (webservers/main.yml) "
           "is built from http_port, defined in group_vars/all/main.yml.",
        fr="« Nginx port: 80 » manque. nginx_port (webservers/main.yml) "
           "se construit à partir de http_port, défini dans "
           "group_vars/all/main.yml.",
    )


def test_vault_backup_key(host):
    """vault_backup_key (group_vars/all/vault.yml) déchiffré."""
    content = host.file("/tmp/lab80-challenge.txt").content_string
    # 'bkp-lab80-7Hq2xZ' = 16 caractères. La preuve porte une longueur, jamais
    # un morceau du secret.
    assert "Backup key length: 16" in content, message(
        en="The backup key is not decrypted. It is in "
           "group_vars/all/vault.yml: a clear file and an encrypted file "
           "coexist in the same directory, and Ansible loads both.",
        fr="La clé de sauvegarde n'est pas déchiffrée. Elle est dans "
           "group_vars/all/vault.yml : un fichier clair et un fichier chiffré "
           "cohabitent dans le même répertoire, et Ansible charge les deux.",
    )


@pytest.mark.parametrize(
    ("ligne", "nom"),
    [("API token length: 18", "vault_api_token"),
     ("TLS passphrase length: 15", "vault_tls_passphrase")],
)
def test_vault_webservers(host, ligne, nom):
    """Les deux secrets de group_vars/webservers/vault.yml déchiffrés."""
    content = host.file("/tmp/lab80-challenge.txt").content_string
    assert ligne in content, message(
        en=f"« {ligne} » is missing. {nom} lives in "
           "group_vars/webservers/vault.yml, which only applies to hosts of "
           "that group: check web1.lab really belongs to webservers.",
        fr=f"« {ligne} » manque. {nom} vit dans "
           "group_vars/webservers/vault.yml, qui ne s'applique qu'aux hôtes "
           "de ce groupe : vérifie que web1.lab appartient bien à webservers.",
    )


def test_aucun_secret_dans_la_preuve(host):
    """La preuve ne contient que des longueurs, aucun secret ni morceau de secret."""
    content = host.file("/tmp/lab80-challenge.txt").content_string
    for valeur in SECRETS:
        for morceau in (valeur, valeur[:10]):
            assert morceau not in content, message(
                en="/tmp/lab80-challenge.txt contains a secret, or its first "
                   "characters. The proof carries lengths only: "
                   "{{ vault_api_token | length }}.",
                fr="/tmp/lab80-challenge.txt contient un secret, ou ses premiers "
                   "caractères. La preuve ne porte que des longueurs : "
                   "{{ vault_api_token | length }}.",
            )


@pytest.mark.parametrize("groupe", ["all", "webservers"])
def test_vault_yml_chiffre(groupe):
    """Chaque vault.yml est chiffré EN ENTIER, comme le demande le pattern.

    Un fichier en clair, ou dont seules les valeurs sont chiffrées, passe les
    autres tests : Ansible lit les deux formes. Seule la première ligne dit si
    le fichier peut être commité.
    """
    fichier = LAB_ROOT / "inventory" / "group_vars" / groupe / "vault.yml"
    assert fichier.is_file(), message(
        en=f"inventory/group_vars/{groupe}/vault.yml is missing: create it with "
           "the values given in the challenge, then encrypt it.",
        fr=f"inventory/group_vars/{groupe}/vault.yml est absent : créez-le avec "
           "les valeurs données par l'énoncé, puis chiffrez-le.",
    )
    premiere = fichier.read_text(encoding="utf-8").splitlines()[:1]
    assert premiere and premiere[0].startswith("$ANSIBLE_VAULT;"), message(
        en=f"inventory/group_vars/{groupe}/vault.yml is not encrypted as a whole "
           "(its first line is not $ANSIBLE_VAULT;…): ansible-vault encrypt "
           "--vault-password-file=.vault_password <file>.",
        fr=f"inventory/group_vars/{groupe}/vault.yml n'est pas chiffré en entier "
           "(sa première ligne n'est pas $ANSIBLE_VAULT;…) : ansible-vault "
           "encrypt --vault-password-file=.vault_password <fichier>.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
