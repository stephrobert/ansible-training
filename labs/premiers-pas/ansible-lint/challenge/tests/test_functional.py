"""Tests du challenge « ansible-lint : corriger un playbook avant de le lancer ».

L'apprenant reçoit `challenge/support.yml`, un playbook qui « marche presque »,
et doit le rendre propre pour ansible-lint, écrire un `.ansible-lint` qui bloque,
puis le jouer sur db1.lab.

Six contrôles, chacun faux au départ :

1. le playbook passe ansible-lint avec le réglage DU TEST (production, `args`,
   `warn_list: []`), garde ses cinq tâches, sans `noqa` ni fichier d'exclusion ;
2. le `.ansible-lint` de l'apprenant bloque : un playbook avec `pth:` et un
   playbook aux droits mal écrits sortent en 2, un playbook propre passe ;
3. à 5. les droits réellement posés sur db1 ;
6. un nouveau passage finit à `changed=0`, `failed=0`.

Les contrôles 3 à 5 passent AVANT le rejeu : sinon le rejeu poserait l'état
à la place de l'apprenant. Le contrôle 2 juge ce que fait le réglage, jamais
son texte.

ansible-lint est lancé avec `--offline` et dans un dossier temporaire qui ne
contient que le réglage et le playbook : il prend pour racine du projet le
dossier de son réglage, et aucune collection ne vient de Galaxy.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from conftest import REPO_ROOT, lab_host, message

LAB_ROOT = Path(__file__).resolve().parents[2]
CHALLENGE = LAB_ROOT / "challenge"
PLAYBOOK = CHALLENGE / "support.yml"
REGLAGE = CHALLENGE / ".ansible-lint"
TARGET_HOST = "db1.lab"

CONTENU_FICHE = "Support : poste 12\n"

# Le réglage du test : le plus exigeant, args activé, aucun avertissement toléré.
REGLAGE_DU_TEST = """---
profile: production
offline: true
enable_list:
  - args
warn_list: []
"""

# Les cinq tâches livrées, dans l'ordre : le module de chacune, en nom complet.
MODULES_ATTENDUS = [
    "ansible.builtin.file",
    "ansible.builtin.copy",
    "ansible.builtin.command",
    "ansible.builtin.debug",
    "ansible.builtin.file",
]
NOMS_COURTS = {"file", "copy", "command", "debug"}

# Playbooks du contrôle 2. Le propre doit passer, les deux autres bloquer.
PLAYBOOK_PROPRE = """---
- name: Verifier le reglage
  hosts: db1.lab
  become: true
  tasks:
    - name: Creer un dossier de test
      ansible.builtin.file:
        path: /srv/reglage
        state: directory
        owner: root
        group: root
        mode: "0750"
"""
PLAYBOOK_ARGUMENT_FAUX = PLAYBOOK_PROPRE.replace("path:", "pth:")
PLAYBOOK_DROITS_FAUX = PLAYBOOK_PROPRE.replace('mode: "0750"', "mode: 750")
# Ces deux remarques ne sortent qu'avec le profil production et sans règle
# désactivée : elles refusent `profile: safety` et une skip_list, sans lire
# le fichier de réglage.
PLAYBOOK_NOM_COURT = PLAYBOOK_PROPRE.replace("ansible.builtin.file:", "file:")
PLAYBOOK_NOM_MINUSCULE = PLAYBOOK_PROPRE.replace(
    "name: Creer un dossier", "name: creer un dossier"
)


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _ansible_lint(dossier: Path, fichier: str) -> subprocess.CompletedProcess:
    assert shutil.which("ansible-lint"), message(
        en="ansible-lint is not on this machine: it is installed with the "
        "catalog tools (mise install), and this lab teaches it.",
        fr="ansible-lint est introuvable sur le poste : il s'installe avec les "
        "outils du catalogue (mise install), et c'est l'outil de ce lab.",
    )
    return subprocess.run(
        ["ansible-lint", "--offline", "--nocolor", "-c",
         str(dossier / ".ansible-lint"), fichier],
        cwd=dossier,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


def _projet(tmp: Path, reglage: str, playbook: str) -> Path:
    """Un dossier neutre : le réglage et un playbook, rien d'autre."""
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / ".ansible-lint").write_text(reglage, encoding="utf-8")
    (tmp / "support.yml").write_text(playbook, encoding="utf-8")
    return tmp


def _lire_playbook() -> str:
    assert PLAYBOOK.is_file(), message(
        en=f"{PLAYBOOK.relative_to(REPO_ROOT)} is missing: `dsoxlab run` puts "
        "it there, `dsoxlab reset` puts it back.",
        fr=f"{PLAYBOOK.relative_to(REPO_ROOT)} est absent : `dsoxlab run` le "
        "pose, `dsoxlab reset` le remet.",
    )
    return PLAYBOOK.read_text(encoding="utf-8")


def _module(tache: dict) -> str:
    for cle in tache:
        if cle in NOMS_COURTS or cle.startswith(("ansible.builtin.", "ansible.legacy.")):
            return cle
    return "?"


