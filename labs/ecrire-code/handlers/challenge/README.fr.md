# Nginx annonce son numéro de version à toute la planète

## La situation

Le rapport de pentest est revenu avec deux remarques qui ne coûtent rien à
corriger et qui traînent depuis un an : **db1.lab** répond à chaque requête
HTTP avec sa version exacte de nginx dans l'en-tête `Server`, et signe ses
pages d'erreur des mêmes détails. De la reconnaissance offerte à qui scanne la
plage. Second point du rapport : les réponses ne portent aucun en-tête
`X-Content-Type-Options`, et laissent donc les navigateurs deviner eux-mêmes le
type des contenus servis. Changer la configuration, c'est deux lignes. La faire
prendre effet **sans redémarrer nginx à chaque passage du playbook**, et
laisser une trace pour l'audit, voilà le vrai travail. Vous travaillez depuis
la racine du dépôt, sur votre poste.

Votre mission :

1. Sur `db1.lab`, durcir la configuration de `nginx` pour qu'il cesse
   d'annoncer sa version, puis lui faire refuser le MIME sniffing.
2. Faire **notifier deux handlers** par la tâche de durcissement : le
   rechargement, et une entrée horodatée dans un journal local que les
   auditeurs pourront lire.
3. Préférer un **reload** à un restart, et forcer les handlers à tourner dans
   le même play pour vérifier l'effet immédiatement.
4. Le prouver de l'extérieur : l'en-tête `Server` doit valoir exactement
   `nginx`, sans version, la réponse doit porter `X-Content-Type-Options:
   nosniff`, et un second passage ne doit notifier personne.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/playbooks/handlers/

## 🎯 Challenge — Deux handlers, une tâche, et flush_handlers

Vous avez écrit une tâche qui notifie un handler. Le challenge consiste à
déclencher **deux handlers depuis une seule tâche** et à forcer leur exécution
**immédiate** via `meta: flush_handlers` pour tester la nouvelle config dans
le même play.

### ✅ Objectif

Écrire `solution.yml` qui :

1. Cible `db1.lab`
2. Installe `nginx`, le démarre, l'active
3. Modifie `/etc/nginx/nginx.conf` pour poser **`server_tokens off;`** ET
   **`add_header X-Content-Type-Options "nosniff";`** dans le bloc `http`, via
   **deux tâches `lineinfile`**

   > `server_tokens off;` retire la version de l'en-tête `Server` **et** de
   > la signature des pages d'erreur.
   >
   > Ajoutez `validate: /usr/sbin/nginx -t -c %s` aux deux tâches. Les
   > `include` de `nginx.conf` sont en chemins absolus, donc nginx sait
   > contrôler le fichier temporaire que lui passe `%s`.
4. La **première tâche** (`server_tokens`) notifie **deux handlers** :
   `Reload nginx` ET `Notifier journal local` (un fichier journal)
5. La **deuxième tâche** (`add_header`) notifie uniquement `Reload nginx`
6. Après les deux modifications, force le déclenchement des handlers via
   **`meta: flush_handlers`**
7. **Teste** l'effet via `uri:` qui appelle `http://localhost` et garde
   l'en-tête `Server` dans une variable, comme l'exercice 7 du cours

Squelette des handlers :

```yaml
handlers:
  - name: Reload nginx
    ansible.builtin.systemd:
      name: ???
      state: ???              # reloaded ≠ restarted, choisir le moins disruptif

  - name: Notifier journal local
    ansible.builtin.lineinfile:
      path: /var/log/ansible-handlers.log
      line: "Config nginx modifiée le {{ ??? }}"   # l'heure du passage
      create: ???
      mode: "0644"
```

> 💡 **Pièges** :
>
> - `state: reloaded` recharge la config sans tuer les connexions actives
>   (préférable à `restarted` pour nginx).
> - Les deux directives vont dans le bloc `http { ... }` : pensez à
>   `insertafter:` pour ne pas les écrire en dehors, où nginx les refuserait.
> - Pour l'heure du passage, reprenez la fonction de l'exercice 4 du cours.
>   `ansible_date_time` vient du cache des facts et peut dater d'un ancien
>   passage.
> - `create: true` est nécessaire pour le **premier** run (le fichier journal
>   n'existe pas encore).

### 🧩 Consignes

1. Créez `challenge/solution.yml`.
2. Lancez :

   ```bash
   ansible-playbook labs/ecrire-code/handlers/challenge/solution.yml
   ```

3. Au **premier run**, vous voyez les **deux handlers** tourner (notifiés par
   les deux tâches).
4. Au **second run**, **aucun handler** ne tourne (`changed=0`).

### 🧪 Validation

`dsoxlab check ecrire-code-handlers` vérifie sur **db1.lab** :

- `nginx` est installé, running, enabled
- `/etc/nginx/nginx.conf` contient `server_tokens off;`
- `/etc/nginx/nginx.conf` contient un `add_header X-Content-Type-Options`
- Le fichier journal `/var/log/ansible-handlers.log` existe et contient une
  entrée, preuve que le **second handler** s'est bien déclenché
- La requête HTTP sur `db1.lab` retourne **200**
- Le **header Server** dans la réponse HTTP est exactement **`nginx`**
  (sans version), preuve que `server_tokens off;` est appliqué (le handler
  reload a bien tourné)
- La réponse porte **`X-Content-Type-Options: nosniff`**, même preuve pour la
  seconde tâche : la directive dans le fichier ne suffit pas, il faut que le
  reload ait eu lieu

```bash
dsoxlab check ecrire-code-handlers
```

### 🚀 Pour aller plus loin

- Refaites le challenge en utilisant **`listen:`** sur un topic
  `nginx-config-changed`. Les deux tâches notifient ce topic, et les deux
  handlers l'écoutent. Sortie identique, code plus découplé.
- Provoquez volontairement une **erreur de syntaxe** dans `nginx.conf`
  (par exemple `server_tokens Garbage;`). Le `validate:` doit empêcher
  l'écriture du fichier ET le handler ne doit **pas** être notifié.

---

Bonne chance ! 🧠

### 🧹 Reset

Pour rejouer le challenge dans un état neutre :

```bash
dsoxlab clean ecrire-code-handlers
```

Cette commande retire de `nginx.conf` les deux directives posées par la
solution, supprime le journal, puis fait relire sa configuration à nginx.
nginx reste installé.
