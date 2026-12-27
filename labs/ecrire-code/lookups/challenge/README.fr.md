# Le token est ici, le serveur en a besoin là-bas

## La situation

Le token d'API est dans un fichier sur le control node. **db1.lab** ne l'a
jamais vu, et ne devrait jamais en détenir de copie au-delà du fichier de
configuration que vous allez générer. Un collègue a proposé de copier d'abord
le token sur db1 puis de le lire depuis là, ce qui annule tout l'intérêt de le
garder sur une seule machine. Ansible sait lire une donnée locale au moment du
templating et ne pousser que le résultat. C'est à ça que servent les lookups,
et le sens de circulation est toute la leçon.

Vous travaillez depuis **control-node.lab**.

Votre mission :

1. Lire le **token d'API dans un fichier du control node** et le pousser dans
   `/tmp/lookups-challenge.txt` sur `db1.lab`.
2. Y ajouter une valeur prise dans l'**environnement** du control node, et une
   autre prise dans la **sortie d'une commande** exécutée localement.
3. Vous convaincre du sens : les trois valeurs décrivent votre control node,
   pas db1, alors même que le fichier atterrit sur db1.
4. Retenir qu'un lookup de fichier se résout **relativement au playbook**, et
   non à votre shell, et savoir quand `query` doit remplacer `lookup`.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/lookups/

## 🎯 Challenge — Combinaison de 3 lookups

### ✅ Objectif

Écrire `challenge/solution.yml` qui sur **db1.lab** pose
`/tmp/lookups-challenge.txt` contenant **3 valeurs** lues sur le **control
node** (pas sur le managed node) via 3 plugins lookup différents.

### 🧩 Préparation : créer le fichier source

Les `lookup('file', ...)` cherchent un fichier **côté control node** (relatif
au répertoire du playbook). Préparez-le :

```bash
mkdir -p labs/ecrire-code/lookups/challenge/files
echo "MAGIC-TOKEN-RHCE-2026" > labs/ecrire-code/lookups/challenge/files/api-token.txt
```

### 🧩 3 lookups à utiliser

| Lookup | Rôle | Exemple |
| --- | --- | --- |
| `file` | Lit le contenu d'un fichier local (control node) | `lookup('file', 'files/api-token.txt')` |
| `env` | Lit une variable d'environnement du control node | `lookup('env', 'HOME')` |
| `pipe` | Exécute une commande shell sur le control node, retourne stdout | `lookup('pipe', 'hostname -s')` |

> ⚠️ Tous les lookups s'exécutent **sur le control node**, **pas** sur le
> managed node — c'est ce qui fait leur intérêt (pousser un secret local sur
> les hôtes distants).

### 🧩 Sortie attendue

`/tmp/lookups-challenge.txt` (côté db1) doit contenir :

```text
token=MAGIC-TOKEN-RHCE-2026
home=/home/<vous>
host_local=<hostname court de votre poste>
```

### 🧩 Squelette

```yaml
---
- name: Challenge - 3 lookups (file, env, pipe)
  hosts: ???
  become: ???

  tasks:
    - name: Poser /tmp/lookups-challenge.txt avec 3 lookups
      ansible.builtin.copy:
        dest: ???
        mode: "0644"
        content: |
          token={{ lookup('???', '???') }}
          home={{ lookup('???', '???') }}
          host_local={{ lookup('???', '???') }}
```

> 💡 **Pièges** :
>
> - **Côté control node** : les 3 lookups s'exécutent **localement**, pas
>   sur `db1.lab`. Quand vous lisez `lookup('env', 'HOME')`, vous lisez
>   la home de **votre poste**, pas celle de `student` sur db1.lab.
> - **`lookup('file', ...)`** : chemin relatif au **playbook** (pas au
>   CWD ni au lab). Dans votre cas, `solution.yml` est dans `challenge/`
>   donc `lookup('file', 'files/api-token.txt')` cherche
>   `challenge/files/api-token.txt`.
> - **Erreur « Unable to access the file … File not found »** : si vous
>   oubliez de créer `files/api-token.txt`, l'erreur arrive **quand la tâche
>   s'exécute**, pas avant le play. Vérifiez bien la commande `echo` de la
>   préparation.
> - **`lookup('pipe', '...')`** : la commande passe par un shell du control
>   node, qui développe les variables (`$USER`, `$HOME`) et interprète `;`
>   ou `$(...)`. N'y collez jamais une valeur venue de l'extérieur.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/lookups/challenge/solution.yml
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lookups-challenge.txt"
```

### 🧪 Validation automatisée

```bash
pytest -v labs/ecrire-code/lookups/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-lookups
```

### 💡 Pour aller plus loin

- **`lookup('vars', 'nom')`** : récupère la valeur d'une variable Ansible par
  son nom (utile en programmation dynamique).
- **`lookup('first_found', [...])`** : retourne le premier fichier trouvé dans
  une liste — pattern fréquent pour des configs OS-specific.
- **Différence `lookup` vs `query`** : `query` (ou `q()`) rend **toujours
  une liste**. `lookup` sort un élément unique de sa liste, et joint
  plusieurs textes par des virgules. Préférez `query` quand vous traitez
  plusieurs valeurs.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/lookups/challenge/solution.yml
   ```
