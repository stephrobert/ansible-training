# Préparer les managed nodes

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les VM du lab
> doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Si une machine ne répond pas, lancez `mise run provision` à la racine du
> dépôt (voir le [README racine](../../../README.fr.md#installation)).

## 🧠 Rappel

🔗 [**Préparer les nœuds gérés Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/preparer-noeuds-geres/)

Une machine neuve sort du provisionnement avec un compte, une clé SSH et
quelques paquets. Avant d'y jouer les playbooks de la formation, il faut lui
donner une base connue : une horloge synchronisée, un pare-feu actif qui laisse
passer SSH, des noms qui se résolvent. Ce travail se fait avec Ansible
lui-même, dans un playbook qu'on peut rejouer sans rien casser.

| Besoin | Module |
| --- | --- |
| Installer un paquet | `ansible.builtin.dnf` |
| Démarrer un service, l'activer au démarrage | `ansible.builtin.systemd` |
| Garantir une ligne dans un fichier | `ansible.builtin.lineinfile` |
| Ouvrir un service dans firewalld | `ansible.posix.firewalld` |
| Fixer le mode SELinux | `ansible.posix.selinux` |

Le bootstrap complet du dépôt, celui que joue `mise run provision`, est
`bootstrap/prepare-managed-nodes.yml` à la racine du dépôt.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Installer un paquet et démarrer son service, et lire un second passage à
   `changed=0`.
2. Distinguer un service démarré d'un service activé au démarrage.
3. Faire remplacer une ligne par `lineinfile` au lieu de la dupliquer.
4. Ouvrir un service firewalld maintenant et après un redémarrage.
5. Vérifier que SELinux est en enforcing, sans rien changer.

## 🔧 Préparation

`dsoxlab run bootstrap-prepare-managed-nodes` a posé l'état de départ du
challenge : chronyd et firewalld sont arrêtés sur web1, web2 et db1. Les
exercices, eux, se font sur **control-node.lab**, qui n'est pas noté.

```bash
cd $ANSIBLE_TRAINING/labs/bootstrap/prepare-managed-nodes
mkdir essai
cd essai
```

Dans ce dossier, `ansible` et `ansible-playbook` utilisent la configuration du
dépôt : l'inventaire connaît les quatre machines. Cette configuration ajoute
une ligne de date sous chaque `TASK` et un récapitulatif des durées en fin de
playbook. Les sorties ci-dessous sont raccourcies : ni lignes de date, ni
récapitulatif, ni lignes vides.

## 📚 Exercice 1 : installer un paquet et démarrer son service

Créez `essai.yml` dans `essai/` :

```yaml
---
- name: Exercices du cours
  hosts: control-node.lab
  become: true
  gather_facts: false
  tasks:
    - name: Installer at
      ansible.builtin.dnf:
        name: at
        state: present

    - name: Démarrer atd
      ansible.builtin.systemd:
        name: atd
        state: started
```

Jouez-le :

```bash
ansible-playbook essai.yml
```

```text
PLAY [Exercices du cours] ******************************************************
TASK [Installer at] ************************************************************
changed: [control-node.lab]
TASK [Démarrer atd] ************************************************************
changed: [control-node.lab]
PLAY RECAP *********************************************************************
control-node.lab           : ok=2    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**Avant de relancer la même commande**, prédisez le `PLAY RECAP`.

<details><summary>Réponse</summary>

```text
control-node.lab           : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Le paquet est installé et le service tourne : les deux modules constatent que
l'état demandé est déjà là, et ne font rien. C'est ce qu'on appelle un
playbook idempotent.

</details>

## 📚 Exercice 2 : démarré n'est pas activé

Regardez si atd redémarrera avec la machine :

```bash
ansible control-node.lab -m ansible.builtin.command -a "systemctl is-enabled atd"
```

```text
control-node.lab | CHANGED | rc=0 >>
enabled
```

Votre playbook ne l'a pas demandé : c'est le paquet qui active atd à son
installation. Désactivez-le, puis rejouez le playbook :

```bash
ansible control-node.lab -b -m ansible.builtin.systemd -a "name=atd enabled=false"
ansible-playbook essai.yml
ansible control-node.lab -m ansible.builtin.command -a "systemctl is-enabled atd"
```

**Prédisez** le résultat de la dernière commande.

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
control-node.lab | FAILED | rc=1 >>
disabledThe command exited with a non-zero return code.
```

Le playbook a répondu `ok` sur les deux tâches : atd tourne toujours, et
`state: started` ne regarde que l'état courant. Au prochain redémarrage, atd
ne repartira pas. `systemctl is-enabled` sort en 1 pour un service désactivé,
et Ansible compte ce code comme un échec.

</details>

Ajoutez à la tâche `Démarrer atd` l'option qui l'active au démarrage. Rejouez
le playbook, puis la commande `systemctl is-enabled atd`.

<details><summary>Réponse</summary>

```yaml
    - name: Démarrer atd
      ansible.builtin.systemd:
        name: atd
        state: started
        enabled: true
```

```text
TASK [Démarrer atd] ************************************************************
changed: [control-node.lab]
```

```text
control-node.lab | CHANGED | rc=0 >>
enabled
```

</details>

## 📚 Exercice 3 : remplacer une ligne au lieu de l'ajouter

Ajoutez cette tâche à la fin de `essai.yml`. Elle écrit dans un fichier
d'essai, `/tmp/essai-hosts`, et pas dans `/etc/hosts` :

```yaml
    - name: Inscrire essai.lab
      ansible.builtin.lineinfile:
        path: /tmp/essai-hosts
        create: true
        mode: "0644"
        regexp: '^\S+\s+essai\.lab\b'
        line: "{{ essai_ip }} essai.lab essai"
```

`regexp` désigne la ligne à remplacer : toute ligne qui commence par une
adresse suivie de `essai.lab`. **Prédisez** ce que donne
`ansible-playbook essai.yml`, sans rien d'autre sur la ligne de commande.

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
[ERROR]: Task failed: Finalization of task args for 'ansible.builtin.lineinfile' failed: Error while resolving value for 'line': 'essai_ip' is undefined
```

La variable `essai_ip` n'est définie nulle part. Ansible s'arrête sur cette
tâche, les deux premières ont déjà tourné.

</details>

Donnez une valeur à la variable avec `-e`, puis changez-la :

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.99
ansible-playbook essai.yml -e essai_ip=10.10.20.98
ansible control-node.lab -m ansible.builtin.command -a "cat /tmp/essai-hosts"
```

Les deux passages affichent `changed` sur `Inscrire essai.lab`. **Prédisez**
le contenu du fichier.

<details><summary>Réponse</summary>

```text
control-node.lab | CHANGED | rc=0 >>
10.10.20.98 essai.lab essai
```

Une seule ligne : au second passage, `lineinfile` a trouvé la ligne de
`essai.lab` grâce au `regexp`, et l'a remplacée.

</details>

Retirez la ligne `regexp:` de la tâche, puis rejouez avec une troisième
adresse, `10.10.20.97`, et relisez le fichier. Prédisez avant de lancer.

<details><summary>Réponse</summary>

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.97
ansible control-node.lab -m ansible.builtin.command -a "cat /tmp/essai-hosts"
```

```text
control-node.lab | CHANGED | rc=0 >>
10.10.20.98 essai.lab essai
10.10.20.97 essai.lab essai
```

Sans `regexp`, `lineinfile` vérifie seulement que la ligne exacte existe.
Elle n'existe pas, il l'ajoute, et l'ancienne reste. Deux adresses pour un
même nom : c'est le doublon que le challenge refuse dans `/etc/hosts`.

</details>

## 📚 Exercice 4 : firewalld, maintenant et après un redémarrage

Sur web2, firewalld est arrêté par le setup du lab. Lancez cette commande,
qui tente d'y ouvrir le service `ftp` :

```bash
ansible web2.lab -b -m ansible.posix.firewalld -a "service=ftp permanent=true immediate=true state=enabled"
```

**Prédisez** le résultat.

<details><summary>Réponse</summary>

Sortie raccourcie :

```text
web2.lab | FAILED! => {
    "changed": false,
    "msg": "firewall is not currently running, unable to perform immediate actions without a running firewall daemon"
}
```

`immediate: true` agit sur le pare-feu en marche. S'il est arrêté, le module
refuse. Rien n'a changé sur web2.

</details>

Sur control-node.lab, firewalld tourne. Ajoutez à `essai.yml` une tâche qui
ouvre `ftp` avec `permanent: true` seulement, sans `immediate`. Jouez-la, puis
interrogez les deux configurations de firewalld :

```bash
ansible-playbook essai.yml -e essai_ip=10.10.20.97
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --query-service=ftp"
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --permanent --query-service=ftp"
```

<details><summary>Réponse</summary>

```yaml
    - name: Autoriser ftp
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        state: enabled
```

Sorties raccourcies, dans l'ordre :

```text
control-node.lab | FAILED | rc=1 >>
noThe command exited with a non-zero return code.
```

```text
control-node.lab | CHANGED | rc=0 >>
yes
```

`permanent: true` seul écrit la règle dans la configuration permanente. Le
pare-feu en marche ne la connaît pas encore : il la lira au prochain
rechargement ou redémarrage.

</details>

Ajoutez `immediate: true` à la tâche, rejouez le playbook
(`ansible-playbook essai.yml -e essai_ip=10.10.20.97`), puis la première des
deux commandes `firewall-cmd`. Prédisez ce qu'elle affiche.

<details><summary>Réponse</summary>

```text
TASK [Autoriser ftp] ***********************************************************
changed: [control-node.lab]
```

```text
control-node.lab | CHANGED | rc=0 >>
yes
```

Avec les deux options, la règle est active tout de suite et survit à un
redémarrage. Avec `immediate` seul, elle serait perdue au prochain
rechargement.

</details>

## 📚 Exercice 5 : SELinux, vérifier sans changer

Regardez le mode SELinux des quatre machines :

```bash
ansible rhce_lab:control -m ansible.builtin.command -a getenforce
```

```text
control-node.lab | CHANGED | rc=0 >>
Enforcing
web2.lab | CHANGED | rc=0 >>
Enforcing
db1.lab | CHANGED | rc=0 >>
Enforcing
web1.lab | CHANGED | rc=0 >>
Enforcing
```

L'ordre des machines peut varier d'un passage à l'autre. Ajoutez à
`essai.yml` une tâche `ansible.posix.selinux` qui demande le mode `enforcing`
avec la politique `targeted`. **Prédisez** le résultat de cette tâche, puis
rejouez le playbook avec `ansible-playbook essai.yml -e essai_ip=10.10.20.97`.

<details><summary>Réponse</summary>

```yaml
    - name: SELinux en enforcing
      ansible.posix.selinux:
        state: enforcing
        policy: targeted
```

```text
TASK [SELinux en enforcing] ****************************************************
ok: [control-node.lab]
PLAY RECAP *********************************************************************
control-node.lab           : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

L'image est déjà en enforcing : la tâche ne change rien. Dans un bootstrap,
elle garantit que la machine y reste, même si quelqu'un l'a passée en
permissive.

</details>

## 📚 Exercice 6 : nettoyer

Retirez ce que les exercices ont posé sur control-node.lab, puis le dossier
d'essai :

```bash
ansible control-node.lab -b -m ansible.posix.firewalld -a "service=ftp permanent=true immediate=true state=disabled"
ansible control-node.lab -b -m ansible.builtin.dnf -a "name=at state=absent"
ansible control-node.lab -b -m ansible.builtin.file -a "path=/tmp/essai-hosts state=absent"
cd ..
rm -r essai
cd $ANSIBLE_TRAINING
ansible control-node.lab -b -m ansible.builtin.command -a "firewall-cmd --list-services"
```

La dernière commande sort en 0 et n'affiche plus `ftp` :

```text
control-node.lab | CHANGED | rc=0 >>
cockpit dhcpv6-client ssh
```

## 🤔 Questions de réflexion

1. Un playbook démarre un service avec `state: started` sans `enabled: true`.
   Tout est vert. Quand le problème apparaîtra-t-il, et qui le verra ?
2. Pourquoi ancrer le `regexp` de `lineinfile` sur le nom plutôt que sur
   l'adresse, quand l'adresse peut changer ?
3. Vous ouvrez SSH avec `immediate: true` seul sur un serveur distant. Que se
   passe-t-il au prochain `firewall-cmd --reload` ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- Lisez `bootstrap/prepare-managed-nodes.yml` à la racine du dépôt : il pose
  aussi les paquets Python des modules, le fuseau horaire, et inscrit tous les
  nœuds dans `/etc/hosts` à partir de leurs facts.
  Sur ces VM, `/etc/hosts` commence par un en-tête de cloud-init
  (`manage_etc_hosts`) : cloud-init peut le réécrire au démarrage et effacer
  ces lignes. Si `ping web1.lab` ne résout plus le nom, relancez
  `mise run bootstrap-nodes`.
- Le module `ansible.builtin.raw` envoie une commande par SSH sans passer par
  Python : c'est lui qui installe Python sur une machine qui ne l'a pas encore.
