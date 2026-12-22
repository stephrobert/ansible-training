"""Épreuve A1 : converger un serveur web par un playbook idempotent.

Un test par état attendu, et chacun lit l'état des machines, jamais le
playbook. Les tests qui REJOUENT le playbook vérifient d'abord que le parc est
servi : sans ce garde-fou, ils rejoueraient la solution de référence sur un
parc vierge et passeraient au vert à l'état de départ.

Les quatre premiers tests lisent l'état, et un travail fait à la main les
passerait. Les quatre suivants prouvent que c'est le PLAYBOOK qui produit cet
état : il répare une dérive, il lit la liste de comptes qu'on lui donne, il ne
change rien au second passage, et il ne vise que le groupe webservers.
"""

import re
import shlex
import subprocess
from pathlib import Path

from conftest import (
    REPO_ROOT,
    _find_lab_root,
    _inventory_args,
    _lab_key,
    lab_host,
    lab_playbook,
    message,
)

WEBSERVERS = ["web1.lab", "web2.lab"]
HORS_GROUPE = "db1.lab"
CONTROL_NODE = "control-node.lab"
PAGE = "/usr/share/nginx/html/index.html"

# Le fichier de variables fourni : deux comptes actifs, un désactivé.
COMPTES_ACTIFS = ["noemie", "bastien"]
COMPTE_DESACTIVE = "karim"

# La liste de remplacement passée par -e : deux comptes que le fichier fourni
# ne connaît pas. setup.yaml et cleanup.yaml les retirent aussi.
VARIANTE_ACTIF = "lucie"
VARIANTE_DESACTIVE = "theo"

_LAB_ROOT = _find_lab_root(Path(__file__))
_RECAP = re.compile(
    r"^(\S+)\s*:\s*ok=(\d+)\s+changed=(\d+)\s+unreachable=(\d+)\s+failed=(\d+)"
)


def _nginx_sert(host_name):
    """Vrai si nginx tourne sur l'hôte : l'état minimal avant tout rejeu."""
    return lab_host(host_name).service("nginx").is_running


def _exiger_parc_servi():
    """Garde-fou des tests qui rejouent le playbook."""
    absents = [h for h in WEBSERVERS if not _nginx_sert(h)]
    assert not absents, message(
        en=f"nginx is not running on {', '.join(absents)}: converge the "
        "webservers first, this check replays your playbook afterwards.",
        fr=f"nginx ne tourne pas sur {', '.join(absents)} : convergez d'abord "
        "le groupe webservers, ce contrôle rejoue ensuite votre playbook.",
    )


def _jouer(*args):
    """Joue le playbook livré avec l'inventaire livré, plus `args`.

    Rend la sortie et le PLAY RECAP lu hôte par hôte.
    """
    playbook, vault_args = lab_playbook(__file__)
    lab_name = _lab_key(_LAB_ROOT)
    cmd = [
        "ansible-playbook", *vault_args, str(playbook.relative_to(REPO_ROOT)),
        *_inventory_args(lab_name, _LAB_ROOT), *args,
    ]
    res = subprocess.run(
        cmd, cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        timeout=900, stdin=subprocess.DEVNULL,
    )
    recap = {}
    for line in res.stdout.splitlines():
        m = _RECAP.match(line.strip())
        if m:
            recap[m.group(1)] = {
                "ok": int(m.group(2)),
                "changed": int(m.group(3)),
                "unreachable": int(m.group(4)),
                "failed": int(m.group(5)),
            }
    return res.stdout, recap


def _exiger_les_deux_serveurs(sortie, recap):
    """web1 et web2 sont allés au bout du play, sans erreur."""
    for host_name in WEBSERVERS:
        etat = recap.get(host_name)
        assert etat and etat["failed"] == 0 and etat["unreachable"] == 0, message(
            en=f"{host_name} did not finish the play: {etat}.\n" + sortie[-1500:],
            fr=f"{host_name} n'est pas allé au bout du play : {etat}.\n"
            + sortie[-1500:],
        )


def _comptes_presents(host_name, noms):
    host = lab_host(host_name)
    return [nom for nom in noms if host.run(f"getent passwd {nom}").rc == 0]


def test_nginx_installe_actif_et_active():
    """P01 : nginx installé, démarré, et lancé au démarrage."""
    for host_name in WEBSERVERS:
        host = lab_host(host_name)
        assert host.package("nginx").is_installed, message(
            en=f"nginx is not installed on {host_name}.",
            fr=f"nginx n'est pas installé sur {host_name}.",
        )
        service = host.service("nginx")
        assert service.is_running, message(
            en=f"nginx is installed but not running on {host_name}.",
            fr=f"nginx est installé mais ne tourne pas sur {host_name}.",
        )
        assert service.is_enabled, message(
            en=f"nginx runs on {host_name} but will not start at boot.",
            fr=f"nginx tourne sur {host_name} mais ne démarrera pas au boot.",
        )


