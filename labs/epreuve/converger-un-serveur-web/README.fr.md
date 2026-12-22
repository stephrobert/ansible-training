# Épreuve : converger un serveur web par un playbook idempotent

Cette épreuve vérifie que vous savez écrire, seul, un playbook qui amène deux
serveurs à un état précis et qui n'y change plus rien au passage suivant. Elle
ne contient ni cours ni indice : vous livrez, et les tests lisent l'état des
machines.

## Ce que l'épreuve vérifie

- Compléter un inventaire pour cibler un groupe de serveurs.
- Installer, démarrer et activer un service avec les modules adaptés.
- Ouvrir un service dans firewalld pour maintenant et pour les redémarrages.
- Produire une page différente sur chaque machine à partir de ses variables.
- Lire un fichier de variables et n'appliquer une boucle qu'aux éléments qui
  remplissent une condition.
- Obtenir `changed=0` au second passage.

## Comment c'est noté

Huit contrôles de même poids. Le seuil de réussite est de **80 %** : un seul
contrôle manqué est toléré.

1. nginx est installé, actif et activé sur web1.lab et web2.lab ;
2. le service http est ouvert dans firewalld, en cours et en permanent ;
3. depuis control-node.lab, chaque serveur répond une page qui porte son propre
   nom ;
4. les comptes non désactivés du fichier de variables existent, le compte
   désactivé n'existe pas ;
5. le test défait une partie de l'état (nginx arrêté sur web1.lab, sa page
   retirée, http fermé sur web2.lab), rejoue votre playbook, puis vérifie que
   tout est revenu ;
6. le test rejoue votre playbook avec une autre liste dans la variable
   `comptes` : il doit créer le compte actif de cette liste, et pas le compte
   désactivé ;
7. le test rejoue votre playbook : le récapitulatif doit afficher `changed=0`
   sur web1.lab et sur web2.lab ;
8. le test rejoue votre playbook avec un troisième serveur injoignable dans le
   groupe : web1.lab et web2.lab doivent aller au bout du play, et db1.lab,
   hors du groupe, ne doit pas être visé.

Les contrôles 5 à 8 rejouent votre playbook. Ils ne s'évaluent qu'une fois
nginx en marche sur les deux serveurs.

## Ce que l'épreuve n'impose pas

Ni le nombre de tâches, ni le contenu exact de la page au-delà du nom de la
machine, ni la façon d'écrire la condition. Seul l'état final compte, et le fait
qu'un second passage ne change rien.

## Durée indicative

Une heure.

Le détail de la mission est dans [challenge/README.fr.md](challenge/README.fr.md).
