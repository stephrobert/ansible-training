# Le même projet, deux machines, deux résultats

## La situation

Le déploiement marchait en juillet et échoue aujourd'hui, sur le même commit.
Rien n'a bougé dans le dépôt : les rôles sont installés par leur seul nom, donc
téléchargés sur Galaxy, qui a subi un incident de sécurité : rien ne garantit
le contenu qu'il sert. Votre
poste, le runner de CI et le collègue arrivé la semaine dernière n'exécutent pas
forcément le même code.

Votre mission, depuis le répertoire du lab :

1. Déclarer les dépendances du projet dans **un seul** `requirements.yml`, avec
   une liste `roles:` et une liste `collections:`.
2. Tirer **chaque** rôle et **chaque** collection du dépôt Git de son auteur,
   épinglé sur un **commit complet**. Aucune entrée ne vient de Galaxy.
3. Donner à chaque rôle le nom que les playbooks appellent, et pas le nom de son
   dépôt.
4. Installer sans aller chercher de dépendance sur Galaxy, et prouver sur le
   disque que chaque rôle est au commit déclaré.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/installer-roles-galaxy/

## 🎯 Challenge : rôles et collections depuis Git

### ✅ Mission

1. **Écrire** `labs/galaxy/installer-roles/requirements.yml` (livré en
   squelette) :

   | Attente | Détail |
   | --- | --- |
   | `roles:` | au moins 2 rôles, chacun avec `src` (URL Git), `scm: git`, `name` et `version` = commit complet |
   | Nom choisi | au moins un rôle dont `name` diffère du nom de son dépôt |
   | `collections:` | au moins 1 collection en `type: git`, `version` = commit complet |
   | Galaxy | aucune entrée |

2. **Installer** ce fichier dans le lab (réseau requis, vers GitHub) :
   les rôles dans `challenge/deps/roles/`, les collections dans
   `challenge/deps/collections/`, avec `--no-deps`.

### 🧪 Ce que vérifient les tests

- le fichier porte les deux listes, aucune entrée ne vient de Galaxy, chaque
  rôle et chaque collection est épinglé sur un commit ;
- chaque rôle est installé dans `challenge/deps/roles/<name>/`, et son
  `meta/.galaxy_install_info` porte le commit déclaré ;
- le rôle renommé est sous son `name`, pas sous le nom de son dépôt ;
- `challenge/deps/roles/` ne contient que les rôles déclarés ;
- les collections sont installées dans `challenge/deps/collections/`.

### 🧩 Bloqué ?

```bash
dsoxlab hint galaxy-installer-roles
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

```bash
pytest -v labs/galaxy/installer-roles/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean galaxy-installer-roles
```

### 💡 Pour aller plus loin

- Changer le commit d'un rôle, réinstaller, et vérifier ce qui est réellement
  sur le disque.
- Vendoriser `challenge/deps/` ou pas : qu'est-ce que chaque choix protège ?
