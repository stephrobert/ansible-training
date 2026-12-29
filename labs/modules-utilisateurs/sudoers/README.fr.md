# Module `sudoers:` (gérer les droits sudo)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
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

## 🧠 Rappel

🔗 [**Module sudoers Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/utilisateurs/module-sudoers/)

`community.general.sudoers:` écrit une règle par fichier dans
`/etc/sudoers.d/`, et la fait contrôler par `visudo -cf` avant de la poser.
C'est le module de référence pour gérer les droits sudo de façon idempotente.
Il est plus sûr qu'un `lineinfile:` sur `/etc/sudoers` : une ligne mal formée
n'y est pas refusée, elle part sur le disque.

Ce module appartient à la collection **`community.general`** — sur Ansible Core
2.20, il faut `ansible-galaxy collection install -r requirements.yml --no-deps` (depuis la racine du dépôt).

Options principales : **`name:`** (nom du fichier dans `/etc/sudoers.d/`),
**`user:`** ou **`group:`**, **`commands:`**, **`nopassword:`**, **`state:`**,
**`runas:`**, **`validation:`** (par défaut `detect`, qui appelle `visudo -cf`
quand `visudo` est présent).

> ⚠️ **Important sur `nopassword:`** : le défaut est **`true`** (sudo sans
> mot de passe), et ce depuis la création du module. Pour exiger un mot de
> passe, écrivez **explicitement** `nopassword: false`. Sans cette ligne, la
> règle porte `NOPASSWD:`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Créer** une règle sudo simple via le module `sudoers:`.
2. **Limiter** l'accès à des **commandes précises** (principe de moindre
   privilège).
3. **Exiger** un mot de passe avec `nopassword: false`, puisque le défaut du
   module est `true` (sans mot de passe).
4. **Gérer** des règles **sur un groupe** plutôt qu'un user individuel.
5. **Pourquoi** ne **jamais** modifier `/etc/sudoers` directement.

## 🔧 Préparation

Les exercices travaillent sur trois comptes et un groupe propres au cours :
`carole`, `david`, `appli` et `support`. Créez-les sur db1.lab :

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
ansible db1.lab -b -m ansible.builtin.user -a "name=carole"
ansible db1.lab -b -m ansible.builtin.user -a "name=david"
ansible db1.lab -b -m ansible.builtin.user -a "name=appli"
ansible db1.lab -b -m ansible.builtin.group -a "name=support"
```

Tous les exercices ajoutent leurs tâches dans un même fichier,
`labs/modules-utilisateurs/sudoers/lab.yml`. Créez-le avec ce play vide :

```yaml
---
- name: Cours sudoers
  hosts: db1.lab
  become: true
  tasks:
```

Après chaque ajout, relancez le play :

```bash
ansible-playbook labs/modules-utilisateurs/sudoers/lab.yml
```

## 📚 Exercice 1 — Pourquoi pas `lineinfile:` sur `/etc/sudoers`

```yaml
# ❌ DANGEREUX
- ansible.builtin.lineinfile:
    path: /etc/sudoers
    line: "alice ALL=(ALL) NOPASSWD:ALL"
```

🔍 **Risques** :

- Si la ligne est **mal formée** (faute de frappe, syntaxe inconnue de sudo),
  rien ne la refuse : `lineinfile:` l'écrit telle quelle.
- Depuis sudo 1.9.3, `sudo` ignore la ligne fautive et affiche l'erreur de
  syntaxe à **chaque** appel, pour tous les utilisateurs. Les autres règles
  s'appliquent toujours. Avant 1.9.3, `sudo` refusait de fonctionner tant que
  le fichier contenait une erreur.
- Si la faute touche la ligne de `root` ou celle du compte qui administre la
  machine, ce compte **perd** `sudo`. Il faut alors un autre accès root (console,
  `su`) pour réparer.

**Avec le module `sudoers:`**, la validation `visudo -cf` est jouée **par
défaut** : un fichier invalide n'est pas déposé. L'exercice 8 montre ce qui se
passe quand on la désactive.

## 📚 Exercice 2 — Une règle complète, avec mot de passe

Ajoutez à `lab.yml` une tâche `community.general.sudoers` qui donne à
**carole** toutes les commandes, **avec** mot de passe. Le fichier s'appelle
`cours-carole`.

Relancez le play, puis lisez le fichier posé :

```bash
ansible db1.lab -b -a "cat /etc/sudoers.d/cours-carole"
ansible db1.lab -b -a "stat -c '%U %G %a' /etc/sudoers.d/cours-carole"
```

<details><summary>Réponse</summary>

```yaml
    - name: Sudo complet pour carole, avec mot de passe
      community.general.sudoers:
        name: cours-carole
        user: carole
        commands: ALL
        nopassword: false
        state: present
