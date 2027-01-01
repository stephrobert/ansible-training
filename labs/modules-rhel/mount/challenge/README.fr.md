# Donner à l'application un volume dédié qui revient après un reboot

## La situation

L'application de **db1.lab** écrit ses données directement sur le système de
fichiers racine, et un log parti en vrille a déjà rempli le disque et arrêté le
système. Il lui faut son espace à elle, isolé, mais le disque physique n'arrivera
pas avant plusieurs semaines. Un fichier image monté comme un volume achète
l'isolation tout de suite, sans attendre le matériel. La vraie exigence est celle
que tout le monde oublie : un volume monté à la main disparaît au reboot suivant,
et l'application se remet à écrire sur la racine sans prévenir.

Votre mission :

1. Sur **db1.lab**, créer le **fichier image de 100 Mo** de façon qu'un second
   passage ne le recrée pas, puis le **formater en ext4**.
2. **Monter l'image et l'inscrire dans `/etc/fstab`** en une seule étape.
3. Durcir le volume : il ne doit porter **ni fichiers de périphérique ni
   binaires setuid**, et ne pas écrire la date d'accès à chaque lecture.
4. Prouver la persistance : le volume revient après un redémarrage.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-mount/

## Challenge : un volume image qui survit au redémarrage

### Énoncé

Écrivez `challenge/solution.yml`, qui amène **db1.lab** dans cet état :

1. `/opt/lab-disk.img` est un fichier d'environ 100 Mo qui porte un système de
   fichiers ext4.
2. Ce fichier est monté sur `/mnt/lab-data`. Dans `/etc/fstab`, la ligne de
   `/mnt/lab-data` désigne le fichier lui-même, avec le type ext4.
3. Sur ce volume, les fichiers de périphérique sont sans effet, les bits
   setuid sont ignorés, et la date d'accès n'est pas écrite à chaque lecture.
   Ces trois réglages sont actifs maintenant, et écrits dans la ligne fstab.
4. Après un redémarrage de db1, le volume est de nouveau monté, avec les mêmes
   réglages.
5. Un second passage du playbook répond `changed: 0`.

> 🎯 **Pas de squelette ici, volontairement.** Vous partez d'un fichier vide,
> comme à l'EX294. Le cours vous a montré le module `mount` sur un autre
> volume : ici, c'est à vous de trouver les options.

### Critères de réussite

- `findmnt /mnt/lab-data` montre le volume en ext4, avec ses trois réglages.
- La ligne `/mnt/lab-data` de `/etc/fstab` désigne `/opt/lab-disk.img`.
- Après un redémarrage, `findmnt` montre la même chose.
- Le second passage répond `changed: 0`.

### 🧩 Bloqué ?

```bash
dsoxlab hint modules-rhel-mount
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation automatisée

> ⏱️ **Un test redémarre db1** (environ 90 s). Il est marqué `slow`, et il est
> là volontairement : la persistance après redémarrage est le piège qui fait
> échouer les candidats RHCSA et RHCE, et lire le fichier de configuration
> n'en prouve rien. Le temps de vos essais, vous pouvez l'écarter :
>
> ```bash
> pytest -m 'not slow' labs/modules-rhel/mount/challenge/tests/
> ```
>
> Lancez la suite complète au moins une fois avant de considérer le
> challenge terminé.

```bash
pytest -v labs/modules-rhel/mount/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-rhel-mount
```
