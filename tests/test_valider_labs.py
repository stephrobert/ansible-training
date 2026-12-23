"""Le validateur de labs juge juste, sans jouer un seul lab.

`scripts/valider-labs.py` éprouve chaque lab dans les deux sens (0 avant le
travail, 100 après la solution de référence). Une campagne complète demande les
quatre VM et plusieurs heures : ce module ne la rejoue pas. Il remplace les
commandes (`dsoxlab`, le reset des VM, le rejeu de la solution, l'inventaire
des conteneurs) par des doublures, et tient les règles qui font la valeur du
verdict :

- un lab qui rend des points AVANT le travail est ROUGE ;
- une solution qui ne passe pas tous les tests est ROUGE ;
- une isolation impossible arrête le lab avant `run` ;
- le premier check se joue SANS `.vault-pass`, qui revient ensuite, y compris
  quand le check lève ;
- un conteneur laissé, un fichier versionné modifié ou une solution restée dans
  `challenge/` rendent le lab ROUGE ;
- chaque verdict porte la date de son rejeu, et `--check` échoue sur un ROUGE ;
- un squelette versionné que la solution réécrit reste en place le temps du
  second check (`VALIDER_LABS_RESTAURE_LE_LAB=1` pour le conftest), puis il est
  rendu, même si le check lève, avant le jugement des traces. Sans cela, un lab
  juste sortait ROUGE 0 -> 0 (tests-ansible-lint-production, 2026-12-22).

    pytest tests/test_valider_labs.py -v
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
# Le module partagé, identique dans les douze catalogues.
sys.path.insert(0, str(RACINE / "scripts"))
import verdict_check

SCRIPT = RACINE / "scripts" / "valider-labs.py"


def _charger():
    spec = importlib.util.spec_from_file_location("valider_labs", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    # Les dataclasses relisent leur module dans sys.modules à la définition.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def vl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Le module, rebranché sur un faux dépôt : rien ne touche au vrai."""
    m = _charger()
    depot = tmp_path / "depot"
    lab = depot / "labs" / "vault" / "introduction"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (lab / "lab.yaml").write_text("id: vault-introduction\ntitle: t\nlevel: l1\n", encoding="utf-8")
    (depot / "labs" / "vault" / "autre").mkdir(parents=True)
    (depot / "labs" / "vault" / "autre" / "lab.yaml").write_text("id: vault-autre\n", encoding="utf-8")
    (depot / "labs" / "roles" / "premier").mkdir(parents=True)
    (depot / "labs" / "roles" / "premier" / "lab.yaml").write_text("id: roles-premier\n", encoding="utf-8")
    (depot / "solution" / "vault" / "introduction").mkdir(parents=True)
    (depot / "solution" / "vault" / "introduction" / "solution.yml").write_text(
        "$ANSIBLE_VAULT;1.1;AES256\n", encoding="utf-8"
    )
    (depot / ".git").mkdir()
    (depot / ".vault-pass").write_text("secret-de-test\n", encoding="utf-8")

    monkeypatch.setattr(m, "RACINE", depot)
    monkeypatch.setattr(m, "LABS", depot / "labs")
    monkeypatch.setattr(m, "SOLUTIONS", depot / "solution")
    monkeypatch.setattr(m, "VERDICTS", depot / "validation-labs.json")
    monkeypatch.setattr(m, "VAULT", depot / ".vault-pass")
    monkeypatch.setattr(m, "CACHETTE", depot / ".git" / "valider-labs.vault-pass")
    monkeypatch.setattr(m, "_conteneurs", lambda: set())
    monkeypatch.setattr(m, "_etat_fichiers", lambda _lab: (set(), set()))
    monkeypatch.setattr(m, "_ramener_a_la_base", lambda _lab: ["db1.lab"])
    monkeypatch.setattr(m, "_poser_la_solution", lambda _lab: None)
    m.LAB = lab
    return m


def _sortie(score: int, reussis: int, total: int, skippes: int = 0) -> str:
    """Le document de `dsoxlab check --json`, tel que le moteur le rend.

    C'est `status` que le script lit, et non `ok` ni `score` : une suite
    entièrement skippée rend `ok: true` et `score: 0`, qui se contredisent.
    """
    mesure = total > skippes
    return json.dumps({
        "schema": 1,
        "check": {
            "ok": reussis == total - skippes,
            "passed": reussis,
            "total": total,
            "skipped": skippes,
            "score": score,
            "max_score": 100,
            "recorded": mesure,
            "status": ("not_measured" if not mesure
                       else "passed" if reussis == total else "failed"),
            "output": f"{reussis} passed, {total - reussis - skippes} failed",
        },
    })


