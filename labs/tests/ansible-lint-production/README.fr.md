# `ansible-lint` en profil production, avec pre-commit

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Ce lab ne touche aucune VM : tout se passe sur votre poste. Il vous faut
> trois outils, installés avec `pipx` :
>
> ```bash
> pipx install ansible-lint==26.11.1
> pipx install yamllint==1.38.0
> pipx install pre-commit==4.7.0
> ```
>
> `pipx install ansible-lint` installe aussi `ansible-core` dans le même
> environnement. Le dernier exercice télécharge des hooks depuis GitHub : il
> demande un accès à Internet. Il crée aussi un commit : votre identité git
> doit être configurée (`git config user.name` et `git config user.email`
> affichent chacun une valeur).

## 🧠 Rappel

🔗 [**ansible-lint en mode production**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/ansible-lint-production-profile/)

`ansible-lint` lit vos playbooks et vos rôles et signale ce qui risque de mal
tourner : un module appelé par son nom court, une tâche sans nom, un mode de
fichier mal écrit, une commande qui se déclare toujours « changed ». Chaque
signalement porte le nom d'une règle, par exemple `fqcn[action-core]`, et
chaque règle a sa page de documentation.

Les règles sont rangées en **six profils**, du plus souple au plus strict :
`min`, `basic`, `moderate`, `safety`, `shared` et `production`. Chaque profil
reprend toutes les règles du précédent et en ajoute. `ansible-lint -P` affiche
la liste complète. L'outil décrit lui-même `production` comme le niveau exigé
pour qu'un contenu soit accepté comme contenu validé ou certifié dans Ansible
Automation Platform.

Deux autres outils complètent la chaîne :

- **yamllint** juge le YAML en tant que YAML (indentation, booléens ambigus,
  lignes trop longues), sans rien savoir d'Ansible ;
- **pre-commit** lance ces contrôles à chaque `git commit` et refuse le commit
  tant qu'un contrôle échoue.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lire un rapport d'`ansible-lint` et retrouver la règle derrière chaque ligne.
2. Fixer le profil et les exclusions dans un fichier `.ansible-lint`.
3. Écrire un `.yamllint` qui transforme un avertissement en erreur.
4. Brancher ces contrôles dans pre-commit, avec un hook qui bloque les clés
   privées.

## 🔧 Préparation

Les exercices se font dans un dossier d'essai, en dehors du dépôt de
formation. Le challenge, lui, se fait dans le dossier du lab.

```bash
mkdir ~/essai-lint
cd ~/essai-lint
git init
```

Le dépôt git sert à deux choses : `ansible-lint` s'en sert pour savoir où
commence votre projet, et pre-commit en a besoin à l'exercice 5.

## 📚 Exercice 1 : lire un rapport

Créez `~/essai-lint/site.yml` avec ce contenu. Il fonctionne, mais il est écrit
à la va-vite :

```yaml
---
- name: Préparer le poste
  hosts: localhost
  gather_facts: no
  tasks:
    - lineinfile:
        path: /tmp/essai-lint.conf
        line: niveau=essai
        create: yes
        mode: 600

    - name: Lire le compte courant
      command: whoami
```

**Avant de lancer l'outil**, notez sur papier ce qui vous semble fautif dans ce
fichier. Puis lancez :

```bash
ansible-lint site.yml
```

Sortie obtenue (le texte peut se replier autrement selon la largeur de votre
terminal) :

```text
WARNING  Listing 7 violation(s) that are fatal
yaml[truthy]: Truthy value should be one of [false, true]
site.yml:4

fqcn[action-core]: Use FQCN for builtin module actions (lineinfile).
site.yml:6:7 Use `ansible.builtin.lineinfile` or `ansible.legacy.lineinfile` instead.

name[missing]: All tasks should be named.
site.yml:6 Task/Handler: lineinfile path=/tmp/essai-lint.conf line=niveau=essai create=True mode=600

risky-octal: `mode: 600` should have a string value with leading zero `mode: "01130"` or use symbolic mode.
site.yml:6 Task/Handler: lineinfile path=/tmp/essai-lint.conf line=niveau=essai create=True mode=600

yaml[truthy]: Truthy value should be one of [false, true]
site.yml:9

no-changed-when: Commands should not change things if nothing needs doing.
site.yml:12 Task/Handler: Lire le compte courant

fqcn[action-core]: Use FQCN for builtin module actions (command).
site.yml:13:7 Use `ansible.builtin.command` or `ansible.legacy.command` instead.

Read documentation for instructions on how to ignore specific rule violations.

# Rule Violation Summary

  1 name profile:basic tags:idiom
  2 yaml profile:basic tags:formatting,yaml
  1 risky-octal profile:basic tags:formatting
  1 no-changed-when profile:basic tags:command-shell,idempotency
  2 fqcn profile:basic tags:formatting

Failed: 7 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
```

