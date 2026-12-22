# A CI/CD pipeline for your Execution Environments

> **This lab touches no VM.** Everything happens on your workstation, and no
> pipeline runs on GitHub or GitLab: you write the files, local tools check
> them. You need `git`, `mise`, `podman` and Internet access (to read action tags on
> github.com and to download the Trivy vulnerability database, close to 2 GB on
> disk at the first scan).

## 🧠 Reminder

[**CI pipeline for an EE: build, scan, sign, publish**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/execution-environments/exec-playbook/#pipeline-github-actions)

An EE built by hand on a laptop is rebuilt by nobody, and nobody can prove that
the image in the registry is the one that was built. CI solves both problems:
it rebuilds the image for every release, scans it, pushes it and signs it,
always the same way.

The pipeline itself has access to the registry and to tokens, so it becomes a
target. Four settings limit what an attacker can get out of it:

- **pin each action to a commit SHA**: a `v4` tag can be moved to other code,
  a SHA cannot;
- **`permissions: {}`** at workflow level, then, in each job, only the
  permissions it uses;
- **`persist-credentials: false`** on `actions/checkout`, so that the token is
  not left available to the following steps;
- **a blocking scan**: Trivy returns a non-zero exit code as soon as it finds a
  vulnerability of the requested severity, and the job stops.

Two tools run locally: **actionlint** reads a GitHub Actions workflow and
reports syntax errors, misspelled permissions and script injections; **Trivy**
looks for known vulnerabilities in the packages of an image.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Find the commit SHA behind an action tag, with `git ls-remote`.
2. Read an actionlint report and fix a script injection.
3. Reduce the permissions of a workflow with `permissions:`.
4. Trigger a workflow on a tag and keep a job for tags only.
5. Turn off token persistence in `actions/checkout`.
6. Generate the build context of an EE with `ansible-builder create`.
7. Run Trivy locally, on an image or on its archive, and read its exit code.
8. Chain GitLab CI jobs, pass a file between them and request an OIDC token.

## 🔧 Setup

The exercises take place in a scratch directory, outside the training
repository. The challenge takes place in the lab's `challenge/work/`.

```bash
mkdir ~/essai-ci
cd ~/essai-ci
git init
mise use aqua:rhysd/actionlint@1.7.12 aqua:aquasecurity/trivy@0.77.0 pipx:ansible-builder@3.2.0
```

`mise use` installs the three tools in the versions pinned by the training
repository and writes a `mise.toml` in the scratch directory: they are only
active in that directory. `git init` is there for actionlint: with no option,
it looks for workflows in `.github/workflows/` at the root of the git
repository.

## 📚 Exercise 1: the SHA behind a tag

A pinned `uses:` is written with the 40-character SHA followed by the tag as a
comment, for example `uses: owner/action@<sha> # v2.6.0`. It still has to be
the right SHA.

Read the `v2.6.0` tags of the `ossf/scorecard-action` action:

```bash
git ls-remote --tags https://github.com/ossf/scorecard-action v2.6.0 'v2.6.0^{}'
```

```text
56eaeac26fc540dfface1f07f79b9426f1956b4d	refs/tags/v2.6.0
23f22cd43608bae7a1f1fa2603d7314dee9538a5	refs/tags/v2.6.0^{}
```

Two lines, two different SHAs. **Before reading on**, decide which one you
would put in `uses:`.

<details><summary>Answer</summary>

The one on the `^{}` line, `23f22cd4…`. This tag is **annotated**: it is a git
object of its own, with an author and a message, that points to a commit. The
first line gives the SHA of that tag object, the `^{}` line the SHA of the
commit it designates. That commit holds the action's code.

</details>

Do the same for the `v6.1.0` tag of `actions/cache`. **Predict** the number of
lines before running the command, then check.

<details><summary>Answer</summary>

A single line, `55cc8345863c7cc4c66a329aec7e433d2d1c52a9 refs/tags/v6.1.0`.
This tag is **lightweight**: it is only a name on a commit, there is no tag
object to dereference. The SHA shown is the commit itself.

</details>

**Observation**: always asking for the tag and its `^{}` form gives the
right answer in both cases. If there is a `^{}` line, use it. Otherwise the
only line is already the commit. The challenge compares each SHA of your
workflow with the commits of the action's tags and rejects the SHA of a tag
object.

## 📚 Exercise 2: a script injection

Create `~/essai-ci/.github/workflows/saluer.yml`. This workflow thanks the
author of each pull request:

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

Run actionlint from `~/essai-ci`, then print its exit code:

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

The message gives the file, the line, the column, then the rule name in square
brackets (`[expression]`). The exit code is 1.

**Before fixing it**, think: anyone can write the title of a pull request. What
happens if the title is `x"; env; echo "`?

<details><summary>Answer</summary>

GitHub replaces `${{ … }}` with the title text **before** starting the shell.
The line becomes `echo "Merci pour - x"; env; echo ""`, and the shell runs
`env`, which prints the job's variables. The title has become code. Instead of
`env`, an attacker puts whatever they want, with the job's permissions.

</details>

Fix it as the message asks: add an `env:` key to the step that declares a
`TITRE` variable with the value `${{ github.event.pull_request.title }}`, then
have `echo` read `$TITRE`. Run `actionlint` and `echo $?` again: no message
any more, and the exit code is 0.

**Observation**: passed through `env:`, the value arrives in an environment
variable. The shell reads it as data and never runs it.

In the challenge, your workflow is in `challenge/work/`, which is not the root
of a git repository: the root is the training repository, with its own
workflows. Run without an argument, actionlint would read those. Give it the
path of your file: `actionlint .github/workflows/build-ee.yml`.

## 📚 Exercise 3: just the permissions needed

Without a `permissions:` key, a job's `GITHUB_TOKEN` gets the repository's
default permissions, which can go as far as write access. This workflow only
reads the code.

In `saluer.yml`, add:

- at workflow level, between `on:` and `jobs:`, a `permissions` key whose value
  is an empty dictionary;
- in the `saluer` job, at the same level as `runs-on`, a `permissions` key that
  grants read access to the repository contents. Write `content` instead of
  `contents` on purpose.

**Predict** what actionlint will say, then run it.

<details><summary>Answer</summary>

```text
.github/workflows/saluer.yml:10:7: unknown permission scope "content". all available permission scopes are "actions", "artifact-metadata", "attestations", "checks", "contents", "deployments", "discussions", "id-token", "issues", "models", "packages", "pages", "pull-requests", "repository-projects", "security-events", "statuses" [permissions]
```

actionlint knows the list of permissions and prints all of it. The line number
depends on where you put the key.

</details>

Fix it to `contents`. Then try the value `lire` instead of `read`: actionlint
answers that the allowed values are `read`, `write` and `none`. Put `read`
back and run it again until the exit code is 0.

**Observation**: `permissions: {}` at the top removes every default
permission. Each job must then ask for what it uses, and a job that asked for
nothing gets nothing. In the challenge, the job that publishes the image also
asks for `packages: write` to push to `ghcr.io` and `id-token: write` to get
the OIDC token for keyless signing.

## 📚 Exercise 4: a job for tags only

The challenge workflow checks every pull request, but only publishes for a
tag. You are going to do the same with `saluer.yml`.

Under `on:`, next to `pull_request:`, add a `push:` trigger that only reacts to
tags starting with `doc-`. The key is called `tags` and takes a list of
patterns, here `['doc-*']`. Without a `branches` key, a branch push does not
start anything.

Then add a second job, at the same level as `saluer`:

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

`github.ref` is `refs/tags/<name>` for a tag and `refs/heads/<name>` for a
branch. Fill in the `???` so that `annoncer` only runs for a `doc-*` tag. Run
`actionlint`: the exit code must be 0.

<details><summary>Answer</summary>

`if: startsWith(github.ref, 'refs/tags/doc-')`

</details>

Now write `needs: salut` instead of `needs: saluer` and run actionlint again:

```text
.github/workflows/saluer.yml:21:3: job "annoncer" needs job "salut" which does not exist in this workflow [job-needs]
```

The line number depends on your file.

Put `saluer` back. **Question**: on a pull request, what does the `annoncer`
job do?

<details><summary>Answer</summary>

It does not run. The workflow starts, `saluer` runs, then the condition of
`annoncer` is false: for a pull request, `github.ref` is
`refs/pull/<number>/merge`. GitHub shows the job as skipped. On a `doc-1.0`
tag, both jobs run, `annoncer` after `saluer`.

</details>

**Observation**: `needs:` sets the order and `if:` decides whether the job
runs. In the challenge, the `publier` job combines both: it waits for
`controler` and only runs for a tag.

## 📚 Exercise 5: the token after the checkout

By default, `actions/checkout` keeps the job's token after fetching the code.
Under the `uses: actions/checkout@v4` step of the `saluer` job, add a `with:`
key with `persist-credentials: false`. Run `actionlint` again: it still returns 0.

**Question**: without this setting, what is the kept token for, and who can use
it?

<details><summary>Answer</summary>

The `actions/checkout` README explains it: the token is kept in the local git
configuration so that the following steps can run authenticated git commands,
for example `git push`. It is only removed by the end-of-job cleanup. Any step
after the checkout can therefore use it, with the job's permissions: read the
repository with `contents: read`, push with `contents: write`. That includes
the code of a third-party action or of a compromised script. Where it is
stored depends on the version of the action: in v4, the one in `saluer.yml`,
it is written into `.git/config`; since v6, so with the challenge's v7, it is
in a separate file under `$RUNNER_TEMP`, and remains usable the same way. A
job that runs no authenticated git command has no need for it.

</details>

**Observation**: actionlint said nothing about `actions/checkout@v4`. It
checks syntax, permissions and expressions, not pinning. It only reports a
version too old for GitHub's runners, for example `actions/checkout@v2`.
Replace `v4` with `v2` and run it again to see it, then put `v4` back. Pinning
is checked by the `git ls-remote` of exercise 1.

## 📚 Exercise 6: what `ansible-builder create` prepares

The challenge's check job runs `ansible-builder create`, not
`ansible-builder build`. In `~/essai-ci`, create the `recette` directory and,
inside it, `execution-environment.yml`:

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

From `~/essai-ci/recette`, run:

```bash
ansible-builder create
```

```text
Complete! The build context can be found at: /home/<you>/essai-ci/recette/context
```

**Question**: what was created, and which image was built? Look with
`ls -R context` and `podman images` before reading the answer.

<details><summary>Answer</summary>

A `context/` directory, with a `Containerfile` and a `_build/` subdirectory
that holds `requirements.yml` and the installation scripts. No image: `create`
runs neither podman nor docker, and the `podman images` list has not changed.
`ansible-builder build` is what chains `create` and the actual build.

</details>

Remove `context/`, then replace `dependencies:` with `dependences:` in the
recipe. **Predict** what `ansible-builder create` will do, then run it followed
by `echo $?`.

<details><summary>Answer</summary>

It fails with exit code 1 and does not create `context/`. The output is a long
Python traceback; the useful message is on the last line:

```text
ansible_builder.exceptions.DefinitionError: Additional properties are not allowed ('dependences' was unexpected)
```

</details>

Put `dependencies:` back. **Observation**: `create` checks the shape of the
recipe (known keys, schema version, dependency files present), without
downloading any image. It does not check everything: a typo inside `galaxy:`,
for example `collection:` instead of `collections:`, goes through without an
error and would only show at build time. The challenge uses it as a quick
check on every pull request, with read access to the repository as its only
permission.

Go back to the scratch directory for what follows:

```bash
cd ~/essai-ci
```

## 📚 Exercise 7: a scan that blocks

An old image will serve as a test subject: `alpine:3.10`, an Alpine version
that no longer receives fixes. For this first scan, Trivy downloads the image
itself, nothing is added to your local images.

**Predict** the exit code of this scan, which looks for `HIGH` and `CRITICAL`
vulnerabilities:

```bash
trivy image --severity HIGH,CRITICAL docker.io/library/alpine:3.10
echo $?
```

On its first run, Trivy first downloads its vulnerability database. The report
ends with a table, preceded by a line like this one:

```text
Total: 1 (HIGH: 0, CRITICAL: 1)
```

<details><summary>Answer</summary>

The exit code is **0**, despite the critical vulnerability. With no other
option, Trivy reports what it finds but fails nobody. In a pipeline, this scan
would show green.

</details>

In a GitLab pipeline, the scan job does not see the image built by the job
before it: it receives an archive of the image. Make one with the test image:

```bash
podman pull docker.io/library/alpine:3.10
podman save -o alpine.tar docker.io/library/alpine:3.10
```

Now run Trivy on this archive, still on `HIGH` and `CRITICAL`, but this time so
that it fails when it finds something. Two options to add: `--input` replaces
the image name with the path of the archive, and `--exit-code 1` sets the exit
code when a vulnerability is found. Then print the exit code with `echo $?`.

<details><summary>Answer</summary>

```bash
trivy image --input alpine.tar --severity HIGH,CRITICAL --exit-code 1
```

The report is about `alpine.tar (alpine 3.10.9)`, with the same
`Total: 1 (HIGH: 0, CRITICAL: 1)` line. The exit code is **1**: that code is
what stops a job.

</details>

Remove the local image with `podman rmi docker.io/library/alpine:3.10`, then
run `podman load -i alpine.tar`. **Predict**: does `podman images` show the
image again?

<details><summary>Answer</summary>

Yes. `podman load` ends with `Loaded image: docker.io/library/alpine:3.10`, and
the image is back under the same name. That is what the push job does in the
challenge's GitLab pipeline: it loads the archive again, then runs
`podman push`.

</details>

Finally, scan a recent image, `docker.io/library/alpine:3.23`, with
`--severity HIGH,CRITICAL --exit-code 1`. **Predict** before running it.

<details><summary>Answer</summary>

A recent image is not necessarily clean. If Trivy's database knows a `HIGH` or
`CRITICAL` vulnerability in one of its packages, the exit code is 1, and the
count changes from one day to the next with the database. Look at the
`Fixed Version` column: when it holds a version, rebuilding the image with
up-to-date packages fixes the vulnerability. That is why an EE is rebuilt
regularly in CI, even when its recipe does not change.

</details>

**Observation**: the start of the report also says that Trivy looks for
secrets in the image (`[secret] Secret scanning is enabled`). The
`--scanners vuln` option limits the scan to vulnerabilities, which makes it
faster.

## 📚 Exercise 8: chaining GitLab CI jobs

GitLab groups jobs into **stages** that run in order. The `needs:` key states
which jobs a job depends on: it starts as soon as they have succeeded, without
waiting for the rest of the previous stage.

Create `~/essai-ci/.gitlab-ci.yml` and fill in the `???` so that `paquet` runs
after `lint`, and `envoi` after `paquet`:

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

<details><summary>Answer</summary>

`paquet`: `stage: construire` and `needs: [lint]`. `envoi`: `stage: publier`
and `needs: [paquet]`.

</details>

actionlint does not read `.gitlab-ci.yml`: GitLab validates it, on push or in
the pipeline editor. Here are three variants of the `paquet` job. **Predict** for
each one whether GitLab accepts the file.

1. `needs: [envoi]`
2. `needs: [lnit]`
3. `needs: []`

<details><summary>Answer</summary>

1. Rejected: `paquet job: need envoi is not defined in current or prior
   stages`. A job can only depend on a job of the same stage or of an earlier
   stage.
2. Rejected: `paquet job: undefined need: lnit`. A typo in a job name breaks
   the whole pipeline.
3. Accepted, and that is the trap: `needs: []` means "depends on nothing".
   `paquet` starts as soon as the pipeline starts, at the same time as `lint`,
   and a red `lint` no longer stops it.

</details>

Take the corrected file again. The `paquet` job produces a file: replace its
`script:` with `[echo build > paquet.txt]`, and that of `envoi` with
`[cat paquet.txt]`. **Predict**: in a pipeline started by a tag, does `envoi`
find `paquet.txt`?

<details><summary>Answer</summary>

No. Each job starts in its own environment, from the repository content: a
file written by another job is not there. `cat` fails, and so does the `envoi`
job.

</details>

To pass the file on, `paquet` must declare it as an **artifact**: GitLab then
keeps it and drops it into the jobs that wait for it. Add to the `paquet` job
an `artifacts:` key with a `paths:` subkey that lists `paquet.txt`.

<details><summary>Answer</summary>

```yaml
  artifacts:
    paths: [paquet.txt]
```

</details>

Now insert a review step. Add a `relire` stage between `construire` and
`publier`, then a `relecture` job in that stage, which waits for `paquet` and
runs `cat paquet.txt`. Make `envoi` wait for `relecture` instead of `paquet`.
**Predict**: does `relecture` find `paquet.txt`? And `envoi`?

<details><summary>Answer</summary>

`relecture` finds it: it waits for `paquet`, which declares the artifact.
`envoi` no longer finds it. A job that declares `needs:` only receives the
artifacts of the jobs it waits for, here `relecture`, which declares none. To
pass the file on, `relecture` must declare it again with the same
`artifacts:` block.

</details>

In the challenge, the file to pass on is the image itself, as an archive: the
`podman save` and `podman load` steps of exercise 7. The scan job is the
intermediate job, so it declares the archive again.

Signing remains. The job that signs without a key needs an OIDC token, which
GitLab only provides on request. Add this test token to the `envoi` job:

```yaml
  id_tokens:
    JETON_DOC:
      aud: ???
```

The name `JETON_DOC` is free: GitLab creates a variable with that name in the
job, holding the token. The audience states which service the token is meant
for. Fill in the `???` for a token that cosign can present to Sigstore.

<details><summary>Answer</summary>

`aud: sigstore`. Cosign reads the token on its own when the variable is called
`SIGSTORE_ID_TOKEN`: that is the name to give the token in the challenge.

</details>

Each job also starts without credentials: a job that pushes must log in to the
registry before `podman push`. Imagine that `envoi` pushes to
`registry.example.com`, with the username in the `$REG_USER` variable and the
password in `$REG_PASSWORD`.

The `script:` of `envoi` is written between brackets, `[cat paquet.txt]`,
which leaves no room for a second command. First rewrite it as a list, one
dash per command on its own line. Then add this login line as the first item,
and fill in the `???`:

```yaml
    - echo "???" | podman login -u ??? --password-stdin ???
```

<details><summary>Answer</summary>

```yaml
  script:
    - echo "$REG_PASSWORD" | podman login -u "$REG_USER" --password-stdin registry.example.com
    - cat paquet.txt
```

The password comes through standard input (`--password-stdin`). Passed as an
argument with `-p`, it would show in the runner's process list.

</details>

`cosign login` takes the same options, `-u` and `--password-stdin`: the job
that signs logs in the same way, because the signature is written to the
registry.

**Observation**: the `if: $CI_COMMIT_TAG` rule keeps the `envoi` job only in
pipelines started by a tag. A branch or a merge request publishes nothing. In
the challenge, the registry is the GitLab project's own, which provides the
`$CI_REGISTRY`, `$CI_REGISTRY_USER` and `$CI_REGISTRY_PASSWORD` variables.

## 🧹 Cleanup

Trivy's vulnerability database is in `~/.cache/trivy`, shared by all your
scans. If you want the space back, remove it while you are still in
`~/essai-ci`, the only directory where Trivy is installed:

```bash
trivy clean --vuln-db
```

The next scan downloads it again. Remove the image from exercise 7, then the
scratch directory, and move to the challenge directory:

```bash
podman rmi docker.io/library/alpine:3.10
cd ~
rm -rf ~/essai-ci
cd $ANSIBLE_TRAINING/labs/ee/ci-pipeline/challenge/work
```

## 🔍 Things to note

- The SHA to pin is the one on the `^{}` line when it exists, otherwise the
  one on the only line returned.
- A value written by a third party goes through `env:`, never directly into
  `run:`.
- `permissions: {}` at the top of the workflow, then the useful permissions job
  by job.
- actionlint does not check action pinning, and it needs the path of the file
  outside the root of a git repository.
- `needs:` sets the order of jobs, `if:` decides whether a job runs.
- `ansible-builder create` writes the build context, without building any
  image.
- Trivy only fails a job with `--exit-code 1`.
- `trivy image --input` scans an archive written by `podman save`, and
  `podman load` turns it back into an image.
- `needs: []` frees a job from any dependency.
- A file only goes from one GitLab job to another when declared in
  `artifacts:`, and only to the jobs that wait for it through `needs:`.
- Cosign reads on its own an OIDC token named `SIGSTORE_ID_TOKEN`, with the
  `sigstore` audience.
- Each GitLab job logs in itself to the registry it writes to.

## 🤔 Questions to think about

1. A maintainer of an action you use moves the `v2` tag to a malicious commit.
   What changes for a workflow pinned to `@v2`, and for a workflow pinned to a
   SHA?
2. Trivy blocks your pipeline on a `HIGH` vulnerability that has no fix yet
   (empty `Fixed Version`). What options do you have, and which one leaves a
   trace the team will read again?
3. Why does the job that signs the image need `id-token: write`, while the job
   that checks a pull request must certainly not have it?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **zizmor** analyses a workflow from a security angle, beyond what actionlint
  sees, for example unpinned actions.
- **Renovate** or **Dependabot** keep pinned SHAs up to date: they open a pull
  request for each new version of the action, with the new SHA and the tag as
  a comment.
- **cosign verify** checks an image's signature before using it, by checking
  the identity of the workflow that signed it.
