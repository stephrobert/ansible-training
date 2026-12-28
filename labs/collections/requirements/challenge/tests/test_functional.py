"""Tests du challenge requirements.yml : sources multiples, aucune depuis Galaxy."""

import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import (
    assert_idempotent,
    lab_host,
    lab_playbook,
    lab_solution_text,
    message,
)

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/lab94-collections.txt"


def _requirements_collections():
    """Liste `collections:` du requirements.yml RÉELLEMENT en jeu.

    `lab_solution_text` rend `challenge/requirements.yml` (le travail de
    l'apprenant) s'il existe, sinon la référence chiffrée déchiffrée. On inspecte
    donc bien le fichier qui prétend satisfaire l'énoncé, pas le seul fichier
    preuve déposé sur l'hôte (qui, lui, ne dit rien des SOURCES ni du pinning).
    """
    text = lab_solution_text(__file__, name="requirements.yml")
    data = yaml.safe_load(text) or {}
    return data.get("collections", []) or []


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_file_exists(host):
    f = host.file(RESULT_FILE)
    assert f.exists, message(
        en=f"{RESULT_FILE} missing: did solution.yml install and then drop it?",
        fr=f"{RESULT_FILE} absent — solution.yml a-t-elle installé puis déposé ?",
    )


def test_file_mode_0644(host):
    f = host.file(RESULT_FILE)
    assert f.mode == 0o644, message(
        en=f"The file is {oct(f.mode)}, expected 0644.",
        fr=f"Le fichier est en {oct(f.mode)}, attendu 0644.",
    )


def test_file_owned_by_root(host):
    f = host.file(RESULT_FILE)
    assert f.user == "root", message(
        en=f"The file belongs to {f.user}, expected root.",
        fr=f"Le fichier appartient à {f.user}, attendu root.",
    )


def test_file_lists_at_least_three_collections(host):
    """L'inventaire contient au moins 3 collections."""
    content = host.file(RESULT_FILE).content_string
    # Filtrer pour ne compter que les vraies lignes (pas les en-têtes)
    fqcn_lines = [
        line for line in content.splitlines()
        if line.strip()
        and "." in line.split()[0]
        and not line.startswith(("#", "Collection", "---", "Path"))
    ]
    assert len(fqcn_lines) >= 3, message(
        en=f"{RESULT_FILE} must list at least 3 collections in FQCN form, "
        f"seen: {len(fqcn_lines)}.\nContents: {content[:300]}",
        fr=f"{RESULT_FILE} doit lister au moins 3 collections au format FQCN, "
        f"vu : {len(fqcn_lines)}.\nContenu : {content[:300]}",
    )


COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def _nature(entry):
    """git, url, dir, file, ou galaxy : d'où ansible-galaxy tirerait l'entrée."""
    if isinstance(entry, str):
        name, typ = entry, ""
    else:
        name = str(entry.get("name", ""))
        typ = str(entry.get("type", "")).lower()
    if typ == "git" or name.startswith("git+") or name.endswith(".git"):
        return "git"
    if typ in ("url", "dir", "file", "subdirs"):
        return typ
    if name.startswith(("http://", "https://")):
        return "url"
    return "galaxy"


def test_aucune_collection_ne_vient_de_galaxy():
    """Aucune entrée ne part sur Galaxy, le serveur public par défaut.

    Galaxy a subi un incident de sécurité en décembre 2026, et rien ne garantit
    le contenu qu'il sert : un FQCN nu (`community.general`)
    ou une entrée sans `type:` est résolu sur galaxy.ansible.com. Le projet ne
    tire ses collections que de sources qu'il désigne lui-même.
    """
    collections = _requirements_collections()
    galaxy = [e for e in collections if _nature(e) == "galaxy"]
    assert collections and not galaxy, message(
        en="requirements.yml must not install anything from Galaxy: give each "
        "collection its Git repository (type: git) or a local source "
        f"(type: dir, file or url). Galaxy entries seen: {galaxy or collections}",
        fr="requirements.yml ne doit rien installer depuis Galaxy : donnez à "
        "chaque collection son dépôt Git (type: git) ou une source locale "
        f"(type: dir, file ou url). Entrées Galaxy vues : {galaxy or collections}",
    )


