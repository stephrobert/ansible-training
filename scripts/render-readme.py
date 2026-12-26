#!/usr/bin/env python3
"""Génère la liste des labs des README racine depuis meta.yml.

Le README a deux marqueurs HTML qui délimitent la zone à régénérer :

    <!-- LABS_LIST_START -->
    ... (contenu généré, ne pas éditer à la main) ...
    <!-- LABS_LIST_END -->

Usage :
    scripts/render-readme.py             # met à jour README.md et README.fr.md
    scripts/render-readme.py --check     # vérifie que les deux sont à jour (CI)
"""

import argparse
import re
import sys
from pathlib import Path

# Un seul chemin de lecture pour le catalogue : voir scripts/lecture_yaml.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lecture_yaml import YamlIllisible, lire_yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
META_YML = REPO_ROOT / "meta.yml"
#: Le dépôt est bilingue : la liste est régénérée dans les deux README, à
#: l'identique de linux-dsoxlab-training. Une seule langue tenue à jour
#: laisserait l'autre moitié des lecteurs sur un catalogue périmé.
TARGETS = {"README.md": "en", "README.fr.md": "fr"}

#: La vidéo de chaque lab qui en a une, par identifiant de lab. Règle du
#: 2026-12-26 : le catalogue cite la vidéo d'un lab dès qu'elle existe. Le
#: fichier est facultatif.
VIDEOS_YML = REPO_ROOT / "videos.yml"
LIBELLE_VIDEO = {"en": "video", "fr": "vidéo"}

START_MARKER = "<!-- LABS_LIST_START -->"
END_MARKER = "<!-- LABS_LIST_END -->"


def load_meta() -> dict:
    """meta.yml est la seule source du catalogue : sans lui, rien à rendre.

    Il est modifiable par une pull request, donc écrit par quelqu'un d'autre.
    Une coquille de YAML y faisait remonter une yaml.scanner.ScannerError
    jusqu'au terminal ; on s'arrête toujours, mais en DISANT quoi.
    """
    try:
        return lire_yaml(META_YML)
    except YamlIllisible as exc:
        sys.exit(f"catalogue ingénérable — {exc}")


def charger_videos(fichier: Path = VIDEOS_YML) -> dict[str, str]:
    """Les vidéos déclarées, `{identifiant de lab: URL}`. Absent : aucune.

    Une valeur qui n'est pas une URL http(s) arrête le rendu en le disant :
    un lien cassé publié dans le README est pire qu'un lien absent.
    """
    if not fichier.exists():
        return {}
    try:
        brut = lire_yaml(fichier) or {}
    except YamlIllisible as exc:
        sys.exit(f"vidéos illisibles — {exc}")
    if not isinstance(brut, dict):
        sys.exit(f"{fichier.name} : attendu une table identifiant: URL")
    videos = {str(k): str(v) for k, v in brut.items()}
    for identifiant, url in videos.items():
        if not url.startswith(("https://", "http://")):
            sys.exit(f"{fichier.name} : {identifiant} n'a pas d'URL http(s) ({url})")
    return videos


def verifier_videos(videos: dict[str, str], identifiants: set[str]) -> None:
    """Une vidéo rattachée à un lab qui n'existe pas arrête le rendu.

    Sans ce contrôle, un identifiant mal tapé ferait disparaître le lien sans
    un mot, et le README sortirait « à jour ».
    """
    inconnus = sorted(set(videos) - identifiants)
    if inconnus:
        sys.exit("videos.yml cite des labs absents de meta.yml : " + ", ".join(inconnus))


def lab_declare(lab_rel: str, lang: str) -> tuple[str, str]:
    """L'identifiant et le titre que le lab DÉCLARE, dans la langue demandée.

    Le chemin ne dit pas ce que fait un lab. Cette fonction rendait pourtant
    `lab_rel.split("/")[-1].replace("-", " ")`, soit « prepare managed nodes »
    pour `bootstrap/prepare-managed-nodes` : ni l'identifiant que l'apprenant
    tape, ni le titre que le lab porte.

    Un `lab.yaml` illisible n'est pas une raison de rendre un catalogue muet :
    on retombe sur le chemin, qui reste une information juste, plutôt que de
    s'arrêter. Le contrat, lui, est vérifié par `dsoxlab validate-structure`.
    """
    chemin = REPO_ROOT / "labs" / lab_rel / "lab.yaml"
    try:
        declare = lire_yaml(chemin) or {}
    except (YamlIllisible, OSError):
        return lab_rel.split("/")[-1], ""

    identifiant = str(declare.get("id") or lab_rel.split("/")[-1])
    titre = str(declare.get("title") or "")
    if lang == "fr":
        traduit = REPO_ROOT / "labs" / lab_rel / "lab.fr.yaml"
        try:
            titre = str((lire_yaml(traduit) or {}).get("title") or titre)
        except (YamlIllisible, OSError):
            pass
    return identifiant, titre


