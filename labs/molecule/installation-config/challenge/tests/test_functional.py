"""Tests de la configuration Molecule enrichie par l'apprenant (lab 63).

La configuration est livrée minimale : ces tests ne passent que lorsque
l'apprenant a écrit requirements.yml, prepare.yml et les enrichissements
de molecule.yml (host_vars, test_sequence, callbacks). `molecule syntax`
est ensuite exécuté réellement pour prouver que la configuration est
acceptée par l'outil.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import yaml

from conftest import message

LAB_ROOT = Path(__file__).resolve().parents[2]
MOLECULE_DIR = LAB_ROOT / "molecule" / "default"


def _molecule_config():
    return yaml.safe_load((MOLECULE_DIR / "molecule.yml").read_text())


def test_requirements_yml_written():
    _garde_molecule_syntax_passes()
    f = MOLECULE_DIR / "requirements.yml"
    assert f.exists(), message(
        en="molecule/default/requirements.yml missing: declare the collections "
        "your scenario depends on",
        fr="molecule/default/requirements.yml manquant : déclarez les "
        "collections dont le scénario dépend",
    )
    data = yaml.safe_load(f.read_text())
    collections = data.get("collections") or []
    assert collections, message(
        en="requirements.yml must declare at least one collection",
        fr="requirements.yml doit déclarer au moins une collection",
    )
    for c in collections:
        assert isinstance(c, dict) and "version" in c, message(
            en="Every collection must carry a version (so the scenario stays "
            "reproducible)",
            fr="Chaque collection doit porter une version "
            "(reproductibilité du scénario)",
        )


def test_requirements_yml_git_pinned_to_a_commit():
    """Aucune collection ne vient de Galaxy : Git seulement, sur un commit.

    Galaxy a subi un incident de sécurité en décembre 2026, et rien ne garantit
    le contenu qu'il sert. Une entrée sans `type: git` part sur Galaxy ; un tag
    ou une branche peut bouger, seul un commit complet désigne un contenu fixe.
    """
    _garde_molecule_syntax_passes()
    f = MOLECULE_DIR / "requirements.yml"
    data = yaml.safe_load(f.read_text()) if f.exists() else {}
    collections = (data or {}).get("collections") or []
    fautives = [
        str(c.get("name") if isinstance(c, dict) else c)
        for c in collections
        if not (
            isinstance(c, dict)
            and c.get("type") == "git"
            and str(c.get("name", "")).startswith("https://")
            and re.fullmatch(r"[0-9a-f]{40}", str(c.get("version", "")))
        )
    ]
    assert collections and not fautives, message(
        en="Every collection must come from its Git repository: `name:` the "
        "https URL of the repository, `type: git`, `version:` a full commit "
        f"(40 hex characters). Not compliant: {', '.join(fautives) or 'none declared'}",
        fr="Chaque collection doit venir de son dépôt Git : `name:` l'URL https "
        "du dépôt, `type: git`, `version:` un commit complet (40 caractères "
        f"hexadécimaux). Non conformes : {', '.join(fautives) or 'aucune déclarée'}",
    )


def test_prepare_yml_written():
    _garde_molecule_syntax_passes()
    f = MOLECULE_DIR / "prepare.yml"
    assert f.exists(), message(
        en="molecule/default/prepare.yml missing: write the play that prepares "
        "the instance (prerequisites outside the role's scope)",
        fr="molecule/default/prepare.yml manquant : écrivez le play de "
        "préparation de l'instance (prérequis hors du périmètre du rôle)",
    )
    plays = yaml.safe_load(f.read_text())
    assert isinstance(plays, list) and plays, message(
        en="prepare.yml must contain a play",
        fr="prepare.yml doit contenir un play",
    )
    assert plays[0].get("tasks"), message(
        en="prepare.yml must contain at least one task (diagnostic packages...)",
        fr="prepare.yml doit contenir au moins une tâche (paquets de diagnostic...)",
    )


def test_dependency_uses_requirements_file():
    _garde_molecule_syntax_passes()
    config = _molecule_config()
    options = config.get("dependency", {}).get("options", {})
    joined = " ".join(str(v) for v in options.values())
    assert "requirements" in joined, message(
        en="dependency galaxy must point at your requirements.yml "
        "(options.requirements-file)",
        fr="dependency galaxy doit pointer votre requirements.yml "
        "(options.requirements-file)",
    )



def test_dependency_passes_no_deps():
    """`no-deps: true` : Molecule passe alors --no-deps à ansible-galaxy.

    Sans lui, ansible-galaxy cherche sur Galaxy les dépendances d'une
    collection Git. Mesuré avec Molecule 26.12.0 : l'option devient
    `--no-deps` sur `ansible-galaxy install` et `collection install`.
    """
    _garde_molecule_syntax_passes()
    options = _molecule_config().get("dependency", {}).get("options", {}) or {}
    assert options.get("no-deps") is True, message(
        en="dependency galaxy must pass `no-deps: true` in its options, so no "
        "dependency is looked up on Galaxy",
        fr="dependency galaxy doit passer `no-deps: true` dans ses options, pour "
        "qu'aucune dépendance ne soit cherchée sur Galaxy",
    )


def test_molecule_yml_has_inventory_host_vars():
    """host_vars surcharge les variables du rôle pour l'instance."""
    _garde_molecule_syntax_passes()
    config = _molecule_config()
    host_vars = config.get("provisioner", {}).get("inventory", {}).get("host_vars", {})
    assert host_vars, message(
        en="provisioner.inventory.host_vars missing: override "
        "webserver_listen_port for the instance",
        fr="provisioner.inventory.host_vars manquant : surchargez "
        "webserver_listen_port pour l'instance",
    )
    ports = [v.get("webserver_listen_port") for v in host_vars.values() if isinstance(v, dict)]
    assert 8080 in ports, message(
        en="webserver_listen_port must be 8080 through host_vars: that is the "
        "port verify.yml (provided) actually checks",
        fr="webserver_listen_port doit valoir 8080 via host_vars : c'est le "
        "port que verify.yml (livré) contrôle réellement",
    )


