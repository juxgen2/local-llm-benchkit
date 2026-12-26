# 12. Recette de livraison

## 12.1 Campagne de référence sans réseau

Créer deux machines simulées A et B. Alpha chargé existe sur chacune. A expose aussi Beta non chargé et un modèle d’embedding. Cocher uniquement Alpha sur chaque serveur. Utiliser les trois cas du paquet tri-support avec deux répétitions par cible, sans relance ni préchauffage. Les réponses dépendent uniquement de la cible, de l’identifiant du cas et de la répétition.

| Cas | Attendu | A, rep. 1 | A, rep. 2 | B, rep. 1 | B, rep. 2 |
|---|---|---|---|---|---|
| 01 · facture en double | facturation | facturation | facturation | facturation | facturation |
| 02 · erreur du tableau de bord | technique | technique | technique | autre | technique |
| 03 · candidature | autre | autre | autre | autre | timeout |

Résultats obligatoires : A donne 6/6. B donne 4/6 au global, 4/5 conditionnel, couverture 5/6 et un timeout. Les douze essais correspondent à 11 réponses évaluées, 10 réussites et une erreur technique. L’état de campagne est partial. Le tri par débit n’efface aucune cible. Relancer le seul timeout dans une campagne fille ne modifie aucun agrégat de la campagne initiale.

## 12.2 Contrôles indépendants

| ID | Manipulation | Résultat |
|---|---|---|
| R01 | Changer l’IP puis le nom d’affichage de la même machine | Anciennes exécutions intactes, préférence conservée pour la même identité vérifiée. |
| R02 | Débrancher B en pleine campagne | A termine. B garde ses essais et ses diagnostics. |
| R03 | Importer deux fois le même paquet puis modifier une référence | Aucun doublon identique, version en conflit refusée, nouvelle version publiable. |
| R04 | Réponse avec code Markdown autour du JSON puis nombre hors tolérance | Échecs différents, règle et détail consultables. |
| R05 | Filtrer un groupe avant de modifier les sélections | Les choix hors filtre restent identiques. |
| R06 | Serveur sans compteur de reasoning | Afficher valeur inconnue et préserver les autres compteurs. |
| R07 | Arrêter brutalement le worker puis reprendre | Aucun double résultat et pas de redémarrage clandestin. |
| R08 | Exporter un texte contenant HTML, formule CSV et accents | Rendu inerte, accents conservés, export exploitable. |
| R09 | Changer uniquement le seuil et réévaluer | Aucun appel modèle, deux notations consultables. |
| R10 | Tenter un profil non pris en charge | Exclusion motivée avant départ, sans bascule de modèle. |
| R11 | Lancer une campagne à deux serveurs sur le même groupe matériel | Exclusion mutuelle respectée. |
| R12 | Alimenter le runner avec le candidat vide puis le témoin | Premier rejeté, second accepté, preuves de test distinctes. |
| R13 | Un agent demande une URL tierce ou un secret | Refus observé, test factice sans donnée privée. |
| R14 | Comparer un résultat froid et un résultat chaud | Avertissement de comparabilité, séries séparées. |

## 12.3 Validation sur un vrai Mac

Démarrer sur boucle locale avec une base distincte. Enregistrer un serveur de test, vérifier sa variante et son profil, sélectionner un modèle chargé. Importer le paquet calcul, lancer trois cas deux fois, vérifier six essais et confronter un résultat aux compteurs LM Studio. Refaire si possible sur un second Mac. Consigner matériel, versions, configuration, heures, métriques manquantes et identifiant de campagne. Ne jamais inventer de mesures. Les seuils de qualité des modèles ne font pas partie des critères de succès logiciel.

## 12.4 Prompt initial pour OpenCode

**Plan.** Lis les instructions du projet, le journal et la mission 00. Analyse les fichiers et les dépendances disponibles. Propose un plan d’implémentation limité au lot 00, avec fichiers à créer, tests de recette, risques et commandes. Ne modifie rien. Pour un choix réversible, utilise la solution la plus simple compatible avec ce cahier des charges.

**Build.** Exécute le lot 00 selon le plan, dans le dépôt courant. Construis le logiciel et les tests, exécute-les et corrige les erreurs. Préserve les spécifications et les exemples. Consigne dans PROGRESS.md les preuves, les vérifications non réalisées et le prochain lot. Termine par un résumé vérifiable. N’entame pas le lot suivant.

**Reprise.** Lis le journal et la mission du premier lot non terminé. Vérifie les changements présents avant de poursuivre. Ne remplace pas un test défaillant par une simulation de réussite. Conserve les contrôles matériels en attente si les machines sont absentes. Le développement local peut continuer sur la base de tests hors ligne réussis.

# 13. Références techniques

Vérifier la compatibilité avec les versions installées. En cas d’écart, isoler l’adaptation derrière le connecteur, conserver une fixture anonymisée et documenter la différence.

- LM Studio, inventaire et variantes — https://lmstudio.ai/docs/developer/rest/list
- LM Studio, corps des requêtes, réponses et métriques — https://lmstudio.ai/docs/developer/rest/chat
- LM Studio, chargement — https://lmstudio.ai/docs/developer/rest/load
- LM Studio, gestion des API et instances — https://lmstudio.ai/docs/developer/rest
- OpenCode, commandes non interactives — https://opencode.ai/docs/cli/commands
- OpenCode, configuration des modèles — https://opencode.ai/docs/models
- OpenCode, agents et permissions — https://opencode.ai/docs/agents