🔍 **Observation** : chaque signalement donne la règle, puis le fichier et la
ligne. Comparez avec votre liste. Le cas `risky-octal` mérite qu'on s'y
arrête : sans guillemets, YAML lit `600` comme l'entier décimal 600, ce qui
vaut `1130` en octal. Le fichier n'aurait pas les droits `rw-------` que vous
pensiez demander.

Relancez maintenant avec le profil `basic`. **Prédisez d'abord** : y aura-t-il
plus ou moins de signalements, et lesquels resteront ?

```bash
ansible-lint --profile basic site.yml
```

Il en reste trois : les deux `yaml[truthy]` et le `name[missing]`. La dernière
ligne le dit :

```text
Failed: 3 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'basic' was required, but 'min' profile passed.
```

Le profil ne change pas votre fichier : il choisit les règles appliquées.
Sans option ni fichier de configuration, l'outil applique toutes ses règles et
vous dit quel profil le fichier atteint (`min` ici).

## 📚 Exercice 2 : fixer le profil dans `.ansible-lint`

Passer `--profile` à chaque commande, c'est compter sur la mémoire de chacun.
Le profil se déclare une fois dans un fichier `.ansible-lint`, à la racine du
projet, que l'outil lit tout seul.

Créez `~/essai-lint/.ansible-lint`. Il commence par `---` et contient une seule
clé : `profile`, avec la valeur `basic`. Lancez ensuite l'outil **sans aucun
argument** :

```bash
ansible-lint
```

Sans argument, l'outil parcourt tout le projet. Vous devez retrouver les trois
signalements de l'exercice 1 et, en dernière ligne, `Profile 'basic' was
required`.

Ajoutez maintenant un vieux fichier que personne ne maintient. Créez le dossier
`~/essai-lint/brouillon/` et, dedans, `vieux.yml` :

```yaml
---
- hosts: all
  tasks:
    - shell: echo ancien