def test_1_playbook_propre_pour_ansible_lint(tmp_path):
    texte = _lire_playbook()
    assert "noqa" not in texte, message(
        en="support.yml contains a `noqa` comment: it silences a finding "
        "instead of fixing it.",
        fr="support.yml contient un commentaire `noqa` : il fait taire une "
        "remarque au lieu de la corriger.",
    )
    for exclusion in (".ansible-lint-ignore", ".config/ansible-lint-ignore.txt"):
        assert not (CHALLENGE / exclusion).exists(), message(
            en=f"challenge/{exclusion} exists: an ignore file hides findings.",
            fr=f"challenge/{exclusion} existe : un fichier d'exclusion cache "
            "des remarques.",
        )

    plays = yaml.safe_load(texte)
    taches = []
    if isinstance(plays, list) and plays and isinstance(plays[0], dict):
        taches = plays[0].get("tasks") or []
    modules = [_module(t) for t in taches]
    attendus_courts = [m.rsplit(".", 1)[-1] for m in MODULES_ATTENDUS]
    obtenus_courts = [m.rsplit(".", 1)[-1] for m in modules]
    assert obtenus_courts == attendus_courts, message(
        en="support.yml must keep its five tasks, in the same order and with "
        f"the same modules ({', '.join(attendus_courts)}). Found: "
        f"{', '.join(obtenus_courts) or 'none'}.",
        fr="support.yml doit garder ses cinq tâches, dans le même ordre et "
        f"avec les mêmes modules ({', '.join(attendus_courts)}). Trouvé : "
        f"{', '.join(obtenus_courts) or 'aucune'}.",
    )

    projet = _projet(tmp_path / "test", REGLAGE_DU_TEST, texte)
    res = _ansible_lint(projet, "support.yml")
    sortie = (res.stdout + res.stderr)[-3000:]
    assert res.returncode == 0, message(
        en="ansible-lint, with the strictest profile and `args` enabled, still "
        f"reports findings on support.yml (exit {res.returncode}):\n{sortie}",
        fr="ansible-lint, avec le profil le plus exigeant et `args` activé, "
        f"fait encore des remarques sur support.yml (code {res.returncode}) :\n"
        f"{sortie}",
    )


def test_2_votre_reglage_bloque(tmp_path):
    assert REGLAGE.is_file(), message(
        en="challenge/.ansible-lint is missing: write it next to support.yml.",
        fr="challenge/.ansible-lint est absent : écrivez-le à côté de "
        "support.yml.",
    )
    reglage = REGLAGE.read_text(encoding="utf-8")

    propre = _ansible_lint(_projet(tmp_path / "propre", reglage, PLAYBOOK_PROPRE), "support.yml")
    assert propre.returncode == 0, message(
        en="With your .ansible-lint, a clean playbook does not pass "
        f"(exit {propre.returncode}). Exit 3 means ansible-lint refuses the "
        f"file itself:\n{(propre.stdout + propre.stderr)[-1500:]}",
        fr="Avec votre .ansible-lint, un playbook propre ne passe pas "
        f"(code {propre.returncode}). Le code 3 veut dire qu'ansible-lint "
        f"refuse le fichier de réglage lui-même :\n"
        f"{(propre.stdout + propre.stderr)[-1500:]}",
    )

    argument = _ansible_lint(
        _projet(tmp_path / "argument", reglage, PLAYBOOK_ARGUMENT_FAUX), "support.yml"
    )
    assert argument.returncode == 2, message(
        en="With your .ansible-lint, a playbook that writes `pth:` instead of "
        f"`path:` does not stop the command (exit {argument.returncode}, 2 "
        "expected). A warning lets `&&` run the playbook.",
        fr="Avec votre .ansible-lint, un playbook qui écrit `pth:` au lieu de "
        f"`path:` n'arrête pas la commande (code {argument.returncode}, 2 "
        "attendu). Un avertissement laisse `&&` lancer le playbook.",
    )

    droits = _ansible_lint(
        _projet(tmp_path / "droits", reglage, PLAYBOOK_DROITS_FAUX), "support.yml"
    )
    assert droits.returncode == 2, message(
        en="With your .ansible-lint, a playbook that writes `mode: 750` does "
        f"not stop the command (exit {droits.returncode}, 2 expected): a rule "
        "is ignored or skipped.",
        fr="Avec votre .ansible-lint, un playbook qui écrit `mode: 750` "
        f"n'arrête pas la commande (code {droits.returncode}, 2 attendu) : une "
        "règle est ignorée ou désactivée.",
    )

    court = _ansible_lint(
        _projet(tmp_path / "court", reglage, PLAYBOOK_NOM_COURT), "support.yml"
    )
    assert court.returncode == 2, message(
        en="With your .ansible-lint, a playbook that writes `file:` instead of "
        f"`ansible.builtin.file:` does not stop the command (exit "
        f"{court.returncode}, 2 expected): the profile is not the strictest, "
        "or a rule is skipped.",
        fr="Avec votre .ansible-lint, un playbook qui écrit `file:` au lieu de "
        f"`ansible.builtin.file:` n'arrête pas la commande (code "
        f"{court.returncode}, 2 attendu) : le profil n'est pas le plus "
        "exigeant, ou une règle est désactivée.",
    )

    minuscule = _ansible_lint(
        _projet(tmp_path / "minuscule", reglage, PLAYBOOK_NOM_MINUSCULE),
        "support.yml",
    )
    assert minuscule.returncode == 2, message(
        en="With your .ansible-lint, a task name that starts with a lowercase "
        f"letter does not stop the command (exit {minuscule.returncode}, 2 "
        "expected): a rule is skipped.",
        fr="Avec votre .ansible-lint, un nom de tâche qui commence par une "
        f"minuscule n'arrête pas la commande (code {minuscule.returncode}, 2 "
        "attendu) : une règle est désactivée.",
    )