def test_http_ouvert_runtime_et_permanent():
    """P02 : le service http est ouvert en cours ET en permanent."""
    for host_name in WEBSERVERS:
        host = lab_host(host_name)
        assert host.run("firewall-cmd --query-service=http").rc == 0, message(
            en=f"http is not open in the running firewall of {host_name}.",
            fr=f"http n'est pas ouvert dans le pare-feu en cours de {host_name}.",
        )
        permanent = host.run("firewall-cmd --permanent --query-service=http")
        assert permanent.rc == 0, message(
            en=f"http is open on {host_name} but not permanently: it closes "
            "at the next reload.",
            fr=f"http est ouvert sur {host_name} mais pas en permanent : il se "
            "referme au prochain rechargement.",
        )


def test_page_servie_porte_le_nom_d_hote():
    """P03 : la page reçue depuis le control node nomme la machine qui répond."""
    control = lab_host(CONTROL_NODE)
    for host_name in WEBSERVERS:
        court = host_name.split(".")[0]
        autre = next(h for h in WEBSERVERS if h != host_name).split(".")[0]
        reponse = control.run(f"curl -s --max-time 10 http://{host_name}/")
        assert reponse.rc == 0, message(
            en=f"No HTTP answer from {host_name} seen from {CONTROL_NODE} "
            f"(curl rc={reponse.rc}).",
            fr=f"Aucune réponse HTTP de {host_name} vue depuis {CONTROL_NODE} "
            f"(curl rc={reponse.rc}).",
        )
        page = reponse.stdout
        assert re.search(rf"\b{court}\b", page), message(
            en=f"The page served by {host_name} does not contain its host "
            f"name ({court}).",
            fr=f"La page servie par {host_name} ne contient pas son nom "
            f"d'hôte ({court}).",
        )
        assert not re.search(rf"\b{autre}\b", page), message(
            en=f"The page served by {host_name} also names {autre}: each "
            "machine must serve its own name.",
            fr=f"La page servie par {host_name} nomme aussi {autre} : chaque "
            "machine doit servir son propre nom.",
        )


def test_comptes_actifs_seulement():
    """P04 : les comptes actifs existent, le compte désactivé n'existe pas."""
    for host_name in WEBSERVERS:
        manquants = sorted(
            set(COMPTES_ACTIFS) - set(_comptes_presents(host_name, COMPTES_ACTIFS))
        )
        assert not manquants, message(
            en=f"Active accounts missing on {host_name}: "
            f"{', '.join(manquants)}.",
            fr=f"Comptes actifs absents sur {host_name} : "
            f"{', '.join(manquants)}.",
        )
        assert not _comptes_presents(host_name, [COMPTE_DESACTIVE]), message(
            en=f"{COMPTE_DESACTIVE} is disabled in the variables file but "
            f"exists on {host_name}.",
            fr=f"{COMPTE_DESACTIVE} est désactivé dans le fichier de variables "
            f"mais existe sur {host_name}.",
        )


def test_le_playbook_repare_une_derive():
    """P05 : l'état défait à la main revient quand on rejoue le playbook."""
    _exiger_parc_servi()
    web1, web2 = (lab_host(h) for h in WEBSERVERS)
    page_avant = web1.run(f"cat {PAGE}").stdout
    # La dérive : nginx arrêté et désactivé sur web1, sa page retirée, et http
    # fermé sur web2, en cours comme en permanent.
    web1.run("systemctl disable --now nginx")
    web1.run(f"rm -f {PAGE}")
    web2.run("firewall-cmd --permanent --remove-service=http")
    web2.run("firewall-cmd --remove-service=http")
    try:
        sortie, recap = _jouer()
        _exiger_les_deux_serveurs(sortie, recap)

        service = web1.service("nginx")
        assert service.is_running and service.is_enabled, message(
            en="nginx was stopped and disabled on web1.lab, and your playbook "
            "did not bring it back.",
            fr="nginx a été arrêté et désactivé sur web1.lab, et votre playbook "
            "ne l'a pas rétabli.",
        )
        page = lab_host(CONTROL_NODE).run("curl -s --max-time 10 http://web1.lab/")
        assert re.search(r"\bweb1\b", page.stdout), message(
            en="The page of web1.lab was removed, and your playbook did not put "
            "it back.",
            fr="La page de web1.lab a été retirée, et votre playbook ne l'a pas "
            "remise.",
        )
        ouvert = web2.run("firewall-cmd --query-service=http").rc == 0
        permanent = web2.run("firewall-cmd --permanent --query-service=http").rc == 0
        assert ouvert and permanent, message(
            en="http was closed on web2.lab, and your playbook did not open it "
            "again, now and permanently.",
            fr="http a été fermé sur web2.lab, et votre playbook ne l'a pas "
            "rouvert, en cours et en permanent.",
        )
    finally:
        # Remettre ce que ce test a défait, que le playbook l'ait réparé ou
        # non : sans cela, un échec ici ferait échouer les tests suivants.
        web1.run("systemctl enable --now nginx")
        if web1.run(f"test -s {PAGE}").rc != 0:
            web1.run(f"printf %s {shlex.quote(page_avant)} > {PAGE}")
        web2.run("firewall-cmd --permanent --add-service=http")
        web2.run("firewall-cmd --add-service=http")


