# Lab 80 : playbooks mixtes, un main.yml et un vault.yml par groupe

> **Pré-requis** : `ansible all -m ansible.builtin.ping` répond `pong` sur les
> 4 VMs.

## Rappel

[**Playbooks mixtes (clair + chiffré)**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/playbooks-mixtes/)

Chaque groupe de l'inventaire reçoit deux fichiers dans
`group_vars/<groupe>/` :

- `main.yml`, en clair, pour la configuration publique (port, version,
  environnement) ;
- `vault.yml`, chiffré en entier par `ansible-vault`, pour les secrets.

Ansible lit tous les fichiers du répertoire d'un groupe pour les hôtes de ce
groupe, chiffrés ou non. Le playbook n'a rien à charger : il utilise
`{{ http_port }}` et `{{ vault_admin_token }}` de la même façon.

Les variables des fichiers chiffrés portent le préfixe **`vault_`**. En
lisant un playbook, on sait sans rien ouvrir qu'une variable vient d'un
fichier chiffré.

Ce découpage a trois effets concrets. On lit et on relit les changements de
`main.yml` dans Git sans le mot de passe. Un secret qui fuit se change dans le
seul fichier de son groupe. Et le mot de passe ne sert qu'à ceux qui lancent
les playbooks ou modifient les secrets.

## Objectifs

À la fin de ce lab, vous saurez :

1. Créer un mot de passe vault dans un fichier protégé et exclu de Git.
2. Donner à un groupe un `main.yml` en clair et un `vault.yml` chiffré en
   entier.
3. Utiliser les deux dans un playbook, sans `vars_files`.
4. Prévoir ce qui se passe sans le mot de passe, et quand une variable est
   définie dans les deux fichiers.

## Préparation

```bash
dsoxlab run vault-playbooks-mixtes
cd $ANSIBLE_TRAINING/labs/vault/playbooks-mixtes
ls inventory/group_vars/*
cat inventory/group_vars/all/main.yml
```

Le lab livre l'inventaire (`inventory/hosts.yml`) et les `main.yml` des
groupes `all` et `webservers`. Les `vault.yml` n'existent pas encore : les
écrire fait partie du travail.

Toutes les commandes de ce lab se lancent depuis ce répertoire. Le cours
travaille sur le groupe `dbservers` (db1.lab). Le challenge travaille sur les
groupes `all` et `webservers` (web1.lab).

## Exercice 1 : le mot de passe vault

Ansible lit le mot de passe dans un fichier passé par
`--vault-password-file`. Vous ne le tapez jamais sur la ligne de commande.

```bash
openssl rand -base64 32 > .vault_password
chmod 600 .vault_password
```

Ce fichier ne doit jamais partir dans Git. Vérifiez qu'il est ignoré, et par
quelle règle :

```bash
git check-ignore -v .vault_password
```

La commande affiche la ligne du `.gitignore` du dépôt qui l'exclut. Si elle
n'affichait rien, le fichier serait commitable.

## Exercice 2 : un groupe, deux fichiers

Créez le répertoire `inventory/group_vars/dbservers/`, puis deux fichiers.

`main.yml`, la configuration publique :

```yaml
db_port: 5432
db_name: cours
```

`vault.yml`, le secret, avec le préfixe `vault_` :

```yaml
vault_db_password: "CoursDbPass-2026"
```

Ce `vault.yml` est encore en clair. Chiffrez-le avec `ansible-vault encrypt`
et votre fichier de mot de passe, puis comparez la première ligne des deux
fichiers avec `head -1`.

<details><summary>Réponse</summary>

```bash
ansible-vault encrypt --vault-password-file=.vault_password inventory/group_vars/dbservers/vault.yml
head -1 inventory/group_vars/dbservers/vault.yml
head -1 inventory/group_vars/dbservers/main.yml
```

```text
$ANSIBLE_VAULT;1.1;AES256
db_port: 5432
```

</details>

Relisez le secret sans le déchiffrer sur le disque :

```bash
ansible-vault view --vault-password-file=.vault_password inventory/group_vars/dbservers/vault.yml
```

La valeur ci-dessus est fictive. Pour un vrai secret, `ansible-vault create`
ouvre un éditeur et enregistre directement un fichier chiffré : la valeur ne
passe ni par un fichier en clair ni par l'historique du shell.

## Exercice 3 : un playbook qui mélange les deux

Créez `playbook.yml` dans le répertoire du lab et complétez-le. Il écrit sur
db1.lab les valeurs publiques et seulement la **longueur** du secret.

