"""Tests pytest pour le challenge module fetch.

Particularité : `fetch:` rapatrie des fichiers du managed node vers le
control node. Les tests vérifient des fichiers LOCAUX (côté
control node = la machine où tourne pytest), pas via testinfra ssh.
"""

import os
from pathlib import Path

from conftest import assert_idempotent, message

# Les collectes vont dans collected/ à la racine du dépôt. Un dest: relatif
# partirait du dossier du playbook (mesuré en ansible-core 2.21.7) : la solution
# l'ancre sur {{ inventory_dir }}/../collected/. On déduit la racine
# de l'emplacement de ce fichier
# (labs/<section>/<lab>/challenge/tests/) plutôt que de la coder en dur :
# le dépôt se clone où l'apprenant veut. ANSIBLE_TRAINING_ROOT reste
# prioritaire pour les cas particuliers.
_REPO_ROOT = Path(__file__).resolve().parents[5]
COLLECTED_DIR = Path(os.environ.get("ANSIBLE_TRAINING_ROOT", _REPO_ROOT)) / "collected"


# Garde-fou : vrai avant tout travail, il ne se compte pas seul. Il est
# joué au début de chaque test d'objectif, si bien qu'un objectif atteint
# en cassant ce que la garde protège ne passe pas.
def _garde_collected_dir_exists():
    assert COLLECTED_DIR.is_dir(), message(
        en=f"The {COLLECTED_DIR} directory does not exist. A relative "
           f"dest: starts from the playbook's folder, not from the root of "
           f"the repository: anchor it with {{{{ inventory_dir }}}}/../collected/.",
        fr=f"Le répertoire {COLLECTED_DIR} n'existe pas. Un dest: relatif "
           f"part du dossier du playbook, pas de la racine du dépôt : "
           f"ancrez-le avec {{{{ inventory_dir }}}}/../collected/.",
    )


def test_web1_os_release_fetched():
    _garde_collected_dir_exists()
    f = COLLECTED_DIR / "web1-os-release.txt"
    assert f.exists(), message(
        en=f"{f.name} is not in {COLLECTED_DIR}. By default fetch rebuilds "
           f"the whole remote path under dest: use flat: true to land on the "
           f"exact name. A relative dest: lands next to the playbook, not in "
           f"collected/ at the root of the repository.",
        fr=f"{f.name} n'est pas dans {COLLECTED_DIR}. Par défaut, fetch "
           f"reconstruit tout le chemin distant sous dest: utilisez flat: true "
           f"pour atterrir sur le nom exact. Un dest: relatif atterrit à côté "
           f"du playbook, pas dans collected/ à la racine du dépôt.",
    )
    assert "NAME=" in f.read_text(), message(
        en=f"{f.name} does not hold an os-release: the fetched file is not "
           f"/etc/os-release.",
        fr=f"{f.name} ne porte pas un os-release : le fichier rapatrié n'est "
           f"pas /etc/os-release.",
    )


def test_db1_os_release_fetched():
    _garde_collected_dir_exists()
    f = COLLECTED_DIR / "db1-os-release.txt"
    if (COLLECTED_DIR / "web1-os-release.txt").exists():
        pourquoi = message(
            en=f"{f.name} was not fetched, while web1's was: the play only "
               f"targets one host, or dest: does not depend on "
               f"inventory_hostname and the two files overwrite each other.",
            fr=f"{f.name} n'a pas été rapatrié alors que celui de web1 l'a été : "
               f"le play ne vise qu'un hôte, ou dest: ne dépend pas "
               f"d'inventory_hostname et les deux fichiers s'écrasent.",
        )
    else:
        pourquoi = message(
            en=f"{f.name} is not in {COLLECTED_DIR}. A relative dest: lands "
               f"next to the playbook, not in collected/ at the root of the "
               f"repository.",
            fr=f"{f.name} n'est pas dans {COLLECTED_DIR}. Un dest: relatif "
               f"atterrit à côté du playbook, pas dans collected/ à la racine "
               f"du dépôt.",
        )
    assert f.exists(), pourquoi
    assert "NAME=" in f.read_text(), message(
        en=f"{f.name} does not hold an os-release.",
        fr=f"{f.name} ne porte pas un os-release.",
    )


def test_web1_tag_content():
    _garde_collected_dir_exists()
    f = COLLECTED_DIR / "web1-tag.txt"
    assert f.exists(), message(
        en=f"{f.name} was not fetched.",
        fr=f"{f.name} n'a pas été rapatrié.",
    )
    assert "RHCE-LAB-2026" in f.read_text(), message(
        en=f"{f.name} does not hold RHCE-LAB-2026: the tag file has to be "
           f"written on the remote host before being fetched back.",
        fr=f"{f.name} ne porte pas RHCE-LAB-2026 : le fichier de tag doit "
           f"être écrit sur l'hôte distant avant d'être rapatrié.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Ce lab n'avait aucun contrôle d'idempotence, et sans la justification que
    portent les trois labs légitimement exemptés (touch, async, changed_when).
    C'était un oubli : `fetch` compare les sommes de contrôle et ne rapatrie
    pas un fichier identique, la solution converge (mesuré).
    """
    assert_idempotent(__file__)
