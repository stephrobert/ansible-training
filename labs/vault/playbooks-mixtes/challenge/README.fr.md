# Il faut le mot de passe vault juste pour lire un numéro de port

## La situation

L'accueil d'un nouveau a buté cette semaine. Une collègue voulait savoir sur quel
port écoutent les serveurs web. Cette valeur est publique, sans enjeu, et enfermée
dans un fichier `group_vars` chiffré, à côté d'un token d'administration : lui
répondre imposait de lui confier le mot de passe vault. La configuration de
l'équipe et ses secrets vivent dans le même fichier, et c'est le secret qui dicte
les règles d'accès aux deux.

Votre mission, depuis le répertoire `labs/vault/playbooks-mixtes/` :

1. Couper chaque `group_vars/<groupe>/` en deux : la configuration publique en
   clair, les secrets dans un **fichier chiffré séparé** chargé au même endroit.
2. Adopter une convention de nommage qui rende une variable sensible
   reconnaissable au premier coup d'œil, sans rien ouvrir.
3. Vérifier qu'Ansible fusionne les deux fichiers de façon transparente au
   runtime : prouver sur **web1.lab** que valeurs publiques et secrets
   déchiffrés, venus du groupe `all` comme du groupe web, atterrissent tous dans
   le même play.
4. Constater le gain : `main.yml` reste lisible, et ses diffs restent relisibles.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/playbooks-mixtes/

## 🎯 Challenge — Mixer `main.yml` (clair) et `vault.yml` (chiffré) par groupe

### ✅ Objectif

Les `main.yml` des groupes `all` et `webservers` sont livrés. À vous d'écrire,
depuis `labs/vault/playbooks-mixtes/` :

1. `inventory/group_vars/all/vault.yml`, avec :

   ```yaml
   vault_admin_token: "lab80-admin-token-2026"
   ```

2. `inventory/group_vars/webservers/vault.yml`, avec :

   ```yaml
   vault_web_secret: "web_secret_lab80_xyz"
   vault_web_db_password: "WebDbPassLab80!"
   ```

3. Les deux fichiers **chiffrés en entier** avec votre `.vault_password`
   (exercice 1 du cours).
4. `challenge/solution.yml`, un playbook sur `webservers` qui pose la preuve
   ci-dessous, sans `vars_files` : ce sont les `group_vars` qui apportent les
   valeurs.

| Cible | Fichier produit | Contenu attendu |
| --- | --- | --- |
| `web1.lab` | `/tmp/lab80-challenge.txt`, mode `0600` | `Env: lab80`, `Port: 80`, `Admin token length: 22`, `Web secret length: 20` |

`Env` vient de `env_name` et `Port` de `http_port`, tous deux dans
`group_vars/all/main.yml`. La preuve ne contient que des longueurs : aucun
secret, ni aucun morceau de secret.

### 🧩 Bloqué ?

```bash
dsoxlab hint vault-playbooks-mixtes
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

```bash
cd $ANSIBLE_TRAINING/labs/vault/playbooks-mixtes
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password challenge/solution.yml
ansible-playbook -i inventory/hosts.yml --vault-password-file=.vault_password challenge/solution.yml   # changed=0 attendu
```

### 🧪 Validation

```bash
dsoxlab check vault-playbooks-mixtes
```

Les tests lisent la preuve sur web1.lab, vérifient qu'elle ne contient aucun
secret, que les deux `vault.yml` commencent bien par `$ANSIBLE_VAULT;`, et que
le second passage ne change rien.

### 🧹 Reset

```bash
dsoxlab clean vault-playbooks-mixtes
```

Le reset retire la preuve de web1.lab. Vos fichiers (`.vault_password`, les
`vault.yml`, `challenge/solution.yml`) restent : ils sont ignorés par Git.

### 💡 Pour aller plus loin

- **Deux fichiers ou des valeurs chiffrées dans `main.yml`** (`!vault |`, lab
  78) : les deux marchent, mais un `vault.yml` par groupe garde `main.yml`
  entièrement lisible.
- **Précédence** : `group_vars/webservers/` l'emporte sur `group_vars/all/`
  pour une même variable.