class FausseCLI:
    """Doublure de `dsoxlab` : rend un score par check, note les appels."""

    def __init__(self, vl, checks: list[str], rc_run: int = 0, rc_clean: int = 0):
        self.vl = vl
        self.checks = list(checks)
        self.rc_run = rc_run
        self.rc_clean = rc_clean
        self.appels: list[str] = []
        self.vault_pendant_check: list[bool] = []

    def __call__(self, *args: str, timeout: int = 900):
        self.appels.append(args[0])
        rc, sortie = 0, ""
        if args[0] == "check":
            self.vault_pendant_check.append(self.vl.VAULT.exists())
            sortie = self.checks.pop(0)
        elif args[0] == "run":
            rc = self.rc_run
        elif args[0] == "clean":
            rc = self.rc_clean
        return subprocess.CompletedProcess(["dsoxlab", *args], rc, sortie, "")


def test_un_lab_juste_est_valide(vl, monkeypatch) -> None:
    cli = FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)])
    monkeypatch.setattr(vl, "_dsoxlab", cli)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert (v.score_avant, v.score_apres, v.tests) == (0, 100, "4/4")
    assert cli.appels == ["clean", "run", "check", "check", "clean"]


def test_des_points_avant_le_travail_rendent_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(50, 2, 4)]))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "AVANT tout travail" in v.pourquoi


def test_une_solution_partielle_rend_le_lab_rouge(vl, monkeypatch) -> None:
    """On juge sur les tests : un 100 de score avec 3/4 tests reste ROUGE."""
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 3, 4)]))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "3/4" in v.pourquoi


def test_une_solution_impossible_a_poser_rend_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4)]))
    monkeypatch.setattr(vl, "_poser_la_solution", lambda _lab: "la solution n'a pas pu être posée")

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "posée" in v.pourquoi


def test_une_isolation_impossible_arrete_le_lab_avant_run(vl, monkeypatch) -> None:
    cli = FausseCLI(vl, [])
    monkeypatch.setattr(vl, "_dsoxlab", cli)

    def sans_base(_lab):
        raise vl.IsolationEteinte("pas de base figée pour db1.lab")

    monkeypatch.setattr(vl, "_ramener_a_la_base", sans_base)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "isolation impossible" in v.pourquoi
    assert "run" not in cli.appels
    assert cli.appels[-1] == "clean"


def test_un_run_en_echec_rend_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [], rc_run=2))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "`run` a échoué" in v.pourquoi


def test_une_suite_entierement_skippee_est_skip(vl, monkeypatch) -> None:
    """Trois tests collectés, aucun joué : rien n'a été mesuré.

    Le moteur rend alors `ok: true` et `score: 0`, qui se contredisent. Lire
    l'un ou l'autre concluait au succès ou à l'échec là où le lab n'avait pas
    tourné : c'est le poste qui n'était pas prêt, pas le lab.
    """
    monkeypatch.setattr(vl, "_dsoxlab",
                        FausseCLI(vl, [_sortie(0, 0, 3, skippes=3)]))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "SKIP"
    assert "tous skippé" in v.pourquoi, v.pourquoi


def test_le_premier_check_se_joue_sans_vault_et_le_second_avec(vl, monkeypatch) -> None:
    """Le cœur de l'adaptation Ansible : l'apprenant n'a jamais `.vault-pass`."""
    cli = FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)])
    monkeypatch.setattr(vl, "_dsoxlab", cli)

    vl.valider("vault-introduction", vl.LAB)

    assert cli.vault_pendant_check == [False, True]
    assert vl.VAULT.read_text(encoding="utf-8") == "secret-de-test\n"
    assert not vl.CACHETTE.exists()


def test_le_vault_revient_meme_si_le_check_leve(vl, monkeypatch) -> None:
    def check_qui_leve(*args, timeout=900):
        if args[0] == "check":
            raise subprocess.TimeoutExpired(["dsoxlab", *args], timeout)
        return subprocess.CompletedProcess(["dsoxlab", *args], 0, "", "")

    monkeypatch.setattr(vl, "_dsoxlab", check_qui_leve)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "délai dépassé" in v.pourquoi
    assert vl.VAULT.exists() and not vl.CACHETTE.exists()