def test_requirements_mixes_git_and_another_source():
    """Au moins une source Git ET une source d'une autre nature."""
    natures = {_nature(e) for e in _requirements_collections()} - {"galaxy"}
    assert "git" in natures and len(natures) >= 2, message(
        en="requirements.yml must combine a Git source (type: git) with another "
        f"kind (type: dir, file or url). Kinds seen: {sorted(natures)}",
        fr="requirements.yml doit combiner une source Git (type: git) et une "
        f"autre nature (type: dir, file ou url). Natures vues : {sorted(natures)}",
    )


def test_every_git_source_is_pinned_to_a_commit():
    """Chaque source Git est épinglée sur un commit complet.

    Une branche bouge, et une étiquette peut être déplacée par qui contrôle le
    dépôt amont. Seul l'identifiant complet d'un commit (40 caractères
    hexadécimaux) désigne toujours le même code.
    """
    mouvantes = [
        (e.get("name") if isinstance(e, dict) else e,
         e.get("version") if isinstance(e, dict) else None)
        for e in _requirements_collections()
        if _nature(e) == "git"
        and not (isinstance(e, dict) and COMMIT_RE.match(str(e.get("version", ""))))
    ]
    assert not mouvantes, message(
        en="Each Git source must be pinned to a full commit ID (40 hex "
        f"characters), not a branch or a tag. Not pinned: {mouvantes}",
        fr="Chaque source Git doit être épinglée sur l'identifiant complet d'un "
        "commit (40 caractères hexadécimaux), pas sur une branche ni une "
        f"étiquette. Non épinglées : {mouvantes}",
    )


def _commandes_d_installation(noeud):
    """Les commandes `collection install` du playbook, chacune sur une ligne.

    Une commande s'écrit en une chaîne (`cmd:`, `ansible.builtin.command: ...`)
    ou en liste d'arguments (`argv:`). Une liste de chaînes est donc lue aussi
    comme une seule commande : sinon une tâche juste, écrite avec `argv:`, serait
    refusée, aucun de ses éléments ne contenant à lui seul « collection install ».
    """
    trouvees = []

    def parcourir(n):
        if isinstance(n, str):
            trouvees.append(" ".join(n.split()))
        elif isinstance(n, dict):
            for valeur in n.values():
                parcourir(valeur)
        elif isinstance(n, list):
            if n and all(isinstance(v, str) for v in n):
                trouvees.append(" ".join(" ".join(v.split()) for v in n))
            for valeur in n:
                parcourir(valeur)

    parcourir(noeud)
    vues = [c for c in trouvees if "collection install" in c]
    # Une liste argv produit la commande entière ; ses morceaux isolés, eux,
    # ne contiennent jamais « collection install » : pas de doublon.
    return vues


def _dependances_manquantes(racine):
    """Pour chaque collection installée sous `racine`, ses dépendances absentes.

    Rend une liste de « collection -> dépendance ». Avec `--no-deps`,
    ansible-galaxy n'installe aucune dépendance : celles que déclare le
    MANIFEST.json de chaque collection doivent figurer dans requirements.yml.
    """
    installees = {
        f"{ns.name}.{col.name}": col
        for ns in racine.iterdir()
        if ns.is_dir()
        for col in ns.iterdir()
        if col.is_dir()
    }
    manquantes = []
    for nom, dossier in sorted(installees.items()):
        manifeste = dossier / "MANIFEST.json"
        if not manifeste.is_file():
            continue
        infos = json.loads(manifeste.read_text(encoding="utf-8")).get("collection_info", {})
        for dependance in sorted((infos.get("dependencies") or {}).keys()):
            if dependance not in installees:
                manquantes.append(f"{nom} -> {dependance}")
    return manquantes


