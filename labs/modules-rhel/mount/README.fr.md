# Lab : le module `mount` (fstab et montages)

> **Lab autonome.** Pré-requis : `ansible-galaxy collection install -r requirements.yml --no-deps`
> (depuis la racine du dépôt). Le disque secondaire **`/dev/vdb`** (5 GiB) de
> **db1.lab** est provisionné par l'infra du lab.

## Rappel

[**Module mount Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-mount/)

`ansible.posix.mount` gère deux choses à la fois : la ligne d'un point de
montage dans `/etc/fstab`, et le montage réel, celui que montre `findmnt`.
L'option `state:` décide lesquelles des deux la tâche touche. Les options
principales sont `path:` (le point de montage), `src:` (le périphérique ou le
fichier), `fstype:` (`xfs`, `ext4`…), `opts:` (les options de montage) et
`state:`.

## Objectifs

À la fin de ce lab, vous saurez :

1. Dire ce que font `present`, `mounted`, `unmounted` et `absent` sur fstab et
   sur le montage réel.
2. Désigner un volume par son UUID.
3. Changer les options d'un volume monté, et savoir quand le changement
   s'applique.
4. Diagnostiquer un volume occupé qui refuse de se démonter.
5. Repérer et retirer une ligne fstab qui bloquerait le démarrage suivant.

## Préparation

`dsoxlab run modules-rhel-mount` joue le `setup.yaml` du lab. Il formate
`/dev/vdb` en xfs et retire de `/etc/fstab` les lignes d'un passage précédent.
Vérifiez :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "lsblk -f /dev/vdb"
```

Écrivez vos playbooks dans `labs/modules-rhel/mount/lab.yml`. Trois commandes
reviennent dans tous les exercices : elles lisent la ligne fstab, le montage
réel et le dossier.

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep archives /etc/fstab"
ansible db1.lab -b -m ansible.builtin.command -a "findmnt /srv/archives"
ansible db1.lab -b -m ansible.builtin.command -a "ls -ld /srv/archives"
```

Une commande qui ne trouve rien répond `FAILED` avec `rc=1` ou `rc=2` : c'est
une réponse, pas une panne.

## Exercice 1 : écrire dans fstab sans monter

```yaml
---
- name: Monter le disque des archives
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Volume des archives
      ansible.posix.mount:
        path: /srv/archives
        src: /dev/vdb
        fstype: xfs
        state: present
```

Avant de jouer le playbook, notez ce que répondront les trois commandes de la
préparation. Jouez-le, puis vérifiez.

<details><summary>Réponse</summary>

La ligne `/dev/vdb /srv/archives xfs defaults 0 0` est dans fstab. Sans
`opts:`, le module écrit `defaults`. Rien n'est monté, et le dossier
`/srv/archives` n'existe pas : `present` ne touche qu'à fstab.

</details>

## Exercice 2 : monter

Remplacez `present` par `mounted`. Notez ce qui changera pour les trois
commandes, puis jouez le playbook deux fois.

<details><summary>Réponse</summary>

Le premier passage répond `changed`. Le module crée le dossier `/srv/archives`
et monte le volume : `findmnt` affiche `/dev/vdb` en `xfs`. La ligne fstab ne
change pas. Le second passage répond `ok`.

</details>

## Exercice 3 : désigner le volume par son UUID

Un nom comme `/dev/vdb` dépend de l'ordre dans lequel le noyau découvre les
disques : ajoutez un disque, et il peut désigner un autre volume au démarrage
suivant. L'UUID, lui, est écrit dans le système de fichiers. Lisez-le :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "blkid /dev/vdb"
```

Remplacez `src: /dev/vdb` par `src: UUID=` suivi de la valeur lue. Avant de
jouer le playbook, notez combien de lignes `/srv/archives` fstab contiendra,
puis vérifiez.

<details><summary>Réponse</summary>

Une seule. La tâche répond `changed` : le module remplace la ligne de
`/srv/archives` au lieu d'en ajouter une. Il reconnaît une ligne par son point
de montage, pas par sa source. Le volume reste monté, et `findmnt` affiche
toujours `/dev/vdb`, le nom que l'UUID désigne.

Attention : si `src:` désignait cette fois un autre volume, le module
réécrirait la ligne sans démonter l'ancien. `findmnt` montrerait encore l'ancien
volume jusqu'au démarrage suivant.

</details>

## Exercice 4 : ajouter une option à un volume monté

Ajoutez `opts: defaults,noatime` à la tâche. `noatime` évite d'écrire la date
de dernier accès à chaque lecture. L'option sera-t-elle active tout de suite,
ou seulement au démarrage suivant ? Jouez le playbook, puis lisez les options
actives :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "findmnt -no OPTIONS /srv/archives"
```