def test_un_vault_reste_ecarte_est_remis_en_place(vl) -> None:
    vl.VAULT.rename(vl.CACHETTE)

    vl.remettre_le_vault()

    assert vl.VAULT.exists() and not vl.CACHETTE.exists()


def test_vault_et_cachette_ensemble_sont_refuses(vl) -> None:
    vl.CACHETTE.write_text("autre\n", encoding="utf-8")

    with pytest.raises(RuntimeError, match="ambiguë"), vl.sans_vault():
        pass
    assert vl.VAULT.read_text(encoding="utf-8") == "secret-de-test\n"


def test_un_conteneur_laisse_rend_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    etats = iter([set(), {"podman:molecule-instance", "docker:dsoxlab-service"}])
    monkeypatch.setattr(vl, "_conteneurs", lambda: next(etats))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert v.traces == ["podman:molecule-instance"]


def test_un_fichier_versionne_modifie_rend_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    etats = iter([(set(), set()), ({"labs/vault/introduction/challenge/lab.yml"}, set())])
    monkeypatch.setattr(vl, "_etat_fichiers", lambda _lab: next(etats))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "fichiers versionnés" in v.pourquoi


def test_une_solution_restee_dans_challenge_rend_le_lab_rouge(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    reste = "labs/vault/introduction/challenge/solution.sh"
    etats = iter([(set(), set()), (set(), {reste})])
    monkeypatch.setattr(vl, "_etat_fichiers", lambda _lab: next(etats))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert reste in v.pourquoi


def test_un_fichier_cree_par_le_cycle_est_retire_et_nomme(vl, monkeypatch) -> None:
    """Ce que la solution crée hors des fichiers suivis (un `build/`, un
    `.github/`) ne survit pas au cycle : laissé là, il ferait passer les tests
    AVANT tout travail à la campagne suivante, et le lab sortirait ROUGE."""
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    rel = "labs/vault/introduction/challenge/build/x.tar.gz"
    cree = vl.RACINE / rel
    etats = iter([(set(), set()), (set(), {rel})])

    def etat(_lab):
        suivant = next(etats)
        if suivant[1]:
            cree.parent.mkdir(parents=True, exist_ok=True)
            cree.write_text("archive\n", encoding="utf-8")
        return suivant

    monkeypatch.setattr(vl, "_etat_fichiers", etat)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert v.traces == [f"retiré : {rel}"]
    assert not cree.exists()
    assert not cree.parent.exists(), "le dossier vidé par le retrait reste"
    assert (vl.LAB / "challenge").is_dir(), "un dossier du lab a été emporté"


def test_un_dossier_vide_cree_par_le_cycle_est_retire(vl, monkeypatch) -> None:
    """`ansible-galaxy collection init` crée des dossiers vides (`docs/`,
    `roles/`) que git ne liste pas : un test qui vérifie la présence du dossier
    de la collection passerait au cycle suivant, avant tout travail."""
    cli = FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)])
    vide = vl.LAB / "challenge" / "collection_root" / "student" / "docs"
    deja_la = vl.LAB / "challenge" / "work"
    deja_la.mkdir()

    def dsoxlab(*args, timeout=900):
        if args[0] == "check":
            vide.mkdir(parents=True, exist_ok=True)
        return cli(*args, timeout=timeout)

    monkeypatch.setattr(vl, "_dsoxlab", dsoxlab)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert not (vl.LAB / "challenge" / "collection_root").exists()
    assert deja_la.is_dir(), "un dossier présent avant le cycle a été retiré"
    assert (vl.LAB / "challenge" / "tests").is_dir()


def test_un_depot_git_cree_par_le_cycle_est_retire(vl, monkeypatch) -> None:
    """Un dépôt imbriqué (le clone d'`ansible-pull`) est listé par git comme
    un dossier, `repo-pull/` : il part en entier, sans faire planter le cycle."""
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    rel = "labs/vault/introduction/repo-pull/"
    depot = vl.RACINE / rel
    etats = iter([(set(), set()), (set(), {rel})])

    def etat(_lab):
        suivant = next(etats)
        if suivant[1]:
            (depot / ".git").mkdir(parents=True, exist_ok=True)
            (depot / "site.yml").write_text("- hosts: all\n", encoding="utf-8")
        return suivant

    monkeypatch.setattr(vl, "_etat_fichiers", etat)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert v.traces == [f"retiré : {rel}"]
    assert not depot.exists()


