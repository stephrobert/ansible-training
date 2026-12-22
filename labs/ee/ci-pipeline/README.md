# A CI/CD pipeline for your Execution Environments

> 💡 **This lab touches no VM.** Everything happens on your workstation, and no
> pipeline runs on GitHub or GitLab: you write the files, local tools check
> them. You need `git`, `mise` and Internet access (to read action tags on
> github.com and to download the Trivy vulnerability database, close to 2 GB on
> disk at the first scan).

## 🧠 Reminder

🔗 [**CI pipeline for an EE: build, scan, sign, publish**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/execution-environments/exec-playbook/#pipeline-github-actions)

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
4. Turn off token persistence in `actions/checkout`.
5. Run Trivy locally and read its exit code.
6. Chain GitLab CI jobs with `stage:` and `needs:`.

## 🔧 Setup

The exercises take place in a scratch directory, outside the training
repository. The challenge takes place in the lab's `challenge/work/`.

```bash
mkdir ~/essai-ci
cd ~/essai-ci
git init
mise use aqua:rhysd/actionlint@1.7.12 aqua:aquasecurity/trivy@0.77.0
```

`mise use` installs both tools in the versions pinned by the training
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

🔍 **Observation**: always asking for the tag and its `^{}` form gives the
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

🔍 **Observation**: passed through `env:`, the value arrives in an environment
variable. The shell reads it as data and never runs it.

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

🔍 **Observation**: `permissions: {}` at the top removes every default
permission. Each job must then ask for what it uses, and a job that asked for
nothing gets nothing. In the challenge, the job that publishes the image also
asks for `packages: write` to push to `ghcr.io` and `id-token: write` to get
the OIDC token for keyless signing.

## 📚 Exercise 4: the token after the checkout

By default, `actions/checkout` keeps the job's token after fetching the code.
Under the `uses: actions/checkout@v4` step, add a `with:` key with
`persist-credentials: false`. Run `actionlint` again: it still returns 0.

**Question**: without this setting, what is the kept token for, and who can use
it?

<details><summary>Answer</summary>

The `actions/checkout` README explains it: the token is kept in the local git
configuration so that the following steps can run authenticated git commands,
for example `git push`. It is only removed by the end-of-job cleanup. Any step
after the checkout can therefore push with it, including the code of a
third-party action or a compromised script. Since version 6 of the action, the
token is no longer written directly into `.git/config` but into a separate
file under `$RUNNER_TEMP`: it remains usable the same way. A pipeline that
pushes nothing through git has no need for it.

</details>

🔍 **Observation**: actionlint said nothing about `actions/checkout@v4`. It
checks syntax, permissions and expressions, not pinning. It only reports a
version too old for GitHub's runners, for example `actions/checkout@v2`.
Replace `v4` with `v2` and run it again to see it, then put `v4` back. Pinning
is checked by the `git ls-remote` of exercise 1.

## 📚 Exercise 5: a scan that blocks

An old image will serve as a test subject: `alpine:3.10`, an Alpine version
that no longer receives fixes. Trivy downloads the image itself, nothing is
added to your local images.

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

Run the same command again with `--exit-code 1`, then `echo $?`. The exit code
is now 1: that code is what stops a job.

Finally, scan a recent image, `docker.io/library/alpine:3.23`, with the same
options. **Predict** before running it.

<details><summary>Answer</summary>

A recent image is not necessarily clean. If Trivy's database knows a `HIGH` or
`CRITICAL` vulnerability in one of its packages, the exit code is 1, and the
count changes from one day to the next with the database. Look at the
`Fixed Version` column: when it holds a version, rebuilding the image with
up-to-date packages fixes the vulnerability. That is why an EE is rebuilt
regularly in CI, even when its recipe does not change.

</details>

🔍 **Observation**: the start of the report also says that Trivy looks for
secrets in the image (`[secret] Secret scanning is enabled`). The
`--scanners vuln` option limits the scan to vulnerabilities, which makes it
faster.

## 📚 Exercise 6: chaining GitLab CI jobs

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

No local tool validates a `.gitlab-ci.yml`: GitLab does it, on push or in the
pipeline editor. Here are three variants of the `paquet` job. **Predict** for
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

🔍 **Observation**: the `if: $CI_COMMIT_TAG` rule keeps the `envoi` job only in
pipelines started by a tag. A branch or a merge request publishes nothing.

## 🧹 Cleanup

```bash
cd ~
rm -rf ~/essai-ci
```

Trivy's vulnerability database stays in `~/.cache/trivy`, shared by all your
scans. `trivy clean --vuln-db` removes it if you want the space back. The next
scan downloads it again.

## 🔍 Things to note

- The SHA to pin is the one on the `^{}` line when it exists, otherwise the
  one on the only line returned.
- A value written by a third party goes through `env:`, never directly into
  `run:`.
- `permissions: {}` at the top of the workflow, then the useful permissions job
  by job.
- actionlint does not check action pinning.
- Trivy only fails a job with `--exit-code 1`.
- `needs: []` frees a job from any dependency.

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
