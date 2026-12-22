# Your EE was built by hand, and it is nine months old

## The situation

The team's EE runs all of production. It was built on a laptop last autumn and
pushed with a personal token. Nobody has rebuilt it since, and nobody can prove
that the image in the registry is the one that was built.

The team wants two things from CI:

- on every **pull request**, a quick check of the recipe that cannot write
  anything anywhere;
- on every **`v*` tag**, a full release: build, blocking scan, push, then
  signature. It only starts if the check passed.

Both pipelines ship as skeletons in `challenge/work/`, next to the EE recipe
(`execution-environment.yml` and its dependency files).

## What is expected

### `.github/workflows/build-ee.yml`

| Point | Expected |
| --- | --- |
| Triggers | `pull_request`, and `push` limited to `v*` tags. A branch push starts nothing. |
| Permissions | `{}` at workflow level. |
| `controler` job | Only `contents: read`. It runs `ansible-builder create` on the recipe. |
| `publier` job | Waits for `controler` (`needs:`), only runs for a tag (`if:` on `github.ref`). Rights: `contents: read`, `packages: write`, `id-token: write`, and nothing else. |
| Order in `publier` | Build (`ansible-builder build`, `docker build` or `podman build`), scan with Trivy blocking on `HIGH` and `CRITICAL`, log in to `ghcr.io` (`docker login` or `podman login`, with the job token), push to `ghcr.io` with `docker push` or `podman push`, then sign with `cosign sign`. |
| Checkout | `persist-credentials: false` in every job. |
| Actions | Every `uses:` pinned on the SHA of the **commit** of a real tag of the action. |
| Syntax | `actionlint` reports nothing. |

### `.gitlab-ci.yml`

| Point | Expected |
| --- | --- |
| Stages | `controle`, `build`, `scan`, `push`, `sign`, in this order. |
| Jobs | One job per stage. Each job only waits for the job of the previous stage (`needs:`). |
| Control | The job of the `controle` stage runs `ansible-builder create` on the recipe. |
| Image between jobs | Each job runs in its own container: the image built by `build` no longer exists in the next job. `build` saves it as an archive (`podman save` or `docker save`) and declares it in `artifacts: paths:`. |
| Scan | Trivy reads the archive (`trivy image --input …`) with `--exit-code 1`, and declares the archive again as an artifact: `push` only waits for the scan. |
| Push | Loads the archive (`podman load` or `docker load`), logs in to the project registry (`podman login`, with `$CI_REGISTRY_USER` and `$CI_REGISTRY_PASSWORD`), then pushes the image. |
| Signature | Logs in to the registry as well (`cosign login`), since the signature is written there, then runs `cosign sign`. It requests an OIDC token: under `id_tokens:`, a token named `SIGSTORE_ID_TOKEN`, with audience `aud: sigstore`. |
| Push and signature | Only for a tag: `rules:` with `if: $CI_COMMIT_TAG`, and no other rule. |

The tests read the structure of both files. They also run `actionlint` and
compare every SHA with the tags of the action, through `git ls-remote`. That
last check needs access to github.com.

## Stuck?

```bash
dsoxlab hint ee-ci-pipeline
```

Hints are progressive and cost points.

## Validation

```bash
dsoxlab check ee-ci-pipeline
```

## Reset

```bash
dsoxlab clean ee-ci-pipeline
```
