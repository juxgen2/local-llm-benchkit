# 11. Plan de développement pour Muse Glimmer 1.5



Exécuter les lots par numéro croissant. En mode Plan, rendre le découpage du seul lot actif, les tests et les risques. En mode Build, implémenter ce lot, lancer les vérifications, corriger les écarts et mettre à jour le journal. Préférer une session par lot. Les prérequis matériels manquants doivent rester visibles dans le bilan. Les fichiers de la version fractionnée correspondent aux chapitres 1–2, 3–4, 5–6, 7–8 et 9–10.

## Lot 00 · Socle exécutable

Lire specs/01-produit.md, specs/05-technique.md. Prérequis : aucun code préalable.

**Travail.** Créer le projet Python avec dépendances verrouillées, configuration, migration initiale, cycle de vie, layout accessible et route de santé. Préserver les fichiers du kit. Prévoir un répertoire de données ignoré par Git.

**Recette.** Démarrage à froid documenté sur boucle locale. Une base temporaire vierge migre. Le test HTTP de santé retourne 200, l’accueil vide offre une action utile, les erreurs de configuration sont lisibles.

**Livrable.** make setup, make migrate, make test, make lint, make dev, README.

## Lot 01 · Inventaire LM Studio

Lire specs/02-inference.md, specs/05-technique.md. Prérequis : lot 00 et ses tests.

**Travail.** Créer machines, serveurs, modèles et instances, synchronisation HTTPX et écran de sélection par groupe. Utiliser les deux inventaires de recette comme réponses HTTP simulées.

**Recette.** Les deux cibles alpha restent distinctes. Seuls les LLM sont éligibles. Un filtrage puis enregistrement conserve les choix non visibles. Une erreur 401 ou une panne ne supprime pas le cache. Une seconde synchronisation ne duplique rien. Tester URL interdite, archivage et secret sentinelle.

**Livrable.** Gestion des hôtes et préférences persistantes.

## Lot 02 · Datasets et versions

Lire specs/03-mesures.md, specs/05-technique.md. Prérequis : lot 01 et ses tests.

**Travail.** Implémenter contrats de paquets, brouillons, import transactionnel JSON, JSONL et CSV, prévisualisation, validation, édition et publication. Afficher les références dans l’éditeur uniquement.

**Recette.** Importer les quatre paquets du kit, retrouver 12 cas. Aller-retour sans perte. Tester doublon de clé et de cas, ligne invalide, schéma distant, limite de taille, 409 de version et immutabilité.

**Livrable.** Catalogue utilisable et versions exportables.

## Lot 03 · Notation déterministe

Lire specs/03-mesures.md. Prérequis : lot 02 et ses tests.

**Travail.** Développer un module pur de parsing et notation. Ajouter l’écran de prévisualisation sans inférence. Utiliser les oracles comme données de test, jamais comme logique de production.

**Recette.** Les sept oracles de recette passent. Ajouter des cas indépendants pour boolean, liste ordonnée, pointeur échappé, null, nombre écrit en texte, clé absente, seuil exact, regex bornée et JSON entouré de Markdown.

**Livrable.** Rapport par champ et tests unitaires.

## Lot 04 · Inférence instrumentée

Lire specs/02-inference.md, specs/03-mesures.md. Prérequis : lot 03 et ses tests.

**Travail.** Implémenter profils, précontrôle et appel natif. Démarrer avec la politique déjà chargé et un transport fictif injectable. Capturer durée et compteurs. Ajouter une sonde facultative réelle, hors CI.

**Recette.** Inspecter le corps enregistré par un faux serveur. Aucun expected, cas précédent ni secret transmis dans le corps. Tester plusieurs blocs output, absence de stats, timeout, modèle incompatible, contexte excessif, variantes et valeur non prise en charge.

**Livrable.** Un cas réel ou simulé rejouable et mesuré.

## Lot 05 · Campagnes durables

Lire specs/02-inference.md, specs/05-technique.md. Prérequis : lot 04 et ses tests.

**Travail.** Assembler essais, worker, réservations, politiques de charge optionnelles, préchauffage, retries, SSE et commandes du cycle de vie. Terminer l’assistant de lancement.

**Recette.** Deux machines distinctes peuvent travailler simultanément, deux URL du même groupe ne se chevauchent jamais. Produire 12 résultats pour 2 × 3 × 2, hors préchauffages. Tester double clic, pause, reprise après crash, annulation et refus de décharger un tiers.