```yaml
---
- name: Playbook mixte du cours
  hosts: ???
  become: true
  gather_facts: false
  tasks:
    - name: Poser un fichier qui combine variables claires et chiffrées
      ansible.builtin.copy:
        dest: /tmp/playbook-mixte.txt
        mode: "0600"
        content: |
          deployment_environment: {{ deployment_environment }}
          db_name: {{ ??? }}
          db_port: {{ ??? }}
          vault_db_password length: {{ ??? }}
      no_log: true
```

`deployment_environment` vient de `group_vars/all/main.yml`. `no_log: true`
masque le détail du résultat de la tâche, y compris avec `-v`.

Lancez-le deux fois :

```bash
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password playbook.yml
```

Le premier passage répond `changed`, le second `ok`. Affichez le fichier
posé :

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -b -m ansible.builtin.command -a "cat /tmp/playbook-mixte.txt"
```

<details><summary>Une solution</summary>

```yaml
  hosts: dbservers
  ...
          db_name: {{ db_name }}
          db_port: {{ db_port }}
          vault_db_password length: {{ vault_db_password | length }}
```

Le fichier contient `deployment_environment: production`, `db_name: cours`,
`db_port: 5432` et `vault_db_password length: 16`. Le playbook ne cite aucun
fichier de variables : Ansible a lu les trois fichiers qui concernent db1.lab.

</details>

## Exercice 4 : sans le mot de passe

Avant de lancer, prévoyez le résultat de ces deux commandes, qui n'ont pas
`--vault-password-file`. La seconde n'utilise aucune variable.

```bash
ansible-playbook -i inventory/hosts.yml playbook.yml
ansible db1.lab -i inventory/hosts.yml -m ansible.builtin.ping
```

<details><summary>Réponse</summary>

Les deux échouent, avec le code retour 4 :

```text
[ERROR]: Attempting to decrypt but no vault secrets found.
```

Ansible charge les variables de l'hôte avant d'exécuter quoi que ce soit, donc
il déchiffre `dbservers/vault.yml` même pour un `ping`. Lire `main.yml` ne
demande pas le mot de passe. Lancer quoi que ce soit sur un hôte dont un
groupe a un `vault.yml`, si.

</details>

## Exercice 5 : la même variable dans les deux fichiers

Un collègue ajoute par erreur cette ligne à `dbservers/main.yml` :

```yaml
vault_db_password: "clair"
```

Prévoyez la longueur que va afficher cette commande, puis lancez-la :

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -m ansible.builtin.debug -a "msg={{ vault_db_password | length }}"
```

<details><summary>Réponse</summary>

`16`, la longueur de la valeur de `vault.yml`. Ansible lit les fichiers d'un
répertoire `group_vars/<groupe>/` dans l'ordre alphabétique, et le dernier lu
l'emporte : `vault.yml` passe après `main.yml`. Rien ne signale le doublon,
d'où l'intérêt du préfixe `vault_`, qui n'a rien à faire dans un `main.yml`.

</details>

Retirez la ligne ajoutée.

## Nettoyage

```bash
ansible db1.lab -i inventory/hosts.yml --vault-password-file=.vault_password -b -m ansible.builtin.file -a "path=/tmp/playbook-mixte.txt state=absent"
rm -r inventory/group_vars/dbservers
rm playbook.yml
```

Gardez `.vault_password` : le challenge s'en sert.

## Questions de réflexion

1. Pourquoi préfixer les variables chiffrées par `vault_`, alors qu'Ansible
   n'en tient aucun compte ?
2. Un secret des serveurs web a fuité. Quels fichiers changez-vous, et
   qu'est-ce qui ne change pas ?
3. Pourquoi un fichier par groupe, plutôt que tous les secrets dans
   `all/vault.yml` ?

## Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) applique le
même découpage aux groupes `all` et `webservers`, et prouve sur web1.lab que
les quatre sources de variables arrivent dans le même play.

```bash
dsoxlab challenge vault-playbooks-mixtes
dsoxlab check vault-playbooks-mixtes
```

## Pour aller plus loin

- **Rotation** : `ansible-vault edit` modifie un `vault.yml` sans le laisser
  en clair sur le disque. `ansible-vault rekey` change le mot de passe de
  fichiers déjà chiffrés.
- **Plusieurs mots de passe** (lab 79) : un mot de passe par environnement
  avec `--vault-id`.
- **Dans un rôle** (lab 81) : `defaults/main.yml` et `vars/vault.yml`.
