# Handlers : relire un service seulement quand sa configuration change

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

🔗 [**Handlers Ansible : notify, listen, flush_handlers et restart-on-config-change**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/playbooks/handlers/)

Un **handler** est une tâche qui ne tourne que si une autre tâche l'a
**notifiée** et que cette tâche a rapporté `changed`. Il sert à relire ou
redémarrer un service seulement quand sa configuration a changé.

| Mot-clé | Où | Rôle |
| --- | --- | --- |
| **`notify:`** | sur une tâche | nomme le ou les handlers à prévenir |
| **`handlers:`** | section du play, à côté de `tasks:` | déclare les handlers |
| **`listen:`** | sur un handler | lui fait écouter un nom commun à plusieurs handlers |
| **`meta: flush_handlers`** | tâche spéciale | fait partir tout de suite les handlers en attente |

Une tâche `state: restarted` redémarre le service à chaque passage. Un
handler ne le fait que si quelque chose a changé.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Constater** qu'un fichier de configuration modifié n'est pas lu par un
   service déjà démarré.
2. **Écrire** un handler notifié par une tâche, et vérifier qu'il ne repart
   pas quand rien ne change.
3. **Prévenir** plusieurs handlers, directement ou avec `listen:`.
4. **Faire partir** les handlers avant une tâche qui en dépend, avec
   `meta: flush_handlers`.
5. **Diagnostiquer** une notification perdue quand une tâche échoue après
   elle.
6. **Faire refuser** une ligne fausse avec `validate:`.

## 🔧 Préparation

Les exercices visent les deux serveurs du groupe `webservers`, **web1.lab**
et **web2.lab**. Ils y installent nginx et ajoutent des en-têtes à sa
configuration. La section Nettoyage retire ces en-têtes. Placez-vous à la
racine du dépôt, vérifiez que les machines répondent, puis créez le dossier
de travail du cours :

```bash
cd $ANSIBLE_TRAINING
ansible webservers -m ansible.builtin.ping
mkdir -p labs/ecrire-code/handlers/essai
```

Tous les fichiers des exercices vont dans `labs/ecrire-code/handlers/essai/`.
Ce dossier est ignoré par Git.

## 📚 Exercice 1 : une configuration écrite n'est pas une configuration lue

Créez `essai/playbook.yml`. Le play vise `webservers`, avec `become: true` et
une variable `salle: projection` dans `vars:`. Écrivez quatre tâches :

1. **Installer nginx** : `ansible.builtin.dnf`, `name: nginx`,
   `state: present` ;
2. **Démarrer nginx** : `ansible.builtin.systemd_service`, `name: nginx`,
   `state: started`, `enabled: true` ;
3. **Ouvrir http** : `ansible.posix.firewalld`, `service: http`,
   `permanent: true`, `immediate: true`, `state: enabled` ;
4. **Annoncer la salle** : `ansible.builtin.lineinfile` avec :
   - `path: /etc/nginx/nginx.conf`
   - `regexp: '^\s*add_header\s+X-Cinema\s+'`
   - `line: '    add_header X-Cinema "{{ salle }}";'`
   - `insertafter: '^http\s*\{'`, pour que la ligne arrive dans le bloc
     `http`.

Lancez le playbook, puis lisez le fichier et les en-têtes servis par web1 :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml
ansible webservers -b -a "grep -n X-Cinema /etc/nginx/nginx.conf"
curl -sI http://web1.lab/
```

**Avant de lire la réponse de `curl`**, dites si l'en-tête `X-Cinema` y sera.

<details><summary>Ce que vous devez lire</summary>

La ligne est dans le fichier des deux serveurs :

```text
web1.lab | CHANGED | rc=0 >>
18:    add_header X-Cinema "projection";
```

Mais la réponse de nginx ne porte pas l'en-tête :

```text
HTTP/1.1 200 OK
Server: nginx/1.20.1
...
```

nginx lit sa configuration au démarrage ou quand on lui demande de la
relire. Ici, il tournait déjà quand la ligne a été écrite. Le numéro de
version de `Server:` dépend du paquet installé sur votre serveur.

</details>

## 📚 Exercice 2 : un handler relit nginx

**À vous** : ajoutez `notify: Relire nginx` à la tâche **Annoncer la salle**.
Puis ajoutez au play une section `handlers:`, au même niveau que `tasks:`,
avec un handler nommé `Relire nginx`. Il utilise
`ansible.builtin.systemd_service` avec `name: nginx` et `state: reloaded`.

Le nom écrit dans `notify:` doit être exactement celui du handler,
majuscules et espaces compris.

Lancez avec une autre valeur de salle, puis relisez les en-têtes :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=accueil
curl -sI http://web1.lab/
```