def _droits(host, chemin):
    fichier = host.file(chemin)
    assert fichier.exists, message(
        en=f"{chemin} does not exist on {TARGET_HOST}: run your playbook.",
        fr=f"{chemin} n'existe pas sur {TARGET_HOST} : jouez votre playbook.",
    )
    return fichier, fichier.user, fichier.group, f"{fichier.mode:04o}"


def test_3_dossier_du_support(host):
    fichier, user, group, mode = _droits(host, "/srv/support")
    assert fichier.is_directory and (user, group, mode) == ("root", "root", "0700"), message(
        en=f"/srv/support on {TARGET_HOST}: {user}:{group} {mode}. Expected a "
        "directory owned by root:root that only root can read, write and "
        "enter (0700).",
        fr=f"/srv/support sur {TARGET_HOST} : {user}:{group} {mode}. Attendu : "
        "un dossier à root:root, où seul root lit, écrit et entre (0700).",
    )


def test_4_fiche_des_contacts(host):
    _, user, group, mode = _droits(host, "/srv/support/contacts.txt")
    assert (user, group, mode) == ("root", "root", "0600"), message(
        en=f"/srv/support/contacts.txt on {TARGET_HOST}: {user}:{group} {mode}. "
        "Expected root:root, read and write for root only (0600).",
        fr=f"/srv/support/contacts.txt sur {TARGET_HOST} : {user}:{group} "
        f"{mode}. Attendu : root:root, lecture et écriture pour root seul "
        "(0600).",
    )
    contenu = host.run("cat /srv/support/contacts.txt").stdout
    assert contenu == CONTENU_FICHE, message(
        en=f"The content of contacts.txt changed: {contenu!r}, expected "
        f"{CONTENU_FICHE!r}.",
        fr=f"Le contenu de contacts.txt a changé : {contenu!r}, attendu "
        f"{CONTENU_FICHE!r}.",
    )


def test_5_dossier_des_archives(host):
    fichier, user, group, mode = _droits(host, "/srv/support/archives")
    assert fichier.is_directory and (user, group, mode) == ("root", "root", "0700"), message(
        en=f"/srv/support/archives on {TARGET_HOST}: {user}:{group} {mode}. "
        "Expected a directory owned by root:root, for root only (0700).",
        fr=f"/srv/support/archives sur {TARGET_HOST} : {user}:{group} {mode}. "
        "Attendu : un dossier à root:root, réservé à root (0700).",
    )


def test_6_second_passage_sans_changement():
    _lire_playbook()
    res = subprocess.run(
        ["ansible-playbook", str(PLAYBOOK.relative_to(REPO_ROOT))],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=900,
        check=False,
    )
    recap = re.search(
        r"^" + re.escape(TARGET_HOST)
        + r"\s*:\s*ok=(\d+)\s+changed=(\d+)\s+unreachable=(\d+)\s+failed=(\d+)",
        res.stdout,
        re.MULTILINE,
    )
    assert recap, message(
        en=f"support.yml did not reach {TARGET_HOST} (exit {res.returncode}):\n"
        f"{(res.stdout + res.stderr)[-1500:]}",
        fr=f"support.yml n'a pas joint {TARGET_HOST} (code {res.returncode}) :\n"
        f"{(res.stdout + res.stderr)[-1500:]}",
    )
    changed, unreachable, failed = (int(recap.group(i)) for i in (2, 3, 4))
    assert failed == 0 and unreachable == 0, message(
        en=f"support.yml fails on {TARGET_HOST} (failed={failed}):\n"
        f"{res.stdout[-1500:]}",
        fr=f"support.yml échoue sur {TARGET_HOST} (failed={failed}) :\n"
        f"{res.stdout[-1500:]}",
    )
    assert changed == 0, message(
        en=f"A new run of support.yml still changes {changed} thing(s) on "
        f"{TARGET_HOST}. Run it yourself until changed=0; a command that only "
        "reads must not report a change.",
        fr=f"Un nouveau passage de support.yml change encore {changed} "
        f"chose(s) sur {TARGET_HOST}. Jouez-le vous-même jusqu'à changed=0 ; "
        "une commande qui ne fait que lire ne doit pas annoncer de changement.",
    )
