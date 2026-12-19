"""Un setup ou un cleanup ne cherche pas un fichier local depuis `inventory_dir`.

dsoxlab passe l'inventaire à ansible-runner sous forme de dictionnaire.
ansible-runner l'écrit alors dans un dossier temporaire
(`/tmp/dsoxlab-runner-*/inventory`), et c'est là que pointe `inventory_dir`.
Un chemin construit dessus ne désigne aucun fichier du dépôt : `state: absent`
réussit sans rien supprimer.

Mesuré le 2026-12-19 sur `decouvrir-configuration-ansible` : l'ansible.cfg
laissé par la solution survivait au setup, et 4 tests sur 14 passaient avant
tout travail. `playbook_dir`, lui, désigne le dossier du lab dans les deux cas :
par dsoxlab (lien `project/` vers le lab) comme par `ansible-playbook`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
PLAYBOOKS = sorted(
    p
    for nom in ("setup.yaml", "cleanup.yaml")
    for p in (RACINE / "labs").rglob(nom)
)


def test_des_playbooks_sont_trouves() -> None:
    """Garde-fou : une recherche vide rendrait le test suivant vert à vide."""
    assert len(PLAYBOOKS) > 50


@pytest.mark.parametrize(
    "playbook", PLAYBOOKS, ids=lambda p: str(p.relative_to(RACINE / "labs"))
)
def test_aucun_chemin_local_ne_part_de_inventory_dir(playbook: Path) -> None:
    lignes = [
        f"{n}: {ligne.strip()}"
        for n, ligne in enumerate(playbook.read_text(encoding="utf-8").splitlines(), 1)
        if "inventory_dir" in ligne and not ligne.lstrip().startswith("#")
    ]
    assert not lignes, (
        "inventory_dir désigne le dossier temporaire d'ansible-runner sous "
        "dsoxlab : utiliser playbook_dir pour un fichier du lab.\n" + "\n".join(lignes)
    )