<details><summary>Ce que vous devez lire</summary>

```text
TASK [Annoncer la salle] *******************************************************
changed: [web1.lab]
changed: [web2.lab]

RUNNING HANDLER [Relire nginx] *************************************************
changed: [web1.lab]
changed: [web2.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=5    changed=2    unreachable=0    failed=0  ...
```

`curl` montre maintenant `X-Cinema: accueil`. Le handler est parti après
toutes les tâches du play : c'est le moment par défaut.

</details>

## 📚 Exercice 3 : rien ne change, rien ne part

**Avant de lancer**, prédisez le bilan d'un second passage avec la même
valeur. Puis lancez :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=accueil
```

<details><summary>Ce que vous devez lire</summary>

```text
web1.lab                   : ok=4    changed=0    unreachable=0    failed=0  ...
```

Aucune ligne `RUNNING HANDLER`. La ligne était déjà la bonne, la tâche a
répondu `ok`, donc elle n'a prévenu personne.

</details>

## 📚 Exercice 4 : prévenir deux handlers

`notify:` accepte une liste. **À vous** : faites prévenir par la tâche
**Annoncer la salle** les deux handlers `Relire nginx` et
`Noter le changement`. Écrivez ce second handler :

```yaml
- name: Noter le changement
  ansible.builtin.lineinfile:
    path: /tmp/cours-handlers.txt
    line: "salle {{ salle }} le {{ now() }}"
    create: true
    mode: "0644"
```

`now()` donne l'heure du poste au moment du passage. Lancez avec
`-e salle=balcon`, puis lisez le journal :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=balcon
ansible webservers -a "cat /tmp/cours-handlers.txt"
```

Les deux handlers tournent, dans l'ordre où ils sont écrits dans
`handlers:`, pas dans l'ordre de la liste `notify:`.

> ⚠️ N'utilisez pas `ansible_date_time` pour dater un journal dans ce dépôt.
> Les facts y sont gardés en cache deux heures (`ansible.cfg`), et la valeur
> lue peut être celle d'un passage bien plus ancien. Sur nos machines, un
> journal écrit à 11 h 25 portait ainsi 07:31 UTC.

## 📚 Exercice 5 : `listen:`, un nom pour plusieurs handlers

Remplacez la liste de `notify:` par un seul nom, `salle changee`. Ajoutez
`listen: salle changee` aux deux handlers. Lancez avec `-e salle=loge` :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=loge
```

La tâche ne nomme plus aucun handler, et les deux tournent. Un troisième
handler qui écoute `salle changee` partirait aussi, sans toucher à la tâche.

## 📚 Exercice 6 : deux tâches, une seule relecture

Revenez à `notify: Relire nginx` sur **Annoncer la salle**, et gardez le seul
handler `Relire nginx`. **À vous** : ajoutez une tâche **Annoncer le film**,
copie de la précédente, qui pose `add_header X-Film "{{ film }}";` et prévient
aussi `Relire nginx`.

**Avant de lancer**, prédisez combien de fois le handler va tourner quand les
deux lignes changent. Puis lancez :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=mezzanine -e film=metropolis
```

<details><summary>Ce que vous devez lire</summary>

Les deux tâches sont `changed`, et il n'y a qu'**une** ligne
`RUNNING HANDLER [Relire nginx]`. Un handler prévenu plusieurs fois ne part
qu'une fois.

</details>

## 📚 Exercice 7 : lire la réponse dans le même play

