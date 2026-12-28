# Lab 75 — Auditing an Ansible role before adoption

> 💡 **Landing directly on this lab without having done the previous ones?**
> Prerequisite: Ansible installed. No VMs needed (purely local lab + reading).

## 🧠 Recap

🔗 [**Auditing a third-party Ansible role**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/auditer-role-existant/) (in French)

Before adopting a third-party role in your project (and therefore
**running it with `become: true`** on your production servers), put it
through an **audit checklist**. Third-party roles are **arbitrary
code** that will run as root on your machines.

| Risk | If not audited |
| --- | --- |
| Maintenance | Role abandoned for 3 years, Ansible 2.18 breaking change |
| Security | Unencrypted HTTP download, hardcoded secret |
| Quality | No idempotence, breaks on 2nd run |
| Compat | RHEL 7 only targets, your prod is RHEL 10 |

## 🎯 Objectives

By the end of this lab, you will know how to:

1. Evaluate a role on **6 axes**: maintainer, quality, security, tests,
   compat, idempotence.
2. Read `meta/main.yml` to identify the **supported platforms**.
3. Detect the classic **anti-patterns** (missing FQCN, hardcoded secrets,
   `command:` without `creates:`).
4. Compute a numeric **audit score** (9-10/10 = adopt).
5. **Decide**: adopt / fork / reject.

## 🔧 Preparation

The example role, `geerlingguy.docker`, is installed from its Git repository,
at the commit of its 8.0.1 release, never from Galaxy: the public server suffered
a security incident in December 2026, and nothing guarantees the content it
serves.

```bash
ansible-galaxy role install \
  git+https://github.com/geerlingguy/ansible-role-docker.git,5daab495728fb2b6fa35613039bd26b4034cf414,geerlingguy.docker \
  -p ~/audit-roles --no-deps
ls ~/audit-roles/geerlingguy.docker/
```

`--no-deps` installs no dependency: the role's dependencies are read in
`meta/main.yml` (here `dependencies: []`) and audited one by one. At the end of
the lab: `rm -rf ~/audit-roles`.

## ⚙️ Directory tree

```text
labs/galaxy/auditer-role-existant/
├── README.md
├── AUDIT_CHECKLIST.md       ← shipped checklist (to study)
├── roles/
│   └── webserver/            ← healthy example role (for comparison)
└── vendor/
    └── thirdparty_backup/    ← third-party role TO AUDIT (challenge)
```

## 📚 Exercise 1 — Read `AUDIT_CHECKLIST.md`

The checklist covers **6 sections**:

| Section | Key items |
| --- | --- |
| ✅ Maintainer | Author, last commit date, CHANGELOG |
| ✅ Code quality | meta/main.yml, argument_specs, FQCN, prefixed variables |
| ✅ Security | Secrets, HTTPS, checksum, permissions, become |
| ✅ Tests | molecule, verify, ansible-lint, CI/CD |
| ✅ Compatibility | Platforms, min_ansible_version, obsolete deps |
| ✅ Idempotence | changed=0 on 2nd run, justified changed_when |
| ✅ Maintainability | Comments, defaults, structure |

**Your turn.** Open `AUDIT_CHECKLIST.md`. How many points does it hold?
Which ones can you check without reading a single line of the role's code?

<details><summary>Answer</summary>

30 points. Five can be checked on the repository page, without opening the
code: the author, the last commit date, recent issues, the CHANGELOG and an
active CI.

</details>

## 📚 Exercise 2 — Practical audit of `geerlingguy.docker`

```bash
cd ~/audit-roles/geerlingguy.docker/

# Last commit date: the installed role has no .git folder,
# read it on the repository page (Commits tab) or in a clone.

# Check FQCN (find the non-FQCN ones)
grep -rE "^\s*-\s*(dnf|apt|copy|template|file|service):" tasks/

# Check presence of argument_specs
ls meta/argument_specs.yml 2>/dev/null

# Check molecule scenario
ls molecule/default/molecule.yml 2>/dev/null
```

🔍 **Observation**: `geerlingguy.docker` is a **widely used role**:
it should pass most of the checkpoints.

## 📚 Exercise 3 — Detect the classic red flags

Stay in `~/audit-roles/geerlingguy.docker/`. Each search targets an
anti-pattern from the Security or Quality section:

