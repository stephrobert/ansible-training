# Lab : le module `fetch` (rapatrier des fichiers)

> **Lab autonome.** Pré-requis unique : les VM du lab répondent au ping
> Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Si une VM ne répond pas, lancez `mise install && dsoxlab provision` à la
> racine du dépôt (voir le [README racine](../../../README.fr.md#installation)).

## Rappel

[**Module fetch Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-fetch/)

`ansible.builtin.fetch` fait le trajet inverse de `copy` : il lit un fichier sur
un managed node et l'écrit sur le control node, la machine qui lance
`ansible-playbook`. Il sert à collecter des logs, à sauvegarder une
configuration avant de la modifier ou à récupérer un rapport produit sur les
serveurs. Il ne transfère qu'un fichier par tâche, jamais un dossier.

## Objectifs

À la fin de ce lab, vous saurez :

1. Lire l'arborescence par hôte que `fetch` crée par défaut.
2. Ranger un fichier par hôte avec `flat: true` et `inventory_hostname_short`.
3. Prévoir où atterrit un `dest:` relatif, et l'ancrer sur l'inventaire.
4. Choisir entre l'échec et le passage silencieux quand le fichier manque.
5. Collecter un fichier lisible par root seulement, dans un dossier daté.
6. Distinguer `fetch` de `slurp`.

## Préparation

`dsoxlab run modules-fichiers-fetch` vide le dossier `collected/` de la racine
du dépôt. Travaillez depuis la racine (`cd $ANSIBLE_TRAINING`) et écrivez vos
playbooks dans `labs/modules-fichiers/fetch/lab.yml`. Chaque exercice remplace
le contenu de ce fichier.

## Exercice 1 : le mode par défaut

```yaml
---
- name: Collecter le nom des webservers
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Rapatrier /etc/hostname
      ansible.builtin.fetch:
        src: /etc/hostname
        dest: recolte/
```

Vous lancez ce playbook depuis la racine du dépôt :

```bash
ansible-playbook labs/modules-fichiers/fetch/lab.yml
```

Avant de le jouer, notez où vous pensez trouver le dossier `recolte/`, et ce
qu'il contiendra. Jouez-le, puis cherchez :

```bash
find . -path '*recolte*' -type f
```

<details><summary>Réponse</summary>

Le dossier est créé à côté du playbook, pas à la racine du dépôt :

```text
./labs/modules-fichiers/fetch/recolte/web1.lab/etc/hostname
./labs/modules-fichiers/fetch/recolte/web2.lab/etc/hostname
```

Un `dest:` relatif part du dossier du playbook, quel que soit le dossier d'où
vous lancez la commande. Par défaut, `fetch` range chaque fichier sous
`dest/<nom de l'hôte dans l'inventaire>/<chemin complet du fichier>`. Deux
hôtes ne peuvent donc jamais s'écraser.

</details>

Rejouez le playbook. Les deux tâches répondent `ok` : `fetch` compare la somme
de contrôle du fichier distant à celle de la copie locale, et ne transfère pas
un fichier identique.

## Exercice 2 : un fichier par hôte, à plat

Pour un seul fichier par hôte, l'arborescence est lourde. Avec `flat: true`,
`fetch` écrit le fichier exactement au chemin donné par `dest:`. Remplacez la
tâche par celle-ci :

```yaml
    - name: Rapatrier /etc/hostname à plat
      ansible.builtin.fetch:
        src: /etc/hostname
        dest: recolte/hostname.txt
        flat: true
```

Avant de la jouer deux fois, notez ce que contiendra `recolte/hostname.txt`, et
ce que répondra le second passage. Vérifiez ensuite :

```bash
cat labs/modules-fichiers/fetch/recolte/hostname.txt
```

<details><summary>Réponse</summary>

Le fichier ne contient qu'un nom, celui du dernier hôte qui l'a écrit. Les deux
hôtes écrivent au même chemin, et chacun écrase l'autre. Pour la même raison,
la tâche ne se stabilise jamais : à chaque passage, au moins un hôte répond
`changed`, parce que la copie locale ne peut pas correspondre aux deux fichiers
distants à la fois. Lequel dépend de l'ordre dans lequel les hôtes écrivent.

Même effet avec un `dest:` qui finit par `/` : `flat: true` y pose le fichier
sous son nom de base, ici `hostname`, pour tous les hôtes.

</details>

Corrigez `dest:` pour obtenir `recolte/web1-hostname.txt` et
`recolte/web2-hostname.txt`. La variable `inventory_hostname_short` donne le
nom de l'hôte dans l'inventaire, coupé au premier point : `web1` pour
`web1.lab`.

```yaml
        dest: recolte/???-hostname.txt
```

Jouez deux fois. Le second passage doit répondre `ok`.

<details><summary>Une solution</summary>

```yaml
        dest: "recolte/{{ inventory_hostname_short }}-hostname.txt"
```

Ici la valeur commence par `recolte/`, donc les guillemets ne sont pas
obligatoires, mais ils restent conseillés. Ils deviennent obligatoires dès que
`{{` ouvre la valeur : sans eux, Ansible refuse le playbook avec
`YAML parsing failed`.

</details>

## Exercice 3 : ancrer la destination sur l'inventaire

Les collectes de ce dépôt se rangent dans `collected/`, à la racine. Vous avez
vu qu'un `dest:` relatif n'y mène pas : il part du dossier du playbook. Écrire
le chemin absolu de votre machine ne vaut pas mieux, il change d'un poste à
l'autre.

La variable `inventory_dir` donne le dossier du fichier d'inventaire. Dans ce
dépôt, c'est `inventory/`, à la racine. `{{ inventory_dir }}/../collected/`
désigne donc toujours `collected/` à la racine du dépôt, d'où que vous lanciez
le playbook. Affichez-la :

```bash
ansible web1.lab -m ansible.builtin.debug -a "var=inventory_dir"
```

Écrivez un playbook qui rapatrie `/etc/chrony.conf` des webservers dans
`collected/web1-chrony.conf` et `collected/web2-chrony.conf`, à la racine du
dépôt :

```yaml
---
- name: Collecter la configuration NTP
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Rapatrier /etc/chrony.conf
      ansible.builtin.fetch:
        src: /etc/chrony.conf
        dest: ???
        flat: true
```

Vérifiez :

```bash
ls collected/
```

<details><summary>Une solution</summary>

```yaml
        dest: "{{ inventory_dir }}/../collected/{{ inventory_hostname_short }}-chrony.conf"
```

</details>

## Exercice 4 : un fichier qui manque

Ajoutez une tâche qui rapatrie un fichier absent des serveurs :

```yaml
    - name: Rapatrier une licence
      ansible.builtin.fetch:
        src: /etc/myapp/license.key
        dest: recolte/
```

Avant de jouer le playbook, notez ce que la tâche répondra.

<details><summary>Réponse</summary>

La tâche échoue sur les deux hôtes, et le play s'arrête pour eux :

```text
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "the remote file does not exist, not transferring, ignored"}
```

Le message dit `ignored`, mais la tâche est bien en échec. L'option
`fail_on_missing` vaut `true` par défaut.

</details>

Ajoutez `fail_on_missing: false` à la tâche et rejouez. Elle répond `ok`, avec
le même message, et n'écrit rien. Gardez le défaut pour une collecte qui doit
être complète, comme un audit. Réservez `false` aux fichiers facultatifs, ceux
qui n'existent que sur une partie du parc.

## Exercice 5 : un fichier réservé à root, dans un dossier daté

`/etc/ssh/sshd_config` n'est lisible que par root (`0600`). Le fichier
`ansible.cfg` du dépôt active `become` pour toutes les tâches. Désactivez-le
pour voir ce qui se passe :

```yaml
---
- name: Audit SSH
  hosts: webservers
  become: false
  gather_facts: false
  tasks:
    - name: Rapatrier sshd_config
      ansible.builtin.fetch:
        src: /etc/ssh/sshd_config
        dest: recolte/
```

La tâche échoue avec `File is not readable: /etc/ssh/sshd_config` :
`fetch` lit le fichier avec le compte de connexion, `ansible`, qui n'a pas le
droit de le lire. Repassez `become: true`.

Rangez maintenant chaque copie dans un dossier au nom du jour,
`collected/audit-<date du jour>/`. La date vient des faits : passez
`gather_facts: true`, puis écrivez `dest:` avec
`ansible_facts['date_time']['date']`. `fetch` crée lui-même les dossiers qui
manquent.

```yaml
        dest: "{{ inventory_dir }}/../collected/audit-???/{{ inventory_hostname_short }}-sshd_config"
        flat: true
```

<details><summary>Une solution</summary>

```yaml
        dest: "{{ inventory_dir }}/../collected/audit-{{ ansible_facts['date_time']['date'] }}/{{ inventory_hostname_short }}-sshd_config"
```

</details>

Vous trouverez l'ancienne forme `ansible_date_time.date` dans beaucoup
d'exemples. Remplacez la variable et rejouez : ansible-core 2.21 affiche
`[DEPRECATION WARNING]: INJECT_FACTS_AS_VARS default to True is deprecated` et
annonce son retrait pour la version 2.24. Lisez les faits dans
`ansible_facts`.

## Exercice 6 : `slurp`, lire sans écrire

`ansible.builtin.slurp` lit un fichier distant et le rend dans une variable,
encodé en base64. Il n'écrit rien sur le control node. Pour retrouver le texte,
on passe la valeur au filtre Jinja `b64decode`, qui décode le base64.

```yaml
---
- name: Lire un fichier distant
  hosts: webservers
  gather_facts: false
  tasks:
    - name: Lire /etc/hostname
      ansible.builtin.slurp:
        src: /etc/hostname
      register: contenu

    - name: Afficher le contenu
      ansible.builtin.debug:
        msg: "{{ contenu.content | ??? }}"
```

Remplacez `???` par ce filtre, puis jouez le playbook. Chaque hôte
doit afficher son nom.

<details><summary>Une solution</summary>

```yaml
        msg: "{{ contenu.content | b64decode }}"
```

</details>

Prenez `slurp` pour tester un contenu dans le playbook, par exemple vérifier
qu'une option est présente avant d'agir. Prenez `fetch` pour garder une copie
sur disque, qu'on pourra comparer ou joindre à un rapport.

## Nettoyage

Retirez ce que le cours a créé : le dossier `recolte/` à côté du playbook, et
les collectes du cours dans `collected/`.

```bash
rm -r labs/modules-fichiers/fetch/recolte
rm collected/web1-chrony.conf collected/web2-chrony.conf
rm -r collected/audit-*
```

## À retenir

- `fetch` va du managed node vers le control node, un fichier par tâche.
- Par défaut, il range sous `dest/<hôte>/<chemin complet>` : jamais
  d'écrasement.
- Avec `flat: true`, mettez `inventory_hostname_short` dans `dest:`, sinon les
  hôtes s'écrasent et au moins un hôte répond `changed` à chaque passage.
- Un `dest:` relatif part du dossier du playbook. `{{ inventory_dir }}/../`
  l'ancre sur la racine de ce dépôt.
- Un fichier absent fait échouer la tâche. `fail_on_missing: false` la laisse
  passer.
- `fetch` lit avec le compte de connexion : `become: true` pour un fichier
  réservé à root.

## Questions de réflexion

1. Vous collectez `/var/log/messages` de 50 serveurs dans un dossier daté.
   Quel `dest:` écrivez-vous, et pourquoi faut-il `become: true` ?
2. Un fichier n'existe que sur une partie du parc. Quelle option choisissez-vous,
   et comment saurez-vous ensuite quels hôtes l'avaient ?
3. Pour vérifier qu'une ligne est présente dans un fichier de configuration sur
   tous les serveurs, `slurp` ou `fetch` ?

## Challenge final

L'énoncé est dans [`challenge/README.fr.md`](challenge/README.fr.md).

## Pour aller plus loin

- Pour plusieurs fichiers, créez une archive sur le managed node avec
  `community.general.archive`, puis rapatriez-la avec un seul `fetch`.
- `ansible.posix.synchronize` copie des dossiers entiers avec rsync, dans les
  deux sens.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-fichiers/fetch/lab.yml
ansible-lint labs/modules-fichiers/fetch/challenge/solution.yml
```

`Passed: 0 failure(s), 0 warning(s)` indique un code conforme aux règles par
défaut : FQCN, `name:` sur chaque tâche, modes de fichier en chaîne.
