# Un pipeline CI/CD pour vos Execution Environments

> 💡 **Ce lab ne touche aucune VM.** Tout se passe sur votre poste, et aucun
> pipeline n'est lancé sur GitHub ni sur GitLab : vous écrivez les fichiers,
> les outils locaux les contrôlent. Il vous faut `git`, `mise` et un accès à
> Internet (pour lire les tags des actions sur github.com et pour télécharger
> la base de vulnérabilités de Trivy, près de 2 Go sur le disque au premier
> scan).

## 🧠 Rappel

🔗 [**Pipeline CI d'un EE : build, scan, signature, publication**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/execution-environments/exec-playbook/#pipeline-github-actions)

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
4. Couper la persistance du jeton de `actions/checkout`.
5. Lancer Trivy en local et lire son code de retour.
6. Enchaîner des jobs GitLab CI avec `stage:` et `needs:`.

## 🔧 Préparation

Les exercices se font dans un dossier d'essai, hors du dépôt de formation. Le
challenge, lui, se fait dans `challenge/work/` du lab.

```bash
mkdir ~/essai-ci
cd ~/essai-ci
git init
mise use aqua:rhysd/actionlint@1.7.12 aqua:aquasecurity/trivy@0.77.0
```

`mise use` installe les deux outils dans les versions épinglées par le dépôt de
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

🔍 **Observation** : demander toujours le tag et sa forme `^{}` donne la bonne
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

🔍 **Observation** : passée par `env:`, la valeur arrive dans une variable
d'environnement. Le shell la lit comme une donnée et ne l'exécute jamais.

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

🔍 **Observation** : `permissions: {}` en haut retire tout droit par défaut.
Chaque job doit alors demander ce qu'il utilise, et un job qui n'a rien demandé
n'a rien. Dans le challenge, le job qui publie l'image demande en plus
`packages: write` pour pousser dans `ghcr.io` et `id-token: write` pour obtenir
le jeton OIDC de la signature sans clé.

## 📚 Exercice 4 : le jeton après le checkout

Par défaut, `actions/checkout` garde le jeton du job après avoir récupéré le
code. Sous l'étape `uses: actions/checkout@v4`, ajoutez une clé `with:` avec
`persist-credentials: false`. Relancez `actionlint` : il rend toujours 0.

**Question** : sans ce réglage, à quoi sert ce jeton gardé, et qui peut s'en
servir ?

<details><summary>Réponse</summary>

Le README de `actions/checkout` l'explique : le jeton est conservé dans la
configuration git locale pour que les étapes suivantes puissent lancer des
commandes git authentifiées, par exemple `git push`. Il n'est retiré qu'au
nettoyage de fin de job. Toute étape qui suit le checkout peut donc pousser
avec lui, y compris le code d'une action tierce ou un script compromis. Depuis
la version 6 de l'action, le jeton n'est plus écrit directement dans
`.git/config` mais dans un fichier à part, sous `$RUNNER_TEMP` : il reste
utilisable de la même façon. Un pipeline qui ne pousse rien par git n'en a
aucun besoin.

</details>

🔍 **Observation** : actionlint n'a rien dit sur `actions/checkout@v4`. Il
vérifie la syntaxe, les droits et les expressions, pas l'épinglage. Il signale
seulement une version trop ancienne pour les runners de GitHub, par exemple
`actions/checkout@v2`. Remplacez `v4` par `v2` et relancez pour le voir, puis
remettez `v4`. Le contrôle de l'épinglage, c'est le `git ls-remote` de
l'exercice 1.

## 📚 Exercice 5 : un scan qui bloque

Une image ancienne va servir de cobaye : `alpine:3.10`, une version d'Alpine
qui ne reçoit plus de correctifs. Trivy télécharge l'image lui-même, rien
n'est ajouté à vos images locales.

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

Relancez la même commande en ajoutant `--exit-code 1`, puis `echo $?`. Le code
de retour vaut maintenant 1 : c'est ce code qui arrête un job.

Scannez enfin une image récente, `docker.io/library/alpine:3.23`, avec les
mêmes options. **Prédisez** avant de lancer.

<details><summary>Réponse</summary>

Une image récente n'est pas forcément propre. Si la base de Trivy connaît une
faille `HIGH` ou `CRITICAL` dans l'un de ses paquets, le code de retour vaut
1, et le nombre change d'un jour à l'autre avec la base. Regardez la colonne
`Fixed Version` : quand elle porte une version, reconstruire l'image avec les
paquets à jour corrige la faille. C'est pour cela qu'un EE se reconstruit
régulièrement en CI, même quand sa recette ne change pas.

</details>

🔍 **Observation** : le début du rapport signale aussi que Trivy cherche les
secrets dans l'image (`[secret] Secret scanning is
enabled`). L'option `--scanners vuln` limite le scan aux vulnérabilités, ce qui
le rend plus rapide.

## 📚 Exercice 6 : enchaîner des jobs GitLab CI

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

Aucun outil local ne valide un `.gitlab-ci.yml` : c'est GitLab qui le fait, au
push ou dans l'éditeur de pipeline. Voici trois variantes du job `paquet`.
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

🔍 **Observation** : la règle `if: $CI_COMMIT_TAG` ne garde le job `envoi`
que dans les pipelines lancés par un tag. Une branche ou une merge request ne
publie rien.

## 🧹 Nettoyage

```bash
cd ~
rm -rf ~/essai-ci
```

La base de vulnérabilités de Trivy reste dans `~/.cache/trivy`, commune à tous
vos scans. `trivy clean --vuln-db` la supprime si vous voulez récupérer la
place. Le prochain scan la téléchargera de nouveau.

## 🔍 Observations à noter

- Le SHA à épingler est celui de la ligne `^{}` quand elle existe, sinon celui
  de la seule ligne rendue.
- Une valeur écrite par un tiers passe par `env:`, jamais directement dans
  `run:`.
- `permissions: {}` en haut du workflow, puis les droits utiles job par job.
- actionlint ne contrôle pas l'épinglage des actions.
- Trivy ne fait échouer un job qu'avec `--exit-code 1`.
- `needs: []` libère un job de toute dépendance.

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
