# Démarrer avec Muse Glimmer 1.5 et OpenCode

Le dossier extrait est la racine du futur projet. Il ne contient pas encore le logiciel. Ouvre-le dans VS Code ou utilise le terminal depuis ce dossier. Si le dossier est neuf, initialise Git avec git init. Garde tes projets de production séparés de cette expérience.

1. Charge Muse Glimmer 1.5 dans LM Studio et démarre son serveur. Sélectionne dans OpenCode le modèle de cette instance. Vérifie le fournisseur, le nom exact et la variante avant de donner accès aux fichiers. Si tu utilises un Mac distant, contrôle que la requête arrive sur la bonne machine.
2. Lance opencode dans cette racine et choisis Plan. Utilise le premier prompt ci-dessous. Passe à Build dans la même session pour le deuxième.
3. Quand le lot est terminé, vérifie le journal et le diff. Pour les lots suivants, ouvre une nouvelle session si nécessaire et emploie la consigne de reprise. La V1 est utilisable après 06. Les lots 07 à 12 étendent le même projet.

## Premier message en mode Plan

> Lis AGENTS.md, PROGRESS.md et missions/00.md. Inspecte le dépôt. Prépare le lot 00 uniquement. Indique les fichiers à créer, l’ordre des changements, les vérifications à exécuter et les risques. Respecte les contrats du kit. Ne modifie aucun fichier.

## Deuxième message en mode Build

> Implémente maintenant le lot 00 selon le plan et ses critères de recette. Écris et lance les tests, corrige les erreurs, documente le démarrage et mets à jour PROGRESS.md. Montre les commandes réellement exécutées et leur résultat. Arrête-toi à la fin de ce lot.

## Poursuite en mode Build

> Lis AGENTS.md et PROGRESS.md. Reprends le premier lot en cours ou à faire et ouvre sa fiche dans missions/. Vérifie les changements déjà présents. Livre uniquement ce lot, teste aussi les précédents et consigne les preuves. Si le matériel manque, conserve la vérification réelle en attente et termine les tests hors ligne.

## Carte du dossier

- specs/ contient le cahier des charges découpé par thème.
- missions/ contient les 13 fiches numérotées.
- examples/ contient quatre paquets à importer dès le lot 02.
- recette/ contient deux inventaires fictifs, un exemple de réponse, sept oracles de notation et un exercice Python. Seul pagination/projet est remis à l’agent évalué avec le texte du plan. Garder les tests cachés et le témoin hors de son environnement.
- PROGRESS.md permet la reprise du développement. Ne jamais y inscrire de secret.