def test_un_fichier_present_avant_le_cycle_est_garde(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    rel = "labs/vault/introduction/challenge/notes.txt"
    present = vl.RACINE / rel
    present.write_text("à moi\n", encoding="utf-8")
    monkeypatch.setattr(vl, "_etat_fichiers", lambda _lab: (set(), {rel}))

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert v.traces == []
    assert present.read_text(encoding="utf-8") == "à moi\n"


def test_un_clean_final_en_echec_rend_le_lab_rouge(vl, monkeypatch) -> None:
    cli = FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)])
    monkeypatch.setattr(vl, "_dsoxlab", cli)
    cli.rc_clean = 2

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert "`clean` a échoué" in v.pourquoi


def test_lab_repetable_section_et_id_inconnu(vl) -> None:
    catalogue = vl.labs_du_catalogue()
    assert {i for i, _ in catalogue} == {"vault-introduction", "vault-autre", "roles-premier"}

    retenus, inconnus = vl.selectionner(catalogue, ["vault-autre", "roles-premier"], None)
    assert sorted(i for i, _ in retenus) == ["roles-premier", "vault-autre"]
    assert inconnus == []

    retenus, _ = vl.selectionner(catalogue, None, "vault")
    assert sorted(i for i, _ in retenus) == ["vault-autre", "vault-introduction"]

    _, inconnus = vl.selectionner(catalogue, ["vault-fantome"], None)
    assert inconnus == ["vault-fantome"]


def test_un_travail_en_cours_bloque_la_campagne_sans_etre_touche(vl, monkeypatch, capsys) -> None:
    travail = vl.LAB / "challenge" / "solution.yml"
    travail.write_text("- hosts: lab_target\n", encoding="utf-8")
    monkeypatch.setattr(vl.shutil, "which", lambda _o: "/usr/bin/x")
    monkeypatch.setattr(vl, "valider", lambda *_: pytest.fail("aucun lab ne doit être joué"))

    assert vl.main(["--lab", "vault-introduction"]) == 1
    assert "vault-introduction" in capsys.readouterr().err
    assert travail.read_text(encoding="utf-8") == "- hosts: lab_target\n"


def test_chaque_verdict_porte_la_date_de_son_rejeu(vl, monkeypatch) -> None:
    monkeypatch.setattr(vl.shutil, "which", lambda _o: "/usr/bin/x")
    monkeypatch.setattr(vl, "version", lambda *_: "x 1.0")
    monkeypatch.setattr(vl.signal, "signal", lambda *_: None)
    monkeypatch.setattr(
        vl, "valider", lambda i, p: vl.Verdict(id=i, chemin="vault/introduction", verdict="VALIDE")
    )
    vl.VERDICTS.write_text(
        json.dumps({"labs": {"vault-autre": {"verdict": "VALIDE", "date": "2026-01-01"}}}),
        encoding="utf-8",
    )

    assert vl.main(["--lab", "vault-introduction"]) == 0

    releve = json.loads(vl.VERDICTS.read_text(encoding="utf-8"))
    assert releve["labs"]["vault-introduction"]["date"] == time.strftime("%Y-%m-%d")
    assert releve["labs"]["vault-autre"]["date"] == "2026-01-01"
    assert {"genere_le", "ansible-core", "dsoxlab"} <= releve.keys()


@pytest.mark.parametrize(
    ("labs", "attendu"),
    [
        ({}, 1),
        ({"a": {"verdict": "VALIDE"}, "b": {"verdict": "ROUGE"}}, 1),
        # Un SKIP a son propre code : il ne se répare pas, il se remesure. Le
        # rendre en 0 faisait passer pour vert un catalogue dont la moitié
        # n'avait pas pu être jouée.
        ({"a": {"verdict": "VALIDE"}, "b": {"verdict": "SKIP"}}, 10),
        ({"a": {"verdict": "SKIP"}, "b": {"verdict": "ROUGE"}}, 1),
        ({"a": {"verdict": "VALIDE"}}, 0),
    ],
)
def test_le_mode_check(vl, labs: dict, attendu: int) -> None:
    vl.VERDICTS.write_text(json.dumps({"labs": labs}), encoding="utf-8")

    assert vl.main(["--check"]) == attendu


