# Construire un stockage extensible sans fenêtre de maintenance

## La situation

La dernière panne de **db1.lab** a servi de leçon : la partition de données était
pleine, et l'agrandir signifiait démonter, redimensionner et prier. L'équipe
d'architecture a tranché pour le prochain volume, ce sera LVM, précisément pour
que la croissance de demain coûte une commande au lieu d'un dimanche soir. Le
disque secondaire est rattaché et vierge. Vous construisez toute la chaîne
depuis **control-node.lab**, du volume physique jusqu'au volume monté, dans un
playbook que le parc rejouera.

Votre mission :

1. Sur **db1.lab**, faire du **disque secondaire un volume physique** et
   l'agréger dans un **volume group**, en une seule étape comme le permet le
   module dédié.
2. Tailler un **volume logique** dans ce groupe, en laissant de la place dans le
   pool pour la croissance qui justifie tout ce montage.
3. **Formater** le volume logique en xfs et le **monter via fstab**, avec
   l'option qui épargne au disque l'écriture des temps d'accès. Un volume monté
   à la main disparaît au redémarrage suivant, en silence.
4. Confirmer que le second passage affiche **`changed: 0`**.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/lvm-storage/

## Challenge : une chaîne LVM complète, montée au démarrage

### Énoncé

Sur **db1.lab**, le disque secondaire **`/dev/vdb`** (5 GiB) est vierge.
Écrivez `challenge/solution.yml`, qui amène la machine dans cet état :

1. `/dev/vdb` entier, sans partition, est un volume physique du groupe de
   volumes **`lab_vg`**.
2. Le volume logique **`lab_lv`** fait **1 GiB** dans `lab_vg`. Le reste du
   groupe reste libre.
3. `lab_lv` porte un système de fichiers **xfs**.
4. `lab_lv` est monté sur **`/mnt/lvm-data`**, sans écrire la date d'accès à
   chaque lecture. Ce réglage est actif maintenant, et écrit dans la ligne
   `/etc/fstab` du volume.
5. Après un redémarrage de db1, le volume est de nouveau monté, avec le même
   réglage.
6. Un second passage du playbook répond `changed: 0`.

> 🎯 **Pas de squelette ici, volontairement.** Vous partez d'un fichier vide,
> comme à l'EX294. Le cours a construit la même chaîne sur d'autres noms et
> un autre système de fichiers : ici, c'est à vous de l'écrire.

### Critères de réussite

- `pvs` montre `/dev/vdb` dans `lab_vg`, et `lvs lab_vg` montre `lab_lv` à
  1 GiB.
- `findmnt /mnt/lvm-data` montre `lab_lv` en xfs, avec `noatime`.
- La ligne `/mnt/lvm-data` de `/etc/fstab` désigne `lab_lv`, en xfs, avec
  `noatime`.
- Après un redémarrage, `findmnt` montre la même chose.
- Le second passage répond `changed: 0`.

### 🧩 Bloqué ?

```bash
dsoxlab hint modules-rhel-lvm-storage
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation automatisée

> ⏱️ **Un test redémarre db1** (environ 90 s). Il est marqué `slow`, et il est
> là volontairement : la persistance après redémarrage est le piège qui fait
> échouer les candidats RHCSA et RHCE, et lire le fichier de configuration
> n'en prouve rien. Le temps de vos essais, vous pouvez l'écarter :
>
> ```bash
> pytest -m 'not slow' labs/modules-rhel/lvm-storage/challenge/tests/
> ```
>
> Lancez la suite complète au moins une fois avant de considérer le
> challenge terminé.

```bash
pytest -v labs/modules-rhel/lvm-storage/challenge/tests/
```

### 🧹 Reset

```bash
dsoxlab clean modules-rhel-lvm-storage
```

Le nettoyage démonte, retire la ligne fstab, supprime volume logique, groupe et
volume physique, puis rend `/dev/vdb` vierge.