```

Le fichier contient :

```text
carole ALL= ALL
```

Et il appartient à `root:root`, en mode `440`.

</details>

🔍 **Observation** : sans la ligne `nopassword: false`, le fichier contiendrait
`carole ALL=NOPASSWD: ALL`. Le défaut du module est `true`.

Le module a :

- **Validé** la syntaxe via `visudo -cf` avant le dépôt.
- **Posé les bonnes permissions** : `0440` (lecture seule, pour `root` et le
  groupe `root`). Dans un autre mode, `visudo -c` signale `bad permissions,
  should be mode 0440`, mais la règle s'applique encore. Si tout le monde peut
  écrire le fichier (`0666`), sudo le refuse : `is world writable`. Même refus
  si le fichier n'appartient pas à root.

## 📚 Exercice 3 — Sudo sans mot de passe (`nopassword: true`)

Ajoutez une tâche qui donne à **david** toutes les commandes, **sans** mot de
passe, dans le fichier `cours-david-nopass`. Relancez, puis lisez le fichier.

<details><summary>Réponse</summary>

```yaml
    - name: Sudo sans mot de passe pour david
      community.general.sudoers:
        name: cours-david-nopass
        user: david
        commands: ALL
        nopassword: true
        state: present
```

```text
david ALL=NOPASSWD: ALL
```

</details>

**`NOPASSWD:`** = sudo sans demande de mot de passe.

**Cas légitimes** :

- **Compte ansible** sur un managed node (`NOPASSWD:ALL` pour tous les modules).
- Compte de **CI/CD** qui doit lancer des commandes sans interaction.

**Cas dangereux** : **utilisateurs humains**. Un attaquant qui prend le compte
a `root` immédiatement. À éviter sauf raison technique précise.

## 📚 Exercice 4 — Limiter les commandes (moindre privilège)

carole doit pouvoir **redémarrer** et **démarrer** le service `chronyd`, sans
mot de passe, et rien d'autre. Ajoutez la tâche, dans le fichier
`cours-carole-chronyd`. Les commandes s'écrivent avec leur chemin absolu.

Relancez, puis demandez à sudo ce que carole a le droit de lancer :

```bash
ansible db1.lab -b -a "sudo -l -U carole"
```

<details><summary>Réponse</summary>

```yaml
    - name: Autoriser carole a redemarrer et demarrer chronyd
      community.general.sudoers:
        name: cours-carole-chronyd
        user: carole
        commands:
          - /usr/bin/systemctl restart chronyd
          - /usr/bin/systemctl start chronyd
        nopassword: true
        state: present
```

La liste de `sudo -l` contient, en plus de la règle de l'exercice 2 :

```text
    (root) NOPASSWD: /usr/bin/systemctl restart chronyd, /usr/bin/systemctl start chronyd
```

</details>

🔍 **Observation** : sans mot de passe, carole ne peut lancer que ces deux
commandes. Pour `sudo -n systemctl restart sshd`, sudo répond `a password is
required` : cette commande ne relève que de la règle de l'exercice 2, qui
demande le mot de passe.

`systemctl status chronyd` n'a pas sa place dans la règle : carole le lance
déjà sans sudo. L'ajouter élargit la règle sans rien lui donner.

**Pattern moindre privilège** : combiner avec un user dédié et des clés SSH
restreintes (module `authorized_key:`) : un développeur peut **uniquement**
redémarrer son service, sans accès root complet.

## 📚 Exercice 5 — Règles sur un **groupe** plutôt qu'un user

Tous les membres du groupe **support** doivent avoir toutes les commandes,
**avec** mot de passe. Ajoutez la tâche, dans le fichier `cours-support`.
Relancez, puis lisez le fichier.

<details><summary>Réponse</summary>

```yaml
    - name: Sudo complet pour le groupe support
      community.general.sudoers:
        name: cours-support
        group: support
        commands: ALL
        nopassword: false
        state: present
