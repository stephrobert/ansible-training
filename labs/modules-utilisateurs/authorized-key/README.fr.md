# Module authorized_key : clés SSH des utilisateurs

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les VM du lab
> doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Si une machine ne répond pas, lancez `mise run provision` à la racine du
> dépôt (voir le [README racine](../../../README.fr.md#installation)).

## 🧠 Rappel

🔗 [**Module authorized_key Ansible : clés SSH des utilisateurs**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/utilisateurs/module-authorized-key/)

`ansible.posix.authorized_key` gère le fichier `~/.ssh/authorized_keys` d'un
compte : il y ajoute une clé publique, l'en retire, ou impose la liste exacte
des clés autorisées. Une clé présente dans ce fichier permet de se connecter en
SSH à ce compte avec la clé privée correspondante.

Le module vient de la collection `ansible.posix`, pas de `ansible.builtin`. Le
dépôt l'installe avec ses autres collections :

```bash
ansible-galaxy collection list ansible.posix
```

```yaml
- name: <ce que fait la tâche>
  ansible.posix.authorized_key:
    user: <compte>                # le compte doit déjà exister
    key: <clé publique complète>  # ssh-ed25519 AAAA... commentaire
    state: present                # ou absent
    key_options: <restrictions>   # optionnel : from=, command=, no-pty...
    exclusive: true               # optionnel : ne garder que ces clés
```

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Créer un compte, lui donner une clé et vous y connecter.
2. Reconnaître les permissions qui font refuser une clé par sshd.
3. Limiter une clé à un réseau avec `from=`.
4. Réduire une clé de service à une seule commande.
5. Imposer la liste exacte des clés avec `exclusive: true`, sans tout effacer
   par accident.
6. Donner plusieurs clés à plusieurs comptes en une tâche avec `subelements`.
7. Révoquer une clé et défaire ce que vous avez posé.

## 🔧 Préparation

Les exercices se font sur **web1.lab**, avec deux comptes, `carla` et `dan`. Le
challenge, lui, porte sur db1.lab : vous n'y touchez pas pendant le cours.

```bash
cd $ANSIBLE_TRAINING/labs/modules-utilisateurs/authorized-key
mkdir essai
cd essai
```

Créez une paire de clés pour carla :

```bash
ssh-keygen -t ed25519 -N '' -f carla -C carla@poste
```

`carla` est la clé privée, `carla.pub` la clé publique : c'est elle que le
module dépose sur web1. Le commentaire `carla@poste` termine la ligne de la clé
publique et sert à la reconnaître.

Créez de la même façon trois autres paires dans `essai/` : `carla2`, `dan` et
`robot`, avec les commentaires `carla2@poste`, `dan@poste` et `robot@poste`.

Dans ce dossier, `ansible` et `ansible-playbook` utilisent la configuration du
dépôt : l'inventaire connaît les quatre machines. Cette configuration ajoute
une ligne de date sous chaque `TASK` et un récapitulatif des durées en fin de
playbook. Les sorties ci-dessous sont raccourcies : ni lignes de date, ni
récapitulatif, ni lignes vides. Les clés y sont aussi coupées après `AAAA`.

## 📚 Exercice 1 : un compte, une clé, une connexion

Créez `cours.yml` dans `essai/` :

```yaml
---
- name: Exercices du cours
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Créer les comptes carla et dan
      ansible.builtin.user:
        name: "{{ item }}"
        state: present
      loop:
        - carla
        - dan

    - name: Clé de carla
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', 'carla.pub') }}"
        state: present
```

`lookup('file', 'carla.pub')` lit le fichier sur votre poste et donne son
contenu au module. Le fichier lui-même n'est pas copié : seule la ligne de la
clé arrive dans `authorized_keys`. `become: true` est nécessaire, parce que le
module écrit dans le dossier personnel d'un autre compte.

Jouez-le :

```bash
ansible-playbook cours.yml
```

```text
PLAY [Exercices du cours] ******************************************************
TASK [Créer les comptes carla et dan] ******************************************
changed: [web1.lab] => (item=carla)
changed: [web1.lab] => (item=dan)
TASK [Clé de carla] ************************************************************
changed: [web1.lab]
PLAY RECAP *********************************************************************
web1.lab                   : ok=2    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Regardez ce que le module a créé :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "namei -l /home/carla/.ssh/authorized_keys"
```

```text
web1.lab | CHANGED | rc=0 >>
f: /home/carla/.ssh/authorized_keys
dr-xr-xr-x root  root  /
drwxr-xr-x root  root  home
drwx------ carla carla carla
drwx------ carla carla .ssh
-rw------- carla carla authorized_keys
```

`namei -l` affiche les droits et le propriétaire de chaque dossier du chemin,
jusqu'au fichier. Le dossier `.ssh` est en `0700` (`drwx------`) et le fichier
en `0600` (`-rw-------`), tous deux à carla. Le module les a créés avec ces
droits.

Connectez-vous maintenant en carla, avec sa clé privée :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config -i carla carla@web1.lab hostname
```

```text
Warning: Permanently added '10.10.20.12' (ED25519) to the list of known hosts.
web1.lab
```

`-F` lit le fichier de configuration SSH que dsoxlab génère : il connaît
l'adresse de web1.lab. `-i carla` choisit la clé privée. `hostname` est la
commande lancée sur web1, qui répond `web1.lab`. La ligne `Warning` revient à
chaque connexion, parce que cette configuration ne garde pas les empreintes des
machines du lab : les sorties suivantes l'omettent.

**Avant de relancer `ansible-playbook cours.yml`**, prédisez la ligne
`web1.lab` du `PLAY RECAP`.

<details><summary>Réponse</summary>

```text
web1.lab                   : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Les comptes existent et la clé est déjà dans le fichier : rien ne change.

</details>

## 📚 Exercice 2 : les permissions que sshd exige

sshd vérifie les droits du fichier de clés avant de le lire. Ouvrez le fichier
de carla en lecture à tous :

```bash
ansible web1.lab -b -m ansible.builtin.file -a "path=/home/carla/.ssh/authorized_keys mode=0644"
```

**Prédisez** : la connexion de l'exercice 1 passe-t-elle encore ? Essayez.

<details><summary>Réponse</summary>

Elle passe :

```text
web1.lab
```

Un fichier lisible par tous ne pose pas de problème : il ne contient que des
clés publiques.

</details>

Rendez-le maintenant modifiable par le groupe, avec `mode=0664`, et
reconnectez-vous.

```text
carla@10.10.20.12: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

Le client ne dit pas pourquoi. La raison est dans le journal de sshd, sur
web1 :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "journalctl -u sshd -n 3 -o cat"
```

```text
web1.lab | CHANGED | rc=0 >>
Authentication refused: bad ownership or modes for file /home/carla/.ssh/authorized_keys
Authentication refused: bad ownership or modes for file /home/carla/.ssh/authorized_keys
Connection closed by authenticating user carla 10.10.20.1 port 32922 [preauth]
```

`-n 3` garde les trois dernières lignes, `-o cat` n'affiche que les messages.

Un fichier que d'autres comptes peuvent **modifier** est refusé : n'importe qui
du groupe pourrait y ajouter sa clé. La même règle vaut pour le dossier
`.ssh` : `0755` passe, `0775` est refusé.

**Prédisez** : si vous rejouez `cours.yml`, le module remet-il le fichier en
`0600` ? Rejouez-le, puis relisez les droits avec la commande `namei -l` de
l'exercice 1.

<details><summary>Réponse</summary>

Non. La tâche rend `ok`, et le fichier reste en `-rw-rw-r--` :

```text
TASK [Clé de carla] ************************************************************
ok: [web1.lab]
```

Le module remet `0700` et `0600` seulement quand il **écrit** le fichier, donc
quand la tâche rend `changed` : à la création, ou quand une clé s'ajoute. Une
tâche `ok` ne touche pas aux droits. Un fichier abîmé par un `copy` ou un
`chmod` à la main le reste donc tant que ses clés ne changent pas : remettez-le
en `0600` avec la commande `ansible.builtin.file` du début de l'exercice, puis
vérifiez que la connexion repasse.

</details>

## 📚 Exercice 3 : limiter une clé à un réseau

`key_options:` ajoute des restrictions en tête de la ligne de la clé.
`from="…"` n'accepte la clé que depuis les adresses indiquées. Créez `dan.yml` :

```yaml
---
- name: Clé restreinte de dan
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Clé de dan, limitée à un réseau
      ansible.posix.authorized_key:
        user: dan
        key: "{{ lookup('file', 'dan.pub') }}"
        key_options: 'from="192.0.2.0/24"'
        state: present
```

Jouez-le, puis connectez-vous en dan avec la clé `dan`, sur le modèle de la
commande `ssh` de l'exercice 1.

```text
dan@10.10.20.12: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

Lisez le journal de sshd comme à l'exercice 2.

```text
web1.lab | CHANGED | rc=0 >>
/home/dan/.ssh/authorized_keys:1: Authentication tried for dan with correct key but not from a permitted host (host=10.10.20.1, ip=10.10.20.1, required=192.0.2.0/24).
error: Refused by key options
Connection closed by authenticating user dan 10.10.20.1 port 39110 [preauth]
```

La clé est la bonne, mais votre poste arrive par l'adresse `10.10.20.1`, hors
de `192.0.2.0/24`.

Corrigez `dan.yml` pour accepter le réseau du lab, `10.10.20.0/24`.
**Prédisez** le `changed` du passage suivant, et le nombre de lignes de
`/home/dan/.ssh/authorized_keys` après lui. Jouez-le, lisez le fichier avec
`cat`, puis reconnectez-vous.

<details><summary>Réponse</summary>

`changed=1`, et le fichier garde **une** ligne :

```text
from="10.10.20.0/24" ssh-ed25519 AAAA... dan@poste
```

Le module reconnaît la clé à son contenu : il remplace les options de la ligne
existante au lieu d'en ajouter une seconde. La connexion répond `web1.lab`.

</details>

## 📚 Exercice 4 : une clé qui ne lance qu'une commande

Un robot de supervision doit lire la charge de web1 avec le compte dan, et rien
d'autre. Ces options le permettent :

| Option | Effet |
| --- | --- |
| `command="/chemin"` | lance cette commande, quelle que soit celle que demande le client |
| `no-pty` | refuse le terminal : pas de session interactive |
| `no-port-forwarding` | refuse les tunnels (`ssh -L`, `ssh -R`) |
| `no-X11-forwarding` | refuse le renvoi d'affichage X11 |
| `no-agent-forwarding` | refuse le transfert de l'agent SSH |

Écrivez `robot.yml` : il dépose `robot.pub` dans le compte dan, avec la
commande imposée `/usr/bin/uptime` et les quatre autres restrictions. Les
options se séparent par des virgules, dans une seule chaîne.

Jouez-le, puis demandez `hostname` avec la clé `robot` :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config -i robot dan@web1.lab hostname
```

**Prédisez** la réponse, puis essayez. Ajoutez ensuite `-tt` avant `dan@`, qui
réclame un terminal.

<details><summary>Réponse</summary>

```yaml
---
- name: Clé de service de dan
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Clé robot, commande imposée
      ansible.posix.authorized_key:
        user: dan
        key: "{{ lookup('file', 'robot.pub') }}"
        key_options: 'command="/usr/bin/uptime",no-pty,no-port-forwarding,no-X11-forwarding,no-agent-forwarding'
        state: present
```

Le client demande `hostname`, sshd lance `uptime` :

```text
 23:40:32 up  1:00,  0 users,  load average: 0.06, 0.03, 0.00
```

Avec `-tt`, le terminal est refusé :

```text
PTY allocation request failed on channel 0
```

La clé `dan` du même compte, elle, garde un accès normal : les restrictions
portent sur une ligne, pas sur le compte. Qui volerait la clé `robot` ne
pourrait que lire la charge de web1.

</details>

## 📚 Exercice 5 : imposer la liste des clés

`exclusive: true` retire du fichier toutes les clés que la tâche ne donne pas.
Créez `exclusive.yml`, qui veut laisser à carla ses deux clés et seulement
elles :

```yaml
---
- name: Liste exclusive dans une boucle
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Deux clés pour carla, avec exclusive
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', item) }}"
        exclusive: true
      loop:
        - carla.pub
        - carla2.pub
```

**Prédisez** le contenu de `/home/carla/.ssh/authorized_keys` après un passage.
Jouez-le, lisez le fichier, puis rejouez le playbook.

<details><summary>Réponse</summary>

Il ne reste que la seconde clé :

```text
ssh-ed25519 AAAA... carla2@poste
```

Chaque tour de boucle est une tâche à part : le second tour garde `carla2.pub`
et efface la clé posée par le premier. Le second passage affiche encore
`changed` sur les deux tours : la tâche n'est pas idempotente.

```text
changed: [web1.lab] => (item=carla.pub)
changed: [web1.lab] => (item=carla2.pub)
```

</details>

Corrigez la tâche : sans boucle, donnez les deux clés dans un seul `key:`, une
par ligne. Un bloc YAML `|` garde les retours à la ligne. Le second passage doit
afficher `changed=0`, et le fichier contenir les deux clés.

<details><summary>Réponse</summary>

```yaml
    - name: Les deux clés de carla, et seulement elles
      ansible.posix.authorized_key:
        user: carla
        key: |
          {{ lookup('file', 'carla.pub') }}
          {{ lookup('file', 'carla2.pub') }}
        exclusive: true
```

</details>

## 📚 Exercice 6 : le fichier de clé vide

Une clé lue dans un fichier vide est une chaîne vide. Avec `exclusive: true`,
le module ne garde alors aucune clé. Créez un fichier vide et `vide.yml` :

```bash
touch vide.pub
```

```yaml
---
- name: Liste exclusive depuis un fichier
  hosts: web1.lab
  become: true
  gather_facts: false
  vars:
    fichier_cle: vide.pub
  tasks:
    - name: Clé unique de carla
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', fichier_cle) }}"
        exclusive: true
```

Jouez-le d'abord avec un fichier qui n'existe pas, en remplaçant la variable
sur la ligne de commande :

```bash
ansible-playbook vide.yml -e fichier_cle=absent.pub
```

```text
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "Task failed: Finalization of task args for 'ansible.posix.authorized_key' failed: Error while resolving value for 'key': The lookup plugin 'file' failed: Unable to access the file 'absent.pub': File not found. Use -vvvvv to see paths searched."}
```

Le `lookup` échoue avant l'appel au module : le fichier de carla n'a pas bougé.

**Prédisez** ce que fait maintenant `ansible-playbook vide.yml`, avec le fichier
vide. Jouez-le, puis connectez-vous en carla avec la clé `carla`.

<details><summary>Réponse</summary>

La tâche réussit en `changed`, et le fichier de carla est vide : la connexion
est refusée avec les deux clés. Ansible n'affiche aucune erreur. Sur un compte
d'administration, c'est l'accès qui disparaît sur toutes les machines du play.

</details>

Protégez la tâche : avant elle, chargez la clé dans une variable avec
`ansible.builtin.set_fact`, puis faites échouer le play avec
`ansible.builtin.assert` si cette variable est vide une fois les espaces
retirés (filtres `trim` et `length`). La tâche `authorized_key` utilise ensuite
la variable. Avec `vide.pub`, le play doit s'arrêter sur l'`assert`.

Rendez ensuite ses deux clés à carla en rejouant le `exclusive.yml` corrigé.

<details><summary>Réponse</summary>

```yaml
  tasks:
    - name: Charger la clé
      ansible.builtin.set_fact:
        cle_carla: "{{ lookup('file', fichier_cle) }}"

    - name: Vérifier que la clé n'est pas vide
      ansible.builtin.assert:
        that:
          - cle_carla | trim | length > 0
        fail_msg: "{{ fichier_cle }} est vide : exclusive effacerait toutes les clés"

    - name: Clé unique de carla
      ansible.posix.authorized_key:
        user: carla
        key: "{{ cle_carla }}"
        exclusive: true
```

```text
fatal: [web1.lab]: FAILED! => {
    "assertion": "cle_carla | trim | length > 0",
    "changed": false,
    "evaluated_to": false,
    "msg": "vide.pub est vide : exclusive effacerait toutes les clés"
}
```

La tâche `authorized_key` n'est pas jouée.

</details>

## 📚 Exercice 7 : plusieurs comptes, plusieurs clés, une tâche

Créez une paire `dan2` dans `essai/`, comme à la préparation. Puis créez
`equipe.yml` :

```yaml
---
- name: Clés de l'équipe
  hosts: web1.lab
  become: true
  gather_facts: false
  vars:
    equipe:
      - name: carla
        cles:
          - carla.pub
          - carla2.pub
      - name: dan
        cles:
          - dan2.pub
  tasks:
    - name: Chaque clé de chaque compte
      ansible.posix.authorized_key:
        user: "{{ item.0.name }}"
        key: "{{ lookup('file', item.1) }}"
        state: present
      loop: "{{ equipe | subelements('cles') }}"
      loop_control:
        label: "{{ item.0.name }} {{ item.1 }}"
```

`subelements('cles')` fait une paire par clé : `item.0` est le compte, `item.1`
la clé. `label` raccourcit l'affichage de chaque tour.

**Prédisez** le statut de chacun des trois tours, puis jouez le playbook.

<details><summary>Réponse</summary>

```text
TASK [Chaque clé de chaque compte] *********************************************
ok: [web1.lab] => (item=carla carla.pub)
ok: [web1.lab] => (item=carla carla2.pub)
changed: [web1.lab] => (item=dan dan2.pub)
```

Les deux clés de carla sont déjà là depuis l'exercice 6. Seule `dan2` est
nouvelle. Sans `exclusive`, les clés `dan` et `robot` restent dans le fichier
de dan : vérifiez-le avec `cat`.

</details>

## 📚 Exercice 8 : révoquer une clé, puis tout défaire

Écrivez `revoquer.yml`, qui retire la clé `carla2` du compte carla avec
`state: absent`. Jouez-le deux fois, puis connectez-vous en carla avec la clé
`carla2`, puis avec la clé `carla`.

<details><summary>Réponse</summary>

```yaml
---
- name: Révoquer
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer la seconde clé de carla
      ansible.posix.authorized_key:
        user: carla
        key: "{{ lookup('file', 'carla2.pub') }}"
        state: absent
```

Le premier passage rend `changed`, le second `ok`. La clé `carla2` est refusée,
la clé `carla` passe toujours : le module retrouve la ligne à retirer par le
contenu de la clé.

</details>

Écrivez enfin `nettoyage.yml`, qui supprime les comptes carla et dan de web1
avec leur dossier personnel. Jouez-le **deux fois** : le second passage doit
afficher `changed=0`, sans erreur.

<details><summary>Réponse</summary>

```yaml
---
- name: Remettre web1 dans son état de départ
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer carla et dan, avec leur dossier personnel
      ansible.builtin.user:
        name: "{{ item }}"
        state: absent
        remove: true
        force: true
      loop:
        - carla
        - dan
```

Sans `force: true`, le passage qui suit de près une connexion SSH échoue :

```text
failed: [web1.lab] (item=dan) => {"ansible_loop_var": "item", "changed": false, "item": "dan", "msg": "userdel: user dan is currently used by process 6858\n", "name": "dan", "rc": 8}
```

Ce processus est le `systemd --user` de dan, que sa dernière connexion a
démarré et qui survit quelques secondes. `force: true` supprime le compte
malgré lui.

</details>

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous demande
de poser trois accès sur **db1.lab** : une clé libre, une clé limitée à un
réseau et sans terminal, une clé de service qui ne lance qu'un script. Les clés
déjà en place doivent rester.

## 💡 Pour aller plus loin

- `path:` écrit les clés dans un autre fichier que `~/.ssh/authorized_keys`,
  quand sshd est configuré pour les chercher ailleurs.
- `manage_dir: false` laisse le dossier `~/.ssh` tel quel, pour un dossier
  personnel géré par un autre outil.
- `key:` accepte aussi une URL, comme `https://github.com/<compte>.keys`, qui
  liste les clés publiques d'un compte GitHub.

## 🔍 Linter avec `ansible-lint`

Avant de lancer le contrôle, faites relire votre solution par `ansible-lint` :

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/modules-utilisateurs/authorized-key/challenge/solution.yml
```

Sur une solution propre, la dernière ligne est :

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

## 🧹 Nettoyage

`dsoxlab clean modules-utilisateurs-authorized-key` retire ce que posent le
cours et le challenge : les comptes carla et dan sur web1, les fichiers de
clés d'alice et de bob sur db1, et le dossier `essai/`.