**Livrable.** Campagne complète consultable après redémarrage.

## Lot 06 · Comparaison et livraison V1

Lire specs/01-produit.md, specs/03-mesures.md, specs/05-technique.md. Prérequis : lot 05 et ses tests.

**Travail.** Créer vues de détail et comparaison, filtres, profils d’éligibilité, exports sûrs et relecture. Documenter installation sur Mac, sauvegarde et restauration. Exécuter le parcours V1 de la recette.

**Recette.** Reproduire l’oracle d’agrégation et la campagne simulée de référence. Montrer les deux machines côte à côte, y compris si le même modèle est utilisé. Export et score réévalué conservent l’original. Vérifier 390 et 1440 px. Distinguer démo et mesure réelle.

**Livrable.** V1 testée hors ligne et procès-verbal de recette live distinct.

## Lot 07 · Scénarios et isolation

Lire specs/04-agents.md, specs/05-technique.md. Prérequis : lot 06 et ses tests.

**Travail.** Créer scénarios Git et précontrôles. Construire d’abord le runner avec candidat fictif, image figée, validation externe, copie propre, budgets et nettoyage. Utiliser le petit exercice de pagination.

**Recette.** Témoin valide accepté, candidat vide rejeté. Tester deux espaces propres, absence des tests privés, refus réseau et chemins interdits, timeout et nettoyage. Vérifier que le dépôt source est intact. Environnement indisponible implique scénario bloqué.

**Livrable.** Runner isolé et preuves de confinement.

## Lot 08 · OpenCode Build

Lire specs/02-inference.md, specs/04-agents.md. Prérequis : lot 07 et ses tests.

**Travail.** Connecter OpenCode non interactif via passerelle restreinte. Figer les versions. Ajouter parseur JSONL et reporting diff, coûts, revue, tests cachés et budget.

**Recette.** Deux cibles reçoivent le même plan et le même contenu initial. Tester CLI absente, ligne inconnue, sortie zéro avec tests en échec, budget dépassé et modèle non autorisé. Mesurer un essai réel si possible.

**Livrable.** Comparaison B avec artefacts par cible.

## Lot 09 · Plans et outils

Lire specs/04-agents.md. Prérequis : lot 08 et ses tests.

**Travail.** Ajouter C en lecture seule et D avec outils locaux simulés. Préparer deux scénarios versionnés, dont un avec erreur transitoire et plusieurs chemins valides.

**Recette.** Détecter un chemin inventé, interdire une écriture en Plan, accepter deux séquences correctes, distinguer appel superflu, arguments invalides et objectif manqué.

**Livrable.** Grille C et traces D.

## Lot 10 · Contexte et matrices

Lire specs/02-inference.md, specs/03-mesures.md, specs/04-agents.md. Prérequis : lot 09 et ses tests.

**Travail.** Développer génération de combinaisons par capacités, prévision de charge et corpus E contrôlé. Préparer vue des résultats par contexte.

**Recette.** Les profils incompatibles sont signalés, les équivalents dédupliqués. Vérifier trois positions de faits, tailles réellement ingérées et troncature observable ou inconnue.

**Livrable.** Matrice rejouable et comparaison E.

## Lot 11 · Créativité et notation avancée

Lire specs/03-mesures.md, specs/04-agents.md. Prérequis : lot 10 et ses tests.

**Travail.** Construire F avec anonymisation, notation manuelle, juge indépendant, grille sur douze, revue des désaccords et similarité optionnelle.

**Recette.** Une note invalide du juge part en revue. Les noms de cible restent masqués avant validation. Les coûts du juge sont isolés et une nouvelle évaluation ne relance pas le candidat.

**Livrable.** Revue anonyme et historique de notation.

## Lot 12 · Stabilité et livraison complète

Lire specs/03-mesures.md, specs/04-agents.md, specs/05-technique.md. Prérequis : lot 11 et ses tests.

**Travail.** Construire G, comparaison de versions, intervalles appariés, programmation locale, alertes, exports HTML et profils pondérés. Rejouer la recette complète.

**Recette.** Un jeu contrôlé déclenche la perte de cinq points. Tester absence de doublon après mise en veille, arrêt de programmation, restauration et classement sans réussite. Documenter performances réelles et limites.

**Livrable.** Rapport de livraison V3, tests et guide utilisateur.