def test_install_runs_with_no_deps():
    """L'installation passe `--no-deps`.

    Sans lui, ansible-galaxy résout les dépendances d'une collection Git sur
    Galaxy, et le manifeste tout en Git ne protège plus de rien.
    """
    playbook = yaml.safe_load(lab_solution_text(__file__)) or []
    lignes = _commandes_d_installation(playbook)
    assert lignes and all("--no-deps" in ligne for ligne in lignes), message(
        en="solution.yml must install the collections with "
        "`ansible-galaxy collection install ... --no-deps`. Lines seen: "
        f"{lignes or 'none'}",
        fr="solution.yml doit installer les collections avec "
        "`ansible-galaxy collection install ... --no-deps`. Lignes vues : "
        f"{lignes or 'aucune'}",
    )


def test_les_collections_sont_reellement_installees():
    """L'installation dans `local_collections/` doit avoir eu lieu.

    Tous les autres tests lisent /tmp/lab94-collections.txt sur db1. Or ce
    fichier peut être écrit à la main : un apprenant qui le fabriquerait sans
    jamais lancer `ansible-galaxy collection install` passerait l'intégralité du
    challenge. L'énoncé demande pourtant d'INSTALLER les collections dans
    `local_collections/`, ce que rien ne vérifiait.

    On regarde donc l'arborescence réellement produite, à côté du playbook joué
    (`{{ playbook_dir }}/../local_collections` dans l'énoncé). Le chemin est
    dérivé de `lab_playbook` et non codé en dur, pour valoir aussi bien en mode
    apprenant qu'en mode formateur, où le playbook joué n'est pas au même
    endroit.
    """
    playbook, _ = lab_playbook(__file__)
    racine = Path(playbook).parent.parent / "local_collections" / "ansible_collections"

    assert racine.is_dir(), message(
        en=f"{racine} does not exist: the collections were not installed. The "
        "file dropped on db1 is not enough, the brief asks you to install "
        "them with `ansible-galaxy collection install -r requirements.yml "
        "-p <...>/local_collections --no-deps`.",
        fr=f"{racine} est introuvable : les collections n'ont pas été installées. "
        "Le fichier déposé sur db1 ne suffit pas, l'énoncé demande de les "
        "installer avec `ansible-galaxy collection install -r requirements.yml "
        "-p <...>/local_collections --no-deps`.",
    )

    # Une collection installée, c'est <namespace>/<nom>/ : on compte les feuilles.
    installees = sorted(
        f"{ns.name}.{col.name}"
        for ns in racine.iterdir()
        if ns.is_dir()
        for col in ns.iterdir()
        if col.is_dir()
    )

    assert len(installees) >= 3, message(
        en=f"{len(installees)} collection(s) installed in {racine} "
        f"({', '.join(installees) or 'none'}), while the brief asks for at "
        "least 3, from at least 2 kinds of source (Git and another one).",
        fr=f"{len(installees)} collection(s) installée(s) dans {racine} "
        f"({', '.join(installees) or 'aucune'}), alors que l'énoncé en demande "
        "au moins 3, depuis au moins 2 natures de source (Git et une autre).",
    )


def test_les_dependances_declarees_sont_installees():
    """Point 3 de l'énoncé : déclarer soi-même les dépendances.

    `--no-deps` empêche ansible-galaxy d'aller chercher les dépendances sur
    Galaxy, mais il ne les installe pas non plus. Une collection installée dont
    une dépendance manque échouera au premier module qui s'en sert.
    """
    playbook, _ = lab_playbook(__file__)
    racine = Path(playbook).parent.parent / "local_collections" / "ansible_collections"
    assert racine.is_dir(), message(
        en=f"{racine} does not exist: the collections were not installed.",
        fr=f"{racine} est introuvable : les collections n'ont pas été installées.",
    )
    manquantes = _dependances_manquantes(racine)
    assert not manquantes, message(
        en="These collections declare a dependency that is not installed: "
        f"{', '.join(manquantes)}. With --no-deps, every dependency listed in "
        "a collection's MANIFEST.json must be declared in requirements.yml.",
        fr="Ces collections déclarent une dépendance qui n'est pas installée : "
        f"{', '.join(manquantes)}. Avec --no-deps, chaque dépendance écrite dans "
        "le MANIFEST.json d'une collection doit être déclarée dans "
        "requirements.yml.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
