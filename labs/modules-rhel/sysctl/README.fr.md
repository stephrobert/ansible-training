# Lab 46 : le module `sysctl` (paramètres du noyau)

> **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo (cf.
> [README racine](../../../README.fr.md#installation) pour les détails).

## Rappel

[**Module sysctl Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-sysctl/)

Un paramètre du noyau (`vm.dirty_ratio`, `net.core.somaxconn`…) a deux vies :
sa **valeur active**, que le noyau utilise maintenant et que `sysctl -n` lit,
et la **ligne d'un fichier** de `/etc/sysctl.d/`, relue à chaque démarrage.
`ansible.posix.sysctl` gère les deux :

- il écrit la ligne `nom=valeur` dans le fichier désigné par `sysctl_file:`
  (`/etc/sysctl.conf` si vous ne dites rien) ;
- avec `reload: true`, **qui est le défaut**, il relit ce fichier avec
  `sysctl -p <fichier>` quand quelque chose a changé, ce qui rend la valeur
  active tout de suite.

Le module vient de la collection `ansible.posix`, installée depuis la racine du
dépôt par `ansible-galaxy collection install -r requirements.yml --no-deps`.

## Objectifs

À la fin de ce lab, vous saurez :

1. Poser un paramètre actif tout de suite **et** au prochain démarrage.
2. Ranger vos paramètres dans un fichier dédié de `/etc/sysctl.d/`.
3. Prévoir ce que fait `reload: false`, et ce qu'il ne fait pas.
4. Piloter plusieurs paramètres depuis une seule tâche.
5. Retrouver une faute de frappe dans un nom de paramètre.
6. Savoir ce que `state: absent` retire, et ce qu'il laisse.

## Préparation

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
ansible db1.lab -m ansible.builtin.ping
```

Tous les exercices écrivent dans `/etc/sysctl.d/50-cours.conf`, un fichier qui
ne sert qu'au cours. Le challenge utilise un autre fichier et d'autres
paramètres. Écrivez vos playbooks dans `labs/modules-rhel/sysctl/lab.yml`.

Pour lire une valeur active, une commande suffit :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -n vm.dirty_ratio"
```

## Exercice 1 : poser un paramètre dans un fichier dédié

`vm.dirty_ratio` fixe la part de mémoire que le noyau laisse se remplir de
données à écrire sur disque avant de forcer l'écriture. Lisez d'abord sa valeur
active sur db1.lab avec la commande ci-dessus.

Jouez ensuite ce playbook deux fois :

```yaml
---
- name: Paramètres du noyau pour le cours
  hosts: db1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Réduire vm.dirty_ratio
      ansible.posix.sysctl:
        name: vm.dirty_ratio
        value: "15"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

```bash
ansible-playbook labs/modules-rhel/sysctl/lab.yml
```

Vérifiez les deux vies du paramètre :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -n vm.dirty_ratio"
ansible db1.lab -b -m ansible.builtin.command -a "cat /etc/sysctl.d/50-cours.conf"
```

La tâche ne dit rien de `reload:`, et la valeur active vaut pourtant 15 :
`reload` vaut `true` par défaut. Le premier passage répond `changed`, le second
`ok`. L'option `value:` attend une chaîne : les guillemets évitent que YAML lise
un nombre.

## Exercice 2 : prévoir l'effet de `reload: false`

Ajoutez cette tâche au playbook. `kernel.dmesg_restrict: 1` réserve la lecture
des messages du noyau (`dmesg`) à root.

```yaml
    - name: Restreindre dmesg, sans recharger
      ansible.posix.sysctl:
        name: kernel.dmesg_restrict
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
        reload: false
```

Avant de lancer le playbook, notez ce que vont afficher
`sysctl -n kernel.dmesg_restrict` et le contenu du fichier. Lancez-le, puis
vérifiez avec les deux commandes de l'exercice 1.

<details><summary>Réponse</summary>

Le fichier contient `kernel.dmesg_restrict=1`, mais la valeur active reste `0`.
Avec `reload: false`, le module écrit le fichier et ne touche pas au noyau : la
restriction ne s'appliquera qu'au prochain démarrage.

</details>

Retirez maintenant la ligne `reload: false` et relancez. La tâche répond
`changed` alors que le fichier était déjà juste : le module compare aussi la
valeur active, et il recharge le fichier quand elle diffère. Le piège n'est donc
pas d'oublier `reload: true`, c'est d'écrire `reload: false`.

## Exercice 3 : plusieurs paramètres, une seule tâche

Complétez cette tâche pour poser deux paramètres réseau dans le même fichier :
`net.core.somaxconn` à `8192` (file d'attente des connexions en attente
d'acceptation) et `net.ipv4.tcp_fin_timeout` à `30` (secondes passées par une
connexion fermée dans l'état FIN-WAIT-2).

```yaml
    - name: Réglages réseau du cours
      ansible.posix.sysctl:
        name: ???
        value: ???
        sysctl_file: /etc/sysctl.d/50-cours.conf
      loop:
        - ???
        - ???
```

Jouez le playbook deux fois. Le second passage doit répondre `ok` sur les deux
éléments de la boucle. Vérifiez les deux valeurs actives, puis le fichier.

<details><summary>Une solution</summary>

```yaml
    - name: Réglages réseau du cours
      ansible.posix.sysctl:
        name: "{{ item.name }}"
        value: "{{ item.value }}"
        sysctl_file: /etc/sysctl.d/50-cours.conf
      loop:
        - { name: net.core.somaxconn, value: "8192" }
        - { name: net.ipv4.tcp_fin_timeout, value: "30" }
```

</details>

## Exercice 4 : la panne de la faute de frappe

Un collègue a ajouté cette tâche, qui doit journaliser les paquets aux adresses
impossibles. Ajoutez-la à votre playbook et lancez-le.

```yaml
    - name: Journaliser les paquets suspects
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martian
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

La tâche échoue. Lisez le message, puis regardez le contenu du fichier
`/etc/sysctl.d/50-cours.conf`. Trouvez la cause, puis remettez le fichier en
état.

<details><summary>Réponse</summary>

Le message se termine par
`sysctl: cannot stat /proc/sys/net/ipv4/conf/all/log_martian: No such file or directory` :
le paramètre s'appelle `log_martians`, avec un `s`. Le module a **déjà écrit**
la ligne fausse dans le fichier avant de le recharger, et elle y reste : tant
qu'elle est là, chaque rechargement de ce fichier échoue.

Pour réparer, retirez la ligne fausse, puis corrigez le nom :

```yaml
    - name: Retirer la ligne fausse
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martian
        state: absent
        sysctl_file: /etc/sysctl.d/50-cours.conf

    - name: Journaliser les paquets suspects
      ansible.posix.sysctl:
        name: net.ipv4.conf.all.log_martians
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

</details>

## Exercice 5 : ce que `state: absent` laisse derrière lui

Vous retirez `vm.dirty_ratio` du fichier :

```yaml
    - name: Retirer vm.dirty_ratio
      ansible.posix.sysctl:
        name: vm.dirty_ratio
        state: absent
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

Avant de lancer le playbook, notez la valeur active que vous attendez ensuite.
Lancez-le, puis lisez `sysctl -n vm.dirty_ratio`.

<details><summary>Réponse</summary>

La ligne a disparu du fichier, mais la valeur active vaut toujours `15`. Le
module recharge le fichier, qui ne dit plus rien de ce paramètre : le noyau
garde donc la valeur qu'il a. Elle reviendra à celle de la distribution au
prochain démarrage. Pour la rétablir tout de suite, il faut l'écrire :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -w vm.dirty_ratio=30"
```

</details>

## Exercice 6 : un paramètre qui porte le nom d'une interface

Certains paramètres contiennent le nom d'une interface réseau, par exemple
`net.ipv4.conf.eth0.log_martians`. Ce nom change d'une machine à l'autre
(`eth0`, `ens18`, `enp1s0`…). Le fait `ansible_facts['default_ipv4']['interface']`
donne celui de l'interface qui porte la route par défaut.

Écrivez un play séparé, avec `gather_facts: true`, qui pose
`log_martians` à `1` sur cette interface, dans le même fichier. Vérifiez avec
`sysctl -n` en remplaçant le nom par celui que vous lisez avec
`ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_default_ipv4"`.

<details><summary>Une solution</summary>

```yaml
- name: Paramètre lié à l'interface principale
  hosts: db1.lab
  become: true
  gather_facts: true
  tasks:
    - name: Journaliser les paquets suspects sur l'interface principale
      ansible.posix.sysctl:
        name: "net.ipv4.conf.{{ ansible_facts['default_ipv4']['interface'] }}.log_martians"
        value: "1"
        sysctl_file: /etc/sysctl.d/50-cours.conf
```

Sur db1.lab, l'interface s'appelle `eth0`.

</details>

## Nettoyage

Retirez le fichier du cours, puis rendez au noyau les valeurs de la
distribution : retirer le fichier ne les rétablit pas (exercice 5).

```bash
ansible db1.lab -b -m ansible.builtin.file -a "path=/etc/sysctl.d/50-cours.conf state=absent"
ansible db1.lab -b -m ansible.builtin.command -a "sysctl -w vm.dirty_ratio=30 kernel.dmesg_restrict=0 net.core.somaxconn=4096 net.ipv4.tcp_fin_timeout=60 net.ipv4.conf.all.log_martians=0 net.ipv4.conf.eth0.log_martians=0"
```

`dsoxlab clean modules-rhel-sysctl` fait la même chose.

## À retenir

- `ansible.posix.sysctl` écrit une ligne dans un fichier et, par défaut, la rend
  active tout de suite (`reload: true`).
- Un fichier dédié de `/etc/sysctl.d/` par usage plutôt que `/etc/sysctl.conf`.
- `reload: false` laisse la valeur active inchangée jusqu'au prochain démarrage.
- Une faute de frappe dans `name:` laisse une ligne fausse dans le fichier.
- `state: absent` retire la ligne, pas la valeur active.

## Questions de réflexion

1. Vous posez dix paramètres dans le même fichier. Que gagnez-vous à écrire
   `reload: false` sur les neuf premiers, et que risquez-vous si le playbook
   s'arrête avant le dixième ?
2. Le même paramètre figure dans `/etc/sysctl.d/10-app.conf` et dans
   `/etc/sysctl.d/90-securite.conf`. Lequel l'emporte au démarrage, sachant que
   les fichiers sont lus dans l'ordre alphabétique ?

## Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) pour la validation pytest+testinfra.

## Pour aller plus loin

- `sysctl_set: true` écrit aussi la valeur dans le noyau avec `sysctl -w`
  quand elle diffère, même avec `reload: false`.
- `ignoreerrors: true` fait ignorer les clés inconnues au rechargement.
- Le module `community.general.modprobe` charge un module du noyau
  (`br_netfilter`, `nf_conntrack`), dont certains paramètres `sysctl` dépendent.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/sysctl/lab.yml
ansible-lint --profile production labs/modules-rhel/sysctl/challenge/solution.yml
```

Si `ansible-lint` répond `Passed: 0 failure(s), 0 warning(s)`, le fichier
respecte les règles du profil choisi.