def test_molecule_yml_has_test_sequence():
    """test_sequence personnalisée déclarée dans molecule.yml."""
    _garde_molecule_syntax_passes()
    config = _molecule_config()
    seq = config.get("scenario", {}).get("test_sequence", [])
    assert seq, message(
        en="Declare scenario.test_sequence (a custom sequence)",
        fr="Déclarez scenario.test_sequence (séquence personnalisée)",
    )
    for step in ("prepare", "converge", "idempotence", "verify"):
        assert step in seq, message(
            en=f"The '{step}' step must appear in test_sequence: idempotence in "
            "particular is the role's safety net",
            fr=f"L'étape '{step}' doit figurer dans test_sequence : "
            "l'idempotence notamment est le filet de sécurité du rôle",
        )


def test_molecule_yml_has_callback_options():
    """Callbacks Ansible activés (profiling des tâches)."""
    _garde_molecule_syntax_passes()
    config = _molecule_config()
    defaults = (
        config.get("provisioner", {}).get("config_options", {}).get("defaults", {})
    )
    # `callback_enabled` a été renommé `callbacks_enabled` en ansible-core 2.19.
    # On accepte encore l'ancienne clé pour ne pas casser une configuration
    # existante, mais l'énoncé et la solution enseignent la nouvelle.
    callbacks = str(
        defaults.get("callbacks_enabled") or defaults.get("callback_enabled", "")
    )
    assert "profile_tasks" in callbacks, message(
        en="Enable the profile_tasks callback (time per task) through "
        "provisioner.config_options.defaults.callbacks_enabled",
        fr="Activez le callback profile_tasks (temps par tâche) via "
        "provisioner.config_options.defaults.callbacks_enabled",
    )
    assert "timer" in callbacks, message(
        en="Enable the timer callback too (total duration)",
        fr="Activez aussi le callback timer (durée totale)",
    )


# Garde-fou : vrai avant tout travail, il ne se compte pas seul. Il est
# joué au début de chaque test d'objectif, si bien qu'un objectif atteint
# en cassant ce que la garde protège ne passe pas.
def _garde_molecule_syntax_passes():
    """Exécute réellement `molecule syntax` sur la configuration enrichie."""
    assert shutil.which("molecule"), message(
        en="molecule is not on this machine: install it (pipx install molecule), "
        "it is the tool this lab teaches",
        fr="molecule est introuvable sur le poste : installez-le "
        "(pipx install molecule), c'est l'outil enseigné par ce lab",
    )
    env = dict(os.environ, ANSIBLE_ROLES_PATH=str(LAB_ROOT / "roles"))
    result = subprocess.run(
        ["molecule", "syntax"],
        cwd=LAB_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, message(
        en=f"`molecule syntax` fails on your configuration:\n{result.stdout}{result.stderr}",
        fr=f"`molecule syntax` échoue sur votre configuration :\n{result.stdout}{result.stderr}",
    )
