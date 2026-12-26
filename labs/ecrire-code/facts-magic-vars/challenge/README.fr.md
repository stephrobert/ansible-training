# Le tableur d'inventaire auquel plus personne ne croit

## La situation

Le rapport de capacité est un tableur, rempli à la main, et il est faux depuis
des mois : le chiffre de mémoire de db1 date d'avant son dernier
redimensionnement, et l'IP de web1 a bien été mise à jour lors du changement
de réseau, dans un des deux onglets. Pendant ce temps, les machines savent
tout cela d'elles-mêmes, et Ansible le collecte au début de chaque run avant
de le jeter. Depuis **control-node.lab**, vous construisez une synthèse qui lit
les machines plutôt que le tableur.

Votre mission :

1. Sur `db1.lab`, écrire `/tmp/facts-summary.txt` portant son nom d'inventaire,
   sa distribution et sa mémoire totale, **lus dans les facts** et non saisis à
   la main.
2. Y ajouter le nombre d'hôtes que contient réellement le groupe `webservers`,
   pris dans l'inventaire lui-même et non de mémoire.
3. Y ajouter l'**adresse IP de web1.lab** via `hostvars`, depuis un play qui
   tourne sur db1.
4. S'assurer que les facts de web1 existent avant de les lire : `hostvars` ne
   porte que ce qui a déjà été collecté. Le play qui collecte web1 limite sa
   collecte au sous-ensemble `network` avec `gather_subset`.

Le cours du lab fait pratiquer chaque expression dont vous avez besoin. Le
guide compagnon les explique :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/facts-magic-vars/

## 🎯 Challenge : synthèse des facts via `hostvars`

### ✅ Objectif

Écrire `challenge/solution.yml`, un playbook en **deux plays** :

1. un premier play sur **web1.lab**, sans tâche, qui collecte ses facts en se
   limitant au sous-ensemble `network` ;
2. un second play sur **db1.lab** qui écrit `/tmp/facts-summary.txt`.

Le fichier contient exactement ces cinq lignes, dans cet ordre :

```text
db1_hostname=db1.lab
db1_os=AlmaLinux
db1_memory=<entier>
webservers_count=2
web1_ip=<IPv4 réelle de web1, lue dans ses facts>
```

Aucune valeur n'est écrite en dur : chacune vient d'un fact, d'une variable
magique ou de `hostvars`.

### 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-facts-magic-vars
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

```bash
ansible-playbook labs/ecrire-code/facts-magic-vars/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/facts-summary.txt"
```

Vérifiez que les cinq lignes sont présentes, avec les bonnes valeurs.

> 💡 **Pièges** :
>
> - **Le cache de facts du dépôt.** `ansible.cfg` garde les facts pendant
>   2 heures. Un playbook sans le play qui collecte web1 peut donc marcher chez
>   vous, avec les facts d'une exécution précédente, et échouer ailleurs.
>   Rejouez avec `--flush-cache` pour partir d'un cache vide.
> - **`gather_facts: false`** sur le play de db1 : ses facts n'existent plus,
>   sauf ceux que le cache aurait gardés.
> - **L'ancienne écriture** `ansible_distribution` marche encore, mais
>   affiche un avertissement de dépréciation. Écrivez `ansible_facts['...']`.

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-facts-magic-vars
```

Les tests relisent `/tmp/facts-summary.txt` sur db1.lab et comparent l'adresse
de web1 à celle de la machine. Ils rejouent aussi votre playbook avec un cache
de facts vide : il doit réussir, et les facts de web1 collectés doivent porter
l'adresse sans porter la mémoire. Enfin, le second passage ne doit rien
changer.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-facts-magic-vars
```

### 💡 Pour aller plus loin

- **Le rôle du cache** : mettez le premier play en commentaire, puis lancez
  le playbook deux fois, sans option puis avec `--flush-cache`. Notez ce qui
  change, puis remettez le premier play.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/facts-magic-vars/challenge/solution.yml
   ```
