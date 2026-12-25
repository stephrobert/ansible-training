# L'hôte qui doit dire à qui il appartient

## La situation

La moitié du parc n'a pas de propriétaire. Quand une machine déraille à
2 heures du matin, l'ingénieur d'astreinte doit deviner quelle équipe
réveiller, et la seule réponse vit dans une page de wiki vieille d'un an.
L'inventaire ne peut pas aider : il décrit ce qu'Ansible gère, pas ce que la
machine porte. Donc la machine va le dire elle-même, et Ansible le relira à
chaque run, à côté des facts qu'il collecte déjà. Vous commencez par
**db1.lab**, depuis **control-node.lab**.

Votre mission :

1. Déposer sur db1 un **custom fact INI statique** déclarant le projet auquel
   il appartient, sa version, et l'équipe qui en est propriétaire.
2. Déposer un second fact qui est un **script exécutable retournant du JSON** :
   ce qu'aucun fichier statique ne peut savoir, comme le noyau courant et
   l'uptime.
3. Poser les bons modes : un fact statique se lit, un fact dynamique doit être
   **exécutable**. Le mauvais mode est l'échec classique ici, et son message
   d'erreur ne vous aidera pas.
4. Re-collecter les facts, puis relire les deux via **`ansible_local`** et
   écrire le fichier de preuve sur db1.

Le cours du lab fait pratiquer chacun de ces gestes. Le guide compagnon les
explique :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/custom-facts/

## 🎯 Challenge : deux custom facts et un fichier de preuve

### ✅ Objectif

Écrire `challenge/solution.yml`, un playbook qui vise **db1.lab** et fait tout
dans **un seul play** :

1. Déposer `/etc/ansible/facts.d/lab14a.fact`, en mode `0644`, avec ce
   contenu :

   ```ini
   [project]
   name = lab14a
   version = 2.3.0

   [team]
   owner = equipe-data
   ```

2. Déposer `/etc/ansible/facts.d/lab14a-uptime.fact`, en mode `0755` : un
   script Bash qui affiche un objet JSON à deux clés, `kernel` (la sortie de
   `uname -r`) et `uptime_seconds` (un entier, les secondes depuis le
   démarrage).
3. Relire les deux facts avec `ansible_local`, puis écrire
   `/tmp/lab14a-custom-facts.txt`, en mode `0644`, propriétaire `root`, avec
   quatre lignes, dans cet ordre :

   ```text
   project: <name de la section project>
   version: <version de la section project>
   owner: <owner de la section team>
   kernel: <kernel renvoyé par le script>
   ```

   Par exemple, pour un autre projet sur une autre machine :

   ```text
   project: facturation
   version: 1.0.7
   owner: equipe-web
   kernel: 6.12.0-55.el10.x86_64
   ```

Chaque ligne du fichier de preuve est lue dans `ansible_local`, jamais écrite
en dur.

### 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-custom-facts
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/custom-facts/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.setup -a "filter=ansible_local"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/lab14a-custom-facts.txt"
```

> 💡 **Pièges** :
>
> - **Le cache de facts du dépôt.** Au second lancement, les custom facts
>   viennent du cache, et un playbook qui oublie de relire les facts après le
>   dépôt semble marcher. Testez avec `dsoxlab clean ecrire-code-custom-facts`
>   puis `--flush-cache`.
> - **Un fichier mal lu ne fait pas échouer la collecte** : Ansible affiche un
>   `[WARNING]` et met un message d'erreur à la place de la valeur. C'est la
>   tâche qui lit une clé qui échoue ensuite.

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-custom-facts
```

Les tests vérifient les modes des deux fichiers, puis ce qu'Ansible relit
avec `setup -a "filter=ansible_local"` : le contenu du fact INI, et un
`kernel` égal au noyau de db1 avec un `uptime_seconds` entier. Ils comparent
le fichier de preuve aux quatre lignes attendues. Ils rejouent enfin votre
playbook sur un db1 sans `/etc/ansible/facts.d` et avec un cache de facts
vide : il doit tout refaire du premier coup, puis ne rien changer au second
passage.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-custom-facts
```

### 💡 Pour aller plus loin

- **Un autre dossier** : le module `setup` accepte `fact_path:` pour lire les
  custom facts ailleurs que dans `/etc/ansible/facts.d`.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/custom-facts/challenge/solution.yml
   ```