```

Relancez `ansible-lint`. Le rapport compte désormais **6** signalements, dont
trois dans `brouillon/vieux.yml`.

Pour sortir un dossier du contrôle, `.ansible-lint` accepte la clé
`exclude_paths`, qui prend une liste de chemins. Ajoutez-la avec `brouillon/`
comme seul élément, puis relancez. **Prédisez** le nombre de signalements avant
de regarder.

Enfin, passez `profile` à `production` et relancez. La dernière ligne doit
être :

```text
Failed: 7 failure(s), 0 warning(s) in 2 files processed of 2 encountered. Profile 'production' was required, but 'min' profile passed.
```

🔍 **Observation** : `exclude_paths` sert à écarter ce que vous n'écrivez pas
(caches, dépendances téléchargées, fichiers générés). S'en servir pour cacher
votre propre code rouge revient à éteindre l'alarme. Même chose pour les clés
`skip_list` et `warn_list`, qui sautent ou rétrogradent des règles : un signalement
qu'on saute n'est pas corrigé.

## 📚 Exercice 3 : corriger jusqu'au vert

Corrigez `site.yml` jusqu'à ce que `ansible-lint` sorte en 0, en vous guidant
uniquement sur les messages. Relancez l'outil après chaque correction et
regardez le compte baisser. Quelques repères :

- un booléen YAML s'écrit `true` ou `false` ;
- le message `fqcn[action-core]` vous donne lui-même le nom complet à écrire ;
- un mode de fichier s'écrit en chaîne, entre guillemets, avec le zéro de tête ;
- une tâche qui ne fait que lire n'a rien changé : la clé `changed_when`
  permet de le dire ;
- la règle `ignore-errors`, que vous croiserez dans le challenge, refuse
  qu'une tâche ignore toutes ses erreurs : on dit laquelle est tolérée, avec
  `register` puis `failed_when`.

Le comportement du playbook ne doit pas changer : même fichier, même ligne,
même commande. Quand tout est corrigé :

```text
Passed: 0 failure(s), 0 warning(s) in 2 files processed of 2 encountered. Profile 'production' was required, and it passed.
```

Vérifiez aussi que le playbook tourne toujours :

```bash
ansible-playbook site.yml
```

Le play vise `localhost` : sans inventaire, Ansible prévient qu'il n'utilise
que la machine locale (`No inventory was parsed, only implicit localhost is
available`). Le `PLAY RECAP` doit finir en `failed=0`, et le fichier
`/tmp/essai-lint.conf` doit exister avec les droits `-rw-------`.

## 📚 Exercice 4 : yamllint, de l'avertissement à l'erreur

Créez `~/essai-lint/reglages.yml` :

```yaml
---
actif: yes
journal: no
```

Lancez yamllint, puis affichez son code retour :

```bash
yamllint reglages.yml
echo $?
```

Les deux lignes sont signalées en `warning` (règle `truthy`), et le code
retour vaut **0** : un avertissement ne fait pas échouer yamllint. **Prédisez**
le code retour avec l'option `--strict`, puis vérifiez :

```bash
yamllint --strict reglages.yml
echo $?
```

`--strict` fait échouer yamllint sur le moindre avertissement : le code retour
vaut 2.

L'autre façon de rendre une règle bloquante est de la régler dans un fichier
`.yamllint`. Créez `~/essai-lint/.yamllint` : il commence par `---`, déclare
`extends: default` pour repartir des règles par défaut, puis une clé `rules`.
Sous `rules`, réglez la règle `truthy` avec `level: error`. Relancez
`yamllint reglages.yml` sans `--strict` : les lignes passent en `error` et le
code retour vaut 1.

Lancez maintenant `ansible-lint`. Il lit lui aussi votre `.yamllint`, et il
n'est pas d'accord :

```text
WARNING  Found incompatible custom yamllint configuration (.yamllint), please either remove the file or edit it to comply with:
  - comments.min-spaces-from-content must be 1
  - comments-indentation must be false
  - braces.max-spaces-inside must be 1
  - octal-values.forbid-implicit-octal must be true
  - octal-values.forbid-explicit-octal must be true.

Read https://docs.ansible.com/projects/lint/rules/yaml/ for more details regarding why we have these requirements. Fix mode will not be available.
```

La dernière ligne compte : tant que cet avertissement reste,
`ansible-lint --fix` est désactivé.

Ajoutez ces cinq réglages sous `rules` dans votre `.yamllint`. Pour
`comments`, `braces` et `octal-values`, suivez la forme de `truthy` : la
règle, puis ses options en dessous. `comments-indentation` se règle
directement : `comments-indentation: false`. Relancez
`ansible-lint` jusqu'à ce que l'avertissement disparaisse. Corrigez enfin
`reglages.yml` avec `true` et `false` : `yamllint --strict reglages.yml` et
`ansible-lint` doivent tous les deux sortir en 0.

🔍 **Observation** : en YAML 1.1, `yes`, `no`, `on` et `off` sont des booléens.
Un `journal: no` destiné à être la chaîne « no » devient `False`. N'admettre que
`true` et `false` supprime ce piège. Vous allez en avoir besoin dans le
challenge : la règle `truthy` y accepte une option `allowed-values`, qui fixe la
liste des valeurs admises (voir la page de la règle dans la documentation de
yamllint).

## 📚 Exercice 5 : pre-commit bloque une clé privée

Un contrôle qu'on lance quand on y pense finit par ne plus être lancé.
pre-commit l'attache à `git commit`. Créez `~/essai-lint/.pre-commit-config.yaml` :

```yaml
---
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: detect-private-key
      - id: check-yaml
```

`rev` fige la version du dépôt de hooks. Sans elle, le même commit pourrait
passer aujourd'hui et échouer demain sans qu'une ligne de votre projet ait
bougé.

Installez le hook dans votre dépôt d'essai, puis fabriquez une fausse clé :

```bash
pre-commit install
ssh-keygen -t ed25519 -N "" -f cle-essai
```

Ajoutez tout et tentez un commit. **Prédisez** ce qui va se passer :

```bash
git add .
git commit -m "Premier essai"
```

Au premier passage, pre-commit télécharge et installe les hooks, puis :

```text
detect private key.......................................................Failed
- hook id: detect-private-key
- exit code: 1