```

```text
%support ALL= ALL
```

</details>

🔍 **Observation** : le préfixe **`%`** désigne un groupe en syntaxe sudoers.
Tous les utilisateurs du groupe `support` héritent des droits.

**Avantage** : ajouter un nouveau membre = `usermod -aG support carl` →
automatiquement sudoer. Pas besoin de modifier le fichier sudoers.

## 📚 Exercice 6 — `runas:` (exécuter en tant que...)

Par défaut, `sudo` exécute en tant que `root`. `runas:` permet de **forcer un
autre utilisateur** comme cible.

carole doit pouvoir lancer le script `/opt/appli/bin/relancer.sh` **en tant
que appli**, sans mot de passe. Ajoutez la tâche, dans le fichier
`cours-carole-as-appli`. Relancez, puis relisez `sudo -l -U carole`.

<details><summary>Réponse</summary>

```yaml
    - name: Autoriser carole a lancer relancer.sh en tant que appli
      community.general.sudoers:
        name: cours-carole-as-appli
        user: carole
        runas: appli
        commands: /opt/appli/bin/relancer.sh
        nopassword: true
        state: present
```

Le fichier contient :

```text
carole ALL=(appli)NOPASSWD: /opt/appli/bin/relancer.sh
```

</details>

🔍 **Observation** : `(appli)` impose que la commande tourne **en tant que
`appli`**, pas root. carole peut faire `sudo -u appli /opt/appli/bin/relancer.sh`
sans mot de passe. Avec `sudo /opt/appli/bin/relancer.sh`, qui vise root, sudo
lui demande son mot de passe : seule la règle de l'exercice 2 couvre ce cas.

**Cas d'usage** : un opérateur peut relancer une app sous le user applicatif
**sans escalade root**.

## 📚 Exercice 7 — Suppression (`state: absent`)

Retirez à david ses droits. Dans `lab.yml`, remplacez la tâche de l'exercice 3
par une tâche qui supprime le fichier `cours-david-nopass`. Relancez, puis
vérifiez :

```bash
ansible db1.lab -b -a "sudo -l -U david"
```

<details><summary>Réponse</summary>

```yaml
    - name: Retirer les droits sudo de david
      community.general.sudoers:
        name: cours-david-nopass
        state: absent
```

```text
User david is not allowed to run sudo on db1.
```

</details>

🔍 **Observation** : le **fichier** `/etc/sudoers.d/cours-david-nopass` est
supprimé, et david n'a plus de droits sudo. Seul `name:` sert à retrouver le
fichier : `user:` et `commands:` ne sont pas nécessaires.

Le module ne touche **que** au fichier nommé par `name:`. Les autres fichiers
de `/etc/sudoers.d/` ne sont pas affectés.

## 📚 Exercice 8 — Le piège : `validation:` désactivée

Ajoutez cette tâche, qui porte une règle fausse et désactive le contrôle :

```yaml
    - name: Regle fautive sans validation
      community.general.sudoers:
        name: cours-broken
        user: carole
        commands: "INVALID SYNTAX !@#$"
        validation: absent
```

Relancez le play. La tâche est `changed`, sans erreur. Demandez ensuite son
avis à `visudo`. Il répond par le code 1, si bien qu'Ansible affiche la
commande en échec (`FAILED | rc=1`), suivie du message de `visudo` :

```bash
ansible db1.lab -b -a "visudo -c"
```

<details><summary>Ce que vous devez lire</summary>

```text
/etc/sudoers.d/cours-broken:1:30: syntax error
carole ALL=NOPASSWD: INVALID SYNTAX !@#$
```

</details>

Ce que fait `sudo` (1.9.3 et plus) avec ce fichier :

- la règle fautive est **ignorée** ;
- les autres règles, celles de `/etc/sudoers` et des autres fichiers de
  `/etc/sudoers.d/`, **s'appliquent toujours** ;
- l'erreur de syntaxe s'affiche à **chaque** appel de `sudo`, quel que soit
  l'utilisateur ;
- `sudo` n'est pas bloqué pour tout le monde. Mais la règle que vous vouliez
  poser n'existe pas, et rien ne vous le dit au moment du déploiement.

Retirez maintenant la ligne `validation: absent`, et changez le nom du fichier
en `cours-broken-2`. Relancez : cette fois, la tâche échoue avant d'écrire.

<details><summary>Ce que vous devez lire</summary>

```text
[ERROR]: Task failed: Module failed: Failed to validate sudoers rule:
stdin:1:30: syntax error
carole ALL=NOPASSWD: INVALID SYNTAX !@#$
```

`/etc/sudoers.d/cours-broken-2` n'existe pas.

</details>

Pour finir, supprimez cette tâche de `lab.yml`, puis retirez le fichier fautif
avec `state: absent`, comme à l'exercice 7.

**Règle** : **ne désactivez pas `validation:`**. La validation coûte quelques
millisecondes, et elle fait échouer la tâche au lieu de déposer une règle
qui ne s'appliquera pas.

## 🧹 Nettoyage

Retirez les fichiers, les comptes et le groupe du cours, puis votre `lab.yml` :

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "rm -f /etc/sudoers.d/cours-*"
ansible db1.lab -b -m ansible.builtin.user -a "name=carole state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.user -a "name=david state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.user -a "name=appli state=absent remove=true"
ansible db1.lab -b -m ansible.builtin.group -a "name=support state=absent"
rm labs/modules-utilisateurs/sudoers/lab.yml
```

