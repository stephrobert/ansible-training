# Corriger la dérive d'horloge et livrer la nouvelle version d'une unité

## La situation

Corréler les logs du parc a viré au jeu de devinettes la semaine dernière :
**web1.lab** dérive de plusieurs secondes, si bien que ses horodatages ne
s'alignent plus avec ceux des autres serveurs pendant un incident. La
synchronisation de temps doit tourner et **revenir toute seule après un
redémarrage**.

Sur la même machine, l'équipe ops a livré une nouvelle version de son marqueur
de démarrage, `lab-marker`. Le fichier a été recopié à la main la dernière
fois, et c'est toujours l'ancienne version qui a tourné. Enfin, l'audit de
sécurité demande que `rpcbind`, inutile sur ce serveur web, ne puisse plus être
lancé du tout.

Votre mission, depuis **control-node.lab** :

1. Installer le service de synchronisation de temps sur **web1.lab**, démarré
   maintenant et au prochain démarrage.
2. Remplacer `lab-marker` par sa version 2, et faire en sorte que **ce soit
   elle qui tourne**, sans la relancer à chaque passage.
3. Interdire `rpcbind`, même à un opérateur qui taperait `systemctl start`.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/paquets-services/module-systemd/

## Challenge : trois services, trois gestes

### Énoncé

Sur **web1.lab**, au départ : le paquet `chrony` est absent, `lab-marker` tourne
en version 1, et `rpcbind` est démarré et activé. Écrivez
`challenge/solution.yml`, qui amène la machine dans cet état :

1. Le paquet **`chrony`** est installé, et **`chronyd`** est démarré et activé
   au démarrage.
2. `/etc/systemd/system/lab-marker.service` contient la version 2 :

   ```ini
   [Unit]
   Description=Lab Marker Service
   After=network.target

   [Service]
   Type=oneshot
   ExecStart=/bin/touch /run/lab-marker.flag
   RemainAfterExit=yes

   [Install]
   WantedBy=multi-user.target
   ```

3. C'est la version 2 qui a tourné : `/run/lab-marker.flag` existe, et
   `lab-marker` est actif et activé au démarrage.
4. **`rpcbind`** est arrêté, et masqué.
5. Après un redémarrage de web1, chronyd tourne, le drapeau de la version 2 est
   de nouveau là, et rpcbind ne tourne pas.
6. Un second passage du playbook répond `changed: 0`.

> 🎯 **Pas de squelette ici, volontairement.** Vous partez d'un fichier vide.
> Le cours a fait les mêmes gestes sur Apache et sur une page d'état : ici,
> c'est à vous de les écrire.

`lab-marker` est de type `oneshot` avec `RemainAfterExit=yes` : il lance sa
commande une fois, puis reste marqué `active`.

### Critères de réussite

- `systemctl is-active chronyd` et `systemctl is-enabled chronyd` répondent
  `active` et `enabled`.
- `systemctl show lab-marker -p Description -p NeedDaemonReload` répond
  `Lab Marker Service` et `no`, et `/run/lab-marker.flag` existe.
- `systemctl is-enabled rpcbind` répond `masked`.
- Après un redémarrage, les trois points tiennent toujours.
- Le second passage répond `changed: 0`.

### 🧩 Bloqué ?

```bash
dsoxlab hint modules-services-systemd
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation automatisée

> ⏱️ **Un test redémarre web1** (environ 90 s). Il est marqué `slow`. Lire
> `is-enabled` ne prouve pas qu'un service revient au démarrage : seul le
> redémarrage le prouve. Le temps de vos essais, vous pouvez l'écarter :
>
> ```bash
> pytest -m 'not slow' labs/modules-services/systemd/challenge/tests/
> ```
>
> Lancez la suite complète au moins une fois avant de considérer le
> challenge terminé.

```bash
pytest -v labs/modules-services/systemd/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-services-systemd
```

Le nettoyage retire `lab-marker`, démasque rpcbind, puis rend chronyd et
rpcbind démarrés et activés.

### 💡 Pour aller plus loin

Masquer `rpcbind.service` laisse `rpcbind.socket` actif jusqu'au prochain
démarrage : systemd garde le port 111 ouvert. Pour fermer le port tout de
suite, il faut aussi arrêter et masquer `rpcbind.socket`.
