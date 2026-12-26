"""Tests pytest pour le challenge installation-ansible.

Ce lab est local au control node : pas de testinfra ni de SSH. Les tests
lancent le `solution.sh` de l'apprenant deux fois : sur le poste tel qu'il
est, où il doit sortir en 0, puis avec un défaut simulé à chaque étape
vérifiable (version trop ancienne, trop peu de modules, aucune collection),
où il doit sortir en 1 et nommer ce qui manque. Seule la liste des 8
commandes se vérifie en lisant le script.
"""

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from conftest import message

CHALLENGE_DIR = Path(__file__).resolve().parent.parent
SOLUTION = CHALLENGE_DIR / "solution.sh"
TIMEOUT = 120
COLLECTIONS = ["ansible.posix", "community.general", "community.libvirt"]


def test_solution_script_exists():
    assert SOLUTION.exists(), message(
        en=f"The {SOLUTION} script must exist. Follow challenge/README.md.",
        fr=f"Le script {SOLUTION} doit exister. Suivre challenge/README.md.",
    )


def test_solution_script_executable():
    assert os.access(SOLUTION, os.X_OK), message(
        en=f"{SOLUTION} must be executable (chmod +x solution.sh).",
        fr=f"{SOLUTION} doit être exécutable (chmod +x solution.sh).",
    )


def test_solution_script_uses_set_eu():
    """Le script utilise `set -euo pipefail` (bonne pratique bash)."""
    content = SOLUTION.read_text()
    assert re.search(r"set\s+-[euo]+", content), message(
        en="The script must start with `set -euo pipefail` (strict failure).",
        fr="Le script doit débuter par `set -euo pipefail` (échec strict).",
    )




def test_solution_script_checks_binaries():
    """Le script vérifie les 8 commandes qu'annonce l'énoncé.

    Ce sont les huit commandes d'ansible-core que le cours vérifie :
    `ansible` et les sept ci-dessous. `ansible-lint` n'en fait pas partie :
    c'est un outil séparé, qu'une installation par pipx d'ansible-core
    n'apporte pas. L'accepter faisait échouer, sur un tel poste, un script
    pourtant conforme à l'énoncé.
    """
    content = SOLUTION.read_text()
    core_binaries = [
        "ansible-playbook",
        "ansible-doc",
        "ansible-galaxy",
        "ansible-vault",
        "ansible-inventory",
        "ansible-config",
        "ansible-console",
    ]
    missing = [b for b in core_binaries if b not in content]
    assert not missing, message(
        en=f"The script must check the 8 ansible-core commands listed in "
        f"the instructions. Missing: {missing}.",
        fr=f"Le script doit vérifier les 8 commandes d'ansible-core de "
        f"l'énoncé. Manquant(s) : {missing}.",
    )






def test_solution_script_returns_zero():
    """solution.sh doit retourner exit 0 quand toutes les vérifications passent."""
    result = subprocess.run(
        [str(SOLUTION)],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
    )
    assert result.returncode == 0, message(
        en=f"solution.sh failed (exit {result.returncode}).\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}",
        fr=f"solution.sh a échoué (exit {result.returncode}).\n"
        f"stdout : {result.stdout}\n"
        f"stderr : {result.stderr}",
    )


# Les trois tests suivants jouent le script sur un poste NON conforme.
#
# Lire le script ne prouve rien : des noms en commentaire suivis d'un
# `exit 0` passaient, et un script qui se fiait au code retour
# d'`ansible-galaxy collection list <nom>` aussi, alors que c'est le piège
# enseigné par le cours. Chaque test place en tête du PATH une fausse
# commande qui simule un seul défaut, et renvoie tout le reste à la vraie
# commande : le script doit alors sortir en 1 et nommer ce qui manque.



def _fake(bin_dir: Path, name: str, condition: str, body: str) -> None:
    """Écrit une fausse commande qui joue `body` si `condition`, sinon la vraie."""
    real = shutil.which(name)
    assert real, message(
        en=f"`{name}` is not in the PATH: install ansible-core first.",
        fr=f"`{name}` n'est pas dans le PATH : installez d'abord ansible-core.",
    )
    script = bin_dir / name
    script.write_text(
        "#!/usr/bin/env bash\n"
        f"if {condition}; then\n{body}\nfi\n"
        f'exec {shlex.quote(real)} "$@"\n'
    )
    script.chmod(0o755)


def _run_with(bin_dir: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return subprocess.run(
        [str(SOLUTION)],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
        env=env,
    )


def _assert_refuses(result: subprocess.CompletedProcess[str], defect_en: str,
                    defect_fr: str, names: list[str]) -> None:
    output = (result.stdout + result.stderr).lower()
    assert result.returncode == 1, message(
        en=f"With {defect_en}, solution.sh must exit 1. It exited "
        f"{result.returncode}.\nstdout: {result.stdout}\nstderr: {result.stderr}",
        fr=f"Avec {defect_fr}, solution.sh doit sortir en 1. Il est sorti en "
        f"{result.returncode}.\nstdout : {result.stdout}\nstderr : {result.stderr}",
    )
    assert any(n.lower() in output for n in names), message(
        en=f"With {defect_en}, the message must name what is missing "
        f"(one of: {names}).\nstdout: {result.stdout}\nstderr: {result.stderr}",
        fr=f"Avec {defect_fr}, le message doit nommer ce qui manque "
        f"(l'un de : {names}).\nstdout : {result.stdout}\nstderr : {result.stderr}",
    )


def test_solution_refuses_old_version(tmp_path):
    """ansible-core 2.15 annoncé : le script refuse, en nommant la version."""
    _fake(
        tmp_path, "ansible", '[ "${1:-}" = "--version" ]',
        "echo 'ansible [core 2.15.13]'\nexit 0",
    )
    _assert_refuses(
        _run_with(tmp_path),
        "ansible-core 2.15", "ansible-core 2.15",
        ["2.18", "2.15", "version"],
    )


def test_solution_refuses_too_few_modules(tmp_path):
    """50 modules listés : le script refuse, en parlant des modules."""
    _fake(
        tmp_path, "ansible-doc", '[[ " $* " == *" -l "* ]]',
        'for i in $(seq 1 50); do echo "faux.module$i  module factice"; done\nexit 0',
    )
    _assert_refuses(
        _run_with(tmp_path),
        "only 50 modules", "seulement 50 modules",
        ["module"],
    )


def test_solution_refuses_missing_collections(tmp_path):
    """Aucune collection : `collection list` ne montre rien et sort en 0."""
    _fake(
        tmp_path, "ansible-galaxy",
        '[ "${1:-}" = "collection" ] && [ "${2:-}" = "list" ]',
        "exit 0",
    )
    _assert_refuses(
        _run_with(tmp_path),
        "no collection installed", "aucune collection installée",
        COLLECTIONS,
    )