<details><summary>Réponse</summary>

Tout de suite. Avec `mounted`, quand la ligne fstab change, le module remonte
le volume avec les nouvelles options : `findmnt` affiche `noatime` à la place
de `relatime`. Il le fait sans démonter, donc sans déranger les fichiers
ouverts sur le volume.

</details>

Retirez maintenant `noatime` (`opts: defaults`) et jouez le playbook. Lisez de
nouveau les options actives.

<details><summary>Réponse</summary>

La tâche répond `changed` et la ligne fstab ne porte plus que `defaults`. Mais
`findmnt` affiche toujours `noatime`. Remonter avec `defaults` n'annule pas une
option déjà active : le volume ne retrouvera `relatime` qu'à un vrai montage,
après un démontage ou au démarrage suivant. L'exercice 5 le fait.

</details>

## Exercice 5 : démonter sans toucher à fstab

Passez la tâche à `state: unmounted`. Notez ce que répondront les trois
commandes, puis jouez le playbook.

<details><summary>Réponse</summary>

Le volume n'est plus monté, mais sa ligne fstab est toujours là, et le dossier
aussi. `unmounted` ne touche qu'au montage réel : au démarrage suivant, le
volume reviendrait.

</details>

Repassez la tâche à `state: mounted` et jouez-la. Lisez les options actives :
elles viennent de la ligne fstab, et `noatime` a disparu.

## Exercice 6 : un volume occupé

Un programme travaille dans `/srv/archives`. Cette commande le simule : elle
lance, en arrière-plan sur db1, un `sleep` de dix minutes dont le dossier de
travail est `/srv/archives`.

```bash
ansible db1.lab -b -B 600 -P 0 -m ansible.builtin.command -a "chdir=/srv/archives sleep 600"
```

Passez la tâche à `state: absent`. Jouez le playbook une fois, puis une
deuxième fois. Après chaque passage, lancez les trois commandes.

<details><summary>Réponse</summary>

Le premier passage échoue : `umount` répond `target is busy`. Pourtant, la
ligne fstab a disparu : le module l'a retirée avant de tenter le démontage. Le
volume, lui, est toujours monté.

Le deuxième passage répond `ok`, et le volume est encore monté. Pour le module,
l'état `absent` se lit dans fstab, et la ligne n'y est plus. Un `ok` ne prouve
donc pas que le volume est démonté : seul `findmnt` le dit.

</details>

Trouvez qui occupe le volume :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "fuser -vm /srv/archives"
```

`fuser` écrit les numéros des processus d'un côté et leurs noms de l'autre :
Ansible affiche d'abord les numéros, sur la ligne qui commence par `kernel`,
puis le tableau des noms. Vous y trouvez deux processus : le `sleep`, et le
programme Python d'Ansible qui le surveille. Arrêtez les deux avec
`ansible.builtin.command` et `kill`, suivi des numéros lus. Passez enfin la
tâche à `state: unmounted` et jouez-la : le démontage passe.

> N'utilisez jamais `fuser -km` sur un dossier qui n'est pas monté : il viserait
> alors le système de fichiers racine, et tuerait tous les processus de la
> machine.

## Exercice 7 : une ligne qui bloquerait le démarrage

> ⚠️ **Ne redémarrez pas db1 pendant cet exercice.** La ligne que vous allez
> écrire pointe vers un disque absent. Sans l'option `nofail`, elle enverrait
> db1 en mode secours au prochain démarrage.

Ajoutez cette tâche au playbook. Le disque `/dev/vdz` n'existe pas sur db1.

```yaml
    - name: Volume d'un disque pas encore livré
      ansible.posix.mount:
        path: /srv/perdu
        src: /dev/vdz1
        fstype: xfs
        state: present
