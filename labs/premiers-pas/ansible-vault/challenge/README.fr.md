# Trois secrets qui ne doivent jamais atterrir dans un log

## La situation

L'application de **db1.lab** a besoin d'un fichier de configuration portant un
mot de passe de base, un secret JWT et un token Redis. La dernière fois que ça
a été fait à la main, les trois valeurs se sont retrouvées en clair dans
l'historique Git et dans la sortie console de la CI. L'audit vous a laissé une
règle : les secrets vivent chiffrés dans le dépôt, ils ne sont déchiffrés
qu'au runtime, et ils n'apparaissent dans **aucune** sortie Ansible.

Depuis votre poste, dans le dépôt de formation, vous construisez cette chaîne
de bout en bout.

Votre mission :

1. Garder le mot de passe vault dans un fichier en `0600`, gitignoré, et nulle
   part ailleurs.
2. Chiffrer les trois secrets dans un **fichier YAML Vault**, puis vérifier sur
   le disque qu'il commence bien par l'en-tête `$ANSIBLE_VAULT`.
3. Le consommer via **`vars_files`** pour générer `/tmp/db1-app.conf` sur
   `db1.lab`, propriétaire `root`, mode `0600`.
4. Museler la tâche qui les manipule pour que les valeurs ne remontent jamais
   en console, en sachant que ce mot-clé appartient à la tâche et non au
   module.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/premiers-pas-ansible-vault/

## 🎯 Challenge — Configuration applicative chiffrée sur `db1.lab`

### ✅ Objectif

Déposer une configuration applicative chiffrée sur `db1.lab`, contenant
**3 secrets** différents.

| Élément | Valeur attendue |
| --- | --- |
| Hôte cible | `db1.lab` |
| Fichier produit | `/tmp/db1-app.conf` |
| Permissions | `0600`, owner `root` |
| Contenu du fichier | trois lignes `db_password=…`, `jwt_secret=…`, `redis_token=…` |
| Noms des variables (**obligatoires**) | `app_db_password`, `app_jwt_secret`, `app_redis_token` |
| Valeurs des secrets | à votre choix et reconnaissables, par exemple `Db-Essai-2041` : le test cherche chaque valeur dans vos fichiers en clair, et un mot courant comme `password` y serait trouvé |
| Source des secrets | **fichier YAML chiffré** (`challenge/files/app_secrets.yml`) |
| Mot de passe vault | `challenge/.vault_password` (mode `0600`, gitignored) |

### 🧩 Bloqué ?

```bash
dsoxlab hint premiers-pas-ansible-vault
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

Depuis la racine du repo :

```bash
ansible-playbook labs/premiers-pas/ansible-vault/challenge/solution.yml \
    --vault-password-file=labs/premiers-pas/ansible-vault/challenge/.vault_password
```

### 🧪 Validation automatisée

```bash
dsoxlab check premiers-pas-ansible-vault
```

Les tests valident :

- `/tmp/db1-app.conf` existe sur `db1.lab` avec mode `0600` et owner `root`.
- Les 3 variables (`db_password=`, `jwt_secret=`, `redis_token=`) sont
  présentes dans le contenu.
- Ces valeurs sont celles des variables du coffre, et aucune n'est écrite en
  clair ailleurs dans `challenge/` ni dans votre playbook.
- Le fichier `challenge/files/app_secrets.yml` est bien **chiffré**
  (commence par `$ANSIBLE_VAULT`).
- Le fichier `challenge/.vault_password` a bien `mode 0600`.
- Aucun secret n'apparaît dans la sortie : le test rejoue votre playbook en
  `--check --diff` avec une valeur d'essai pour `app_db_password`, qui ne doit
  apparaître nulle part.
- La solution est **idempotente** : un second passage n'annonce aucun changement (critère RHCE).

### 🧹 Reset

```bash
dsoxlab clean premiers-pas-ansible-vault
```

`clean` retire `/tmp/db1-app.conf` sur db1.lab, **et aussi** vos fichiers
`challenge/.vault_password` et `challenge/files/app_secrets.yml`. Pour remettre
seulement db1.lab en état sans perdre votre travail, relancez
`dsoxlab run premiers-pas-ansible-vault`.

### 💡 Pour aller plus loin

- **`export ANSIBLE_VAULT_PASSWORD_FILE=…`** dans le `~/.bashrc` du
  poste de travail pour ne plus taper `--vault-password-file`.
- **`ansible-vault rekey`** : changer le mot de passe vault sans
  toucher au contenu (rotation périodique). Après une fuite, il ne
  suffit pas : les copies chiffrées déjà diffusées restent lisibles avec
  l'ancien mot de passe. Il faut changer les secrets eux-mêmes.
- **Précédence des secrets** : `vars_files:` > `defaults/main.yml` —
  attention aux collisions.
