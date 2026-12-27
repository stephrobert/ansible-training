# tox : tester un rôle sur plusieurs versions d'ansible-core

> 💡 Pré-requis : tox installé (`pipx install tox`), Molecule et Podman
> installés, et le lab [Molecule : premier scénario](../../molecule/introduction/)
> fait.

## 🧠 Rappel

🔗 [**Tester un rôle Ansible avec tox multi-version**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-tox-multiversion/)

Un rôle publié tourne chez des utilisateurs qui n'ont pas tous la même
version d'ansible-core. tox sert à le tester sur plusieurs versions avec
une seule commande.

tox lit un fichier `tox.ini`. Chaque section `[testenv:<nom>]` décrit un
**environnement** : tox crée un environnement Python isolé dans
`.tox/<nom>/`, y installe les paquets listés dans `deps`, puis lance les
`commands`. Un environnement par version d'ansible-core donne la matrice :

```text
tox.ini
   ├─ [testenv:ansible2.19]  deps: ansible-core==2.19.15  → molecule test
   ├─ [testenv:ansible2.20]  deps: ansible-core==2.20.12  → molecule test
   └─ [testenv:ansible2.21]  deps: ansible-core==2.21.7   → molecule test
```

Si un environnement échoue et pas les autres, le rôle se comporte
différemment selon la version.

## 🎯 Objectifs

À la fin de ce cours, vous saurez :

1. Écrire un `tox.ini` avec un environnement par version d'ansible-core.
2. Lancer un environnement précis avec `tox -e`, ou toute la liste avec `tox`.
3. Expliquer pourquoi chaque environnement épingle sa version exacte.
4. Nommer un environnement sans tomber dans le piège du tiret.
5. Ajouter un environnement de lint, séparé des tests.
6. Savoir quand `tox -p` fait gagner du temps, et quand il casse.

## 🔧 Préparation

```bash
tox --version
```

Les exercices utilisent un petit playbook, plus rapide à tester qu'un rôle
avec Molecule. Tout se passe dans un dossier `essai/`, depuis le dossier du
lab :

```bash
cd labs/tests/tox-multiversion
mkdir essai
cd essai
```

Créez `version.yml`, un playbook qui affiche la version d'ansible-core qui
l'exécute :

```yaml
---
- name: Afficher la version d'Ansible
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Version utilisée
      ansible.builtin.debug:
        msg: "ansible-core {{ ansible_version.full }}"
```

## 📚 Exercice 1 : un premier environnement

Créez `tox.ini` dans `essai/` :

```ini
[tox]
envlist = ansible2.{20,21}
skipsdist = true

[testenv]
commands =
    ansible-playbook version.yml

[testenv:ansible2.20]
deps =
    ansible-core==2.20.12

[testenv:ansible2.21]
deps =
    ansible-core==2.21.7
```

- `envlist` est la liste des environnements que `tox` lance par défaut.
  `ansible2.{20,21}` se développe en `ansible2.20` et `ansible2.21`.
- `skipsdist = true` dit à tox que le dossier n'est pas un paquet Python à
  construire.
- `[testenv]` porte ce qui est commun à tous les environnements, ici la
  commande.
- Chaque `[testenv:ansible2.X]` porte ce qui change : la version
  d'ansible-core.

Listez les environnements, puis lancez le plus récent :

```bash
tox -l
tox -e ansible2.21
```

```text
ansible2.21: install_deps> python -I -m pip install ansible-core==2.21.7
ansible2.21: commands[0]> ansible-playbook version.yml
...
ok: [localhost] => {
    "msg": "ansible-core 2.21.7"
}
...
  ansible2.21: OK (2.47=setup[2.14]+cmd[0.34] seconds)
  congratulations :) (2.49 seconds)
```

Les deux `[WARNING]` sur l'inventaire sont normaux : le playbook vise
`localhost` sans inventaire.

tox a créé l'environnement dans `.tox/ansible2.21/`. Interrogez-le
directement :

```bash
.tox/ansible2.21/bin/ansible --version
```

La première ligne affiche `ansible [core 2.21.7]`. Le `ansible` de votre
poste n'a pas changé.

## 📚 Exercice 2 : toute la matrice

**À vous :** ajoutez la version 2.19, épinglée sur `2.19.15`. Il faut
modifier `envlist` et ajouter une section. Vérifiez avec `tox -l` que les
trois environnements apparaissent, puis lancez-les tous :

```bash
tox
```

Chaque environnement affiche sa propre version, puis tox résume :

```text
    "msg": "ansible-core 2.19.15"
    "msg": "ansible-core 2.20.12"
    "msg": "ansible-core 2.21.7"
  ansible2.19: OK (2.49=setup[2.17]+cmd[0.32] seconds)
  ansible2.20: OK (2.43=setup[2.09]+cmd[0.34] seconds)
  ansible2.21: OK (0.38=setup[0.01]+cmd[0.37] seconds)
  congratulations :) (5.31 seconds)
```

`ansible2.21` démarre presque tout de suite (`setup[0.01]`) : son
environnement existe déjà depuis l'exercice 1, tox le réutilise.

## 📚 Exercice 3 : pourquoi épingler la version exacte

Dans la section `[testenv:ansible2.19]`, remplacez
`ansible-core==2.19.15` par `ansible-core>=2.19`, puis :

```bash
tox -e ansible2.19
```

```text
ansible2.19: recreate env because requirements removed: ansible-core==2.19.15
ansible2.19: install_deps> python -I -m pip install 'ansible-core>=2.19'
...
    "msg": "ansible-core 2.22.1"
...
  ansible2.19: OK (2.52=setup[2.19]+cmd[0.33] seconds)
```

