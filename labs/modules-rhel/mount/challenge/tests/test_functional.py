"""Tests pytest+testinfra pour le challenge module mount.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

import pytest

from conftest import assert_idempotent, lab_host, message, reboot_and_wait

TARGET_HOST = "db1.lab"

IMAGE = "/opt/lab-disk.img"
POINT = "/mnt/lab-data"
DURCISSEMENT = ("noatime", "nodev", "nosuid")


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_image_file_exists(host):
    f = host.file(IMAGE)
    assert f.exists, message(
        en=f"{IMAGE} is missing. First step: create a 100 MB image, with dd "
           f"and creates: so the task stays idempotent.",
        fr=f"{IMAGE} est absent. Première étape : créer une image de 100 Mo, "
           f"avec dd et creates: pour que la tâche reste idempotente.",
    )
    assert f.is_file, message(
        en=f"{IMAGE} is not an ordinary file.",
        fr=f"{IMAGE} n'est pas un fichier ordinaire.",
    )
    # 100Mo = environ 104857600 bytes
    assert 90 * 1024 * 1024 < f.size < 110 * 1024 * 1024, message(
        en=f"{IMAGE} weighs {f.size // (1024 * 1024)} MB, expected about 100. "
           f"With dd, that is bs=1M count=100, or bs=1024 count=102400.",
        fr=f"{IMAGE} pèse {f.size // (1024 * 1024)} Mo, attendu environ 100. "
           f"Avec dd, c'est bs=1M count=100, ou bs=1024 count=102400.",
    )


def test_mountpoint_is_mounted(host):
    """/mnt/lab-data doit etre un point de montage actif."""
    mp = host.mount_point(POINT)
    assert mp.exists, message(
        en=f"{POINT} is not mounted. state: present only writes to fstab; it "
           f"is state: mounted that writes AND mounts right away.",
        fr=f"{POINT} n'est pas monté. state: present se contente d'écrire dans "
           f"fstab ; c'est state: mounted qui écrit ET monte tout de suite.",
    )
    assert mp.filesystem == "ext4", message(
        en=f"{POINT} carries a {mp.filesystem} filesystem, expected ext4. The "
           f"image has to be formatted before being mounted, with "
           f"community.general.filesystem.",
        fr=f"{POINT} porte un système de fichiers {mp.filesystem}, attendu "
           f"ext4. L'image doit être formatée avant d'être montée, avec "
           f"community.general.filesystem.",
    )


def _ligne_fstab(host):
    """La ligne de /etc/fstab dont le point de montage est POINT, découpée."""
    for ligne in host.file("/etc/fstab").content_string.splitlines():
        champs = ligne.split()
        if len(champs) >= 4 and not champs[0].startswith("#") and champs[1] == POINT:
            return champs
    return None


def test_fstab_contains_entry(host):
    champs = _ligne_fstab(host)
    assert champs is not None, message(
        en=f"/etc/fstab has no entry for {POINT}.",
        fr=f"/etc/fstab n'a aucune entrée pour {POINT}.",
    )
    assert champs[0] == IMAGE, message(
        en=f"The {POINT} entry mounts '{champs[0]}', expected {IMAGE}. Mount "
           f"the FILE, not a /dev/loopN: a loop association made by losetup "
           f"disappears at reboot, and that is exactly what this lab is about.",
        fr=f"L'entrée de {POINT} monte '{champs[0]}', attendu {IMAGE}. Monte "
           f"le FICHIER, pas un /dev/loopN : une association loop faite par "
           f"losetup disparaît au redémarrage, et c'est précisément le sujet "
           f"de ce lab.",
    )
    assert champs[2] == "ext4", message(
        en=f"The {POINT} entry states the '{champs[2]}' type, expected ext4. "
           f"The module's fstype: option writes it.",
        fr=f"L'entrée de {POINT} annonce le type '{champs[2]}', attendu ext4. "
           f"C'est l'option fstype: du module qui l'écrit.",
    )
    options = champs[3].split(",")
    for option in DURCISSEMENT:
        assert option in options, message(
            en=f"The {POINT} entry lacks the {option} option (seen: "
               f"'{champs[3]}'). All options go into a single opts:, "
               f"comma-separated.",
            fr=f"L'entrée de {POINT} n'a pas l'option {option} (vu : "
               f"'{champs[3]}'). Toutes les options vont dans un seul opts:, "
               f"séparées par des virgules.",
        )


def test_mount_options_active(host):
    """Verifier que les options sont actives (pas seulement dans fstab)."""
    cmd = host.run(f"findmnt -no OPTIONS {POINT}")
    assert cmd.rc == 0, message(
        en=f"findmnt does not find {POINT}: nothing is mounted there right "
           f"now, whatever fstab says.",
        fr=f"findmnt ne trouve pas {POINT} : rien n'y est monté à cet instant, "
           f"quoi qu'en dise fstab.",
    )
    for option in DURCISSEMENT:
        assert option in cmd.stdout, message(
            en=f"The {option} option is not active on the live mount (seen: "
               f"'{cmd.stdout.strip()}'). Written in fstab but missing here "
               f"means the filesystem was mounted before the entry, and never "
               f"remounted: state: mounted does both in the right order.",
            fr=f"L'option {option} n'est pas active sur le montage courant "
               f"(vu : '{cmd.stdout.strip()}'). Écrite dans fstab mais absente "
               f"ici, cela signale un système de fichiers monté avant "
               f"l'entrée, et jamais remonté : state: mounted fait les deux "
               f"dans le bon ordre.",
        )


@pytest.mark.slow
def test_loop_device_survit_vraiment_au_reboot():
    """Prouve la persistance en REDÉMARRANT db1, au lieu de lire /etc/fstab.

    C'est le cas le plus piégeux : un `losetup /dev/loop0 fichier` puis un
    montage de /dev/loop0 donne un runtime correct et ne survit PAS au reboot
    (l'association loop disparaît). La forme persistante inscrit le FICHIER
    dans fstab : au démarrage, mount lui associe un loop device tout seul, avec
    ou sans l'option `loop` (mesuré sur AlmaLinux 9.9, util-linux 2.37.4).
    Seul un reboot distingue les deux formes.

    Marqué `slow` (redémarrage ~90 s), désélectionnable avec `pytest -m 'not slow'`.
    """
    host = reboot_and_wait(TARGET_HOST)

    mp = host.mount_point(POINT)
    assert mp.exists, message(
        en=f"After reboot, {POINT} is NOT mounted again. A loop device mounted "
           f"through losetup + /dev/loopN does not survive: the loop "
           f"association is lost. Write the FILE itself in fstab: at boot, "
           f"mount attaches a loop device to it on its own.",
        fr=f"Après reboot, {POINT} n'est PAS remonté. Un loop device monté via "
           f"losetup + /dev/loopN ne survit pas : l'association loop est "
           f"perdue. Inscrivez le FICHIER lui-même dans fstab : au démarrage, "
           f"mount lui associe tout seul un loop device.",
    )
    options = host.check_output(f"findmnt -no OPTIONS {POINT}")
    for opt in DURCISSEMENT:
        assert opt in options, message(
            en=f"After reboot, the {opt} option is gone (seen: '{options}'). "
               f"The automatic remount replays fstab: an option missing here "
               f"was never written there.",
            fr=f"Après reboot, l'option {opt} a disparu (vu : '{options}'). Le "
               f"remontage automatique rejoue fstab : une option absente ici "
               f"n'y a jamais été écrite.",
        )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