Vérifiez que la configuration sudo est saine :

```bash
ansible db1.lab -b -a "visudo -c"
```

## 🔍 Observations à noter

- **Module `community.general.sudoers:`** (pas builtin — collection requise).
- **Validation automatique** via `visudo -cf` — **toujours laisser activée**.
- **Pose les permissions correctes** automatiquement (`0440`).
- **`commands:`** pour le moindre privilège (commandes spécifiques uniquement).
- **`group:`** pour des règles sur un groupe (préfixe `%` en syntaxe sudoers).
- **`runas:`** pour exécuter en tant qu'un autre user (pas root par défaut).
- **`nopassword: true`** = sudo sans mot de passe, et c'est le défaut. À
  réserver aux comptes techniques / CI ; écrivez `nopassword: false` pour les
  humains.
- **Ne jamais** modifier `/etc/sudoers` directement — toujours `/etc/sudoers.d/*`.

## 🤔 Questions de réflexion

1. Vous voulez donner aux développeurs le droit de **redémarrer leur app** sans
   leur donner sudo complet. Combinez `commands:`, `runas:`, et `nopassword:`
   pour le scenario complet.

2. Pourquoi `/etc/sudoers.d/<file>` est-il **plus sûr** que `/etc/sudoers`
   directement ? (indice : isolation des règles, granularité, rollback).

3. Un collègue active `validation: absent` "parce que ça plante en CI sans
   accès root". Comment **vraiment** régler son problème (sans désactiver la
   validation) ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md) pour la validation pytest+testinfra.

## 💡 Pour aller plus loin

- **Pattern Defaults** : `Defaults env_keep += "ANSIBLE_*"` pour préserver des
  variables d'env Ansible. À gérer via `template:` sur `/etc/sudoers.d/defaults`.
- **`community.general.sudoers: noexec: true`** : empêche les programmes
  exécutés via sudo de lancer eux-mêmes des sub-shells.
- **Audit sudo** : `journalctl -u sudo` ou `/var/log/secure` (RHEL) tracent
  toutes les invocations sudo. Combiner avec `Defaults log_input,log_output`
  pour audit complet.
- **`!command`** dans `commands:` : **interdire** une commande même dans un `ALL`.
  Ex : `commands: ['ALL', '!/bin/rm -rf /']` (bien que cette syntaxe ait des
  limites — préférer une whitelist).
- **Modules `user:`, `authorized_key:` et `sudoers:`** : à eux trois, ils
  couvrent l'arrivée d'un membre d'équipe (compte, accès SSH, droits sudo).

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
# Lint de votre fichier de lab (tutoriel guidé)
ansible-lint labs/modules-utilisateurs/sudoers/lab.yml

# Lint de votre solution challenge
ansible-lint labs/modules-utilisateurs/sudoers/challenge/solution.yml

# Profil production (le plus strict — cible RHCE 2026)
ansible-lint --profile production labs/modules-utilisateurs/sudoers/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques : FQCN explicite, `name:` sur chaque tâche,
modes de fichier en chaîne, idempotence respectée, modules dépréciés évités.

> 💡 **Astuce CI** : intégrez `ansible-lint --profile production` dans un hook
> pre-commit pour bloquer tout commit qui introduirait des anti-patterns.