def surcharge(lang: str) -> dict[str, dict]:
    """Les sections de `meta.<lang>.yml`, appariées par `id`.

    C'est le mécanisme du contrat dsoxlab (0.1.54) : `meta.yml` porte
    l'anglais, `meta.<lang>.yml` la surcharge, appariée par `id` et JAMAIS par
    position, de sorte qu'une section insérée au milieu ne décale rien. Son
    absence n'est pas une erreur : c'est le cas de la langue par défaut.

    Ce script lisait auparavant `title_en` et `description_en`, deux clés
    qu'aucune section de `meta.yml` ne portait et que le contrat ne connaît
    pas : la branche anglaise n'était donc jamais emprunte, et les titres
    français partaient dans les deux README.
    """
    if lang == "en":
        return {}
    fichier = REPO_ROOT / f"meta.{lang}.yml"
    if not fichier.exists():
        return {}
    try:
        traduit = lire_yaml(fichier)
    except YamlIllisible as exc:
        print(f"surcharge {lang} ignorée — {exc}", file=sys.stderr)
        return {}
    return {str(s.get("id", "")): s for s in (traduit.get("sections") or [])}


def render_section(
    section: dict, lang: str = "fr", videos: dict[str, str] | None = None
) -> list[str]:
    """Rend une section en liste de lignes Markdown."""
    videos = videos or {}
    lines = []
    traduite = surcharge(lang).get(str(section.get("id", "")), {})
    title = traduite.get("title") or section["title"]
    desc = traduite.get("description") or section.get("description", "")

    lines.append(f"### {title}")
    lines.append("")
    if desc:
        lines.append(desc)
        lines.append("")

    # Depuis le passage au contrat dsoxlab 0.1.6, meta.yml porte des chemins
    # relatifs à labs/ (decouvrir/installation-ansible) et non plus des ids
    # préfixés : il n'y a plus de nom de répertoire à reconstruire.
    for lab_rel in section["labs"]:
        identifiant, titre = lab_declare(lab_rel, lang)
        separateur = " : " if lang == "fr" else ": "
        suite = f"{separateur}{titre}" if titre else ""
        if identifiant in videos:
            suite += f" ([{LIBELLE_VIDEO[lang]}]({videos[identifiant]}))"
        lines.append(f"- [`{identifiant}`](./labs/{lab_rel}/){suite}")

    lines.append("")
    return lines


def render_labs_list(
    meta: dict, lang: str = "fr", videos: dict[str, str] | None = None
) -> str:
    """Rend la liste complète des labs (toutes sections), dans la langue voulue."""
    lines = []
    total_labs = sum(len(s["labs"]) for s in meta["sections"])
    n_sections = len(meta["sections"])
    if lang == "en":
        lines.append(f"**{total_labs} labs** across **{n_sections} sections** "
                     f"(source of truth: [`meta.yml`](./meta.yml)).")
    else:
        lines.append(f"**{total_labs} labs** répartis en **{n_sections} sections** "
                     f"(source de vérité : [`meta.yml`](./meta.yml)).")
    lines.append("")
    for section in meta["sections"]:
        lines.extend(render_section(section, lang, videos))
    return "\n".join(lines).rstrip() + "\n"


def update_readme(meta: dict, check_only: bool = False) -> bool:
    """Met à jour la zone marquée dans chaque README de TARGETS.

    Retourne True si au moins un fichier est périmé (mode check) ou a été
    réécrit. Les deux langues sont traitées d'un bloc : régénérer une seule
    laisserait l'autre catalogue mentir en silence.
    """
    perimes: list[str] = []
    videos = charger_videos()
    verifier_videos(
        videos,
        {
            lab_declare(lab_rel, "en")[0]
            for section in meta["sections"]
            for lab_rel in section["labs"]
        },
    )
    for nom, lang in TARGETS.items():
        chemin = REPO_ROOT / nom
        if not chemin.exists():
            print(f"ERREUR : {chemin} introuvable.", file=sys.stderr)
            sys.exit(1)

        contenu = chemin.read_text(encoding="utf-8")
        motif = re.compile(
            re.escape(START_MARKER) + r"\n.*?\n" + re.escape(END_MARKER),
            re.DOTALL,
        )
        if not motif.search(contenu):
            print(
                f"ERREUR : marqueurs {START_MARKER} / {END_MARKER} absents de {nom}.",
                file=sys.stderr,
            )
            print(
                "Ajoutez-les à l'endroit où la liste des labs doit apparaître.",
                file=sys.stderr,
            )
            sys.exit(1)

        bloc = f"{START_MARKER}\n\n{render_labs_list(meta, lang, videos)}\n{END_MARKER}"
        neuf = motif.sub(bloc, contenu)

        if neuf != contenu:
            perimes.append(nom)
            if not check_only:
                chemin.write_text(neuf, encoding="utf-8")

    if check_only:
        if perimes:
            print(
                "Catalogue périmé dans : " + ", ".join(perimes)
                + "\nLancez : scripts/render-readme.py"
            )
            return True
        print("Catalogue à jour dans " + ", ".join(TARGETS))
        return False

    if perimes:
        print("✅ mis à jour : " + ", ".join(perimes))
        return True
    print("Déjà à jour, rien à faire.")
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="vérifie sans modifier (utile en CI)")
    args = ap.parse_args()

    meta = load_meta()
    changed = update_readme(meta, check_only=args.check)

    if args.check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
