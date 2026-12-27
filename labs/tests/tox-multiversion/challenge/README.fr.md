# Un bug remonté depuis une version que vous n'avez jamais lancée

## La situation

Une issue tombe sur votre rôle publié : il échoue sur `ansible-core` 2.19. Vous
n'arrivez pas à reproduire, parce que votre poste tourne en 2.21 et n'a jamais
fait autrement. Vos utilisateurs, eux, sont ailleurs : certains sont figés sur
une version plus ancienne par leur équipe plateforme, d'autres sont déjà sur la dernière version, et
votre suite mono-version est aveugle aux deux. Reproduire à la main impose de
reconstruire un virtualenv par version, et personne dans l'équipe ne le fera deux
fois.

Votre mission, depuis le répertoire du projet :

1. Déclarer un environnement **par version d'`ansible-core`** à supporter, chacun
   isolé et épinglant la sienne, pour qu'aucune version ne déborde sur l'autre.
2. Faire lancer à chaque environnement le cycle Molecule complet sur le même
   rôle, pour que « ça passe » veuille dire la même chose partout.
3. Rendre toute la matrice jouable en **une seule commande**, et une version
   précise ciblable à la demande quand vous traquez un échec particulier.
4. Lire le verdict : une divergence entre environnements est un bug de
   portabilité du rôle, pas un test instable.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-tox-multiversion/

## 🎯 Challenge : écrire le tox.ini multi-versions

### ✅ Mission

Le fichier `tox.ini` à la racine du lab est livré en squelette. Écrivez la
configuration qui teste le rôle `webserver` sur trois versions
d'ansible-core :

1. `envlist` avec la syntaxe `ansible2.{...}`, au moins trois versions.
2. `[testenv]` lance `molecule test`.
3. Une section `[testenv:ansible2.X]` par version, sans tiret dans le nom.
   Chacune épingle sa version exacte d'ansible-core (par exemple
   `ansible-core==2.21.7`) et installe ce que le scénario emploie :
   `molecule`, et `pytest-testinfra` pour le verifier testinfra. Épinglez
   aussi ces deux paquets.
4. Une section `[testenv:lint]` qui lance `yamllint roles/` puis
   `ansible-lint roles/`, sans monter d'instance.

Lancez `tox` pour la matrice entière, et `tox -e lint` pour le lint. Pas de
`-p` : les environnements partagent la même instance Molecule.

### 🧩 Bloqué ?

```bash
dsoxlab hint tests-tox-multiversion
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

Depuis `labs/tests/tox-multiversion/`, jouez d'abord la matrice et le lint :

```bash
tox
tox -e lint
```

Comptez environ une minute par version. Puis faites valider le lab :

```bash
dsoxlab check tests-tox-multiversion
```

La validation lit votre `tox.ini` : la liste des environnements, la
commande, une version distincte et exacte par environnement, `molecule`
dans chacun, et l'environnement `lint`. Elle lance `tox --listenvs`, puis
`tox -e` sur la version la plus récente, et exige que Molecule y joue
create, converge, idempotence et verify.

### 🧹 Reset

```bash
dsoxlab clean tests-tox-multiversion
```

### 💡 Pour aller plus loin

- Ajoutez `{posargs}` à la commande (`molecule test {posargs}`), puis
  `tox -e ansible2.21 -- --destroy=never` pour garder l'instance et
  l'inspecter avec `molecule login`.
- Les labs ci/github-actions et ci/gitlab lancent une matrice de
  versions dans la CI.
