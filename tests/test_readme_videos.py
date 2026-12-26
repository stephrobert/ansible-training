"""Le README du catalogue cite la vidéo d'un lab quand elle existe.

Règle posée le 2026-12-26 : la liste des labs des deux README pointe vers la
vidéo du lab, s'il en a une. Cette liste est générée par
`scripts/render-readme.py`, et un hook refuse un README retouché à la main.
Le lien part donc d'une source, `videos.yml`, que le générateur lit.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "render_readme", RACINE / "scripts" / "render-readme.py"
)
assert _spec is not None and _spec.loader is not None
render_readme = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(render_readme)

SECTION = {
    "id": "decouvrir",
    "title": "Discover",
    "labs": ["decouvrir/installation-ansible", "decouvrir/prise-en-main-cli"],
}
URL = "https://youtu.be/exemple"


def ligne(lignes: list[str], identifiant: str) -> str:
    return next(x for x in lignes if f"[`{identifiant}`]" in x)


@pytest.mark.parametrize(
    ("lang", "libelle"), [("fr", "vidéo"), ("en", "video")]
)
def test_lab_avec_video(lang: str, libelle: str) -> None:
    lignes = render_readme.render_section(
        SECTION, lang, {"decouvrir-installation-ansible": URL}
    )
    assert ligne(lignes, "decouvrir-installation-ansible").endswith(
        f" ([{libelle}]({URL}))"
    )


def test_lab_sans_video() -> None:
    lignes = render_readme.render_section(
        SECTION, "fr", {"decouvrir-installation-ansible": URL}
    )
    assert "youtu" not in ligne(lignes, "decouvrir-prise-en-main-cli")


def test_videos_absent(tmp_path: Path) -> None:
    assert render_readme.charger_videos(tmp_path / "videos.yml") == {}


def test_videos_lu(tmp_path: Path) -> None:
    fichier = tmp_path / "videos.yml"
    fichier.write_text(f"decouvrir-installation-ansible: {URL}\n", encoding="utf-8")
    assert render_readme.charger_videos(fichier) == {
        "decouvrir-installation-ansible": URL
    }


def test_video_qui_n_est_pas_une_url(tmp_path: Path) -> None:
    fichier = tmp_path / "videos.yml"
    fichier.write_text("decouvrir-installation-ansible: bientôt\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        render_readme.charger_videos(fichier)


def test_video_d_un_lab_inconnu() -> None:
    """Un identifiant mal tapé ne doit pas disparaître en silence."""
    with pytest.raises(SystemExit):
        render_readme.verifier_videos(
            {"decouvrir-installation-ansibel": URL},
            {"decouvrir-installation-ansible"},
        )
