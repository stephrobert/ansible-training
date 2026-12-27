# The `template:` module: `validate`, `backup`, `lstrip_blocks`

> 💡 **Landing on this lab without doing the previous ones?**
> Every lab in this repository stands alone. The lab VMs must answer the
> Ansible ping. From the root of the repository:
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Five `pong` are expected: `localhost` and the four VMs. Otherwise, run at the
> root of the repository:
>
> ```bash
> mise install
> mise run provision
> ```
>
> Details are in the [root README](../../../README.md#installation).

## 🧠 Reminder

🔗 [**Module ansible.builtin.template: validate, backup, lstrip_blocks**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/module-template/) (in French)

`ansible.builtin.template` reads a `.j2` file on your workstation, replaces
the variables and runs the loops and conditions, then writes the result on
the target machine. It is the module for configuration files.

`ansible.builtin.copy` behaves differently depending on the option:

- with **`src:`**, it sends the file **as is**. The `{{ }}` stay written in
  the file on the machine;
- with **`content:`**, the text goes through Jinja2 like any task argument.
  Variables in it are replaced.

Three options of `template:` protect a configuration file:

- **`validate:`** has a command check the file **before** it replaces the
  old one;
- **`backup: true`** keeps a dated copy of the old file;
- **`lstrip_blocks: true`** removes the spaces in front of `{% %}` tags.
  `trim_blocks`, which removes the newline after a tag, is already on by
  default in Ansible.

## 🎯 Objectives

By the end of this lab, you will know how to:

1. **Tell apart** what `copy` with `src:`, `copy` with `content:` and
   `template:` write.
2. **Keep** the old file with `backup: true` and put it back.
3. **Have** a wrong file refused with `validate:`, and read the refusal.
4. **Write** a loop over a dictionary, with a condition, without stray lines
   in the rendered file.
5. **Diagnose** a variable missing from a template.

## 🔧 Preparation

The exercises target **web1.lab**. They write to `/tmp/cours-template/` and
to `/etc/sudoers.d/cinema`, which the Cleanup section removes. Go to the root
of the repository, check that the machine answers, then create the working
folder of the course:

```bash
cd $ANSIBLE_TRAINING
ansible web1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/module-template/essai/templates
```

All the files of the exercises go in
`labs/ecrire-code/module-template/essai/`. Git ignores this folder.

## 📚 Exercise 1: `copy` or `template`, what lands on the machine

Create the template `essai/templates/accueil.j2`:

```jinja
Serveur {{ inventory_hostname }}
Equipe {{ equipe }}
```

Create `essai/accueil.yml`. The play targets `web1.lab`, with
`become: true` and a variable `equipe: projection` in `vars:`. Write four
tasks:

1. `ansible.builtin.file` creates the folder `/tmp/cours-template`
   (`state: directory`, `mode: "0755"`);
2. `ansible.builtin.copy` with `src: templates/accueil.j2` writes
   `/tmp/cours-template/copie.txt`;
3. `ansible.builtin.copy` with `content: "Equipe {{ equipe }}\n"` writes
   `/tmp/cours-template/contenu.txt`;
4. `ansible.builtin.template` with `src: accueil.j2` writes
   `/tmp/cours-template/rendu.txt`.

Give the three files `mode: "0644"`.

**Before running**, write down what each of the three files will contain.
Then run the playbook and read the files:

```bash
ansible-playbook labs/ecrire-code/module-template/essai/accueil.yml
ansible web1.lab -a "cat /tmp/cours-template/copie.txt"
ansible web1.lab -a "cat /tmp/cours-template/contenu.txt"
ansible web1.lab -a "cat /tmp/cours-template/rendu.txt"
```

<details><summary>What you should read</summary>

```text
web1.lab | CHANGED | rc=0 >>
Serveur {{ inventory_hostname }}
Equipe {{ equipe }}

web1.lab | CHANGED | rc=0 >>
Equipe projection

web1.lab | CHANGED | rc=0 >>
Serveur web1.lab
Equipe projection
```

`copy` with `src:` sent the file without reading it: the braces reached the
machine. `content:` and `template:` replaced the variables. `template` looks
for its `src:` in the `templates/` folder next to the playbook, hence the
short name `accueil.j2`.

</details>

🔍 **Observation**: for a file of a few words, `copy` with `content:` is
enough. As soon as the file has several lines, loops or conditions, a `.j2`
template is much easier to read and review.

## 📚 Exercise 2: `backup: true` keeps the old file

In `essai/accueil.yml`, add `backup: true` to the `template` task, then
change the variable: `equipe: accueil`. Run again and list the folder:

```bash
ansible-playbook labs/ecrire-code/module-template/essai/accueil.yml
ansible web1.lab -a "ls /tmp/cours-template"
```

One more file appeared, for example:

```text
rendu.txt.10831.2026-12-27@11:23:46~
```

The name follows the pattern `<file>.<process number>.<date>@<time>~`. Yours
has another number and another time.

**Your turn**: show the content of your backup, then put it back. Use the
name **you have just read**, not the one in the example:

```bash
ansible web1.lab -a "cat /tmp/cours-template/<your backup>"
ansible web1.lab -b -m ansible.builtin.copy -a "src=/tmp/cours-template/<your backup> dest=/tmp/cours-template/rendu.txt remote_src=true"
ansible web1.lab -a "cat /tmp/cours-template/rendu.txt"
```

`remote_src=true` tells `copy` that the source is already on the target
machine. `rendu.txt` contains `Equipe projection` again.

Run the playbook one last time. The `template` task is `changed` again: the
file no longer matches the template, Ansible rewrites it with
`Equipe accueil` and leaves a new backup.

## 📚 Exercise 3: `validate:` refuses a wrong file

A badly written `sudo` rule can break `sudo` on the whole machine. So we have
`visudo` check it before it goes in place.

Create the template `essai/templates/sudo-cinema.j2`:

```jinja
{{ compte }} ALL=(root) NOPASSWD: {{ commande }}
```

Create `essai/sudo.yml`: a play on `web1.lab` with `become: true`, two
variables (`compte: ansible` and `commande: /usr/bin/systemctl status nginx`)
and a single `ansible.builtin.template` task. It writes
`/etc/sudoers.d/cinema` with:

- `owner: root`, `group: root`, `mode: "0440"`;
- `validate: /usr/sbin/visudo -cf %s`.

Ansible renders the template into a temporary file, replaces `%s` with the
path of that file and runs the command. If it fails, the file in place does
not change. The `%s` is required.

```bash
ansible-playbook labs/ecrire-code/module-template/essai/sudo.yml
ansible web1.lab -b -a "cat /etc/sudoers.d/cinema"
```

The rule is in place: `ansible ALL=(root) NOPASSWD: /usr/bin/systemctl status nginx`.

**Fault 1.** In `vars:`, replace the command with `systemctl status nginx`,
without the path. Run again. The task fails with `failed to validate`. Read
the `stderr` field of the message: it says what `visudo` objects to.

<details><summary>The visudo message</summary>

```text
.../source:1:30: expected a fully-qualified path name
ansible ALL=(root) NOPASSWD: systemctl status nginx
                             ^~~~~~~~~
```

`sudo` requires the full path of the command. Read the file in place again:
it still holds the old rule.

</details>

**Fault 2.** Put the full path back. In the template, remove the closing
parenthesis after `root`. Run again, read the message, find the column it
points to, then fix the template and run until it is green.

🔍 **Observation**: `validate:` checks what the command can check.
`visudo -cf` reads the syntax of a rule. It does not say whether the rule
gives the right rights to the right account.

## 📚 Exercise 4: loop over a dictionary and `lstrip_blocks`

Create the template `essai/templates/horaires.j2`. The tags are indented to
keep it readable:

```jinja
[horaires]
{% for jour, heure in horaires.items() %}
    {% if heure != "ferme" %}
{{ jour | capitalize }} = {{ heure }}
    {% endif %}
{% endfor %}
```

`horaires.items()` yields each key and value pair of the dictionary.
`capitalize` puts the first letter in uppercase.

Create `essai/horaires.yml`: a play on `web1.lab` with `become: true` and
this dictionary in `vars:`:

```yaml
horaires:
  lundi: "20:30"
  mardi: ferme
  mercredi: "18:00"
```

The quotes around the times matter: without them, YAML reads `20:30` as a
number. Add a `template` task that writes `/tmp/cours-template/horaires.ini`
with `mode: "0644"`.

**Before running**, write down the file you expect. Run, then show the file
with `cat -A`, which marks the end of each line with a `$`:

```bash
ansible-playbook labs/ecrire-code/module-template/essai/horaires.yml
ansible web1.lab -a "cat -A /tmp/cours-template/horaires.ini"
```

<details><summary>What you should read</summary>

```text
[horaires]$
    Lundi = 20:30$
            Mercredi = 18:00$
    $
```

The closed Tuesday is gone, but the spaces in front of the tags stayed in
the file.

</details>

Add `lstrip_blocks: true` to the task, run again and read the file again:

```text
[horaires]$
Lundi = 20:30$
Mercredi = 18:00$
```

Run a third time: the task answers `ok`, the file is already right.

## 📚 Exercise 5: a variable missing from the template

Create `essai/templates/salle.j2` with a single line:

```jinja
Salle {{ salle }}
```

Create `essai/salle.yml`, a play on `web1.lab` with `become: true` and a
`template` task that writes `/tmp/cours-template/salle.txt`. Declare **no**
variable. Run:

```bash
ansible-playbook labs/ecrire-code/module-template/essai/salle.yml
```

The task fails. The message names the variable and the template:

```text
[ERROR]: Task failed: 'salle' is undefined
...
'salle' is undefined
Origin: .../essai/templates/salle.j2
```

**Your turn**: give a default value in the template with the `default`
filter, so that the file reads `Salle 1` when nothing is declared. Run again
and read the file. Then run with `-e salle=3`: the command-line value wins
over the default.

<details><summary>The fixed template</summary>

```jinja
Salle {{ salle | default("1") }}
```

</details>

## 🧹 Cleanup

Remove the `sudo` rule, the folder on the machine and the working folder:

```bash
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/sudoers.d/cinema state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/tmp/cours-template state=absent"
rm -r labs/ecrire-code/module-template/essai
```

## 🔍 Observations to note

- `copy` with `src:` sends the file as is; `copy` with `content:` and
  `template:` replace the variables.
- `backup: true` leaves `<file>.<number>.<date>@<time>~` at each change.
  Read the real name before using it.
- `validate:` runs a command on a temporary file. If it fails, the file in
  place does not move, and the task fails.
- `lstrip_blocks: true` lets you indent the tags of a template without the
  indentation reaching the file.
- Write the mode in quotes, `mode: "0644"`. Without the leading zero, `644`
  is read as a decimal number and the permissions set are wrong.

## 🤔 Questions to think about

1. You generate `/etc/ssh/sshd_config` with `template:`. Why does
   `validate: /usr/sbin/sshd -t -f %s` matter more here than on `/etc/motd`?

   <details><summary>Answer</summary>

   A refused `sshd_config` stops `sshd` from restarting. The SSH connection,
   the one Ansible uses, can then be lost. A wrong `/etc/motd` blocks
   nothing.

   </details>

2. `template:` rewrites the whole file as soon as it differs from the
   template. What happens to a line added by hand on the machine?

   <details><summary>Answer</summary>

   It disappears on the next run. With `backup: true`, it stays readable in
   the backup.

   </details>

3. A template produces a file where an empty line separates two sections,
   and that line matters. What does it risk if you add tags around it?

   <details><summary>Answer</summary>

   A tag alone on its line disappears with its newline, since `trim_blocks`
   is on. Read the result with `cat -A` after each change.

   </details>

## 🚀 Final challenge

See [`challenge/README.md`](challenge/README.md).

## 💡 Going further

- **`force: false`**: writes the file only if it does not exist yet. Useful
  for a starting configuration that the team then edits by hand.
- **`block_start_string` and `block_end_string`**: change the `{% %}` tags
  to generate a file that itself contains Jinja2.
- **`template` then `lineinfile`**: do not mix them on the same file.
  `template` rewrites everything and erases the lines written by
  `lineinfile`.

## 🔍 Linting with `ansible-lint`

Before running `dsoxlab check`, run your solution through the linter:

```bash
ansible-lint labs/ecrire-code/module-template/challenge/solution.yml
```
