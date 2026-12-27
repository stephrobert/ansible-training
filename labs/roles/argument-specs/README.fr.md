# Lab 61 : rôles, `argument_specs` (validation des entrées)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo (cf.
> [README racine](../../../README.fr.md#installation) pour les détails).

## 🧠 Rappel

🔗 [**Argument specs Ansible : valider les entrées d'un rôle**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/argument-specs/)

La leçon présente `meta/argument_specs.yml` : il décrit les variables d'entrée
d'un rôle (type, valeurs permises, caractère obligatoire), et Ansible les
vérifie avant la première tâche. Ce cours vous le fait observer sur un rôle
réel, puis vous montre quatre limites qu'il faut connaître :

- la validation est plus stricte que les modules ;
- elle vérifie un type, elle ne convertit pas la valeur ;
- `required: true` accepte une chaîne vide ;
- le `default:` du fichier documente, il ne pose aucune valeur.

Le lab fournit un rôle complet, `roles/webserver`, et un `playbook.yml` qui
l'applique à **web1.lab** sur le port 8081. Le cours travaille sur web1. Le
challenge porte sur **db1.lab** : n'y touchez pas pendant le cours.

## 🔧 Préparation

Lancez le lab. La session s'ouvre sur votre poste, à la racine du dépôt :

```bash
dsoxlab run roles-argument-specs
```

Vérifiez que web1 répond :

```bash
ansible web1.lab -m ansible.builtin.ping
```

## 📚 Exercice 1 : la documentation du rôle

Ouvrez `labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml`.
Chaque option y porte un `type:`, souvent un `default:` et une `description:`,
parfois une liste `choices:`.

Le même fichier sert de documentation. Affichez-la :

```bash
ansible-doc -t role -r labs/roles/argument-specs/roles webserver
```

```text
ENTRY POINT: *main* - Installer et configurer nginx avec validation
...
Options (= indicates it is required):
...
- webserver_service_state  État souhaité du service
          choices: [started, stopped, restarted, reloaded]
          default: started
          type: str

- webserver_state  État du paquet
          choices: [present, absent, latest]
          default: present
          type: str
```

`main` est le point d'entrée : il valide `tasks/main.yml`.

**À vous** : dans cette sortie, relevez les options qui ont une liste
`choices:`, le type de `webserver_listen_port`, et les options obligatoires.
Indice pour la dernière question : la légende dit qu'une option obligatoire
porte un `=`.

## 📚 Exercice 2 : un passage valide

Lancez le playbook du lab :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml
```

```text
TASK [webserver : Validating arguments against arg spec 'main' - Installer et configurer nginx avec validation] ***
ok: [web1.lab]

TASK [webserver : Installer le paquet nginx] ***********************************
changed: [web1.lab]
...
PLAY RECAP *********************************************************************
web1.lab                   : ok=9    changed=7    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Vous n'avez écrit aucune tâche de validation : Ansible ajoute la première
tâche lui-même, dès que le rôle a un `meta/argument_specs.yml`.

Vérifiez que la page est servie :

```bash
curl http://web1.lab:8081/
```

```text
<h1>Hello from web1.lab</h1>
```

## 📚 Exercice 3 : plus strict que le module

Le module `ansible.builtin.dnf` accepte `state: installed`, synonyme de
`present`. **À vous** : le rôle passe cette valeur telle quelle au module.
Prédisez si le play l'accepte, puis lancez :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_state=installed
```

```text
TASK [webserver : Validating arguments against arg spec 'main' - Installer et configurer nginx avec validation] ***
[ERROR]: Task failed: Action failed: Validation of arguments failed:
value of webserver_state must be one of: present, absent, latest, got: installed
...
web1.lab                   : ok=0    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

Le refus nomme la variable, la valeur reçue et les valeurs permises. Il vient
de la liste `choices:` du rôle, pas du module. Le rôle fixe son propre
contrat : une valeur que le module aurait acceptée peut y être refusée.

## 📚 Exercice 4 : tôt ou tard

Passez une valeur fausse à `webserver_service_state`, que seule la dernière
tâche du rôle utilise :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_service_state=enabled
```

Le play s'arrête à la tâche de validation, avec `ok=0`.

Retirez maintenant le fichier de spécification, le temps d'un essai :

```bash
mv labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml.off
```

**À vous** : prédisez à quelle tâche le play échoue cette fois, puis relancez
la même commande.

```text
TASK [webserver : Démarrer et activer nginx] ***********************************
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "value of state must be one of: reloaded, restarted, started, stopped, got: enabled"}

PLAY RECAP *********************************************************************
web1.lab                   : ok=6    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

Six tâches sont passées avant l'erreur. Ici elles n'ont rien changé, car nginx
était déjà en place. Sur une machine neuve, le paquet, la configuration et le
pare-feu auraient été modifiés avant l'échec. L'erreur vient du module
`systemd_service` et ne parle plus de `webserver_service_state`.

Lancez `ansible-lint` sur le rôle sans sa spécification :

```bash
ansible-lint labs/roles/argument-specs/roles/webserver
```

```text
Passed: 0 failure(s), 0 warning(s) in 7 files processed of 8 encountered. Profile 'production' was required, and it passed.
```

Le profil `production` passe : il n'exige pas de `meta/argument_specs.yml`.
C'est à vous de l'écrire.

Remettez le fichier en place avant de continuer :

```bash
mv labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml.off labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml
```

## 📚 Exercice 5 : un type vérifié, pas converti

`webserver_listen_port` est déclaré `type: int`. Essayez une valeur qui n'est
pas un nombre :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml -e webserver_listen_port=abcd
```

```text
argument 'webserver_listen_port' is of type str and we were unable to convert to int: "'abcd'" cannot be converted to an int
```

Une valeur passée par `-e` est toujours une chaîne. **À vous** : prédisez si
`-e webserver_listen_port=8008` passe la validation, puis vérifiez en mode
simulation, sans rien changer sur web1 :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check -e webserver_listen_port=8008
```

La validation passe : la chaîne `"8008"` peut devenir un entier. Mais elle
n'est pas convertie pour autant. Dans le rôle, la variable reste la chaîne
`"8008"`. Pour un template, cela ne change rien. Pour un calcul ou une
comparaison numérique dans une tâche, ajoutez le filtre `| int`.

## 📚 Exercice 6 : `required: true`

Ajoutez une option obligatoire à la fin du fichier
`labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml`, alignée
sous les autres options :

```yaml
      webserver_admin_email:
        type: str
        required: true
        description: Adresse de l'administrateur
```

Lancez le playbook en simulation, sans définir la variable :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check
```

```text
missing required arguments: webserver_admin_email
```

**À vous** : prédisez la réponse avec une valeur vide, puis lancez :

```bash
ansible-playbook labs/roles/argument-specs/playbook.yml --check -e webserver_admin_email=""
```

Le play passe, avec `failed=0`. `required: true` vérifie que la variable
existe, pas qu'elle contient quelque chose. Pour refuser une chaîne vide, il
faut une tâche `ansible.builtin.assert` au début du rôle.

Le challenge utilise ce même rôle. Remettez le fichier dans son état
d'origine :

```bash
git restore labs/roles/argument-specs/roles/webserver/meta/argument_specs.yml
```

## 🔍 Le `default:` ne pose aucune valeur

`webserver_listen_port` a `default: 80` dans `argument_specs.yml` **et** dans
`defaults/main.yml`. Seul le second donne la valeur. Si vous changez le
`default:` d'`argument_specs.yml`, le rôle utilise toujours celui de
`defaults/main.yml`. Si vous retirez la variable de `defaults/main.yml`, elle
n'existe plus, et la première tâche qui la lit échoue sur
`'webserver_listen_port' is undefined`. Gardez donc les deux valeurs
identiques : l'une documente, l'autre agit.

## 🧹 Nettoyage

Retirez ce que le cours a posé sur web1 :

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m community.general.seport -a "ports=8081 proto=tcp setype=http_port_t state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8081/tcp permanent=true immediate=true state=disabled"
```

Le rôle avait autorisé le port 8081 dans SELinux : la troisième commande
retire cette autorisation.

Vérifiez que le rôle est revenu à son état d'origine. La commande ne doit rien
afficher :

```bash
git status --short labs/roles/argument-specs
```

Le cours n'a pas touché db1. Le challenge est donc intact :

```bash
dsoxlab check roles-argument-specs
```

Le score vaut 0 : c'est le résultat attendu.

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **Plusieurs points d'entrée** : un rôle qui a `tasks/install.yml` documente
  ce point d'entrée sous une clé `install:`, à côté de `main:`.
- **`type: dict` avec `options:`** : valide la structure interne d'un
  dictionnaire.
- **Plages de valeurs** : `argument_specs` ne sait pas dire « entre 1 et
  65535 ». Une tâche `ansible.builtin.assert` en tête de `tasks/main.yml` le
  fait.