Private key found: cle-essai

check yaml...............................................................Passed
```

Le commit n'a pas eu lieu. `detect-private-key` lit le contenu des fichiers,
pas leur nom : la même clé renommée en `notes.txt` est bloquée de la même
façon. Retirez les deux
fichiers de clé, puis refaites `git add .` et le même `git commit`. Les deux
hooks passent et le commit est créé.

🔍 **Observation** : une clé commitée reste dans l'historique git même après
suppression. La seule parade sûre est alors de la révoquer. Le hook évite d'en
arriver là.

Ajoutez maintenant yamllint. Dans `.pre-commit-config.yaml`, déclarez un
second dépôt sous `repos` : `https://github.com/adrienverge/yamllint`, avec
`rev: v1.38.0` et le hook `yamllint`. Un hook accepte une clé `args`, la liste
des options passées à l'outil. Donnez-lui votre fichier de règles
(`-c .yamllint`) et `--strict`, pour qu'un avertissement bloque lui aussi le
commit.

Remettez `actif: yes` dans `reglages.yml`, puis lancez `git add .` et
`git commit -m "Hook yamllint"`. **Prédisez** quel hook va échouer. Au premier
passage, pre-commit installe d'abord le hook yamllint, puis :

```text
detect private key.......................................................Passed
check yaml...............................................................Passed
yamllint.................................................................Failed
- hook id: yamllint
- exit code: 1

reglages.yml
  2:8       error    truthy value should be one of [false, true]  (truthy)
```

`git log --oneline` ne montre toujours que « Premier essai » : rien n'a été
commité. Remettez `true`, refaites `git add .` et le même `git commit` : les
trois hooks passent.

Le hook ne vit que dans `.git/hooks/` de ce dépôt-ci : chaque personne qui
clone un projet doit lancer `pre-commit install` une fois. Pour tout contrôler
d'un coup, sans commit, il existe `pre-commit run --all-files`.

## 🧹 Nettoyage

```bash
cd ~
rm -rf ~/essai-lint
rm -f /tmp/essai-lint.conf
```

Les hooks téléchargés restent dans le cache de pre-commit
(`~/.cache/pre-commit`), commun à tous vos projets. `pre-commit clean` le vide
en entier si vous voulez récupérer la place.

## 🔍 Observations à noter

- Le profil se déclare dans `.ansible-lint`, pas dans une commande : le poste,
  le hook et la CI appliquent alors la même règle.
- `exclude_paths` écarte ce que vous n'écrivez pas, jamais votre propre code.
- yamllint ne bloque sur un avertissement qu'avec `--strict` ou `level: error`.
- ansible-lint exige cinq réglages précis dans un `.yamllint` personnalisé, et
  il les liste lui-même.
- pre-commit fige ses hooks par `rev` et ne protège que les dépôts où
  `pre-commit install` a été lancé.

## 🤔 Questions de réflexion

1. Votre équipe veut passer d'un coup du profil `basic` au profil `production`
   sur un dépôt de cinquante rôles. Quel profil intermédiaire choisiriez-vous
   d'abord, et comment le lirez-vous dans le rapport ?
2. Un collègue propose d'ajouter `risky-octal` à `skip_list` « le temps de
   corriger ». Qu'est-ce que cela change pour les fichiers que vos rôles
   déposent sur les serveurs ?
3. Le hook pre-commit ne tourne que là où il a été installé. Que faut-il
   ajouter pour qu'un contributeur sans hook ne puisse pas fusionner du code
   rouge ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`ansible-lint --fix`** réécrit le fichier : sur le `site.yml` de
  l'exercice 1, il pose les noms complets des modules et remplace `yes` par
  `true`, mais il ne nomme pas les tâches, ne corrige pas le mode et n'ajoute
  pas `changed_when`. Relisez toujours le fichier après lui.
- **`pre-commit autoupdate`** passe chaque `rev` à la dernière version publiée
  du dépôt de hooks. À relire avant de committer, comme une mise à jour de
  dépendance.
- **Règles maison** : `ansible-lint -r <dossier>` charge des règles écrites en
  Python, par exemple pour interdire un module dans votre entreprise.
