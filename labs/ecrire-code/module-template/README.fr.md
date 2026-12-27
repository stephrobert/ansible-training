# Module `template:` : `validate`, `backup`, `lstrip_blocks`

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est autonome. Les VM du lab doivent répondre au ping
> Ansible. Depuis la racine du dépôt :
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Cinq `pong` sont attendus : `localhost` et les quatre VM. Sinon, lancez à la
> racine du dépôt :
>
> ```bash
> mise install
> mise run provision
> ```
>
> Le détail est dans le [README racine](../../../README.fr.md#installation).

## 🧠 Rappel

🔗 [**Module ansible.builtin.template : validate, backup, lstrip_blocks**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/templates-jinja2/module-template/)

`ansible.builtin.template` lit un fichier `.j2` sur votre poste, remplace les
variables et exécute les boucles et les conditions, puis pose le résultat sur
la machine cible. C'est le module des fichiers de configuration.

`ansible.builtin.copy` se comporte différemment selon l'option :

- avec **`src:`**, il envoie le fichier **tel quel**. Les `{{ }}` restent
  écrits dans le fichier posé ;
- avec **`content:`**, le texte passe par Jinja2 comme tout argument de
  tâche. Les variables y sont donc remplacées.

Trois options de `template:` protègent un fichier de configuration :

- **`validate:`** fait contrôler le fichier par une commande **avant** de
  remplacer l'ancien ;
- **`backup: true`** garde une copie datée de l'ancien fichier ;
- **`lstrip_blocks: true`** retire les espaces placés devant les balises
  `{% %}`. `trim_blocks`, qui retire le saut de ligne après une balise, est
  déjà actif par défaut dans Ansible.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Distinguer** ce que posent `copy` avec `src:`, `copy` avec `content:` et
   `template:`.
2. **Garder** l'ancien fichier avec `backup: true` et le remettre en place.
3. **Faire refuser** un fichier faux avec `validate:`, et lire le refus.
4. **Écrire** une boucle sur un dictionnaire, avec une condition, sans lignes
   parasites dans le fichier rendu.
5. **Diagnostiquer** une variable absente d'un template.

## 🔧 Préparation

Les exercices visent **web1.lab**. Ils écrivent dans `/tmp/cours-template/`
et dans `/etc/sudoers.d/cinema`, que la section Nettoyage retire. Placez-vous
à la racine du dépôt, vérifiez que la machine répond, puis créez le dossier
de travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible web1.lab -m ansible.builtin.ping
mkdir -p labs/ecrire-code/module-template/essai/templates
```

Tous les fichiers des exercices vont dans
`labs/ecrire-code/module-template/essai/`. Ce dossier est ignoré par Git.

## 📚 Exercice 1 : `copy` ou `template`, ce qui arrive sur la machine

Créez le template `essai/templates/accueil.j2` :

```jinja
Serveur {{ inventory_hostname }}
Equipe {{ equipe }}
```

Créez `essai/accueil.yml`. Le play vise `web1.lab`, avec `become: true` et
une variable `equipe: projection` dans `vars:`. Écrivez quatre tâches :

1. `ansible.builtin.file` crée le dossier `/tmp/cours-template`
   (`state: directory`, `mode: "0755"`) ;
2. `ansible.builtin.copy` avec `src: templates/accueil.j2` pose
   `/tmp/cours-template/copie.txt` ;
3. `ansible.builtin.copy` avec `content: "Equipe {{ equipe }}\n"` pose
   `/tmp/cours-template/contenu.txt` ;
4. `ansible.builtin.template` avec `src: accueil.j2` pose
   `/tmp/cours-template/rendu.txt`.

Donnez `mode: "0644"` aux trois fichiers.

**Avant de lancer**, notez ce que contiendra chacun des trois fichiers. Puis
lancez le playbook et lisez les fichiers :

```bash
ansible-playbook labs/ecrire-code/module-template/essai/accueil.yml
ansible web1.lab -a "cat /tmp/cours-template/copie.txt"
ansible web1.lab -a "cat /tmp/cours-template/contenu.txt"
ansible web1.lab -a "cat /tmp/cours-template/rendu.txt"
```

<details><summary>Ce que vous devez lire</summary>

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

`copy` avec `src:` a envoyé le fichier sans le lire : les accolades sont
arrivées sur la machine. `content:` et `template:` ont remplacé les
variables. `template` cherche son `src:` dans le dossier `templates/` à côté
du playbook, d'où le nom court `accueil.j2`.

</details>

🔍 **Observation** : pour un fichier de quelques mots, `copy` avec `content:`
suffit. Dès que le fichier a des lignes, des boucles ou des conditions, un
template `.j2` se lit et se relit beaucoup mieux.

## 📚 Exercice 2 : `backup: true` garde l'ancien fichier

Dans `essai/accueil.yml`, ajoutez `backup: true` à la tâche `template`, puis
changez la variable : `equipe: accueil`. Relancez et listez le dossier :

```bash
ansible-playbook labs/ecrire-code/module-template/essai/accueil.yml
ansible web1.lab -a "ls /tmp/cours-template"
```

Un fichier de plus est apparu, par exemple :

```text
rendu.txt.10831.2026-12-27@11:23:46~
```

Le nom suit le motif `<fichier>.<numéro de processus>.<date>@<heure>~`. Le
vôtre a un autre numéro et une autre heure.

**À vous** : affichez le contenu de votre sauvegarde, puis remettez-la en
place. Utilisez le nom **que vous venez de lire**, pas celui de l'exemple :

```bash
ansible web1.lab -a "cat /tmp/cours-template/<votre sauvegarde>"
ansible web1.lab -b -m ansible.builtin.copy -a "src=/tmp/cours-template/<votre sauvegarde> dest=/tmp/cours-template/rendu.txt remote_src=true"
ansible web1.lab -a "cat /tmp/cours-template/rendu.txt"
```

`remote_src=true` dit à `copy` que la source est déjà sur la machine cible.
`rendu.txt` contient de nouveau `Equipe projection`.

Relancez le playbook une dernière fois. La tâche `template` repasse en
`changed` : le fichier ne correspond plus au template, Ansible le réécrit avec
`Equipe accueil` et pose une nouvelle sauvegarde.

## 📚 Exercice 3 : `validate:` refuse un fichier faux

Une règle `sudo` mal écrite peut bloquer `sudo` sur toute la machine. On la
fait donc contrôler par `visudo` avant de la mettre en place.

Créez le template `essai/templates/sudo-cinema.j2` :

```jinja
{{ compte }} ALL=(root) NOPASSWD: {{ commande }}
```

Créez `essai/sudo.yml` : un play sur `web1.lab` avec `become: true`, deux
variables (`compte: ansible` et `commande: /usr/bin/systemctl status nginx`)
et une seule tâche `ansible.builtin.template`. Elle pose
`/etc/sudoers.d/cinema` avec :

- `owner: root`, `group: root`, `mode: "0440"` ;
- `validate: /usr/sbin/visudo -cf %s`.

Ansible rend le template dans un fichier temporaire, remplace `%s` par le
chemin de ce fichier et lance la commande. Si elle échoue, le fichier en
place ne change pas. Le `%s` est obligatoire.

```bash
ansible-playbook labs/ecrire-code/module-template/essai/sudo.yml
ansible web1.lab -b -a "cat /etc/sudoers.d/cinema"
```

La règle est posée : `ansible ALL=(root) NOPASSWD: /usr/bin/systemctl status nginx`.

**Panne 1.** Dans `vars:`, remplacez la commande par `systemctl status nginx`,
sans le chemin. Relancez. La tâche échoue avec `failed to validate`. Lisez le
champ `stderr` du message : il dit ce que `visudo` reproche à la ligne.

<details><summary>Le message de visudo</summary>

```text
.../source:1:30: expected a fully-qualified path name
ansible ALL=(root) NOPASSWD: systemctl status nginx
                             ^~~~~~~~~
```

`sudo` exige le chemin complet de la commande. Relisez le fichier en place :
il contient toujours l'ancienne règle.

</details>

**Panne 2.** Remettez le chemin complet. Dans le template, retirez la
parenthèse fermante après `root`. Relancez, lisez le message, retrouvez la
colonne signalée, puis corrigez le template et relancez jusqu'au vert.

🔍 **Observation** : `validate:` contrôle ce que la commande sait contrôler.
`visudo -cf` lit la syntaxe d'une règle. Il ne dit pas si la règle donne les
bons droits au bon compte.

## 📚 Exercice 4 : boucle sur un dictionnaire et `lstrip_blocks`

Créez le template `essai/templates/horaires.j2`. Les balises sont indentées
pour qu'il reste lisible :

```jinja
[horaires]
{% for jour, heure in horaires.items() %}
    {% if heure != "ferme" %}
{{ jour | capitalize }} = {{ heure }}
    {% endif %}
{% endfor %}
```

`horaires.items()` donne chaque couple clé et valeur du dictionnaire.
`capitalize` met la première lettre en majuscule.

Créez `essai/horaires.yml` : un play sur `web1.lab` avec `become: true` et ce
dictionnaire dans `vars:` :

```yaml
horaires:
  lundi: "20:30"
  mardi: ferme
  mercredi: "18:00"
```

Les guillemets autour des heures comptent : sans eux, YAML lit `20:30` comme
un nombre. Ajoutez une tâche `template` qui pose
`/tmp/cours-template/horaires.ini` avec `mode: "0644"`.

**Avant de lancer**, écrivez le fichier que vous attendez. Lancez, puis
affichez le fichier avec `cat -A`, qui montre la fin de chaque ligne par un
`$` :

```bash
ansible-playbook labs/ecrire-code/module-template/essai/horaires.yml
ansible web1.lab -a "cat -A /tmp/cours-template/horaires.ini"
```

<details><summary>Ce que vous devez lire</summary>

```text
[horaires]$
    Lundi = 20:30$
            Mercredi = 18:00$
    $
```

Le mardi fermé n'apparaît pas, mais les espaces placés devant les balises
sont restés dans le fichier.

</details>

Ajoutez `lstrip_blocks: true` à la tâche, relancez et relisez le fichier :

```text
[horaires]$
Lundi = 20:30$
Mercredi = 18:00$
```

Relancez une troisième fois : la tâche répond `ok`, le fichier est déjà le
bon.

## 📚 Exercice 5 : une variable absente du template

Créez `essai/templates/salle.j2` avec une seule ligne :

```jinja
Salle {{ salle }}
```

Créez `essai/salle.yml`, un play sur `web1.lab` avec `become: true` et une
tâche `template` qui pose `/tmp/cours-template/salle.txt`. Ne déclarez
**aucune** variable. Lancez :

```bash
ansible-playbook labs/ecrire-code/module-template/essai/salle.yml
```

La tâche échoue. Le message nomme la variable et le template en cause :

```text
[ERROR]: Task failed: 'salle' is undefined
...
'salle' is undefined
Origin: .../essai/templates/salle.j2
```

**À vous** : donnez une valeur par défaut dans le template avec le filtre
`default`, pour que le fichier porte `Salle 1` quand rien n'est déclaré.
Relancez et lisez le fichier. Puis relancez avec `-e salle=3` : la valeur de
la ligne de commande passe avant la valeur par défaut.

<details><summary>Le template corrigé</summary>

```jinja
Salle {{ salle | default("1") }}
```

</details>

## 🧹 Nettoyage

Retirez la règle `sudo`, le dossier de la machine et le dossier de travail :

```bash
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/sudoers.d/cinema state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/tmp/cours-template state=absent"
rm -r labs/ecrire-code/module-template/essai
```

## 🔍 Observations à noter

- `copy` avec `src:` envoie le fichier tel quel ; `copy` avec `content:` et
  `template:` remplacent les variables.
- `backup: true` laisse `<fichier>.<numéro>.<date>@<heure>~` à chaque
  changement. On lit le vrai nom avant de s'en servir.
- `validate:` fait lancer une commande sur un fichier temporaire. Si elle
  échoue, le fichier en place ne bouge pas, et la tâche échoue.
- `lstrip_blocks: true` permet d'indenter les balises du template sans que
  l'indentation arrive dans le fichier.
- Écrivez le mode entre guillemets, `mode: "0644"`. Sans zéro devant, `644`
  est lu comme un nombre décimal et les droits posés sont faux.

## 🤔 Questions de réflexion

1. Vous générez `/etc/ssh/sshd_config` avec `template:`. Pourquoi
   `validate: /usr/sbin/sshd -t -f %s` compte plus ici que sur `/etc/motd` ?

   <details><summary>Réponse</summary>

   Un `sshd_config` refusé empêche `sshd` de redémarrer. La connexion SSH,
   celle qu'Ansible utilise, peut alors être perdue. Un `/etc/motd` faux ne
   bloque rien.

   </details>

2. `template:` réécrit le fichier entier dès qu'il diffère du template. Que
   devient une ligne ajoutée à la main sur la machine ?

   <details><summary>Réponse</summary>

   Elle disparaît au passage suivant. Avec `backup: true`, elle reste
   lisible dans la sauvegarde.

   </details>

3. Un template produit un fichier où une ligne vide sépare deux sections, et
   cette ligne compte. Que risque-t-elle si vous ajoutez des balises autour ?

   <details><summary>Réponse</summary>

   Une balise seule sur sa ligne disparaît avec son saut de ligne, puisque
   `trim_blocks` est actif. Relisez le rendu avec `cat -A` après chaque
   changement.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`force: false`** : ne pose le fichier que s'il n'existe pas encore. Utile
  pour une configuration de départ que l'équipe modifie ensuite à la main.
- **`block_start_string` et `block_end_string`** : changent les balises
  `{% %}` pour générer un fichier qui contient lui-même du Jinja2.
- **`template` puis `lineinfile`** : ne les mélangez pas sur un même fichier.
  `template` réécrit tout et efface les lignes posées par `lineinfile`.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/module-template/challenge/solution.yml
```
