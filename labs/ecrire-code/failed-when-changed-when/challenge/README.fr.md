# La commande qui annonce « rien à signaler » avec rc=1

## La situation

La moitié de l'outillage de **db1.lab** ignore la convention. `grep` retourne 1
quand il ne trouve rien. `diff` retourne 1 quand deux fichiers diffèrent. Le
vérificateur de conformité retourne 1 pour dire « j'ai changé quelque chose ».
Ansible lit tout code retour non nul comme un échec, point final : le play
s'arrête sur une tâche qui a fait exactement ce qu'on lui demandait. Pendant ce
temps, une `command:` en lecture seule se déclare fièrement `changed` à chaque
passage, et votre preuve d'idempotence ne vaut plus rien. Vous apprenez la
vraie sémantique à Ansible, depuis **control-node.lab**.

Votre mission :

1. Lancer sur `db1.lab` une commande qui sort en **rc=1**, et capturer son
   résultat.
2. Redéfinir ce que veut dire **échec** pour cette tâche : 0 et 1 sont des
   issues légitimes, tout ce qui est au-dessus est une vraie erreur.
3. Redéfinir ce que veut dire **changement** : rc=1 est le signal que quelque
   chose a bougé, donc la tâche doit se déclarer `changed`, pas `ok`.
4. Prouver que le play a survécu : la tâche suivante s'exécute et le
   récapitulatif affiche `failed=0`. Puis déterminer laquelle des deux
   conditions Ansible évalue en premier, et pourquoi ça compte.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/failed-when-changed-when/

## 🎯 Challenge — Mapper un code retour à la sémantique Ansible

### ✅ Objectif

Écrire `challenge/solution.yml` qui sur **db1.lab** fait passer une commande
retournant **rc=1** (donc *échec* par défaut Ansible) pour un succès — mais
marquée comme `changed`.

Pourquoi ? Certaines commandes utilisent rc=1 comme **signal métier** (`grep`
qui ne trouve rien, `diff` qui détecte des différences, etc.). Sans
`failed_when`, le play s'arrêterait à tort.

### 🧩 Sémantique attendue

| Code retour | Sémantique Ansible souhaitée |
| --- | --- |
| `rc=0` | `ok` (rien à faire) |
| `rc=1` | `changed` (modification métier détectée — pas un échec) |
| `rc=2,3,…` | `failed` (vraie erreur) |

### 🧩 Mots-clés à combiner

- **`register: result`** : capture le résultat (notamment `result.rc`).
- **`failed_when:`** : redéfinit ce qui est considéré comme un échec.
- **`changed_when:`** : redéfinit ce qui est considéré comme un changement.

```yaml
- name: ...
  ansible.builtin.command: ???
  register: result
  failed_when: result.rc not in [???]    # liste des rc considérés OK
  changed_when: result.rc == ???          # quel rc déclenche "changed"
```

### 🧩 Squelette

```yaml
---
- name: Challenge - failed_when et changed_when
  hosts: db1.lab
  become: true

  tasks:
    - name: Commande qui retourne rc=1
      ansible.builtin.command: /bin/sh -c 'exit 1'
      register: result
      failed_when: ???
      changed_when: ???

    - name: Marqueur (atteint = preuve que la 1ère tâche n'a pas planté)
      ansible.builtin.copy:
        dest: /tmp/failed-when-result.txt
        content: "rc={{ result.rc }} ok=changed\n"
        mode: "0644"
```

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/failed-when-changed-when/challenge/solution.yml
```

🔍 **Sortie attendue** :

- 1ère tâche : `changed` (non `failed`).
- 2ème tâche : `changed` (le fichier est posé).
- `PLAY RECAP` : `changed=2, failed=0`.

> 💡 **Pièges** :
>
> - **`failed_when:`** redéfinit la condition d'échec. Par défaut, une
>   tâche échoue si `rc != 0`. Avec `failed_when: result.rc not in [0, 2]`,
>   les codes 0 et 2 sont OK.
> - **`changed_when:`** redéfinit la condition `changed`. Sans, une
>   `command:` ou `shell:` est **toujours** marquée `changed=1` (anti-
>   idempotence). Pour une lecture-seule : `changed_when: false`.
> - **`changed_when:` + `failed_when:` ensemble** : pour la mission 4,
>   ne le devinez pas, faites-le dire à Ansible. Écrivez
>   `failed_when: result is changed` sur une tâche qui porte aussi un
>   `changed_when:`, puis regardez si la tâche échoue : `failed_when` ne
>   peut lire `result is changed` que si `changed_when` a déjà été évalué.
> - **Boolean expression** : `failed_when: result.stdout != ""` (string
>   non vide), `failed_when: "'ERROR' in result.stderr"` (substring).

### 🧪 Validation automatisée

```bash
pytest -v labs/ecrire-code/failed-when-changed-when/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-failed-when-changed-when
```

### 💡 Pour aller plus loin

- **`failed_when: result.stderr`** : on échoue si stderr est non vide
  (utile pour des commandes qui retournent rc=0 mais écrivent un warning
  bloquant en stderr).
- **`changed_when: '"already exists" not in result.stdout'`** : on n'est
  changed que si la sortie n'indique pas que la chose existe déjà
  (équivalent d'un `creates:` mais via parsing de stdout).
- **Différence avec `block/rescue`** : `failed_when`/`changed_when`
  réinterprètent **une** tâche. `block/rescue` orchestre **plusieurs**
  tâches autour d'un échec.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/failed-when-changed-when/challenge/solution.yml
   ```