L'environnement s'appelle toujours `ansible2.19`, mais pip a installé la
dernière version publiée. Avec ce genre de plage dans chaque section, les
trois environnements testeraient la même version et la matrice ne
prouverait rien. Le résultat dépendrait en plus du jour où on lance tox.

Remettez `ansible-core==2.19.15`. tox voit le changement et recrée
l'environnement. `tox -r -e ansible2.19` force aussi cette recréation, par
exemple après une mise à jour de Python.

## 📚 Exercice 4 : le piège du tiret

Renommez la section `[testenv:ansible2.19]` en `[testenv:ansible-2.19]`,
puis :

```bash
tox -e ansible-2.19
```

```text
ansible-2.19: failed with could not find python interpreter matching any of the specs 2.19
  ansible-2.19: FAIL code 1 (0.02 seconds)
  evaluation failed :( (0.04 seconds)
```

tox découpe le nom d'un environnement sur les tirets. Il lit `2.19` comme
une version de Python demandée, et refuse de démarrer. Écrivez la version
collée au nom : `ansible2.19`. Remettez le nom d'origine.

## 📚 Exercice 5 : un environnement de lint

Le lint ne demande aucune instance : il doit échouer en quelques secondes,
avant le long cycle Molecule.

**À vous :** ajoutez une section `[testenv:lint]` :

- `deps` : `ansible-core==2.21.7`, `ansible-lint==26.11.1` et
  `yamllint==1.38.0` ;
- `commands` : `yamllint version.yml`, puis `ansible-lint version.yml`, une
  commande par ligne.

`lint` n'est pas dans `envlist` : `tox` seul ne le lance pas, il se lance
avec `tox -e lint`.

Pour voir le lint échouer, remplacez dans `version.yml`
`ansible.builtin.debug:` par `debug:`, puis :

```bash
tox -e lint
```

```text
fqcn[action-core]: Use FQCN for builtin module actions (debug).
version.yml:7:7 Use `ansible.builtin.debug` or `ansible.legacy.debug` instead.

lint: exit 2 (2.08 seconds) ...> ansible-lint version.yml pid=99238
  lint: FAIL code 2 (5.52=setup[3.38]+cmd[0.05,2.08] seconds)
  evaluation failed :( (5.53 seconds)
```

Remettez `ansible.builtin.debug:`. Le lint repasse :

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'.
  lint: OK (2.07=setup[0.02]+cmd[0.05,1.99] seconds)
```

## 📚 Exercice 6 : en parallèle, ou pas

`tox -p auto` lance les environnements en même temps, un par processeur :

```bash
tox -p auto
```

Sur ce playbook, les trois environnements passent, mais chacun prend moins
d'une seconde : il n'y a rien à gagner.

Avec Molecule, c'est différent. Les trois environnements lancent le même
scénario, qui crée le même conteneur `instance-alma10` et range son état
au même endroit. En parallèle, ils se marchent dessus. Les trois échouent
avec des erreurs comme :

```text
[ERROR]: Task failed: Command execution failed: Container 'instance-alma10' not found
  ansible2.19: FAIL code 2 (12.11=setup[4.07]+cmd[8.04] seconds)
  ansible2.20: FAIL code 2 (12.22=setup[4.24]+cmd[7.98] seconds)
  ansible2.21: FAIL code 2 (12.30=setup[4.08]+cmd[8.22] seconds)
```

Pour une matrice Molecule, lancez `tox` sans `-p` : les versions passent
l'une après l'autre, environ une minute chacune. Pour aller plus vite, la CI
peut lancer chaque `tox -e` sur une machine séparée.

## 🔁 Avec Molecule : ce que l'environnement doit contenir

Dans le challenge, la commande devient `molecule test`. Chaque environnement
doit alors installer tout ce que le scénario emploie, en plus
d'ansible-core : `molecule`, et `pytest-testinfra` puisque le scénario
vérifie le rôle avec testinfra. Sans `pytest-testinfra`, tout passe jusqu'à
verify, qui échoue :

```text
ERROR: usage: pytest [options] [file_or_dir] [file_or_dir] [...]
pytest: error: unrecognized arguments: --ansible-inventory --connection
CRITICAL Verifier tests failed
```

pytest est bien là, mais sans l'extension testinfra, il ne connaît pas les
options que Molecule lui passe.

## 🧹 Nettoyage

```bash
cd ..
rm -r essai
```

Les environnements de `essai/.tox/` partent avec le dossier.

## 🔍 Observations à noter

- Un environnement tox est un dossier `.tox/<nom>/` réutilisé d'un lancement
  à l'autre. tox le recrée quand ses `deps` changent.
- La version exacte dans chaque section dit sur quoi porte un résultat vert.
  Une plage installe la dernière version publiée.
- Pas de tiret entre `ansible` et la version dans le nom d'un
  environnement.
- Un environnement `lint` à part échoue vite, sans monter d'instance.
- `tox -p` ne convient qu'aux environnements qui ne partagent rien.

## 🤔 Questions

1. Vos trois environnements sont verts. Une 2.22 sort. Que modifiez-vous dans
   `tox.ini` pour la tester, et que gardez-vous ?
2. `ansible2.20` échoue et les deux autres passent. Par quelle commande
   rejouez-vous ce seul cas pendant que vous corrigez le rôle ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md).

## 💡 Pour aller plus loin

- `tox -e ansible2.21 -- --destroy=never` : ce qui suit `--` n'est transmis
  aux commandes que si elles contiennent `{posargs}`, par exemple
  `molecule test {posargs}`.
- `tox-uv` remplace pip par uv pour créer les environnements plus vite.