def test_le_playbook_lit_la_liste_de_comptes(tmp_path):
    """P06 : avec une autre liste `comptes`, le playbook suit cette liste."""
    _exiger_parc_servi()
    variante = tmp_path / "variante.yml"
    variante.write_text(
        "comptes:\n"
        f"  - nom: {VARIANTE_ACTIF}\n"
        "    commentaire: Support web\n"
        "    desactive: false\n"
        f"  - nom: {VARIANTE_DESACTIVE}\n"
        "    commentaire: Stagiaire parti\n"
        "    desactive: true\n",
        encoding="utf-8",
    )
    sortie, recap = _jouer("-e", f"@{variante}")
    _exiger_les_deux_serveurs(sortie, recap)
    for host_name in WEBSERVERS:
        assert _comptes_presents(host_name, [VARIANTE_ACTIF]), message(
            en=f"Run with another `comptes` list, your playbook did not create "
            f"its active account on {host_name}: does it read the `comptes` "
            "variable, or names written by hand?",
            fr=f"Rejoué avec une autre liste `comptes`, votre playbook n'a pas "
            f"créé son compte actif sur {host_name} : lit-il la variable "
            "`comptes`, ou des noms écrits à la main ?",
        )
        assert not _comptes_presents(host_name, [VARIANTE_DESACTIVE]), message(
            en=f"Run with another `comptes` list, your playbook created its "
            f"disabled account on {host_name}.",
            fr=f"Rejoué avec une autre liste `comptes`, votre playbook a créé "
            f"son compte désactivé sur {host_name}.",
        )


def test_second_passage_sans_changement():
    """P07 : rejoué sur un parc convergé, le playbook ne change rien."""
    _exiger_parc_servi()
    sortie, recap = _jouer()
    _exiger_les_deux_serveurs(sortie, recap)
    modifies = {h: s["changed"] for h, s in recap.items() if s["changed"] > 0}
    assert not modifies, message(
        en="A second run still changes something: "
        f"{', '.join(f'{h} changed={c}' for h, c in modifies.items())}.",
        fr="Un second passage modifie encore l'état : "
        f"{', '.join(f'{h} changed={c}' for h, c in modifies.items())}.",
    )


def test_seul_le_groupe_webservers_est_vise(tmp_path):
    """P08 : un hôte injoignable du groupe ne bloque rien, db1 n'est pas visé."""
    _exiger_parc_servi()
    # 192.0.2.10 appartient à TEST-NET-1 (RFC 5737) : aucune machine n'y répond.
    fantome = tmp_path / "fantome.yml"
    fantome.write_text(
        "all:\n"
        "  children:\n"
        "    webservers:\n"
        "      hosts:\n"
        "        fantome.lab:\n"
        "          ansible_host: 192.0.2.10\n"
        "          ansible_ssh_common_args: >-\n"
        "            -o ConnectTimeout=5 -o StrictHostKeyChecking=no\n"
        "            -o UserKnownHostsFile=/dev/null\n",
        encoding="utf-8",
    )
    sortie, recap = _jouer("-i", str(fantome))
    assert recap.get("fantome.lab", {}).get("unreachable", 0) >= 1, message(
        en="The unreachable host was not tried: does your playbook target the "
        "webservers group?\n" + sortie[-1500:],
        fr="L'hôte injoignable n'a pas été tenté : votre playbook vise-t-il le "
        "groupe webservers ?\n" + sortie[-1500:],
    )
    _exiger_les_deux_serveurs(sortie, recap)
    assert HORS_GROUPE not in recap, message(
        en=f"Your playbook also ran on {HORS_GROUPE}, which is not in the "
        "webservers group.",
        fr=f"Votre playbook a aussi tourné sur {HORS_GROUPE}, qui n'est pas "
        "dans le groupe webservers.",
    )
    for host_name in WEBSERVERS:
        assert _nginx_sert(host_name), message(
            en=f"nginx no longer runs on {host_name} after this run.",
            fr=f"nginx ne tourne plus sur {host_name} après ce passage.",
        )
