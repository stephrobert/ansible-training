"""Le gel des VM ne fige plus une machine à moitié démarrée.

Mesuré le 2026-12-19 : après `mise run rebase` sur des VM fraîches, les quatre
VM du catalogue restaient injoignables (« No route to host »), et leur console
montrait le shell UEFI. Le script avait pourtant annoncé « golden vérifiés ».

Trois défauts de `snapshot_base`, alignés ici sur `scripts/isolation_vm.py` des
autres catalogues :

- l'attente du démarrage expirait **sans rien dire** : une VM jamais revenue
  était figée comme une VM prête ;
- la VM était **coupée** (`virsh destroy`) avant de transformer ses disques, y
  compris pendant que cloud-init la configurait encore ;
- une base laissée par un ancien provision était **réutilisée** sous un disque
  neuf, au lieu de prendre le disque frais comme base.

S'y ajoute `rebase-vms.sh`, qui importait le conftest avec un `python3` sans
pytest : `mise run rebase` sortait en `ModuleNotFoundError`.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import conftest

# ── _wait_ssh ────────────────────────────────────────────────────────────────


def _sans_attente(monkeypatch: pytest.MonkeyPatch) -> None:
    """Le temps avance de 100 s à chaque lecture : les boucles expirent vite."""
    horloge = iter(range(0, 10**6, 100))
    monkeypatch.setattr(conftest.time, "monotonic", lambda: next(horloge))
    monkeypatch.setattr(conftest.time, "sleep", lambda s: None)


def test_wait_ssh_nomme_les_hotes_jamais_revenus(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _sans_attente(monkeypatch)
    monkeypatch.setattr(conftest, "_dsoxlab_ssh_config", lambda: tmp_path / "cfg")
    monkeypatch.setattr(
        conftest.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=255, stdout="", stderr=""),
    )

    assert conftest._wait_ssh(["web1.lab", "db1.lab"], timeout=240) == [
        "web1.lab",
        "db1.lab",
    ]


def test_wait_ssh_attend_cloud_init_et_rend_vide_quand_tout_repond(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _sans_attente(monkeypatch)
    monkeypatch.setattr(conftest, "_dsoxlab_ssh_config", lambda: tmp_path / "cfg")
    sondes: list[str] = []

    def faux_run(cmd, **kwargs):
        sondes.append(cmd[-1])
        return SimpleNamespace(returncode=0, stdout="running\n", stderr="")

    monkeypatch.setattr(conftest.subprocess, "run", faux_run)

    assert conftest._wait_ssh(["web1.lab"], timeout=240) == []
    assert "cloud-init status --wait" in sondes[0]


def test_wait_ssh_sans_ssh_config_ne_conclut_pas_au_succes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Une sonde qui n'a pas pu regarder ne rend jamais « tout est prêt »."""
    _sans_attente(monkeypatch)
    monkeypatch.setattr(conftest, "_dsoxlab_ssh_config", lambda: None)

    assert conftest._wait_ssh(["web1.lab"]) == ["web1.lab"]


# ── snapshot_base ────────────────────────────────────────────────────────────


class FausseVM:
    """Un libvirt et un qemu-img réduits à ce que `snapshot_base` interroge."""

    def __init__(self, etat: str, adosse_a: str | None) -> None:
        self.etat = etat
        self.adosse_a = adosse_a
        self.commandes: list[list[str]] = []

    def run(self, cmd, **kwargs):
        cmd = [str(c) for c in cmd]
        self.commandes.append(cmd)
        sortie = ""
        if cmd[:3] == ["sudo", "virsh", "domstate"]:
            sortie = self.etat + "\n"
        elif cmd[:3] == ["sudo", "virsh", "shutdown"]:
            self.etat = "shut off"
        elif cmd[:3] == ["sudo", "virsh", "start"]:
            self.etat = "running"
        elif cmd[:3] == ["sudo", "virsh", "destroy"]:
            self.etat = "shut off"
        elif cmd[:3] == ["sudo", "qemu-img", "info"]:
            infos = {"full-backing-filename": self.adosse_a} if self.adosse_a else {}
            sortie = json.dumps(infos)
        return SimpleNamespace(returncode=0, stdout=sortie, stderr="")

    def index(self, debut: list[str]) -> int:
        for i, cmd in enumerate(self.commandes):
            if cmd[: len(debut)] == debut:
                return i
        return -1


def _brancher(
    monkeypatch: pytest.MonkeyPatch, vm: FausseVM, absents: list[str]
) -> None:
    _sans_attente(monkeypatch)
    monkeypatch.setattr(conftest.subprocess, "run", vm.run)
    monkeypatch.setattr(conftest, "_wait_ssh", lambda fqdns, timeout=240: absents)
    monkeypatch.setattr(conftest, "_domain_disks", lambda f: [f"/pool/{f}.qcow2"])
    monkeypatch.setattr(conftest, "_golden_is_usable", lambda f, m: True)