```

Jouez le playbook. Passez ensuite cette tâche à `state: mounted` et
jouez-le de nouveau. Notez, pour chaque passage, la réponse de la tâche et le
contenu de la ligne `/srv/perdu` dans fstab. Regardez aussi si le dossier
`/srv/perdu` existe.

<details><summary>Réponse</summary>

Avec `present`, la tâche répond `changed`, sans erreur : le module écrit la
ligne sans vérifier que le disque existe. Avec `mounted`, la tâche échoue :
`special device /dev/vdz1 does not exist`. La ligne reste dans fstab. Le
dossier `/srv/perdu` n'existe pas : le module s'est arrêté avant de le créer.

</details>

Au démarrage, systemd attend chaque volume de fstab pendant 90 secondes. Si l'un
d'eux ne vient pas et que sa ligne ne porte pas l'option `nofail`, la machine
s'arrête en mode secours (`emergency mode`) : les services ne démarrent pas, et
il faut une console pour la réparer. Avec `nofail`, le démarrage continue sans
attendre ce volume. systemd le cherche encore 90 secondes en arrière-plan, puis
abandonne.

Cette commande repère la ligne avant qu'un redémarrage ne le fasse :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "findmnt --verify"
```

Elle signale `/srv/perdu` avec `[E] unreachable on boot required target` et
`[W] unreachable source: /dev/vdz1`, et répond `FAILED`. L'erreur `[E]` vient
du dossier absent. Si `/srv/perdu` existait, il ne resterait que les
avertissements `[W]`, et la commande répondrait sans erreur. Lisez donc sa
sortie, pas seulement son code de retour. Passez la tâche de `/srv/perdu` à
`state: absent`, jouez le playbook, puis relancez `findmnt --verify` : la ligne
a disparu, et avec elle l'erreur et les avertissements.

## Nettoyage

```bash
dsoxlab clean modules-rhel-mount
```

Le nettoyage démonte les volumes du lab, retire leurs lignes de `/etc/fstab` et
efface `/dev/vdb`.

## À retenir

- `present` écrit la ligne fstab, `mounted` l'écrit et monte, `unmounted`
  démonte sans toucher à fstab, `absent` démonte et retire la ligne.
- Le module reconnaît une ligne par son point de montage (`path:`). Changer
  `src:` réécrit la ligne, sans démonter l'ancien volume.
- Avec `mounted`, une option ajoutée s'applique tout de suite. Une option
  retirée reste active jusqu'au prochain vrai montage.
- `absent` sur un volume occupé échoue, mais retire quand même la ligne. Le
  passage suivant répond `ok` : vérifiez avec `findmnt`.
- `present` accepte un disque qui n'existe pas. Sans `nofail`, cette ligne
  envoie la machine en mode secours au démarrage suivant. `findmnt --verify` la
  repère avant : lisez sa sortie, pas seulement son code de retour.

## Questions de réflexion

1. Vous préparez le fstab d'un serveur avant que son disque de données ne soit
   branché. Quel `state:` et quelle option choisissez-vous, et pourquoi ?
2. Pourquoi un `ok` de `state: absent` ne suffit-il pas à prouver qu'un volume
   est démonté ?

## Challenge final

```bash
dsoxlab challenge modules-rhel-mount
```

Remettez d'abord db1 en état de départ :

```bash
dsoxlab reset modules-rhel-mount
```

Le challenge demande d'écrire `challenge/solution.yml` à partir d'un fichier
vide. Validation :

```bash
dsoxlab check modules-rhel-mount
```

## Pour aller plus loin

- `state: ephemeral` monte sans jamais écrire dans fstab : le montage
  disparaît au démarrage suivant.
- `state: remounted` remonte un volume avec les options de `opts:`, sans
  toucher à fstab. Il répond `changed` à chaque passage.
- `backup: true` garde une copie datée de `/etc/fstab` avant chaque
  modification.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/mount/lab.yml
ansible-lint --profile production labs/modules-rhel/mount/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
