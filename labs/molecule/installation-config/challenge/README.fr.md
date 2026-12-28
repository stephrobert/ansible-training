# La suite de tests qui passe sur un mensonge

## La situation

Votre scénario Molecule est vert, et il ne prouve presque rien. L'instance
démarre nue : le rôle installe lui-même ses prérequis et le test n'éprouve jamais
l'état de départ réel. Le run ne tire aucune collection : il passe en local et
explose en CI. Personne ne sait quelle tâche mange les quatre minutes. Et la
séquence du cycle n'est écrite nulle part : rien n'empêche qu'on en retire un
jour l'idempotence pour faire passer un rôle qui change quelque chose à chaque
passage. Une suite verte incapable d'échouer n'est qu'une décoration.

Votre mission, depuis le répertoire du projet :

1. Préconditionner l'instance avant l'application du rôle, pour que le test
   parte de l'état d'un vrai serveur, et déclarer les collections dont dépend le
   scénario au lieu de compter sur ce qui traîne déjà installé.
2. Donner à chaque instance ses propres variables, pour que le scénario cesse de
   supposer que toutes les plateformes se ressemblent.
3. Écrire explicitement l'ordre des étapes du cycle, en y gardant l'étape
   d'**idempotence** : la suite doit pouvoir attraper un rôle qui ne se
   stabilise jamais.
4. Activer le chronométrage des tâches, et désigner la plus lente.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-installation-config/

## 🎯 Challenge : enrichir la configuration Molecule

### ✅ Mission

Le rôle `webserver` est livré dans `roles/`. Il installe nginx, le fait
écouter sur le port de `webserver_listen_port` (80 par défaut) et ouvre ce port
dans firewalld. `converge.yml`, `verify.yml`, `create.yml` et `destroy.yml`
sont fournis. `verify.yml` contrôle que nginx est installé et qu'il écoute sur
**8080**, avec la commande `ss`.

`molecule/default/molecule.yml` est livré avec des `???` à remplacer. Le reste
est à écrire :

| Élément | Attente |
| --- | --- |
| `molecule/default/prepare.yml` | à créer : installer et démarrer firewalld, dont le rôle a besoin, et installer `iproute`, qui fournit `ss` à `verify.yml`. L'image n'a ni l'un ni l'autre |
| `molecule/default/requirements.yml` | à créer : les collections dont le scénario dépend, `ansible.posix` pour le rôle et `containers.podman` pour `create.yml`, chacune depuis son dépôt Git (`type: git`) et épinglée sur un commit complet |
| `molecule.yml` : `dependency` | `options.requirements-file` pointe vers votre `requirements.yml`, et `options.no-deps` vaut `true` |
| `molecule.yml` : `host_vars` | `webserver_listen_port: 8080` pour l'instance `instance-alma10` |
| `molecule.yml` : `test_sequence` | une séquence sous `scenario:` qui contient au moins `prepare`, `converge`, `idempotence` et `verify` |
| `molecule.yml` : callbacks | `callbacks_enabled` avec `profile_tasks` et `timer`, et un `result_format` |
| le tout | `molecule test` passe de bout en bout |

### 🧩 Bloqué ?

```bash
dsoxlab hint molecule-installation-config
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

Depuis `labs/molecule/installation-config/`, jouez d'abord le cycle complet,
puis repérez la tâche la plus lente dans le classement de `profile_tasks` :

```bash
molecule test
```

Puis faites valider le lab :

```bash
dsoxlab check molecule-installation-config
```

La validation lit vos fichiers sans créer d'instance : `requirements.yml` en
Git sur des commits, `no-deps`, `prepare.yml` non vide, `requirements-file`, le port 8080 dans
`host_vars`, la séquence et les callbacks. Elle lance ensuite
`molecule syntax`. C'est `molecule test` qui prouve que le scénario
fonctionne vraiment.

### 🧹 Reset

```bash
dsoxlab clean molecule-installation-config
```

### 💡 Pour aller plus loin

- `molecule test --destroy=never` garde l'instance à la fin, pour l'inspecter
  avec `molecule login`.
- Le lab molecule/tdd-cycle développe un rôle en écrivant les tests d'abord.