def test_le_gel_arrete_proprement_avant_de_toucher_aux_disques(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vm = FausseVM(etat="running", adosse_a=None)
    _brancher(monkeypatch, vm, absents=[])

    conftest.snapshot_base(["web1.lab"])

    assert vm.index(["sudo", "virsh", "destroy"]) == -1, "jamais de coupure brutale"
    arret = vm.index(["sudo", "virsh", "shutdown", "web1.lab"])
    premier_mv = vm.index(["sudo", "mv"])
    assert arret != -1 and premier_mv != -1
    assert arret < premier_mv, "les disques ne bougent qu'une fois la VM arrêtée"


def test_le_gel_refuse_une_vm_qui_n_a_pas_fini_de_demarrer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vm = FausseVM(etat="running", adosse_a=None)
    _brancher(monkeypatch, vm, absents=["web1.lab"])

    with pytest.raises(conftest.IsolationEteinte, match="web1.lab"):
        conftest.snapshot_base(["web1.lab"])

    assert vm.index(["sudo", "mv"]) == -1, "aucun disque déplacé"
    assert vm.index(["sudo", "virsh", "managedsave"]) == -1, "rien de figé"


def test_le_gel_prend_le_disque_frais_comme_base_apres_un_provision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Une `.base.qcow2` d'avant le provision ne doit pas survivre au disque neuf."""
    vm = FausseVM(etat="running", adosse_a=None)
    _brancher(monkeypatch, vm, absents=[])
    monkeypatch.setattr(conftest.Path, "exists", lambda self: True)

    conftest.snapshot_base(["web1.lab"])

    i = vm.index(["sudo", "mv", "-f", "/pool/web1.lab.qcow2"])
    assert i != -1, "le disque frais remplace l'ancienne base"
    assert vm.commandes[i][-1] == "/pool/web1.lab.base.qcow2"


def test_le_gel_repete_garde_la_base(monkeypatch: pytest.MonkeyPatch) -> None:
    vm = FausseVM(etat="running", adosse_a="/pool/web1.lab.base.qcow2")
    _brancher(monkeypatch, vm, absents=[])

    conftest.snapshot_base(["web1.lab"])

    assert vm.index(["sudo", "mv", "-f", "/pool/web1.lab.qcow2"]) == -1


def test_le_gel_demarre_une_vm_eteinte_avant_d_attendre(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vm = FausseVM(etat="shut off", adosse_a=None)
    _brancher(monkeypatch, vm, absents=[])

    conftest.snapshot_base(["web1.lab"])

    assert vm.index(["sudo", "virsh", "start", "web1.lab"]) < vm.index(
        ["sudo", "virsh", "shutdown", "web1.lab"]
    )


# ── snapshot_reset ───────────────────────────────────────────────────────────


def test_le_reset_signale_une_vm_qui_ne_revient_pas(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    vm = FausseVM(etat="running", adosse_a=None)
    _brancher(monkeypatch, vm, absents=["web1.lab"])
    monkeypatch.setattr(conftest, "_resync_clocks", lambda f: None)
    disque = tmp_path / "web1.lab.qcow2"
    for chemin in (disque, tmp_path / "web1.lab.qcow2.postboot", tmp_path / "mem"):
        chemin.write_text("")
    monkeypatch.setattr(conftest, "_domain_disks", lambda f: [str(disque)])
    monkeypatch.setattr(conftest, "_mem_save_path", lambda f: str(tmp_path / "mem"))

    assert conftest.snapshot_reset(["web1.lab"]) == ["web1.lab"]


# ── rebase-vms.sh ────────────────────────────────────────────────────────────


def _executable(chemin: Path, contenu: str) -> None:
    chemin.write_text(contenu)
    chemin.chmod(chemin.stat().st_mode | stat.S_IXUSR)


def test_rebase_passe_par_le_python_de_dsoxlab(tmp_path: Path) -> None:
    """Le conftest importe pytest : seul le Python de dsoxlab l'a."""
    outil = tmp_path / "outil" / "bin"
    outil.mkdir(parents=True)
    trace = tmp_path / "trace"
    _executable(outil / "dsoxlab", "#!/bin/sh\nexit 0\n")
    _executable(outil / "python", f"#!/bin/sh\necho dsoxlab-python \"$@\" > {trace}\n")
    leurre = tmp_path / "leurre"
    leurre.mkdir()
    _executable(leurre / "python3", "#!/bin/sh\necho 'No module named pytest' >&2\nexit 1\n")

    env = dict(os.environ, PATH=f"{leurre}:{outil}:/usr/bin:/bin")
    res = subprocess.run(
        ["bash", str(RACINE / "scripts" / "rebase-vms.sh")],
        env=env, capture_output=True, text=True, check=False,
    )

    assert res.returncode == 0, res.stderr
    assert trace.read_text().startswith("dsoxlab-python")
