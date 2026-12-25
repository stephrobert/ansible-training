"""Tests pytest+testinfra pour le challenge custom-facts.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue.

Les tests jugent ce qu'Ansible relit, pas le texte du playbook : un ad-hoc
`setup -a filter=ansible_local` doit rendre les deux facts sans erreur. Un
rejeu « à neuf » (facts.d retiré, cache de facts vide) vérifie que le
playbook relit les facts après les avoir déposés, dans le même play.
"""

import json
import subprocess
import tempfile

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_host, message, run_solution

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/lab14a-custom-facts.txt"
FACTS_DIR = "/etc/ansible/facts.d"
FACT_INI = f"{FACTS_DIR}/lab14a.fact"
FACT_SCRIPT = f"{FACTS_DIR}/lab14a-uptime.fact"
EXPECTED_INI = {
    "project": {"name": "lab14a", "version": "2.3.0"},
    "team": {"owner": "equipe-data"},
}


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def kernel(host):
    return host.check_output("uname -r").strip()


@pytest.fixture(scope="module")
def ansible_local():
    """Les custom facts de db1, tels qu'Ansible les relit."""
    res = subprocess.run(
        ["ansible", TARGET_HOST, "-m", "ansible.builtin.setup",
         "-a", "filter=ansible_local"],
        capture_output=True, text=True, cwd=REPO_ROOT, check=False,
    )
    assert res.returncode == 0 and "=>" in res.stdout, message(
        en=f"Could not read db1's custom facts.\n{res.stdout}{res.stderr}",
        fr=f"Impossible de relire les custom facts de db1.\n{res.stdout}"
           f"{res.stderr}",
    )
    facts = json.loads(res.stdout.split("=>", 1)[1])["ansible_facts"]
    return facts.get("ansible_local", {})


def _proof_lines(kernel):
    return [
        "project: lab14a",
        "version: 2.3.0",
        "owner: equipe-data",
        f"kernel: {kernel}",
    ]


def test_facts_dir_exists(host):
    f = host.file(FACTS_DIR)
    assert f.is_directory, message(
        en=f"{FACTS_DIR}/ must be a directory.",
        fr=f"{FACTS_DIR}/ doit être un dossier.",
    )


def test_static_fact_mode(host):
    f = host.file(FACT_INI)
    assert f.exists, message(
        en=f"{FACT_INI} is missing.",
        fr=f"{FACT_INI} est absent.",
    )
    assert f.mode == 0o644, message(
        en=f"The INI fact must be 0644: Ansible reads it. Seen: {oct(f.mode)}",
        fr=f"Le fact INI doit être en 0644 : Ansible le lit. Vu : "
           f"{oct(f.mode)}",
    )


def test_static_fact_read_back(ansible_local):
    seen = ansible_local.get("lab14a")
    assert seen == EXPECTED_INI, message(
        en=f"Ansible reads ansible_local['lab14a'] as: {seen!r}\nExpected: "
           f"{EXPECTED_INI!r}\nEach INI section becomes a key, and each "
           f"value is a string.",
        fr=f"Ansible relit ansible_local['lab14a'] ainsi : {seen!r}\nAttendu : "
           f"{EXPECTED_INI!r}\nChaque section INI devient une clé, et chaque "
           f"valeur est une chaîne.",
    )


def test_dynamic_fact_mode(host):
    f = host.file(FACT_SCRIPT)
    assert f.exists, message(
        en=f"{FACT_SCRIPT} is missing.",
        fr=f"{FACT_SCRIPT} est absent.",
    )
    assert f.mode == 0o755, message(
        en=f"The script must be 0755: Ansible only runs an executable fact, "
           f"otherwise it reads its text. Seen: {oct(f.mode)}",
        fr=f"Le script doit être en 0755 : Ansible n'exécute qu'un fact "
           f"exécutable, sinon il lit son texte. Vu : {oct(f.mode)}",
    )