```bash
grep -rnE "(password|api_key|secret|token)" defaults/ tasks/ vars/
grep -rn "http://" defaults/ tasks/ vars/
```

Both commands find nothing and exit with code 1: no hardcoded secret, no
plain-text URL.

```bash
grep -rn -A6 "get_url:" tasks/
```

```text
tasks/setup-RedHat.yml:14:  get_url:
tasks/setup-RedHat.yml-15-    url: "{{ docker_yum_repo_url }}"
tasks/setup-RedHat.yml-16-    dest: "/etc/yum.repos.d/docker-{{ docker_edition }}.repo"
tasks/setup-RedHat.yml-17-    owner: root
tasks/setup-RedHat.yml-18-    group: root
tasks/setup-RedHat.yml-19-    mode: 0644
tasks/setup-RedHat.yml-20-  when: docker_add_repo | bool
--
tasks/docker-compose.yml:24:  get_url:
tasks/docker-compose.yml-25-    url: "{{ docker_compose_url }}"
tasks/docker-compose.yml-26-    dest: "{{ docker_compose_path }}"
tasks/docker-compose.yml-27-    mode: 0755
```

**Your turn.** Read these two tasks against the checklist. Which points fail?
Then do the same reading with `grep -rn -A4 -E "(command|shell):" tasks/`.

<details><summary>Answer</summary>

- Neither `get_url` has a `checksum:`: the downloaded file is not checked. The
  second one installs an executable binary (`mode: 0755`).
- The module is written `get_url`, not `ansible.builtin.get_url`: no FQCN. The
  search in exercise 2 missed it, since it only looked for six modules.
- The two `command:` found carry `changed_when: false`: they are reads
  (`zypper refresh`, `docker-compose --version`), so the point passes.

</details>

## 📚 Exercise 4 — Audit score

| Score | Decision |
| --- | --- |
| **9-10/10** sections OK | ✅ Adopt without reservation. |
| **7-8/10** | ⚠️ Acceptable with additional audit. |
| **5-6/10** | 🔧 Risky. Fork or look for an alternative. |
| **< 5/10** | ❌ Reject. Maintenance too costly. |

🔍 **Observation**: a score < 5/10 on a third-party role is a strong signal
to **write your own** rather than inherit the technical debt.

## 📚 Exercise 5 — Audit the lab's `roles/webserver/`

The role shipped in `roles/webserver/` is a **simple** role. Run it through
the checklist:

- [ ] `meta/main.yml` present? Which `galaxy_info` fields?
- [ ] `meta/argument_specs.yml` present?
- [ ] `tasks/main.yml` uses FQCN?
- [ ] `defaults/main.yml` documents the variables?
- [ ] `README.md` present?

Compute its score out of 10.

<details><summary>Answer</summary>

Three points out of five: `meta/main.yml` is complete (author, license,
`min_ansible_version`, EL 9 and 10 platforms, `dependencies: []`), every task
uses FQCN, and `defaults/main.yml` groups its variables under comments.
`meta/argument_specs.yml` and the `README.md` are missing. Scaled to 10, that
is 6: the "risky" zone. For an internal role, both gaps take a few lines to
fill.

</details>

## 🔍 Observations to note

- **Auditing** = mandatory before production adoption.
- A role without **`molecule/`** = no guarantee it works.
- A role without **`argument_specs.yml`** = you must validate the
  inputs yourself at runtime.
- **CHANGELOG.md missing** or empty = the maintainer does not invest in
  communicating breaking changes.
- **Prefer Red Hat / geerlingguy / ansible-collections**: these authors
  have a verifiable track record.

## 🤔 Reflection questions

1. You find a perfect role except that it downloads a binary over HTTP
   (not HTTPS). Do you adopt it? What mitigations do you consider?

2. Difference between **forking** a role and writing your own? What criteria
   to choose?

3. On what criteria do you rate a finding **CRITICAL** (immediate reject) vs
   **MAJOR** (additional audit)?

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`ansible-lint --profile=production`**: run on the audited role.
- **`safety check`** on any `requirements.txt`.
- **`grype`** or **`trivy`**: vulnerability scan on the referenced Docker
  images.
- **Automated audit**: integrate the role into a repo + run
  Molecule to validate in practice.

## 🔍 Linting with `ansible-lint`

```bash
ansible-lint labs/galaxy/auditer-role-existant/
```
