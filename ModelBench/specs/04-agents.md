# 7. B · exécution d’un plan de coding

## 7.1 Scénario versionné

L’utilisateur choisit un dépôt Git local approuvé, une référence résolue en SHA complet et un plan Markdown saisi, collé ou importé. Montrer aperçu, empreinte du plan, SHA, image par digest, version de l’agent, consignes communes, répertoires modifiables, tests visibles, critères privés, budgets, exclusions et artefacts conservés. Une modification non commitée ne fait jamais partie implicitement du scénario. Prévoir un second mode « exercice autonome » avec dépôt minimal créé depuis des fichiers fournis.

Budgets initiaux proposés par essai : 15 minutes, 40 requêtes modèle, 100 000 tokens cumulés si comptabilisables, 2 CPU et 4 Gio pour le conteneur de développement. Distinction entre machine d’inférence et machine exécutant l’agent et les tests. Les ressources d’inférence n’entrent pas dans la limite du conteneur. Réserver aussi les ressources partagées du runner. Refuser avant départ un budget obligatoire que le système ne sait pas contrôler.

## 7.2 Procédure reproductible

1. Vérifier que les tests existants passent sur le commit initial. Vérifier que l’exercice discriminant échoue sur la base et passe avec un correctif témoin conservé hors dépôt candidat. Une base incohérente invalide le scénario.
2. Préparer un espace neuf par cible et répétition, à partir d’un export du SHA. Un worktree seul ne constitue pas un isolement de sécurité. Exclure secrets, hooks, caches, paramètres locaux et instructions d’agent non approuvées. Le dépôt original reste intact.
3. Démarrer un conteneur éphémère non privilégié à utilisateur non root, sans socket Docker, montage du HOME ou dossier parent. Système de fichiers racine en lecture seule avec espace de travail et répertoires temporaires dédiés. Limiter mémoire, CPU, processus, temps, taille des fichiers et des journaux. Dépendances déjà préparées dans une image figée. Si l’isolation manque, arrêter ce scénario avec une explication.
4. Le seul accès réseau de l’agent va à une passerelle interne dédiée à cette tentative. Elle relaie uniquement l’API du modèle choisi, injecte le secret côté serveur, interdit la substitution de modèle et compte les appels. Pas d’accès au backend d’administration, au LAN général, au cloud ou aux tests cachés. Isoler la configuration OpenCode, la session et les caches par essai. Aucun autre modèle auxiliaire à moins qu’il soit déclaré et compté.
5. Vérifier la CLI installée par sa version et son aide. Utiliser un tableau d’arguments sans shell. Exemple de forme documentée : opencode run --agent build --format json --model <provider/model> <plan>. Fournir les consignes comme donnée, sans interpolation shell. Configurer le provider sur la passerelle, vérifier la cible effective par une sonde. Le plugin local du Mac n’est pas automatiquement celui du conteneur.
6. Lire le flux JSON par ligne, conserver événements normalisés, stderr filtré, codes de sortie, horodatages et compteurs. Mettre fin à l’ensemble du groupe de processus si le budget est dépassé. La passerelle coupe les nouvelles requêtes au plafond et signale tout dépassement final. Distinguer budget strict vérifiable et seuil observé après réponse. Un code de sortie zéro ne prouve pas la réussite.
7. Arrêter l’agent, capturer le diff y compris fichiers ajoutés et suppressions. Bloquer les chemins sortants, liens dangereux, fichiers privés, modification des tests protégés et contournement du périmètre. Reconstituer une copie propre de la base avec uniquement les changements admis.
8. Exécuter build, tests initiaux puis tests cachés dans un second environnement isolé sans réseau ni secrets. Conserver les tests de référence hors du workspace de l’agent. Pour un code non fiable, privilégier un contrôleur de tests externe avec interface boîte noire. Aucune rétroaction des tests cachés à l’agent pendant la mesure.
9. Conserver diff, liste de fichiers, durée agent et validation séparées, compteurs, bilan des tests, raisons d’échec et revue. Détruire les espaces temporaires y compris sur crash ou annulation. Aucun commit ni push sur le dépôt de l’utilisateur.

## 7.3 Barème

