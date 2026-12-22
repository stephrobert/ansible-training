# La revue qui rejoue toujours la même dispute

## La situation

Chaque merge request sur les rôles de l'équipe rouvre le même débat : noms de
modules courts, tâches sans `name:`, un `shell:` là où un module dédié existe,
`yes` au lieu de `true`. Les relecteurs en ont assez de servir de linter. Et le
mois dernier, quelqu'un a commité une clé privée : elle est restée trois jours
dans l'historique avant que quelqu'un le remarque. Le style se négocie en
revue ; une clé qui fuit, non. Les deux relèvent d'une machine, et cette machine
doit dire non avant que le commit existe.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-lint-production-profile/

## 🎯 Challenge : mettre un rôle au niveau du profil production

### ✅ Mission

Tout se passe dans `labs/tests/ansible-lint-production/`. Le rôle
`roles/webserver` y est livré **volontairement fautif** : il fonctionne, mais
`ansible-lint --profile production` y relève treize violations. Les trois
fichiers de configuration sont livrés en squelette, avec en commentaire ce qui
est attendu.

1. **`.ansible-lint`** : le profil `production`, et des `exclude_paths` pour ce
   que l'équipe n'écrit pas (`.cache/`, `.git/`, `molecule/`, `tests/`). Ni
   `skip_list`, ni `warn_list`, ni exclusion de `roles/`. Commencez par lui :
   tant que `profile` vaut `???`, ansible-lint refuse de démarrer
   (`Invalid configuration file`).
2. **`.yamllint`** : il étend la configuration `default`, et sa règle `truthy`
   n'admet que `true` et `false`. ansible-lint vous dira lui-même s'il manque
   des réglages pour qu'il accepte ce fichier.
3. **`.pre-commit-config.yaml`** : trois dépôts de hooks, chacun avec un `rev`
   épinglé sur une version :
   - `detect-private-key`, dans `pre-commit/pre-commit-hooks` ;
   - `yamllint`, qui lit votre `.yamllint` et tourne en `--strict` ;
   - `ansible-lint`, avec le profil `production` dans ses `args`.
4. **Le rôle** : corrigez `roles/webserver/tasks/main.yml` jusqu'à ce que
   `ansible-lint --profile production roles/` sorte en 0, **sans changer ce
   qu'il fait** : mêmes six tâches, même paquet, même template, même page
   d'accueil, même port ouvert, même service. Aucun `# noqa`. La tâche
   pare-feu ne doit tolérer qu'un seul échec : l'absence de firewalld.

### 🧩 Bloqué ?

```bash
dsoxlab hint tests-ansible-lint-production
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Vérifier en cours de route

Depuis `labs/tests/ansible-lint-production/` :

```bash
ansible-lint --profile production roles/
yamllint --strict -c .yamllint roles/
```

Les deux doivent sortir en 0.

### 🧪 Validation automatisée

```bash
dsoxlab check tests-ansible-lint-production
```

Le contrôle relance réellement ansible-lint et yamllint. Il relance aussi
ansible-lint sur une copie du rôle avec une configuration neutre : un rôle qui
ne passe que grâce à une exclusion ou à une règle sautée est refusé.

### 🧹 Repartir de zéro

Les fichiers du challenge sont suivis par git dans votre clone du dépôt de
formation. Pour retrouver leur version livrée :

```bash
git restore labs/tests/ansible-lint-production/
```

### 💡 Pour aller plus loin

- `ansible-lint --fix` corrige seul une partie des signalements (noms complets des
  modules, booléens). Relisez le fichier après lui.
