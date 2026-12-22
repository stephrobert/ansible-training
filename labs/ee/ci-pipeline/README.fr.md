# Un pipeline CI/CD pour vos Execution Environments

> **Ce lab ne touche aucune VM.** Tout se passe sur votre poste, et aucun
> pipeline n'est lancé sur GitHub ni sur GitLab : vous écrivez les fichiers,
> les outils locaux les contrôlent. Il vous faut `git`, `mise`, `podman` et un
> accès à Internet (pour lire les tags des actions sur github.com et pour télécharger
> la base de vulnérabilités de Trivy, près de 2 Go sur le disque au premier
> scan).

## 🧠 Rappel

[**Pipeline CI d'un EE : build, scan, signature, publication**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/execution-environments/exec-playbook/#pipeline-github-actions)

Un EE construit à la main sur un portable n'est reconstruit par personne, et
personne ne peut prouver que l'image du registre est bien celle qui a été
construite. La CI règle les deux problèmes : elle reconstruit l'image à chaque
version, la scanne, la pousse et la signe, toujours de la même façon.

Ce pipeline a lui-même accès au registre et à des jetons. Il devient donc une
cible. Quatre réglages réduisent ce qu'un attaquant peut en tirer :

- **épingler chaque action sur un SHA de commit** : un tag `v4` peut être
  déplacé vers un autre code, pas un SHA ;
- **`permissions: {}`** au niveau du workflow, puis, dans chaque job, seulement
  les droits qu'il utilise ;
- **`persist-credentials: false`** sur `actions/checkout`, pour que le jeton
  ne reste pas à disposition des étapes suivantes ;
- **un scan bloquant** : Trivy rend un code de retour non nul dès qu'il trouve
  une faille de la gravité demandée, et le job s'arrête.

Deux outils se lancent en local : **actionlint** lit un workflow GitHub
Actions et signale les erreurs de syntaxe, les droits mal écrits et les
injections de script ; **Trivy** cherche les failles connues dans les paquets
d'une image.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Retrouver le SHA du commit derrière le tag d'une action, avec `git ls-remote`.
2. Lire un rapport d'actionlint et corriger une injection de script.
3. Réduire les droits d'un workflow avec `permissions:`.
4. Déclencher un workflow sur un tag et réserver un job aux tags.
5. Couper la persistance du jeton de `actions/checkout`.
6. Générer le contexte de construction d'un EE avec `ansible-builder create`.
7. Lancer Trivy en local, sur une image ou sur son archive, et lire son code de retour.
8. Enchaîner des jobs GitLab CI, leur passer un fichier et demander un jeton OIDC.

## 🔧 Préparation

Les exercices se font dans un dossier d'essai, hors du dépôt de formation. Le
challenge, lui, se fait dans `challenge/work/` du lab.

```bash
mkdir ~/essai-ci
cd ~/essai-ci
git init
mise use aqua:rhysd/actionlint@1.7.12 aqua:aquasecurity/trivy@0.77.0 pipx:ansible-builder@3.2.0
```

`mise use` installe les trois outils dans les versions épinglées par le dépôt de
formation et écrit un `mise.toml` dans le dossier d'essai : ils ne sont actifs
que dans ce dossier. `git init` sert à actionlint : sans option, il cherche les
workflows dans `.github/workflows/` à la racine du dépôt git.

## 📚 Exercice 1 : le SHA derrière un tag

Un `uses:` épinglé s'écrit avec le SHA de 40 caractères suivi du tag en
commentaire, par exemple `uses: owner/action@<sha> # v2.6.0`. Encore faut-il
le bon SHA.

Lisez les tags `v2.6.0` de l'action `ossf/scorecard-action` :

```bash
git ls-remote --tags https://github.com/ossf/scorecard-action v2.6.0 'v2.6.0^{}'
```

```text
56eaeac26fc540dfface1f07f79b9426f1956b4d	refs/tags/v2.6.0
23f22cd43608bae7a1f1fa2603d7314dee9538a5	refs/tags/v2.6.0^{}
```

Deux lignes, deux SHA différents. **Avant de lire la suite**, décidez lequel
vous mettriez dans `uses:`.

<details><summary>Réponse</summary>

Celui de la ligne `^{}`, `23f22cd4…`. Ce tag est **annoté** : c'est un objet
git à part entière, avec son auteur et son message, qui pointe vers un commit.
La première ligne donne le SHA de cet objet tag, la ligne `^{}` celui du commit
qu'il désigne. C'est ce commit qui contient le code de l'action.

</details>

Faites la même lecture pour le tag `v6.1.0` de `actions/cache`. **Prédisez**
le nombre de lignes avant de lancer la commande, puis vérifiez.

<details><summary>Réponse</summary>

Une seule ligne, `55cc8345863c7cc4c66a329aec7e433d2d1c52a9 refs/tags/v6.1.0`.
Ce tag est **léger** : ce n'est qu'un nom posé sur un commit, il n'y a pas
d'objet tag à déréférencer. Le SHA affiché est directement celui du commit.

</details>

**Observation** : demander toujours le tag et sa forme `^{}` donne la bonne
réponse dans les deux cas. S'il y a une ligne `^{}`, c'est elle. Sinon, la
seule ligne est déjà le commit. Le challenge compare chaque SHA de votre
workflow aux commits des tags de l'action et refuse le SHA d'un objet tag.

## 📚 Exercice 2 : une injection de script

Créez `~/essai-ci/.github/workflows/saluer.yml`. Ce workflow remercie l'auteur
de chaque pull request :

```yaml
---
name: Saluer
on:
  pull_request:
jobs:
  saluer:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Dire bonjour
        run: echo "Merci pour - ${{ github.event.pull_request.title }}"
```

Lancez actionlint depuis `~/essai-ci`, puis affichez son code de retour :

```bash
actionlint
echo $?
```

```text
.github/workflows/saluer.yml:11:37: "github.event.pull_request.title" is potentially untrusted. avoid using it directly in inline scripts. instead, pass it through an environment variable. see https://docs.github.com/en/actions/reference/security/secure-use#good-practices-for-mitigating-script-injection-attacks for more details [expression]
   |
11 |         run: echo "Merci pour - ${{ github.event.pull_request.title }}"
   |                                     ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1
```

Le message donne le fichier, la ligne, la colonne, puis le nom de la règle
entre crochets (`[expression]`). Le code de retour vaut 1.

**Avant de corriger**, réfléchissez : le titre d'une pull request est écrit par
n'importe qui. Que se passe-t-il si ce titre vaut `x"; env; echo "` ?

<details><summary>Réponse</summary>

GitHub remplace `${{ … }}` par le texte du titre **avant** de lancer le shell.
La ligne devient `echo "Merci pour - x"; env; echo ""`, et le shell exécute
`env`, qui affiche les variables du job. Le titre est devenu du code. À la
place de `env`, un attaquant met ce qu'il veut, avec les droits du job.

</details>

Corrigez comme le message le demande : ajoutez à l'étape une clé `env:` qui
déclare une variable `TITRE` avec la valeur
`${{ github.event.pull_request.title }}`, puis faites lire `$TITRE` par
`echo`. Relancez `actionlint` et `echo $?` : plus aucun message, et le code de
retour vaut 0.

**Observation** : passée par `env:`, la valeur arrive dans une variable
d'environnement. Le shell la lit comme une donnée et ne l'exécute jamais.

Dans le challenge, votre workflow est dans `challenge/work/`, qui n'est pas la
racine d'un dépôt git : la racine est celle du dépôt de formation, avec ses
propres workflows. Lancé sans argument, actionlint lirait ceux-là. Donnez-lui
le chemin de votre fichier : `actionlint .github/workflows/build-ee.yml`.

## 📚 Exercice 3 : des droits au plus juste

Sans clé `permissions:`, le jeton `GITHUB_TOKEN` d'un job reçoit les droits
par défaut du dépôt, qui peuvent aller jusqu'à l'écriture. Ce workflow ne fait
que lire le code.

Dans `saluer.yml`, ajoutez :

- au niveau du workflow, entre `on:` et `jobs:`, une clé `permissions` dont la
  valeur est un dictionnaire vide ;
- dans le job `saluer`, au même niveau que `runs-on`, une clé `permissions` qui
  donne la lecture du contenu du dépôt. Écrivez volontairement `content` au
  lieu de `contents`.

**Prédisez** ce que dira actionlint, puis lancez-le.

<details><summary>Réponse</summary>

```text
.github/workflows/saluer.yml:10:7: unknown permission scope "content". all available permission scopes are "actions", "artifact-metadata", "attestations", "checks", "contents", "deployments", "discussions", "id-token", "issues", "models", "packages", "pages", "pull-requests", "repository-projects", "security-events", "statuses" [permissions]
```

actionlint connaît la liste des droits et la donne en entier. Le numéro de
ligne dépend de l'endroit où vous avez posé la clé.

</details>

Corrigez en `contents`. Essayez ensuite la valeur `lire` à la place de `read` :
actionlint répond que les valeurs admises sont `read`, `write` et `none`.
Remettez `read` et relancez jusqu'au code de retour 0.

**Observation** : `permissions: {}` en haut retire tout droit par défaut.
Chaque job doit alors demander ce qu'il utilise, et un job qui n'a rien demandé
n'a rien. Dans le challenge, le job qui publie l'image demande en plus
`packages: write` pour pousser dans `ghcr.io` et `id-token: write` pour obtenir
le jeton OIDC de la signature sans clé.

## 📚 Exercice 4 : un job réservé aux tags

Le workflow du challenge contrôle chaque pull request, mais ne publie que pour
un tag. Vous allez faire la même chose avec `saluer.yml`.

Sous `on:`, à côté de `pull_request:`, ajoutez un déclencheur `push:` qui ne
réagit qu'aux tags qui commencent par `doc-`. La clé s'appelle `tags` et prend
une liste de motifs, ici `['doc-*']`. Sans clé `branches`, un push de branche
ne lance rien.

Ajoutez ensuite un second job, au même niveau que `saluer` :

```yaml
  annoncer:
    needs: saluer
    if: startsWith(github.ref, '???')
    runs-on: ubuntu-latest
    permissions: {}
    steps:
      - name: Annoncer la version
        env:
          VERSION: ${{ github.ref_name }}
        run: echo "Documentation $VERSION publiée"
```

`github.ref` vaut `refs/tags/<nom>` pour un tag et `refs/heads/<nom>` pour une
branche. Complétez le `???` pour que `annoncer` ne tourne que pour un tag
`doc-*`. Lancez `actionlint` : le code de retour doit valoir 0.

<details><summary>Réponse</summary>

`if: startsWith(github.ref, 'refs/tags/doc-')`

</details>

Écrivez maintenant `needs: salut` au lieu de `needs: saluer` et relancez
actionlint :

```text
.github/workflows/saluer.yml:21:3: job "annoncer" needs job "salut" which does not exist in this workflow [job-needs]
```

Le numéro de ligne dépend de votre fichier.

Remettez `saluer`. **Question** : sur une pull request, que fait le job
`annoncer` ?

<details><summary>Réponse</summary>

Il ne tourne pas. Le workflow démarre, `saluer` s'exécute, puis la condition de
`annoncer` est fausse : pour une pull request, `github.ref` vaut
`refs/pull/<numéro>/merge`. GitHub affiche le job comme ignoré (skipped). Sur un
tag `doc-1.0`, les deux jobs tournent, `annoncer` après `saluer`.

</details>

**Observation** : `needs:` fixe l'ordre et `if:` décide si le job tourne. Dans
le challenge, le job `publier` combine les deux : il attend `controler` et ne
tourne que pour un tag.

## 📚 Exercice 5 : le jeton après le checkout

Par défaut, `actions/checkout` garde le jeton du job après avoir récupéré le
code. Sous l'étape `uses: actions/checkout@v4` du job `saluer`, ajoutez une clé
`with:` avec `persist-credentials: false`. Relancez `actionlint` : il rend
toujours 0.

**Question** : sans ce réglage, à quoi sert ce jeton gardé, et qui peut s'en
servir ?

<details><summary>Réponse</summary>

Le README de `actions/checkout` l'explique : le jeton est conservé dans la
configuration git locale pour que les étapes suivantes puissent lancer des
commandes git authentifiées, par exemple `git push`. Il n'est retiré qu'au
nettoyage de fin de job. Toute étape qui suit le checkout peut donc s'en
servir, avec les droits du job : lire le dépôt avec `contents: read`, pousser
avec `contents: write`. Cela vaut aussi pour le code d'une action tierce ou
d'un script compromis. Où il est rangé dépend de la version de l'action : en
v4, celle de `saluer.yml`, il est écrit dans `.git/config` ; depuis la v6, donc
avec la v7 du challenge, il est dans un fichier à part sous `$RUNNER_TEMP`, et
reste utilisable de la même façon. Un job qui ne lance aucune commande git
authentifiée n'en a aucun besoin.

</details>

**Observation** : actionlint n'a rien dit sur `actions/checkout@v4`. Il
vérifie la syntaxe, les droits et les expressions, pas l'épinglage. Il signale
seulement une version trop ancienne pour les runners de GitHub, par exemple
`actions/checkout@v2`. Remplacez `v4` par `v2` et relancez pour le voir, puis
remettez `v4`. Le contrôle de l'épinglage, c'est le `git ls-remote` de
l'exercice 1.

## 📚 Exercice 6 : ce que prépare `ansible-builder create`

Le job de contrôle du challenge lance `ansible-builder create`, et pas
`ansible-builder build`. Dans `~/essai-ci`, créez le dossier `recette` et, dedans,
`execution-environment.yml` :

```yaml
---
version: 3
images:
  base_image:
    name: ghcr.io/ansible-community/community-ee-minimal:2.21.6-1
dependencies:
  galaxy:
    collections:
      - name: ansible.posix
        version: 2.2.2
```

Depuis `~/essai-ci/recette`, lancez :

```bash
ansible-builder create
```

```text
Complete! The build context can be found at: /home/<vous>/essai-ci/recette/context
```

**Question** : qu'est-ce qui a été créé, et quelle image a été construite ?
Regardez avec `ls -R context` et `podman images` avant de lire la réponse.

<details><summary>Réponse</summary>

Un dossier `context/`, avec un `Containerfile` et un sous-dossier `_build/` qui
porte `requirements.yml` et les scripts d'installation. Aucune image : `create`
ne lance ni podman ni docker, et la liste de `podman images` n'a pas bougé.
C'est `ansible-builder build` qui enchaîne `create` puis la construction.

</details>

Supprimez `context/`, puis remplacez `dependencies:` par `dependences:` dans la
recette. **Prédisez** ce que fera `ansible-builder create`, puis lancez-le
suivi de `echo $?`.

<details><summary>Réponse</summary>

Il échoue avec le code de retour 1 et ne crée pas `context/`. La sortie est
une longue trace Python ; le message utile est sur la dernière ligne :

```text
ansible_builder.exceptions.DefinitionError: Additional properties are not allowed ('dependences' was unexpected)
```

</details>

Remettez `dependencies:`. **Observation** : `create` contrôle la forme de la
recette (clés connues, version du schéma, fichiers de dépendances présents),
sans télécharger d'image. Il ne contrôle pas tout : une faute à l'intérieur de
`galaxy:`, par exemple `collection:` au lieu de `collections:`, passe sans
erreur et ne se verrait qu'à la construction. Le challenge s'en sert comme
contrôle rapide sur chaque pull request, avec la lecture du dépôt pour seul
droit.

Revenez dans le dossier d'essai pour la suite :

```bash
cd ~/essai-ci
```

## 📚 Exercice 7 : un scan qui bloque

Une image ancienne va servir de cobaye : `alpine:3.10`, une version d'Alpine
qui ne reçoit plus de correctifs. Pour ce premier scan, Trivy télécharge
l'image lui-même, rien n'est ajouté à vos images locales.

**Prédisez** le code de retour de ce scan, qui cherche les failles de gravité
`HIGH` et `CRITICAL` :

```bash
trivy image --severity HIGH,CRITICAL docker.io/library/alpine:3.10
echo $?
```

Au premier lancement, Trivy télécharge d'abord sa base de vulnérabilités. Le
rapport se termine par un tableau, précédé d'une ligne de ce type :

```text
Total: 1 (HIGH: 0, CRITICAL: 1)
```

<details><summary>Réponse</summary>

Le code de retour vaut **0**, malgré la faille critique. Sans autre option,
Trivy rapporte ce qu'il trouve mais ne fait échouer personne. Dans un pipeline,
ce scan s'afficherait en vert.

</details>

Dans un pipeline GitLab, le job de scan ne voit pas l'image construite par le
job d'avant : il reçoit une archive de l'image. Fabriquez-en une avec l'image
cobaye :

```bash
podman pull docker.io/library/alpine:3.10
podman save -o alpine.tar docker.io/library/alpine:3.10
```

Lancez maintenant Trivy sur cette archive, toujours sur `HIGH` et `CRITICAL`,
mais cette fois pour qu'il échoue s'il trouve. Deux options à ajouter :
`--input` remplace le nom de l'image par le chemin de l'archive, et
`--exit-code 1` fixe le code de retour quand une faille est trouvée. Affichez
ensuite le code de retour avec `echo $?`.

<details><summary>Réponse</summary>

```bash
trivy image --input alpine.tar --severity HIGH,CRITICAL --exit-code 1
```

Le rapport porte sur `alpine.tar (alpine 3.10.9)`, avec la même ligne
`Total: 1 (HIGH: 0, CRITICAL: 1)`. Le code de retour vaut **1** : c'est ce code
qui arrête un job.

</details>

Supprimez l'image locale avec `podman rmi docker.io/library/alpine:3.10`, puis
lancez `podman load -i alpine.tar`. **Prédisez** : `podman images` montre-t-il
de nouveau l'image ?

<details><summary>Réponse</summary>

Oui. `podman load` se termine par `Loaded image: docker.io/library/alpine:3.10`,
et l'image revient sous le même nom. C'est le geste du job qui pousse, dans le
pipeline GitLab du challenge : il recharge l'archive, puis lance `podman push`.

</details>

Scannez enfin une image récente, `docker.io/library/alpine:3.23`, avec
`--severity HIGH,CRITICAL --exit-code 1`. **Prédisez** avant de lancer.

<details><summary>Réponse</summary>

Une image récente n'est pas forcément propre. Si la base de Trivy connaît une
faille `HIGH` ou `CRITICAL` dans l'un de ses paquets, le code de retour vaut
1, et le nombre change d'un jour à l'autre avec la base. Regardez la colonne
`Fixed Version` : quand elle porte une version, reconstruire l'image avec les
paquets à jour corrige la faille. C'est pour cela qu'un EE se reconstruit
régulièrement en CI, même quand sa recette ne change pas.

</details>

**Observation** : le début du rapport signale aussi que Trivy cherche les
secrets dans l'image (`[secret] Secret scanning is
enabled`). L'option `--scanners vuln` limite le scan aux vulnérabilités, ce qui
le rend plus rapide.

## 📚 Exercice 8 : enchaîner des jobs GitLab CI

GitLab range les jobs en **stages** joués dans l'ordre. La clé `needs:`
précise de quels jobs un job dépend : il démarre dès qu'ils ont réussi, sans
attendre le reste du stage précédent.

Créez `~/essai-ci/.gitlab-ci.yml` et complétez les `???` pour que `paquet`
tourne après `lint`, et `envoi` après `paquet` :

```yaml
---
stages: [verifier, construire, publier]

lint:
  stage: verifier
  script: [echo lint]

paquet:
  stage: ???
  needs: ???
  script: [echo build]

envoi:
  stage: ???
  needs: ???
  rules:
    - if: $CI_COMMIT_TAG
  script: [echo push]
```

<details><summary>Réponse</summary>

`paquet` : `stage: construire` et `needs: [lint]`. `envoi` : `stage: publier`
et `needs: [paquet]`.

</details>

actionlint ne lit pas `.gitlab-ci.yml` : c'est GitLab qui le valide, au push ou
dans l'éditeur de pipeline. Voici trois variantes du job `paquet`.
**Prédisez** pour chacune si GitLab accepte le fichier.

1. `needs: [envoi]`
2. `needs: [lnit]`
3. `needs: []`

<details><summary>Réponse</summary>

1. Refusé : `paquet job: need envoi is not defined in current or prior
   stages`. Un job ne peut dépendre que d'un job du même stage ou d'un stage
   précédent.
2. Refusé : `paquet job: undefined need: lnit`. Une faute de frappe dans un
   nom de job casse tout le pipeline.
3. Accepté, et c'est le piège : `needs: []` veut dire « ne dépend de rien ».
   `paquet` démarre dès le lancement du pipeline, en même temps que `lint`, et
   un `lint` rouge ne l'arrête plus.

</details>

Reprenez le fichier corrigé. Le job `paquet` produit un fichier : remplacez son
`script:` par `[echo build > paquet.txt]`, et celui d'`envoi` par
`[cat paquet.txt]`. **Prédisez** : dans un pipeline lancé par un tag, `envoi`
trouve-t-il `paquet.txt` ?

<details><summary>Réponse</summary>

Non. Chaque job démarre dans son propre environnement, à partir du contenu du
dépôt : un fichier écrit par un autre job n'y est pas. `cat` échoue, et le job
`envoi` aussi.

</details>

Pour transmettre le fichier, `paquet` doit le déclarer comme **artefact** :
GitLab le conserve alors et le dépose dans les jobs qui l'attendent. Ajoutez au
job `paquet` une clé `artifacts:` avec une sous-clé `paths:`, qui liste
`paquet.txt`.

<details><summary>Réponse</summary>

```yaml
  artifacts:
    paths: [paquet.txt]
```

</details>

Intercalez maintenant une relecture. Ajoutez un stage `relire` entre
`construire` et `publier`, puis un job `relecture` dans ce stage, qui attend
`paquet` et lance `cat paquet.txt`. Faites attendre `relecture` par `envoi`, à
la place de `paquet`. **Prédisez** : `relecture` trouve-t-il `paquet.txt` ? Et
`envoi` ?

<details><summary>Réponse</summary>

`relecture` le trouve : il attend `paquet`, qui déclare l'artefact. `envoi` ne
le trouve plus. Un job qui déclare `needs:` ne reçoit que les artefacts des
jobs qu'il attend, ici `relecture`, qui n'en déclare aucun. Pour faire suivre
le fichier, `relecture` doit le redéclarer avec le même bloc `artifacts:`.

</details>

Dans le challenge, le fichier à transmettre est l'image elle-même, en archive :
les gestes `podman save` et `podman load` de l'exercice 7. Le job de scan est
le job intermédiaire, il redéclare donc l'archive.

Reste la signature. Le job qui signe sans clé a besoin d'un jeton OIDC, que
GitLab ne fournit que sur demande. Ajoutez au job `envoi` ce jeton d'essai :

```yaml
  id_tokens:
    JETON_DOC:
      aud: ???
```

Le nom `JETON_DOC` est libre : GitLab crée dans le job une variable de ce nom,
qui contient le jeton. L'audience dit à quel service le jeton est destiné.
Complétez le `???` pour un jeton que cosign pourra présenter à Sigstore.

<details><summary>Réponse</summary>

`aud: sigstore`. Cosign lit le jeton tout seul quand la variable s'appelle
`SIGSTORE_ID_TOKEN` : c'est le nom à donner au jeton dans le challenge.

</details>

Chaque job repart aussi sans identifiants : un job qui pousse doit se
connecter au registre avant `podman push`. Imaginez que `envoi` pousse vers
`registry.example.com`, avec l'identifiant dans la variable `$REG_USER` et le
mot de passe dans `$REG_PASSWORD`.

Le `script:` d'`envoi` est écrit entre crochets, `[cat paquet.txt]`, ce qui ne
laisse pas de place à une seconde commande. Réécrivez-le d'abord en liste, un
tiret par commande sur sa propre ligne. Ajoutez ensuite, en premier élément,
cette ligne de connexion, et complétez les `???` :

```yaml
    - echo "???" | podman login -u ??? --password-stdin ???
```

<details><summary>Réponse</summary>

```yaml
  script:
    - echo "$REG_PASSWORD" | podman login -u "$REG_USER" --password-stdin registry.example.com
    - cat paquet.txt
```

Le mot de passe arrive par l'entrée standard (`--password-stdin`). Passé en
argument avec `-p`, il serait visible dans la liste des processus du runner.

</details>

`cosign login` prend les mêmes options, `-u` et `--password-stdin` : le job
qui signe se connecte de la même façon, parce que la signature est écrite dans
le registre.

**Observation** : la règle `if: $CI_COMMIT_TAG` ne garde le job `envoi`
que dans les pipelines lancés par un tag. Une branche ou une merge request ne
publie rien. Dans le challenge, le registre est celui du projet GitLab, qui
fournit les variables `$CI_REGISTRY`, `$CI_REGISTRY_USER` et
`$CI_REGISTRY_PASSWORD`.

## 🧹 Nettoyage

La base de vulnérabilités de Trivy est dans `~/.cache/trivy`, commune à tous
vos scans. Si vous voulez récupérer la place, supprimez-la tant que vous êtes
encore dans `~/essai-ci`, le seul dossier où Trivy est installé :

```bash
trivy clean --vuln-db
```

Le prochain scan la téléchargera de nouveau. Retirez l'image de l'exercice 7,
puis le dossier d'essai, et placez-vous dans le dossier du challenge :

```bash
podman rmi docker.io/library/alpine:3.10
cd ~
rm -rf ~/essai-ci
cd $ANSIBLE_TRAINING/labs/ee/ci-pipeline/challenge/work
```

## 🔍 Observations à noter

- Le SHA à épingler est celui de la ligne `^{}` quand elle existe, sinon celui
  de la seule ligne rendue.
- Une valeur écrite par un tiers passe par `env:`, jamais directement dans
  `run:`.
- `permissions: {}` en haut du workflow, puis les droits utiles job par job.
- actionlint ne contrôle pas l'épinglage des actions, et il lui faut le chemin
  du fichier hors de la racine d'un dépôt git.
- `needs:` fixe l'ordre des jobs, `if:` décide si un job tourne.
- `ansible-builder create` écrit le contexte de construction, sans construire
  d'image.
- Trivy ne fait échouer un job qu'avec `--exit-code 1`.
- `trivy image --input` scanne une archive écrite par `podman save`, et
  `podman load` la recharge en image.
- `needs: []` libère un job de toute dépendance.
- Un fichier ne passe d'un job GitLab à l'autre que déclaré dans `artifacts:`,
  et seulement vers les jobs qui l'attendent par `needs:`.
- Cosign lit seul un jeton OIDC nommé `SIGSTORE_ID_TOKEN`, d'audience
  `sigstore`.
- Chaque job GitLab se connecte lui-même au registre où il écrit.

## 🤔 Questions de réflexion

1. Un mainteneur d'une action que vous utilisez déplace le tag `v2` vers un
   commit malveillant. Qu'est-ce qui change pour un workflow épinglé sur `@v2`,
   et pour un workflow épinglé sur un SHA ?
2. Trivy bloque votre pipeline sur une faille `HIGH` qui n'a pas encore de
   correctif (`Fixed Version` vide). Quelles options avez-vous, et laquelle
   laisse une trace que l'équipe relira ?
3. Pourquoi le job qui signe l'image a-t-il besoin de `id-token: write`, alors
   que le job de contrôle d'une pull request ne doit surtout pas l'avoir ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **zizmor** analyse un workflow sous l'angle de la sécurité, au-delà de ce
  que voit actionlint, par exemple les actions non épinglées.
- **Renovate** ou **Dependabot** tiennent à jour les SHA épinglés : ils ouvrent
  une pull request à chaque nouvelle version de l'action, avec le nouveau SHA
  et le tag en commentaire.
- **cosign verify** contrôle la signature d'une image avant de l'utiliser, en
  vérifiant l'identité du workflow qui l'a signée.
