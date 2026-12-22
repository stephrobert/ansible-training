"""Le fragment SSH du lab vise les adresses que dsoxlab a réellement attribuées.

`scripts/manage-ssh-config.sh add` écrivait en dur 10.10.20.10/.21/.22/.31, les
baux de l'ancien provision.sh. Terraform attribue désormais .11 à .14 : le
fragment ne couvrait plus aucune machine par son adresse, et `ssh ansible@<ip>`
partait sans la clé du lab. Les adresses viennent maintenant du `ssh_config`
que dsoxlab génère, comme dans `manage-hosts.sh`.
"""

import os
import subprocess
from pathlib import Path

DEPOT = Path(__file__).resolve().parents[1]
SCRIPT = DEPOT / "scripts" / "manage-ssh-config.sh"

SSH_CONFIG_DSOXLAB = """\
Host control-node.lab
    HostName 10.10.20.11
    User ansible
Host web1.lab
    HostName 10.10.20.12
    User ansible
Host web2.lab
    HostName 10.10.20.13
    User ansible
Host db1.lab
    HostName 10.10.20.14
    User ansible
"""


def _jouer(tmp_path, *, avec_ssh_config=True):
    # Un faux dépôt : le script lit la clé dans <dépôt>/ssh/id_ed25519, qui n'est
    # pas versionnée. Sans ce faux dépôt, le test sauterait en CI et ne
    # contrôlerait rien. Le fichier n'a pas besoin d'être une vraie clé : le
    # script ne fait qu'en écrire le chemin.
    depot = tmp_path / "depot"
    (depot / "scripts").mkdir(parents=True)
    (depot / "ssh").mkdir()
    (depot / "ssh" / "id_ed25519").write_text("clé factice\n")
    script = depot / "scripts" / SCRIPT.name
    script.write_text(SCRIPT.read_text())
    maison = tmp_path / "maison"
    cache = tmp_path / "cache"
    (maison / ".ssh").mkdir(parents=True)
    (maison / ".ssh" / "config").write_text("Include ~/.ssh/config.d/*.conf\n")
    if avec_ssh_config:
        dossier = cache / "dsoxlab" / "ansible-training"
        dossier.mkdir(parents=True)
        (dossier / "ssh_config").write_text(SSH_CONFIG_DSOXLAB)
    env = {k: v for k, v in os.environ.items() if k not in ("HOME", "XDG_CACHE_HOME")}
    env |= {"HOME": str(maison), "XDG_CACHE_HOME": str(cache)}
    resultat = subprocess.run(
        ["bash", "--noprofile", "--norc", str(script), "add"],
        env=env, capture_output=True, text=True, check=False,
    )
    return resultat, maison / ".ssh" / "config.d" / "ansible-training.conf"


def _ligne_host(fragment):
    return next(ligne for ligne in fragment.read_text().splitlines() if ligne.startswith("Host "))


def test_le_fragment_porte_les_adresses_de_dsoxlab(tmp_path):
    resultat, fragment = _jouer(tmp_path)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    mots = _ligne_host(fragment).split()[1:]
    for nom in ("control-node.lab", "web1.lab", "web2.lab", "db1.lab"):
        assert nom in mots
    for adresse in ("10.10.20.11", "10.10.20.12", "10.10.20.13", "10.10.20.14"):
        assert adresse in mots, f"{adresse} absente de la ligne Host : {mots}"
    for ancienne in ("10.10.20.10", "10.10.20.21", "10.10.20.22", "10.10.20.31"):
        assert ancienne not in mots, f"{ancienne}, ancienne adresse, encore dans la ligne Host"


def test_sans_ssh_config_le_script_refuse_au_lieu_d_inventer(tmp_path):
    resultat, fragment = _jouer(tmp_path, avec_ssh_config=False)
    assert resultat.returncode != 0
    assert not fragment.exists(), "un fragment a été écrit sans aucune adresse connue"
    assert "ssh_config" in resultat.stdout + resultat.stderr