def test_dynamic_fact_read_back(ansible_local, kernel):
    seen = ansible_local.get("lab14a-uptime")
    assert isinstance(seen, dict), message(
        en=f"Ansible reads ansible_local['lab14a-uptime'] as: {seen!r}\nAn "
           f"'error loading facts' value means the file is not executable, "
           f"or its output is neither JSON nor INI.",
        fr=f"Ansible relit ansible_local['lab14a-uptime'] ainsi : {seen!r}\n"
           f"Une valeur « error loading facts » veut dire que le fichier "
           f"n'est pas exécutable, ou que sa sortie n'est ni du JSON ni de "
           f"l'INI.",
    )
    assert seen.get("kernel") == kernel, message(
        en=f"The script's 'kernel' key must be db1's running kernel "
           f"({kernel}), seen: {seen.get('kernel')!r}",
        fr=f"La clé 'kernel' du script doit être le noyau de db1 ({kernel}), "
           f"vu : {seen.get('kernel')!r}",
    )
    uptime = seen.get("uptime_seconds")
    assert isinstance(uptime, int) and uptime > 0, message(
        en=f"The script's 'uptime_seconds' key must be a positive integer "
           f"(a JSON number, without quotes), seen: {uptime!r}",
        fr=f"La clé 'uptime_seconds' du script doit être un entier positif "
           f"(un nombre JSON, sans guillemets), vu : {uptime!r}",
    )


def test_proof_file_mode(host):
    f = host.file(RESULT_FILE)
    assert f.exists, message(
        en=f"{RESULT_FILE} is missing: has the playbook run?",
        fr=f"{RESULT_FILE} est absent : le playbook a-t-il tourné ?",
    )
    assert f.mode == 0o644 and f.user == "root", message(
        en=f"The proof file must be 0644 and belong to root, seen: "
           f"{oct(f.mode)}, {f.user}.",
        fr=f"Le fichier de preuve doit être en 0644 et appartenir à root, "
           f"vu : {oct(f.mode)}, {f.user}.",
    )


def test_proof_file_content(host, kernel):
    lines = [line for line in host.file(RESULT_FILE).content_string.splitlines()
             if line.strip()]
    assert lines == _proof_lines(kernel), message(
        en=f"The proof file must hold exactly these 4 lines:\n"
           f"{chr(10).join(_proof_lines(kernel))}\nSeen:\n{chr(10).join(lines)}",
        fr=f"Le fichier de preuve doit contenir exactement ces 4 lignes :\n"
           f"{chr(10).join(_proof_lines(kernel))}\nVu :\n{chr(10).join(lines)}",
    )


def test_solution_from_scratch(host, kernel):
    """Rejoué sur un db1 sans facts.d et avec un cache vide, tout se refait.

    Les facts collectés au début du play ne contiennent pas encore les
    fichiers déposés pendant ce play : le playbook doit les relire avec
    ansible.builtin.setup après le dépôt.
    """
    host.run(f"sudo rm -rf {FACTS_DIR} {RESULT_FILE}")
    with (
        tempfile.TemporaryDirectory(prefix="cf-cache-") as cache_dir,
        pytest.MonkeyPatch.context() as mp,
    ):
        mp.setenv("ANSIBLE_CACHE_PLUGIN", "jsonfile")
        mp.setenv("ANSIBLE_CACHE_PLUGIN_CONNECTION", cache_dir)
        try:
            run_solution(__file__, "--flush-cache")
            error = None
        except RuntimeError as exc:
            error = str(exc)
    assert error is None, message(
        en="Replayed on a db1 without /etc/ansible/facts.d and with an EMPTY "
           "fact cache, the playbook fails. The facts gathered at the start "
           "of the play do not contain files dropped during that play: run "
           "ansible.builtin.setup after dropping them. On your machine it may "
           "have worked thanks to the repository's fact cache (2 hours).\n"
           f"{(error or '')[-1500:]}",
        fr="Rejoué sur un db1 sans /etc/ansible/facts.d et avec un cache de "
           "facts VIDE, le playbook échoue. Les facts collectés au début du "
           "play ne contiennent pas les fichiers déposés pendant ce play : "
           "relancez ansible.builtin.setup après le dépôt. Chez vous, il a pu "
           "marcher grâce au cache de facts du dépôt (2 heures).\n"
           f"{(error or '')[-1500:]}",
    )
    lines = [line for line in host.file(RESULT_FILE).content_string.splitlines()
             if line.strip()]
    assert lines == _proof_lines(kernel), message(
        en=f"Replayed from scratch, the proof file is wrong.\nSeen:\n"
           f"{chr(10).join(lines)}",
        fr=f"Rejoué à neuf, le fichier de preuve est faux.\nVu :\n"
           f"{chr(10).join(lines)}",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
