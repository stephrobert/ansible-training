# Votre EE a été construit à la main, et il a neuf mois

## La situation

L'EE de l'équipe fait tourner toute la production. Il a été construit sur un
portable l'automne dernier et poussé avec un jeton personnel. Depuis, personne
ne l'a reconstruit, et personne ne peut prouver que l'image du registre est
celle qui a été construite.

L'équipe veut deux choses de la CI :

- à chaque **pull request**, un contrôle rapide de la recette, qui ne peut rien
  écrire nulle part ;
- à chaque **tag `v*`**, une publication complète : construction, scan
  bloquant, push, puis signature. Elle ne part que si le contrôle est passé.

Les deux pipelines sont livrés en squelette dans `challenge/work/`, avec la
recette de l'EE (`execution-environment.yml` et ses fichiers de dépendances).

## Ce qui est attendu

### `.github/workflows/build-ee.yml`

| Point | Attendu |
| --- | --- |
| Déclencheurs | `pull_request`, et `push` limité aux tags `v*`. Un push de branche ne lance rien. |
| Permissions | `{}` au niveau du workflow. |
| Job `controler` | Seulement `contents: read`. Il lance `ansible-builder create` sur la recette. |
| Job `publier` | Attend `controler` (`needs:`), ne tourne que pour un tag (`if:` sur `github.ref`). Droits : `contents: read`, `packages: write`, `id-token: write`, et rien d'autre. |
| Ordre dans `publier` | Construire (`ansible-builder build`, `docker build` ou `podman build`), scanner avec Trivy en bloquant sur `HIGH` et `CRITICAL`, se connecter à `ghcr.io` (`docker login` ou `podman login`, avec le jeton du job), pousser vers `ghcr.io` avec `docker push` ou `podman push`, puis signer avec `cosign sign`. |
| Checkout | `persist-credentials: false` dans chaque job. |
| Actions | Chaque `uses:` épinglé sur le SHA du **commit** d'un tag réel de l'action. |
| Syntaxe | `actionlint` ne signale rien. |

### `.gitlab-ci.yml`

| Point | Attendu |
| --- | --- |
| Stages | `controle`, `build`, `scan`, `push`, `sign`, dans cet ordre. |
| Jobs | Un job par stage. Chaque job n'attend que celui du stage précédent (`needs:`). |
| Contrôle | Le job du stage `controle` lance `ansible-builder create` sur la recette. |
| Image entre les jobs | Chaque job tourne dans son propre conteneur : l'image construite par `build` n'existe plus dans le job suivant. `build` l'enregistre en archive (`podman save` ou `docker save`) et la déclare dans `artifacts: paths:`. |
| Scan | Trivy lit l'archive (`trivy image --input …`) avec `--exit-code 1`, et redéclare l'archive en artefact : `push` n'attend que le scan. |
| Push | Charge l'archive (`podman load` ou `docker load`), se connecte au registre du projet (`podman login`, avec `$CI_REGISTRY_USER` et `$CI_REGISTRY_PASSWORD`), puis pousse l'image. |
| Signature | Se connecte lui aussi au registre (`cosign login`), car la signature y est écrite, puis lance `cosign sign`. Il demande un jeton OIDC : sous `id_tokens:`, un jeton nommé `SIGSTORE_ID_TOKEN`, d'audience `aud: sigstore`. |
| Push et signature | Seulement pour un tag : `rules:` avec `if: $CI_COMMIT_TAG`, et aucune autre règle. |

Les tests lisent la structure des deux fichiers. Ils lancent aussi `actionlint`
et comparent chaque SHA aux tags de l'action, par `git ls-remote`. Ce dernier
contrôle demande un accès à github.com.

## Bloqué ?

```bash
dsoxlab hint ee-ci-pipeline
```

Les indices sont progressifs et coûtent des points.

## Validation

```bash
dsoxlab check ee-ci-pipeline
```

## Remise à zéro

```bash
dsoxlab clean ee-ci-pipeline
```