Retirez la tâche **Annoncer le film**. Après **Annoncer la salle**, ajoutez
deux tâches qui lisent l'en-tête servi par nginx sur chaque serveur :

```yaml
- name: Lire la salle annoncee
  ansible.builtin.uri:
    url: http://localhost/
  register: reponse

- name: Afficher la salle annoncee
  ansible.builtin.debug:
    msg: "{{ reponse.x_cinema | default('aucun en-tete') }}"
```

`uri` range chaque en-tête de la réponse dans le résultat, en minuscules,
avec `_` à la place de `-` : `X-Cinema` devient `x_cinema`.

Lancez avec `-e salle=sans-flush`. **Avant de lire le résultat**, dites
quelle salle la tâche `debug` va afficher.

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=sans-flush
```

<details><summary>Ce que vous devez lire</summary>

```text
TASK [Afficher la salle annoncee] **********************************************
ok: [web1.lab] => {
    "msg": "mezzanine"
}
```

`debug` affiche la salle **précédente**. Le handler n'est parti qu'après
toutes les tâches, donc après la lecture.

</details>

Ajoutez maintenant, entre **Annoncer la salle** et **Lire la salle
annoncee**, une tâche qui fait partir les handlers en attente :

```yaml
- name: Relire maintenant
  ansible.builtin.meta: flush_handlers
```

Relancez avec `-e salle=avec-flush`. La ligne `RUNNING HANDLER` arrive
avant la lecture, et `debug` affiche `avec-flush`.

> 💡 La commande de relecture rend la main avant que nginx ait fini de
> charger sa nouvelle configuration. Une requête envoyée dans les
> millisecondes qui suivent peut recevoir l'ancienne réponse. Sur nos
> machines, la nouvelle est servie au bout de 200 ms environ.

## 📚 Exercice 8 : la tâche qui échoue après la notification

Retirez **Relire maintenant** et les deux tâches de lecture. Après
**Annoncer la salle**, ajoutez une tâche qui pose une page de programme :

```yaml
- name: Poser le programme
  ansible.builtin.copy:
    src: programme.txt
    dest: /usr/share/nginx/html/programme.txt
    mode: "0644"
```

Ne créez **pas** encore `essai/programme.txt`. Lancez avec
`-e salle=panne`, puis lisez les en-têtes :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=panne
curl -sI http://web1.lab/
```

La tâche **Poser le programme** échoue (`Could not find or access
'programme.txt'`). Aucun handler ne part, et `curl` montre toujours
l'ancienne salle.

Créez maintenant le fichier, avec le texte de votre choix, puis relancez :

```bash
echo "programme du soir" > labs/ecrire-code/handlers/essai/programme.txt
ansible-playbook labs/ecrire-code/handlers/essai/playbook.yml -e salle=panne
curl -sI http://web1.lab/
```

**Diagnostiquez** : le passage est vert, la ligne `panne` est dans le
fichier, et pourtant `curl` ne la montre pas.

<details><summary>L'explication</summary>

Au premier passage, **Annoncer la salle** a écrit la ligne et prévenu le
handler. Le play s'est arrêté sur l'erreur suivante, et le handler en attente
n'est jamais parti. Au second passage, la ligne était déjà là : la tâche a
répondu `ok` et n'a prévenu personne. La notification est perdue.

Relisez nginx à la main, puis vérifiez l'en-tête :

```bash
ansible webservers -b -m ansible.builtin.systemd_service -a "name=nginx state=reloaded"
curl -sI http://web1.lab/
```

`force_handlers: true`, écrit au niveau du play **avant** le passage en
échec, fait partir les handlers déjà prévenus malgré l'erreur. Ajouté après
coup, il ne rattrape rien : la notification a été perdue avec le passage qui
a échoué.

</details>

## 📚 Exercice 9 : `validate:` refuse une ligne fausse

Créez `essai/validate.yml`, un play sur `webservers` avec `become: true`. Il
contient la tâche **Annoncer la salle**, avec une ligne fausse et un
contrôle :

```yaml
line: '    add_header X-Cinema;'
validate: /usr/sbin/nginx -t -c %s
```

