# Une administratrice est partie, et personne ne sait ce qu'elle pouvait lire

## La situation

La procédure de départ posait une question simple, et l'équipe n'a pas su
répondre : à quels secrets avait-elle accès, et lesquels sont désormais
compromis ? Tous les secrets du dépôt sont chiffrés avec un mot de passe vault
qu'elle détenait, donc la réponse est « tous », et le remède consiste à tout faire
tourner à la main. Aucune piste d'audit, aucune rotation, aucune expiration.
Ansible Vault protège un fichier. Il ne gère pas la vie d'un secret.

Votre mission, depuis le répertoire du projet :

1. Monter un **serveur de secrets local** (HashiCorp Vault ou son fork open
   source) et y stocker les identifiants de l'application, pour que le secret vive
   dans un système capable de le journaliser, le faire tourner et l'expirer.
2. Faire **lire** ce secret au runtime par un playbook via la collection dédiée,
   avec le point de montage explicite et **aucune valeur secrète écrite dans le
   YAML**, jamais.
3. Garder le montage interchangeable entre les deux implémentations : l'API est la
   même, et la question de licence ne doit pas réécrire vos playbooks.
4. Savoir dire pourquoi le jeton root de dev n'a rien à faire dans un pipeline,
   et ce qu'AppRole donne à la place.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/integration-hashicorp-vault/

## 🎯 Challenge — HashiCorp Vault / OpenBao : lookup KV v2, prouvée

### ✅ Objectif

Écrire `challenge/solution.yml` : un playbook qui récupère **au runtime**
les deux secrets posés dans le Vault local (`db_password` et `api_key`,
chemin `secret/lab82`) via la lookup `community.hashi_vault.vault_kv2_get`,
et qui en dépose la **preuve dérivée** (les longueurs, jamais les valeurs)
dans un fichier local.

Les tests exigent un **Vault qui tourne** : ils interrogent eux-mêmes son
API pour vérifier que ce que votre playbook a écrit correspond aux secrets
réellement stockés. Sans serveur, ils échouent en disant comment le
démarrer : rien ne passe « à vide ».

### 🔧 Pré-requis (infrastructure du lab)

```bash
cd $ANSIBLE_TRAINING
mise install                              # ansible-core et le client Python hvac
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab run vault-integration-hashicorp   # Vault 2.2.3 dev sur 127.0.0.1:8201
```

`dsoxlab run` pose les secrets de démo dans `secret/lab82`. Le jeton root de
dev est `lab82-root`. Exportez-le dans votre terminal avant de lancer le
playbook, comme dans le cours (`export VAULT_TOKEN=lab82-root`) : il ne s'écrit
pas dans le YAML. Le lab publie Vault sur le port 8201, et non sur le 8200 de la
leçon, pour ne pas tomber sur le Vault d'une autre formation.

### 🧩 Contrat attendu

| Élément | Attente |
| --- | --- |
| Cible | `localhost`, `connection: local`, sans `become` |
| Adresse et token | lus depuis l'environnement (`VAULT_ADDR`, `VAULT_TOKEN`). L'adresse a `http://127.0.0.1:8201` pour défaut ; le token n'a pas de défaut et n'apparaît nulle part dans le YAML |
| Lookup | `community.hashi_vault.vault_kv2_get`, chemin `lab82`, `engine_mount_point` explicite |
| Preuve | `/tmp/lab82-vault-lookup.txt`, mode `0600`, contenant exactement les deux lignes `db_password length: <n>` et `api_key length: <n>` |
| Interdit | toute valeur de secret en clair, dans le YAML comme dans le fichier preuve |

### 🧩 Squelette

```yaml
---
- name: Récupérer les secrets depuis Vault et en déposer la preuve
  hosts: ???
  connection: ???
  gather_facts: false
  become: false                        # ansible.cfg l'active globalement : pas ici

  vars:
    ansible_ssh_private_key_file: null   # localhost n'a pas besoin de la clé SSH du lab
    vault_addr: "{{ lookup('env', 'VAULT_ADDR') | default('???', true) }}"
    vault_token: "{{ lookup('env', 'VAULT_TOKEN') }}"
    secrets: "{{ lookup('community.hashi_vault.vault_kv2_get',
                        '???',
                        engine_mount_point='???',
                        url=vault_addr,
                        token=vault_token).secret }}"

  tasks:
    - name: Déposer la preuve (longueurs, jamais les valeurs)
      ansible.builtin.copy:
        dest: ???
        content: |
          db_password length: {{ ??? }}
          api_key length: {{ ??? }}
        mode: ???
```

> 💡 **Pièges** :
>
> - **Collection absente** : `couldn't resolve module/action
>   'community.hashi_vault.vault_kv2_get'` signifie que
>   la collection n'est pas installée :
>   `ansible-galaxy collection install -r $ANSIBLE_TRAINING/requirements.yml --no-deps`
>   l'installe.
> - **`.secret`** : la lookup retourne un dictionnaire ; les paires
>   clé/valeur du KV v2 vivent sous sa clé `secret`.
> - **Chemin** : il part du point de montage. `lab82`, pas `secret/lab82` :
>   la lookup ajoute elle-même `secret/data/`. `engine_mount_point` vaut
>   `secret` par défaut, le contrat demande de l'écrire pour qu'on le lise.
> - **Mode `0600`** : la preuve ne contient que des longueurs, mais le
>   réflexe reste : un fichier issu d'un secret ne se pose jamais en `0644`.
> - **Jeton root de dev** : accepté ici uniquement parce que le serveur est
>   jetable. En production, un pipeline passe par AppRole (exercice 4 du
>   cours), jamais par le jeton root.
> - **`ansible_ssh_private_key_file: null`** : l'inventaire du lab définit
>   la clé SSH via `inventory_dir`, que l'implicite `localhost` ne sait pas
>   résoudre. Sans cette neutralisation, le play plante avant sa 1ère tâche.

### 🚀 Lancement

```bash
ansible-playbook labs/vault/integration-hashicorp/challenge/solution.yml
cat /tmp/lab82-vault-lookup.txt
ansible-playbook labs/vault/integration-hashicorp/challenge/solution.yml   # changed=0 attendu
```

### 🧪 Validation

```bash
dsoxlab check vault-integration-hashicorp
```

Les tests lisent les secrets **directement dans Vault** (API HTTP) et
comparent : longueurs exactes dans la preuve, aucune valeur en clair ni
dans la preuve ni dans votre YAML, aucun token écrit dans le YAML, playbook
rejoué sans `VAULT_ADDR` (l'adresse par défaut doit mener au Vault du lab), et
idempotence au second passage.

### 🧹 Reset

```bash
dsoxlab clean vault-integration-hashicorp
rm -f /tmp/lab82-vault-lookup.txt
```

### 💡 Pour aller plus loin

- **AppRole** : ajoutez `auth_method='approle'` à la lookup, avec une
  politique qui autorise `secret/data/lab82` (cf. exercice 4 du cours).
- **`ansible-lint --profile production labs/vault/integration-hashicorp/challenge/solution.yml`**.
