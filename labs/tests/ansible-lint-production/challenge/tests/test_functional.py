"""Tests du lab tests-ansible-lint-production : lint production et pre-commit.

Le rôle est livré volontairement fautif et les trois fichiers de configuration
en squelette. Chaque test refuse l'état livré :

- les trois configurations se lisent et se vérifient champ par champ ;
- ansible-lint se joue deux fois sur le rôle. Une fois avec la configuration
  de l'apprenant, comme le ferait son hook. Une fois avec une configuration
  écrite par le test, sans exclusion ni règle sautée : c'est elle qui empêche
  de « réussir » en excluant `roles/` ou en remplissant un `skip_list` ;
- yamllint se joue en `--strict`, comme dans le hook : un avertissement
  bloque. Le `yes` livré dans le rôle en lève un ;
- un rôle vidé de ses tâches, ou dont les findings sont tus par `# noqa`, ne
  passe pas : on corrige le style, jamais le comportement.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from conftest import message

LAB_ROOT = Path(__file__).resolve().parents[2]
ROLE = LAB_ROOT / "roles" / "webserver"
TASKS = ROLE / "tasks" / "main.yml"

# Une révision de hook épinglée sur une version : v6.0.0, 1.38.0, v26.11.1.
REV_EPINGLEE = re.compile(r"^v?\d+\.\d+")


def _lire_yaml(chemin: Path) -> dict:
    contenu = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    return contenu if isinstance(contenu, dict) else {}


def _hooks(config: dict) -> dict[str, dict]:
    """Les hooks déclarés, par id, avec le `rev` du dépôt qui les porte."""
    hooks: dict[str, dict] = {}
    for depot in config.get("repos") or []:
        if not isinstance(depot, dict):
            continue
        for hook in depot.get("hooks") or []:
            if isinstance(hook, dict) and hook.get("id"):
                hooks[hook["id"]] = {**hook, "_rev": str(depot.get("rev", ""))}
    return hooks


def _ansible_lint(*args: str, cwd: Path = LAB_ROOT) -> subprocess.CompletedProcess:
    assert shutil.which("ansible-lint"), message(
        en="ansible-lint is not on this machine: install it "
        "(pipx install ansible-lint==26.11.1), it is the tool this lab teaches",
        fr="ansible-lint est introuvable sur le poste : installez-le "
        "(pipx install ansible-lint==26.11.1), c'est l'outil enseigné par ce lab",
    )
    return subprocess.run(
        ["ansible-lint", "--nocolor", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )


def test_ansible_lint_config_written():
    config = _lire_yaml(LAB_ROOT / ".ansible-lint")
    assert config.get("profile") == "production", message(
        en="The profile must be 'production' in .ansible-lint: it is the "
        "strictest of the six profiles",
        fr="Le profil doit être 'production' dans .ansible-lint : c'est le "
        "plus strict des six profils",
    )
    exclusions = [str(e) for e in config.get("exclude_paths") or []]
    assert exclusions, message(
        en="Declare exclude_paths for what you did not write (.cache/, .git/, "
        "molecule/, tests/)",
        fr="Déclarez des exclude_paths pour ce que vous n'écrivez pas (.cache/, "
        ".git/, molecule/, tests/)",
    )
    assert not any(e.strip("./").startswith("roles") for e in exclusions), message(
        en="exclude_paths must not cover roles/: you would exclude the very "
        "code the linter must check",
        fr="exclude_paths ne doit pas couvrir roles/ : vous excluriez le code "
        "même que le linter doit contrôler",
    )
    for cle in ("skip_list", "warn_list"):
        assert not config.get(cle), message(
            en=f"{cle} must stay empty: a rule that is skipped or downgraded "
            "is a finding you hide instead of fixing it",
            fr=f"{cle} doit rester vide : une règle sautée ou rétrogradée est "
            "un finding qu'on cache au lieu de le corriger",
        )


def test_yamllint_config_written():
    config = _lire_yaml(LAB_ROOT / ".yamllint")
    assert config.get("extends") == "default", message(
        en=".yamllint must extend yamllint's default config",
        fr=".yamllint doit étendre la config default de yamllint",
    )
    truthy = (config.get("rules") or {}).get("truthy") or {}
    autorisees = truthy.get("allowed-values", []) if isinstance(truthy, dict) else []
    assert "true" in autorisees and "false" in autorisees, message(
        en="The truthy rule must accept true and false (allowed-values)",
        fr="La règle truthy doit admettre true et false (allowed-values)",
    )
    assert not set(autorisees) - {"true", "false"}, message(
        en="The truthy rule must accept only true and false: yes, no, on and "
        "off are the YAML 1.1 booleans this policy removes",
        fr="La règle truthy ne doit admettre que true et false : yes, no, on et "
        "off sont les booléens YAML 1.1 que cette politique supprime",
    )


def test_pre_commit_config_written():
    config = _lire_yaml(LAB_ROOT / ".pre-commit-config.yaml")
    hooks = _hooks(config)
    for attendu in ("detect-private-key", "yamllint", "ansible-lint"):
        assert attendu in hooks, message(
            en=f"The {attendu} hook is missing from .pre-commit-config.yaml",
            fr=f"Il manque le hook {attendu} dans .pre-commit-config.yaml",
        )
    for nom, hook in hooks.items():
        assert REV_EPINGLEE.match(hook["_rev"]), message(
            en=f"The repo that provides {nom} must pin rev on a version "
            f"(got {hook['_rev']!r}): a moving rev changes the verdict without "
            "a line of your repo changing",
            fr=f"Le dépôt qui fournit {nom} doit épingler rev sur une version "
            f"(lu : {hook['_rev']!r}) : une révision mobile change le verdict "
            "sans qu'une ligne de votre dépôt ait bougé",
        )
    args_lint = " ".join(str(a) for a in hooks["ansible-lint"].get("args") or [])
    assert "production" in args_lint, message(
        en="The ansible-lint hook must enforce the production profile in its "
        "args",
        fr="Le hook ansible-lint doit imposer le profil production dans ses "
        "args",
    )
    args_yaml = [str(a) for a in hooks["yamllint"].get("args") or []]
    assert ".yamllint" in " ".join(args_yaml), message(
        en="The yamllint hook must read your .yamllint (args: -c .yamllint)",
        fr="Le hook yamllint doit lire votre .yamllint (args : -c .yamllint)",
    )
    assert "--strict" in args_yaml, message(
        en="The yamllint hook must run with --strict: at commit time, a "
        "warning must block",
        fr="Le hook yamllint doit tourner en --strict : au moment du commit, "
        "un avertissement doit bloquer",
    )


def test_ansible_lint_production_passes(tmp_path):
    """Le rôle passe le profil production, et il fait toujours son travail.

    Deux exécutions réelles. La première lit la configuration de l'apprenant,
    comme son hook. La seconde lit une configuration écrite ici, sans
    exclusion ni règle sautée : elle mesure le rôle, pas la configuration.
    """
    taches = yaml.safe_load(TASKS.read_text(encoding="utf-8"))
    contenu = yaml.dump(taches)
    assert isinstance(taches, list) and len(taches) >= 6, message(
        en="The role must keep its six tasks (install, remove the default "
        "config, template, home page, firewall, service): we fix the style, "
        "not the behaviour",
        fr="Le rôle doit garder ses six tâches (installer, retirer la config par "
        "défaut, template, page d'accueil, pare-feu, service) : on corrige le "
        "style, pas le comportement",
    )
    for attendu in ("nginx.conf.j2", "firewalld", "webserver_package", "index.html"):
        assert attendu in contenu, message(
            en=f"The role no longer mentions {attendu}: a task was removed "
            "instead of being fixed",
            fr=f"Le rôle ne mentionne plus {attendu} : une tâche a été retirée "
            "au lieu d'être corrigée",
        )
    tus = [
        f.relative_to(LAB_ROOT).as_posix()
        for f in ROLE.rglob("*")
        if f.is_file() and "noqa" in f.read_text(encoding="utf-8", errors="replace")
    ]
    assert not tus, message(
        en=f"# noqa found in {tus}: it silences a finding instead of fixing it",
        fr=f"# noqa trouvé dans {tus} : il fait taire un finding au lieu de le "
        "corriger",
    )

    avec_votre_config = _ansible_lint("--profile", "production", "roles/")
    assert avec_votre_config.returncode == 0, message(
        en="ansible-lint --profile production still fails on the role:\n"
        f"{avec_votre_config.stdout[-4000:]}{avec_votre_config.stderr[-2000:]}",
        fr="ansible-lint --profile production échoue encore sur le rôle :\n"
        f"{avec_votre_config.stdout[-4000:]}{avec_votre_config.stderr[-2000:]}",
    )

    # Le rôle seul, copié dans un projet neutre. ansible-lint prend pour racine
    # du projet le dossier de sa configuration et ignore ce qui est en dehors :
    # la copie garde donc la configuration et le rôle ensemble.
    projet = tmp_path / "projet"
    shutil.copytree(ROLE, projet / "roles" / "webserver")
    (projet / ".ansible-lint").write_text("---\nprofile: production\n", encoding="utf-8")
    sans_votre_config = _ansible_lint("--profile", "production", "roles/", cwd=projet)
    assert sans_votre_config.returncode == 0, message(
        en="With your .ansible-lint the role passes, but not with a neutral "
        "configuration (no exclusion, no skipped rule). The role itself must "
        f"be fixed:\n{sans_votre_config.stdout[-4000:]}",
        fr="Avec votre .ansible-lint le rôle passe, mais pas avec une "
        "configuration neutre (aucune exclusion, aucune règle sautée). C'est le "
        f"rôle lui-même qu'il faut corriger :\n{sans_votre_config.stdout[-4000:]}",
    )


def test_yamllint_passes():
    """yamllint en --strict avec votre configuration, comme votre hook."""
    if shutil.which("yamllint") is None:
        pytest.fail(message(
            en="yamllint is not on this machine: install it "
            "(pipx install yamllint==1.35.1)",
            fr="yamllint est introuvable sur le poste : installez-le "
            "(pipx install yamllint==1.35.1)",
        ))
    result = subprocess.run(
        ["yamllint", "--strict", "-c", ".yamllint", "roles/"],
        cwd=LAB_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, message(
        en="yamllint --strict fails with your configuration (a warning counts "
        f"as an error):\n{result.stdout}{result.stderr}",
        fr="yamllint --strict échoue avec votre configuration (un avertissement "
        f"compte comme une erreur) :\n{result.stdout}{result.stderr}",
    )