def test_le_verdict_se_lit_dans_le_contrat_et_pas_dans_lencadre(vl) -> None:
    """`status` tranche là où `ok` et `score` se contredisent.

    L'encadré que `dsoxlab check` affiche est de l'interface : il a changé en
    0.4.0 et la regex qui le lisait a cessé de trouver quoi que ce soit. Le
    document `--json` porte un `schema`, c'est un contrat.
    """
    c = verdict_check.lire(_sortie(87, 7, 8))

    assert (c["passed"], c["total"], c["score"]) == (7, 8, 87)
    assert c["status"] == "failed"
    assert verdict_check.a_mesure(c)

    skippe = verdict_check.lire(_sortie(0, 0, 5, skippes=5))

    assert skippe["status"] == "not_measured"
    assert not verdict_check.a_mesure(skippe)
    # La note n'est pas lue quand le moteur ne l'a pas inscrite : un 0 sur une
    # exécution non mesurée n'est pas une note, c'est une absence.
    assert skippe["score"] is None


def test_un_dsoxlab_trop_ancien_arrete_la_campagne(vl) -> None:
    """Un document sans `status` vient d'un outil antérieur à la 0.4.1.

    Se taire ferait reprendre exactement le défaut qu'on corrige, et marquer
    400 labs rouges accuserait les labs d'un défaut d'outil. On s'arrête en
    nommant le geste.
    """
    ancien = json.dumps({"schema": 1, "check": {
        "ok": True, "passed": 0, "total": 5, "score": 0,
    }})

    with pytest.raises(verdict_check.JsonIllisible, match="0.4.1"):
        verdict_check.lire(ancien)


def test_le_reattesteur_du_site_reconnait_le_check() -> None:
    """`reattester-labs.py` cherche la chaîne `"--check"` dans le script."""
    assert '"--check"' in SCRIPT.read_text(encoding="utf-8")


# ── La solution d'un lab shell ───────────────────────────────────────────────


@pytest.fixture
def shell(vl, monkeypatch: pytest.MonkeyPatch):
    """Le lab n'a plus qu'une référence `solution.sh`, chiffrée."""
    source = vl.SOLUTIONS / "vault" / "introduction"
    (source / "solution.yml").unlink()
    (source / "solution.sh").write_text("$ANSIBLE_VAULT;1.1;AES256\n", encoding="utf-8")
    monkeypatch.setattr(vl, "_dechiffrer", lambda _chemin: "#!/usr/bin/env bash\nexit 0\n")
    return vl


class CLIQuiRegarde(FausseCLI):
    """Note, à chaque check, si le script est là et exécutable."""

    def __init__(self, vl, checks: list[str], leve_au_second: bool = False):
        super().__init__(vl, checks)
        self.script_pendant_check: list[bool] = []
        self.leve_au_second = leve_au_second

    def __call__(self, *args: str, timeout: int = 900):
        if args[0] == "check":
            script = self.vl.LAB / "challenge" / "solution.sh"
            self.script_pendant_check.append(script.is_file() and os.access(script, os.X_OK))
            if self.leve_au_second and len(self.script_pendant_check) == 2:
                raise subprocess.TimeoutExpired("dsoxlab", timeout)
        return super().__call__(*args, timeout=timeout)


def test_le_script_de_reference_est_la_pendant_le_second_check_seulement(shell, monkeypatch):
    cli = CLIQuiRegarde(shell, [_sortie(0, 0, 8), _sortie(100, 8, 8)])
    monkeypatch.setattr(shell, "_dsoxlab", cli)
    v = shell.valider("vault-introduction", shell.LAB)
    assert cli.script_pendant_check == [False, True]
    assert v.verdict == "VALIDE", v.pourquoi
    assert not (shell.LAB / "challenge" / "solution.sh").exists()


def test_le_script_de_reference_est_retire_meme_si_le_check_leve(shell, monkeypatch):
    cli = CLIQuiRegarde(shell, [_sortie(0, 0, 8)], leve_au_second=True)
    monkeypatch.setattr(shell, "_dsoxlab", cli)
    v = shell.valider("vault-introduction", shell.LAB)
    assert cli.script_pendant_check == [False, True]
    assert v.verdict == "ROUGE"
    assert not (shell.LAB / "challenge" / "solution.sh").exists()


def test_une_reference_en_playbook_ne_pose_aucun_script(vl, monkeypatch):
    cli = CLIQuiRegarde(vl, [_sortie(0, 0, 8), _sortie(100, 8, 8)])
    monkeypatch.setattr(vl, "_dsoxlab", cli)
    (vl.SOLUTIONS / "vault" / "introduction" / "solution.sh").write_text("exit 0\n", encoding="utf-8")
    vl.valider("vault-introduction", vl.LAB)
    assert cli.script_pendant_check == [False, False]


# ── Squelettes versionnés : la solution posée reste en place le temps du check ──