Elle prévient le handler `Relire nginx`, que vous déclarez dans le même play.
Lancez, puis relisez le fichier :

```bash
ansible-playbook labs/ecrire-code/handlers/essai/validate.yml
ansible webservers -b -a "grep -n X-Cinema /etc/nginx/nginx.conf"
```

<details><summary>Ce que vous devez lire</summary>

```text
[ERROR]: Task failed: Module failed: failed to validate: rc:1 error:nginx: [emerg] invalid number of arguments in "add_header" directive in /root/.ansible/tmp/.../tmpkutuuf7g:19
```

Le fichier en place garde la ligne `add_header X-Cinema "panne";`, et le
handler n'est pas parti. Le chemin cité est celui du fichier temporaire.

</details>

🔍 **Observation** : `nginx -t` contrôle la syntaxe. Un réglage accepté mais
faux, un mauvais port ou une mauvaise valeur, passe le contrôle quand même.

## 🧹 Nettoyage

Retirez les en-têtes du cours, relisez nginx, puis retirez les fichiers
posés et le dossier de travail. nginx reste installé.

```bash
ansible webservers -b -m ansible.builtin.lineinfile -a "path=/etc/nginx/nginx.conf regexp=X-Cinema state=absent"
ansible webservers -b -m ansible.builtin.lineinfile -a "path=/etc/nginx/nginx.conf regexp=X-Film state=absent"
ansible webservers -b -m ansible.builtin.systemd_service -a "name=nginx state=reloaded"
ansible webservers -b -m ansible.builtin.file -a "path=/tmp/cours-handlers.txt state=absent"
ansible webservers -b -m ansible.builtin.file -a "path=/usr/share/nginx/html/programme.txt state=absent"
rm -r labs/ecrire-code/handlers/essai
```

## 🔍 Observations à noter

- Un handler ne part que si une tâche le prévient **et** rapporte `changed`.
- Par défaut, les handlers partent à la fin de la section de tâches, une
  seule fois chacun, dans l'ordre de `handlers:`.
- `listen:` donne un nom commun à plusieurs handlers.
- `meta: flush_handlers` les fait partir tout de suite, avant une tâche qui
  dépend de la nouvelle configuration.
- Si une tâche échoue après une notification, le handler ne part pas, et le
  passage suivant ne le rattrape pas. On relit le service à la main.
- `validate:` empêche d'écrire un fichier dont la syntaxe est fausse. Il ne
  dit pas si le réglage est le bon.

## 🤔 Questions de réflexion

1. Un play modifie cinq fichiers de configuration de nginx. Vous voulez une
   seule relecture à la fin. Combien de handlers déclarez-vous, et combien de
   tâches le préviennent ?

   <details><summary>Réponse</summary>

   Un seul handler, prévenu par les cinq tâches. Il ne part qu'une fois.

   </details>

2. Pourquoi pas une tâche `state: reloaded` à la fin du play, à la place du
   handler ?

   <details><summary>Réponse</summary>

   Elle relirait nginx à chaque passage et rapporterait `changed` à chaque
   fois, même quand rien n'a changé. Le bilan ne dirait plus si la
   configuration a bougé.

   </details>

3. Quels sont les deux gestes qui évitent d'envoyer à nginx une
   configuration cassée, puis de croire qu'elle est appliquée ?

   <details><summary>Réponse</summary>

   `validate:` sur la tâche qui écrit le fichier, pour refuser une syntaxe
   fausse. Puis une lecture de la réponse réelle, avec `uri` après
   `meta: flush_handlers`, pour vérifier que le réglage est servi.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Handlers d'un rôle** : ils vivent dans `roles/<rôle>/handlers/main.yml`
  et se préviennent par leur nom depuis les tâches du rôle.
- **`notify:` avec une variable** : `notify: "{{ handler_du_service }}"`
  laisse un rôle choisir le handler à prévenir.

## 🔍 Linter avec `ansible-lint`

Avant de lancer `dsoxlab check`, passez votre solution au linter :

```bash
ansible-lint labs/ecrire-code/handlers/challenge/solution.yml
```
