# On écrase la config, on perd la preuve

## La situation

La bannière de **db1.lab** est générée depuis un template, désormais, et c'est
un progrès. Ce qui n'en est pas un : le run de la semaine dernière l'a
remplacée par une version cassée, et personne n'a pu produire la précédente.
Elle existait à exactement un endroit : le fichier qui venait d'être écrasé.
Sur une bannière, ça coûte des excuses. Sur la configuration d'un service qui
refuse de redémarrer, un vendredi à 18 heures, ça coûte la soirée. Vous
sécurisez la génération depuis la racine du dépôt, sur votre poste.

Votre mission :

1. Générer `/etc/banner.txt` sur `db1.lab` depuis un **template Jinja2**, le
   texte d'en-tête venant d'une variable plutôt que d'une chaîne en dur.
2. Construire le bloc de métadonnées en **itérant sur un dict**, pour
   qu'ajouter un champ plus tard revienne à modifier la donnée, pas le
   template.
3. Poser les permissions explicitement, avec le mode **entre guillemets**.

Conseil : ajoutez `backup: true`, pour qu'un prochain écrasement laisse une
copie datée de l'ancien fichier. Les tests ne le vérifient pas, puisqu'au
premier passage il n'y a rien à sauvegarder.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/module-template/

## 🎯 Challenge — Module `template:` avec `backup`

### ✅ Objectif

Générer **`/etc/banner.txt`** sur **db1.lab** depuis un template, avec
**mode 0644**.

### 🧩 Fichiers à créer

#### 1) `challenge/templates/banner.txt.j2`

Doit produire :

```text
====================
Bienvenue !
====================
Generated: 2026-04-25
Owner: ops-team
```

Le cours a pratiqué les mêmes gestes sur un autre dictionnaire (exercice 4) :
`.items()` donne chaque couple clé et valeur, `capitalize` met la première
lettre en majuscule (`generated` devient `Generated`).

Squelette :

```jinja
====================
{{ ??? }}
====================
{% for ???, ??? in metadata.items() %}
{{ ??? | capitalize }}: {{ ??? }}
{% endfor %}
```

#### 2) `challenge/solution.yml`

Squelette :

```yaml
---
- name: Challenge - module template avec backup
  hosts: db1.lab
  become: true

  vars:
    motd_text: "Bienvenue !"
    metadata:
      generated: "2026-04-25"
      owner: "ops-team"

  tasks:
    - name: Générer /etc/banner.txt depuis le template
      ansible.builtin.template:
        src: ???
        dest: ???
        mode: "0644"
        backup: true              # bonne pratique (prod), non vérifiée par les tests
```

### 🧩 Options à connaître sur `template:`

| Option | Effet |
| --- | --- |
| `src:` | Chemin **relatif au playbook** ou absolu. Convention : `templates/<nom>.j2`. |
| `dest:` | Chemin **sur le managed node**. |
| `mode: "0644"` | Permissions Unix (en chaîne, pas en octal nu). |
| `backup: true` | Sauvegarde la version précédente en `<dest>.<timestamp>~` avant écrasement. |
| `validate: 'cmd %s'` | Valide la syntaxe avant écriture (ex: `nginx -t -c %s`). |
| `trim_blocks: true` | Supprime le `\n` après `{% %}`. |
| `lstrip_blocks: true` | Supprime les espaces de début de ligne avant `{% %}`. |

> 💡 **Pièges** :
>
> - **`backup: true`** crée un backup `<dest>.<timestamp>~` avant
>   écraser. Conseillé pour les configs critiques, **non vérifié par les
>   tests** (au premier passage, rien à sauvegarder).
> - **`validate:`** : commande pour valider le fichier **avant** de
>   l'écrire. Si elle échoue, le fichier d'origine reste intact. Format :
>   `validate: 'sshd -t -f %s'` (le `%s` est remplacé par un fichier
>   temporaire).
> - **`lstrip_blocks`** : retire les espaces placés devant une balise
>   `{% %}`. `trim_blocks` est déjà actif par défaut dans Ansible.
> - **`mode:` entre guillemets** : `mode: "0644"`. Sans zéro devant, `644`
>   est lu comme un nombre décimal et les droits posés sont faux.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/module-template/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /etc/banner.txt"
ansible db1.lab -m ansible.builtin.command -a "ls -la /etc/banner.txt*"
```

🔍 Au **2e run après modif** du template, vous verrez `/etc/banner.txt.<ts>~`
apparaître (preuve de `backup: true`).

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-module-template
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-module-template
```

### 💡 Pour aller plus loin

- **`validate:`** : ajoutez `validate: 'echo %s'` pour voir Ansible passer le
  fichier temporaire à la commande de validation. Sur un nginx.conf, ce serait
  `nginx -t -c %s`. Si la validation échoue, le fichier d'origine reste
  intact.
- **`force: false`** : empêche l'écrasement si le fichier existe déjà
  (l'opposé du défaut).