VARIABLE_RESTAURE = "VALIDER_LABS_RESTAURE_LE_LAB"


def test_la_pose_demande_au_conftest_de_garder_la_solution(vl, monkeypatch) -> None:
    """Le rejeu de la référence part avec la variable posée."""
    vrai = _charger()
    for nom in ("RACINE", "LABS", "SOLUTIONS", "VAULT"):
        monkeypatch.setattr(vrai, nom, getattr(vl, nom))
    vus: list[dict[str, str]] = []

    def run(cmd, **kwargs):
        vus.append(kwargs.get("env") or {})
        return subprocess.CompletedProcess(cmd, 0, "1 passed", "")

    monkeypatch.setattr(vrai.subprocess, "run", run)

    assert vrai._poser_la_solution(vl.LAB) is None
    assert vus and vus[0].get(VARIABLE_RESTAURE) == "1"


@pytest.fixture
def squelette(vl, monkeypatch):
    """Un fichier suivi du lab, que la pose de la solution réécrit."""
    fichier = vl.LAB / "squelette.yml"
    fichier.write_text("livré\n", encoding="utf-8")
    monkeypatch.setattr(vl, "_fichiers_suivis", lambda _lab: [fichier])

    def poser(_lab):
        fichier.write_text("solution\n", encoding="utf-8")

    monkeypatch.setattr(vl, "_poser_la_solution", poser)
    return fichier


def test_le_second_check_voit_la_solution_puis_le_lab_est_rendu(vl, squelette, monkeypatch) -> None:
    lus: list[str] = []
    cli = FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)])

    def dsoxlab(*args, timeout=900):
        if args[0] == "check":
            lus.append(squelette.read_text(encoding="utf-8"))
        return cli(*args, timeout=timeout)

    monkeypatch.setattr(vl, "_dsoxlab", dsoxlab)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "VALIDE", v.pourquoi
    assert lus == ["livré\n", "solution\n"]
    assert squelette.read_text(encoding="utf-8") == "livré\n"


def test_le_lab_est_rendu_meme_si_le_second_check_leve(vl, squelette, monkeypatch) -> None:
    cli = FausseCLI(vl, [_sortie(0, 0, 4)])

    def dsoxlab(*args, timeout=900):
        if args[0] == "check" and not cli.checks:
            raise subprocess.TimeoutExpired("dsoxlab check", timeout)
        return cli(*args, timeout=timeout)

    monkeypatch.setattr(vl, "_dsoxlab", dsoxlab)

    v = vl.valider("vault-introduction", vl.LAB)

    assert v.verdict == "ROUGE"
    assert squelette.read_text(encoding="utf-8") == "livré\n"


def test_le_lab_est_rendu_avant_le_jugement_des_traces(vl, squelette, monkeypatch) -> None:
    """Les traces se jugent sur un lab déjà rendu : sinon la solution posée
    compterait comme un fichier versionné modifié."""
    monkeypatch.setattr(vl, "_dsoxlab", FausseCLI(vl, [_sortie(0, 0, 4), _sortie(100, 4, 4)]))
    contenus: list[str] = []

    def etat(_lab):
        contenus.append(squelette.read_text(encoding="utf-8"))
        return set(), set()

    monkeypatch.setattr(vl, "_etat_fichiers", etat)

    vl.valider("vault-introduction", vl.LAB)

    assert contenus == ["livré\n", "livré\n"]

def _conftest():
    """Le conftest racine, celui que pytest charge pour les labs."""
    sys.path.insert(0, str(RACINE))
    import conftest

    return conftest


class _Requete:
    def __init__(self) -> None:
        self.finaliseurs: list = []

    def addfinalizer(self, f) -> None:
        self.finaliseurs.append(f)


def test_le_conftest_ne_restaure_rien_quand_l_appelant_s_en_charge(monkeypatch) -> None:
    requete = _Requete()
    monkeypatch.setenv(VARIABLE_RESTAURE, "1")

    _conftest()._protect_lab_tree(requete, RACINE / "labs" / "tests" / "ansible-lint-production")

    assert requete.finaliseurs == []


def test_le_conftest_restaure_toujours_sans_la_variable(monkeypatch) -> None:
    requete = _Requete()
    monkeypatch.delenv(VARIABLE_RESTAURE, raising=False)

    _conftest()._protect_lab_tree(requete, RACINE / "labs" / "tests" / "ansible-lint-production")

    assert len(requete.finaliseurs) == 1
