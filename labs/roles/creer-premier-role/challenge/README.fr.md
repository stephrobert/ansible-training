# Arrêter de copier-coller le même playbook web

## La situation

Votre équipe déploie ses serveurs web en recopiant les mêmes vingt tâches dans
chaque nouveau playbook. La semaine dernière, une règle de pare-feu a été
corrigée dans une copie et oubliée dans les quatre autres : un hôte est parti en
production avec HTTP fermé. Le lead a tranché : tout ce qui est réutilisable
devient un **rôle**. Un rôle `webserver` existe déjà comme modèle, on vous l'a
donné tout fait, et une nouvelle application interne réclame un serveur web sur
**db1.lab**. Cette fois, le rôle, c'est vous qui l'écrivez.

Votre mission, depuis votre poste :

1. Générer un rôle **`nginx-server`** avec la structure standard : `tasks/`,
   `defaults/`, `handlers/`, `meta/` et un `README.md`.
2. Lui faire installer **nginx**, le démarrer, l'activer au boot et ouvrir HTTP
   dans firewalld de façon **persistante**, sans casser l'idempotence.
3. Exposer une valeur surchargeable dans `defaults/main.yml` et brancher un
   handler **`Restart nginx`** déclenché par `notify:`.
4. Appeler le rôle depuis un playbook qui ne cible que **db1.lab**.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/creer-premier-role/

## 🎯 Challenge — Écrire son propre rôle et le déployer sur db1.lab

Vous avez déployé le rôle `webserver` sur `web1.lab`, mais ce rôle vous était **fourni tout fait**. Le challenge consiste à **créer vous-même un rôle** `nginx-server` sur le même modèle structurel, et à le déployer sur `db1.lab`.

L'objectif : pratiquer la **création d'un rôle from scratch**, du `ansible-galaxy role init` jusqu'à l'appel depuis un playbook. Le logiciel déployé ne change pas : c'est la structure du rôle qui est le sujet.

### ✅ Objectif

Écrire `solution.yml` qui :

1. Cible **`db1.lab`** uniquement.
2. Appelle un rôle `nginx-server` **que vous allez créer** avec :
   - `roles/nginx-server/tasks/main.yml` qui installe **nginx**, le démarre, ouvre HTTP firewalld
   - `roles/nginx-server/defaults/main.yml` avec au moins `nginx_state: present`
   - `roles/nginx-server/handlers/main.yml` avec `Restart nginx`
   - `roles/nginx-server/meta/main.yml` minimal (galaxy_info)
   - `roles/nginx-server/README.md` minimal

### 🧩 Consignes

#### 1. Créer la structure du rôle

Depuis la racine du dépôt :

```bash
ansible-galaxy role init --init-path labs/roles/creer-premier-role/challenge/roles nginx-server
ls labs/roles/creer-premier-role/challenge/roles/nginx-server
```

`init` crée huit dossiers (`defaults`, `files`, `handlers`, `meta`, `tasks`,
`templates`, `tests`, `vars`) et un `README.md`.

#### 2. Compléter `tasks/main.yml`

```yaml
---
- name: Installer nginx
  ansible.builtin.dnf:
    name: ???
    state: ???
  notify: ???                     # le handler à déclencher

- name: Démarrer + activer nginx
  ansible.builtin.systemd_service:
    name: ???
    state: ???
    enabled: ???

- name: Ouvrir HTTP dans firewalld (persistant + immédiat)
  ansible.posix.firewalld:
    service: ???                  # service standard (pas un port en dur)
    permanent: ???
    immediate: ???
    state: ???
```

#### 3. Compléter `defaults/main.yml`

```yaml
---
nginx_state: ???                   # paquet 'present' par défaut
```

#### 4. Compléter `handlers/main.yml`

```yaml
---
- name: Restart nginx
  ansible.builtin.systemd_service:
    name: nginx
    state: ???                     # restarted
```

#### 5. Écrire `solution.yml` (squelette à compléter)

```yaml
---
- name: "Challenge : déployer nginx via un rôle"
  hosts: ???
  become: ???
  roles:
    - role: ???                    # nom du dossier sous challenge/roles/
```

#### 6. Lancer depuis la racine du repo

```bash
ansible-playbook labs/roles/creer-premier-role/challenge/solution.yml
```

Ansible trouve le rôle dans `challenge/roles/`, le dossier `roles/` voisin de
`solution.yml`.

> 💡 **Pièges** :
>
> - **Idempotence** du rôle : `state: started` (et non `restarted`) dans
>   `tasks/`. Le `restarted` ne va que dans le `handlers/` (déclenché
>   conditionnellement par un `notify`).
> - **`firewalld`** : `service: http` plutôt que `port: 80/tcp`. C'est
>   plus lisible et plus portable (le service est défini dans
>   `/usr/lib/firewalld/services/`).
> - **`ansible-galaxy role init`** crée 8 dossiers : vous n'avez pas besoin
>   de tous les remplir. `defaults/`, `tasks/`, `handlers/`, `meta/`
>   suffisent ici.

#### 7. Tester

   ```bash
   curl http://db1.lab/
   ```

   Sortie attendue : la page de test qu'AlmaLinux livre avec nginx, dont le
   titre est `Test Page for the HTTP Server on AlmaLinux`.

### 🧪 Validation

```bash
dsoxlab check roles-creer-premier-role
```

Les tests vérifient :

- Le paquet `nginx` est installé sur `db1.lab`.
- Le service `nginx` est `running` et `enabled`.
- nginx écoute sur le port 80.
- Le service `http` est ouvert dans firewalld.
- Une requête HTTP locale sur db1.lab retourne **200**.
- Votre playbook appelle un rôle `nginx-server` qui contient
  `tasks/main.yml`, `defaults/main.yml`, `handlers/main.yml` et
  `meta/main.yml`.
- `nginx_state` décide vraiment de l'état du paquet : avec
  `-e nginx_state=absent`, la tâche d'installation change.
- Quand le paquet change, le handler `Restart nginx` part.
- Un second passage de votre playbook ne change rien.

### 🚀 Pour aller plus loin

- Refactorer le rôle pour qu'il accepte un paramètre `nginx_listen_port` et template `nginx.conf` en conséquence. Attention : un port non standard demande une étiquette SELinux. C'est le sujet du lab `roles/variables-defaults-vars`.
- Comparer les sorties `ansible-playbook` avec `--check --diff` avant le run réel.
- Étendre le rôle pour installer aussi `php-fpm` en dépendance : c'est le sujet du lab `roles/dependencies`.

---

Bonne chance ! 🧠

### 🧹 Reset

Pour rejouer le challenge dans un état neutre :

```bash
dsoxlab clean roles-creer-premier-role
```

Cette cible désinstalle/supprime ce que la solution a posé sur les managed
nodes (paquets, fichiers, services, règles firewall) afin que vous puissiez
relancer la solution from scratch.