Tests métier 40 points, non-régression 20, respect du plan 15, qualité du code 10, sécurité 10, maintenabilité 5. Les deux premiers dépendent des fractions de tests réussis, avec liste et pondération gelées. Pour le reste, définir avant lancement des critères binaires observables et répartir le poids de chaque axe entre eux. À défaut de contrôle automatisé, une revue anonyme attribue les points avec justification. Une revue manquante produit une note provisoire, jamais une réussite automatique.

Réussite proposée à 85/100 avec build valide, tests critiques et non-régression intégralement verts, périmètre respecté et aucun incident bloquant. Les critères non applicables doivent être redistribués avant la campagne. Afficher le temps, les tokens, les outils et interventions à côté du score. Identifier les essais assistés et les exclure du classement autonome.

**Recette minimale.** Fonction Python de pagination à compléter. Le contrat impose page indexée à partir de 1, taille positive, liste vide au-delà de la fin, aucune mutation et ValueError sur les bornes invalides. Un candidat qui renvoie toujours une liste vide doit échouer, même avec une sortie CLI réussie. Le correctif témoin passe. Les deux partent du même contenu et ne voient jamais les réponses de l’autre.

# 8. C à G · autres scénarios

| Type | Procédure | Résultat et vérification |
|---|---|---|
| C · Plan | Même besoin et dépôt monté en lecture seule. Agent Plan, commandes limitées explicitement. Livrable Markdown, aucun patch. | Grille sur 100 : compréhension 20, architecture 20, fichiers exacts 15, risques 15, tests 15, faisabilité 15. Vérifier les chemins existants et distinguer les fichiers à créer. Montrer un plan inventant un module, pénalisé par la grille. |
| D · Outils | Environnement simulé avec état réinitialisé, schémas JSON, résultats déterministes et erreurs injectées. Appels via adaptateur compatible avec fonctions, sans service réel. | Vérifier état final, arguments, contraintes d’ordre nécessaires, nombre d’appels, doublons et récupération. Exemple Hermes : lire une fiche, résoudre une erreur temporaire, produire un rapport sans publier. Accepter plusieurs séquences correctes. |
| E · Contexte | Corpus figé, faits contrôlés placés au début, milieu et à la fin, distracteurs, question et référence. Paliers 8k à 128k si supportés. | Mesurer rappel, exactitude croisée, TTFT et latence par palier. Distinguer même texte et même volume de tokens. Signaler troncature ou limite de contexte, jamais masquer les paliers impossibles. |
| F · Créativité | Tirage D’Arcmetal identique, durée, ton et contraintes fixes. Masquer identité et ordre des modèles. | Six axes de 0 à 2 : accroche, clarté, progression, dénouement, mémorisation, envie de revoir. 0 absent, 1 partiel, 2 convaincant avec preuve. Total /12. Contrôle séparé des contraintes obligatoires. |
| G · Stabilité | Répéter une suite épinglée après changement de modèle, runtime ou profil. Enregistrer un point de comparaison. | Moyenne, écart-type population, minimum, taux de désaccord par cas, nouveaux échecs et corrections. Alerte locale si seuil défini franchi, par exemple perte de 5 points de réussite. |

## 8.1 Fonctions communes avancées

**Matrices.** Croiser niveaux de raisonnement, températures, quantifications, contextes et machines disponibles. Prévisualiser le nombre d’essais, les combinaisons non supportées et les durées estimées sur mesures historiques comparables. Éliminer les doublons effectifs. Limiter l’explosion du nombre de combinaisons. Exporter le manifeste reconductible.

**Jugement qualitatif.** Un autre modèle explicitement choisi ou un humain applique une grille figée, avec identités masquées et ordre randomisé. Traiter le contenu évalué comme donnée non fiable. Désactiver les outils du juge, exiger un objet structuré avec note, justification et preuve par axe. Une erreur de juge reste à examiner. Comparer les désaccords avec un échantillon annoté manuellement. Mesurer temps et consommation du juge séparément.

**Récurrence.** Planification locale optionnelle avec fuseau Europe/Paris modifiable, prévention des doublons, gestion de la veille du Mac, historique et bouton désactiver. Ne pas rattraper automatiquement une longue série de campagnes manquées. Les exports HTML sont statiques, autonomes, échappés et sans secrets.
