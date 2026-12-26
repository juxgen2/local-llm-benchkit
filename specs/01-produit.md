# 1. Produit et périmètre

**ModelBench • spécification 1.0 • 26 décembre 2026**

Une application web locale pour sélectionner, à partir de mesures reproductibles, le modèle et la machine à affecter à une tâche. Un utilisateur pilote les campagnes depuis son MacBook. Les modèles tournent sur les serveurs LM Studio qu’il déclare. Un même modèle peut apparaître sur plusieurs machines ou dans plusieurs quantifications.

## 1.1 Trois décisions à rendre possibles

1. Quelle configuration extrait correctement les champs d’un fichier MYXP, à quelle vitesse et avec quels échecs récurrents ?
2. Sur un même Mac, le niveau de raisonnement supplémentaire améliore-t-il assez les résultats pour justifier son coût en temps et en tokens ?
3. Pour un commit et un plan figés, quel modèle exécuté via OpenCode livre un correctif fonctionnel, reproductible et sans régression ?

La page de comparaison doit permettre de répondre à chacune en remontant d’un agrégat jusqu’au cas individuel, à la réponse finale et à la règle ayant fait échouer le test.

## 1.2 Versions et critères de sortie

| Livraison | Capacité utilisable | Critère de sortie |
|---|---|---|
| V1 · lots 00 à 06 | A, tâches précises et statistiques multi-machines | Deux serveurs simulés, sélection persistée, quatre formats, exécution, comparaison et export reproductible. Recette réelle distincte sur au moins un LM Studio accessible. |
| V2 · lots 07 à 09 | B, même plan de coding exécuté par plusieurs modèles. C, qualité des plans. D, appels d’outils | Deux espaces isolés par scénario à deux cibles, validation externe, preuve des différences et mesure des coûts. |
| V3 · lots 10 à 12 | E, contexte. F, créativité. G, stabilité. Matrices, juge, automatisation | Comparaisons appariées, répétitions, alertes locales, exports et reprise vérifiés. |

La V1 ne dépend ni de Docker ni d’OpenCode pour fonctionner. L’agent qui construit ModelBench et les agents qui seront évalués sont deux rôles séparés. Aucune campagne n’utilise ses propres tests d’acceptation comme données d’entrée.

## 1.3 Décisions proposées

- Application personnelle mono-utilisateur, interface française, noms de code en anglais. Conserver intégralement la langue des prompts, plans et réponses.
- Pas de compte cloud, de télémétrie, de CDN, ni de service payant requis. Aucune découverte par balayage réseau. Ne contacter que les URL explicitement enregistrées.
- Cibles initiales renseignables manuellement, sans adresse prédéfinie : Mac Studio M5 Ultra 96 Go, Mac Studio M2 Ultra 128 Go, MacBook Pro M3 Max 36 Go. Ne pas déduire le matériel du nom d’un modèle.
- Priorité à la justesse fonctionnelle. Une réponse rapide invalide ne doit jamais améliorer le classement de qualité. Les mesures de disponibilité, qualité et vitesse restent séparées.
- V1 hors périmètre : entraînement, téléchargement de modèles, modification globale de LM Studio, mesure GPU distante sans collecteur, exécution de code fourni par un dataset, collaboration publique ou facturation.
- La compatibilité avec d’autres fournisseurs passe ultérieurement par un adaptateur. Ne pas produire de boutons inactifs pour les fonctions futures.

## 1.4 Vocabulaire stable

**Machine** = hôte physique identifié par un UUID interne. **Serveur** = une URL LM Studio associée à une machine. **Cible** = serveur + clé du modèle + variante + profil d’inférence gelé. Une instance chargée est éphémère. **Dataset** = cas de test versionnés. **Benchmark** = consignes, format, dataset versionné, évaluateurs et seuil. **Campagne** = exécution d’une version sur plusieurs cibles. **Essai** = un cas sur une cible à une répétition donnée. **Tentative** = un appel initial ou une relance technique de cet essai.

# 2. Parcours et interface

## 2.1 Navigation

Barre latérale compacte sur ordinateur, repliable sur petit écran. Vue principale optimisée pour 1 440 × 900 et utilisable à 1 024 px. À 390 px, lecture, arrêt et reprise restent utilisables. Tables larges à défilement interne, en-têtes fixes, colonnes numériques alignées, unités explicites, comparaison en deux volets. Une couleur n’est jamais le seul indicateur d’état. Clavier, focus visible, contrastes AA, libellés accessibles, dates locales avec fuseau visible, durées en ms ou s. Enregistrer filtres et tri dans l’URL, hors secrets.

| Vue | Données et actions indispensables |
|---|---|
| Accueil | Serveurs joignables, campagnes actives, derniers résultats, erreurs à traiter. À vide, proposer d’ajouter un serveur puis d’importer un exemple. |
| Serveurs | Ajouter, tester, modifier, désactiver, rafraîchir. Inventaire groupé par machine, filtre texte, cocher tout le groupe visible, enregistrer les défauts. |
| Datasets | Créer, cloner, importer, éditer en tableau ou formulaire, valider une ligne, prévisualiser le diff, publier une version. |
| Benchmarks | Assistant par type. Consignes, dataset, format, évaluateurs, contraintes, simulation sur une réponse saisie. Prévisualiser le message réellement envoyé. |
| Nouvelle campagne | Sélection héritée modifiable, paramètres par cible, nombre de répétitions, préchauffage, limite de temps, estimation du nombre d’essais et avertissements. |
| Exécutions | Progression globale et par machine, file, cas en cours, durée, erreurs, pause, reprise, arrêt, relance ciblée. |
| Comparer | Tableau triable et exportable, vue cas × cible, comparaison côte à côte des réponses, attendu, écarts et règles. |
| Classements | Filtres par tâche, version, machine, modèle et profil. Afficher taille d’échantillon, couverture et motifs d’exclusion. |
| Réglages | Délais, politique de charge, rétention, limites d’import et paramètres locaux. Les tokens ne sont jamais réaffichés. |

## 2.2 Parcours nominal de recette

Ajouter deux URL, y sélectionner le même modèle, décocher un autre modèle, recharger la page. Créer une campagne de trois cas et deux répétitions. La prévisualisation annonce 12 essais mesurés. Retirer ponctuellement une cible ramène ce chiffre à 6 sans changer les défauts. La rétablir, lancer une seule fois même après double clic, fermer puis rouvrir le navigateur. Ouvrir un cas rouge, lire le champ fautif et relancer ce cas dans une campagne fille. L’original demeure consultable.

## 2.3 États d’interface

Distinguer hors ligne, authentification refusée, délai dépassé, version incompatible, modèle absent, modèle disponible non chargé et modèle chargé. Montrer la dernière réponse valide et son horodatage si la synchronisation échoue. Indiquer « inconnu » pour les valeurs manquantes. Pour une erreur importée, afficher le chemin et la ligne incriminés, sans détruire le brouillon. Une action destructive indique sa portée avant confirmation.
