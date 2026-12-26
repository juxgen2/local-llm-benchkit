# ModelBench
## Cahier des charges fonctionnel et technique

**Édition destinée à Muse Glimmer 1.5 dans OpenCode**  
Version 1.0 · 26 décembre 2026 · Application locale macOS

**Décision à prendre.** Pour une tâche donnée, quelle combinaison de machine, modèle et réglages atteint la qualité souhaitée avec le meilleur temps par réussite ?

**Mode d’emploi.** Ce document permet de lire la spécification en entier. Pour coder, extraire le kit et suivre DEMARRAGE.md. Le dossier contient les mêmes exigences en petits fichiers, les missions, les exemples et les oracles. Si seul ce document est disponible, demander d’abord à l’agent de créer le journal et de découper le chapitre 11 en lots, puis d’utiliser le paquet du chapitre 5 et la campagne du chapitre 12 pour la première recette. Le kit inclut les fichiers de test supplémentaires.

| Chapitres | Décision ou livrable |
|---|---|
| 1–2 | Version cible, parcours et interface |
| 3–4 | Serveurs LM Studio et campagnes |
| 5–6 | Attendus, notation et métriques |
| 7–8 | Exécution de plans et autres benchmarks B à G |
| 9–10 | Architecture, données, API et exploitation |
| 11 | Missions 00 à 12, tests et livrables |
| 12–13 | Recette, prompts et documentation technique |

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

# 3. Serveurs, modèles et profils

## 3.1 Registre

Un formulaire recueille le nom de la machine, processeur, RAM, OS, identifiant de groupe matériel, libellé du serveur, URL racine avec port et référence facultative à un secret. Le bouton Tester appelle le backend. Normaliser les URL, interdire les identifiants intégrés, fragments, chemins API en double et URL dupliquées. N’accepter que HTTP(S) sur boucle locale ou réseau privé explicitement approuvé. Résoudre et contrôler toutes les adresses à chaque connexion, refuser les redirections, les adresses de métadonnées et le changement vers une destination interdite. Ne pas injecter de proxy hérité de l’environnement.

Délai de connexion 5 s, inventaire 10 s. Actualisation manuelle ou toutes les 60 s pendant l’affichage, temporisée en cas d’échec. La désactivation conserve les résultats et les anciennes sélections, sans permettre de nouveaux départs. Un changement de machine physique demande un nouvel identifiant matériel pour protéger l’historique.

## 3.2 Adaptateur LM Studio natif

- Lire GET /api/v1/models et son tableau models. Garder les champs inconnus utiles à la compatibilité dans une copie filtrée. Seuls les objets de type llm sont éligibles au benchmark texte.
- Lire key, display_name, publisher, architecture, params_string, size_bytes, format, quantization.name et bits_per_weight, max_context_length, capabilities, variants, selected_variant, loaded_instances[].id et config si exposés. Un modèle présent sans instance chargée reste visible.
- Clé de sélection persistante par serveur, clé modèle et variante. Sans variante publiée, utiliser une empreinte stable du format et de la quantification connus. Conserver séparément l’identifiant d’instance. Deux variantes impossibles à distinguer imposent une résolution explicite.
- Après une synchronisation réussie, marquer les absents indisponibles. Ne jamais purger l’historique ni cocher automatiquement un nouveau modèle. Conserver les préférences lorsque le modèle revient. Un changement de variante ne récupère pas silencieusement la sélection de l’ancienne.
- Lister les variantes ne garantit pas qu’elles sont toutes adressables. Activer uniquement les variantes dont le routage est vérifié. Au précontrôle puis à l’exécution, comparer cible demandée et instance effective. En cas d’ambiguïté afficher « variante non vérifiée » et exclure du classement strict.
- Ajouter, si configuré, Authorization Bearer à l’appel backend uniquement. Distinguer 401/403, 404, 429, indisponibilité, erreur réseau, JSON incorrect et réponse incompatible. Ne jamais remplacer automatiquement un modèle ou une URL par un autre.

## 3.3 Appel de référence pour A

POST /api/v1/chat avec un échange indépendant par essai. Corps minimal illustratif, model remplacé par l’identifiant réellement découvert.

```json
{
  "model": "fixture/alpha",
  "system_prompt": "Renvoie uniquement la somme en chiffres.",
  "input": "12 + 7",
  "temperature": 0,
  "max_output_tokens": 256,
  "stream": false,
  "store": false
}
```

Pas de previous_response_id, de MCP, d’historique inter-cas ou de corrigé dans la requête. Joindre dans l’ordre les contenus de output dont type vaut message avec un saut de ligne. Conserver cette réponse finale exacte avant évaluation. Ne pas inclure les blocs de raisonnement dans le texte évalué, l’export ou les logs. Un message vide est un échec de réponse si le protocole est valide. Une absence de structure reconnue est une erreur de protocole. Marquer une coupure par limite de tokens si le serveur l’indique.

Capturer stats.input_tokens, total_output_tokens, reasoning_output_tokens, tokens_per_second, time_to_first_token_seconds et model_load_time_seconds, si disponibles. Le compteur de reasoning fait partie de la sortie totale. Ne jamais l’ajouter deux fois. Une statistique absente est nulle au sens SQL, jamais remplacée par zéro. Une sonde de compatibilité vérifie l’adaptateur sur chaque version du serveur.

## 3.4 Paramètres et charge

Profil immuable par campagne. Les valeurs non renseignées sont omises. Autoriser température, top_p, top_k, min_p, repeat_penalty, max_output_tokens, context_length et reasoning suivant les capacités. Stocker paramètres demandés, envoyés, confirmés et inconnus séparément. N’affirmer qu’un réglage est actif que sur preuve. Ne pas copier reasoning_effort d’une API compatible dans l’API native. Proposer l’intersection des valeurs reconnues par l’adaptateur et capabilities.reasoning.allowed_options. Si non exposé, utiliser le défaut serveur. Ne pas imposer xhigh, off, une seed ou un réglage de décodage spéculatif. Un réglage explicitement exigé mais incompatible bloque la combinaison avec le motif.

Trois politiques de charge distinctes.

1. **Déjà chargé**, par défaut. Attendre la bonne instance ou signaler une cible bloquée avant création. Ne rien décharger.
2. **Chargement autorisé**, sur sélection explicite. Utiliser le chargement natif documenté puis contrôler l’instance obtenue. Conserver le coût de préparation. Réutiliser ou libérer exclusivement les instances créées pour la campagne selon la politique choisie. Ne pas évincer un modèle tiers. Prévenir des effets possibles de la politique JIT du serveur.
3. **À froid contrôlé**, sur serveur dédié avec accord explicite. Vérifier l’absence de l’instance avant chaque mesure et mesurer chargement + inférence. Sinon indiquer « état indéterminé ». Aucun déchargement d’un modèle préexistant.

En mode chaud, un préchauffage fixe par cible hors notation et hors compte des essais, suivi d’un contrôle de présence. Tout rechargement inattendu est signalé et isolé des statistiques chaudes. Distinguer modèle chaud et cache de prompt. Le cache reste « inconnu » si non vérifiable.

# 4. Moteur de campagnes

## 4.1 Ordonnancement

- Construire le produit cibles valides × cas × répétitions. Pour les matrices, développer chaque profil compatible en cible distincte. Présenter inclusions, exclusions et appels de préchauffage avant lancement. Par défaut une répétition, maximum 30, délai par réponse 180 s modifiable. Au-delà de 1 000 essais demander une confirmation de volume.
- Figer les versions, empreintes, paramètres et la liste des cas avant démarrage. Même séquence de cas pour les cibles d’une répétition, ordre pseudo-aléatoire reproductible enregistré. Grouper par modèle pour limiter les rechargements. Garder l’ordre réel et la présence éventuelle d’autres consommateurs du GPU.
- Un seul essai actif par machine physique, y compris si plusieurs serveurs la partagent. Les machines distinctes fonctionnent en parallèle. Commencer par un processus et une file durable SQLite. Aucun verrou de base maintenu pendant un appel HTTP.
- États de campagne : queued, running, pausing, paused, cancelling, cancelled, completed, partial, failed. Un échec de réponse évalué compte comme résultat normal. Une campagne entièrement évaluée est completed même si tous les tests échouent. Erreur technique avec résultats partiels donne partial, sans résultat exploitable donne failed. Les annulations restent cancelled.
- États d’essai : pending, running, evaluated, error, timed_out, interrupted, cancelled, skipped. Valeurs pass et score séparées du statut. Une indisponibilité survenue après le départ ne retire pas les essais prévus du dénominateur.
- Pause arrête l’attribution de nouveaux essais et laisse finir l’essai actif. Reprise ne rejoue pas un résultat terminé. Annulation arrête les nouveaux départs et tente d’interrompre les traitements actifs. Signaler si le serveur peut encore calculer. Ne pas libérer la machine pour une nouvelle mesure tant que son état reste incertain.
- Après crash, enregistrer les tentatives en cours comme interrompues, mettre la campagne en pause et permettre une reprise explicite. Un identifiant de tentative empêche une réponse tardive de remplacer un résultat. Le travail distant peut être exécuté deux fois après rupture réseau, jamais compté deux fois.
- Aucun retry par défaut. Option d’une relance technique bornée sur connexion refusée, 429 ou 503 avec attente et prise en compte de Retry-After. Une erreur fonctionnelle, 401, 403 ou un timeout ambigu ne déclenche aucune relance automatique. Distinguer première tentative et résultat après reprise. Une relance manuelle après clôture crée une campagne fille.

## 4.2 Événements et observabilité

Émettre via SSE des événements versionnés et numérotés : campaign.started, trial.started, trial.finished, target.blocked, campaign.progress et campaign.finished. Chaque événement comporte identifiant, heure UTC et état synthétique sans prompt. À la reconnexion reprendre au dernier événement ou retourner un état complet. Le navigateur n’est pas propriétaire du travail. Le polling de l’état est un repli acceptable si SSE échoue.

# 5. Contrat des tâches A

## 5.1 Version de fichier 1

Un paquet d’import JSON regroupe une version du benchmark et son dataset. L’interface les dissocie pour réutiliser les mêmes cas avec d’autres prompts système. Enregistrer descriptions, tags et provenance facultatifs. Importer également des lignes JSONL et des CSV UTF-8 dont les colonnes obligatoires sont id, input, expected_json. Chaque cellule expected_json contient la valeur JSON sérialisée, guillemets inclus pour une chaîne. L’assistant fournit alors les propriétés communes. Exporter le paquet complet en JSON pour un aller-retour sans perte.

- schema_version vaut 1. slug respecte [a-z0-9-] et version est un entier positif. kind vaut task. Un couple slug/version déjà importé à contenu identique est idempotent. À contenu différent, refuser avec 409 et proposer une nouvelle version.
- system_prompt et input sont des chaînes. input non vide, identifiants de cas uniques, expected obligatoire en V1. Pour une tâche ouverte en V3, la grille se substitue à la référence. Le modèle reçoit le système et l’entrée uniquement. Le texte de la consigne indique explicitement les clés et le format.
- output_format vaut text, number, boolean, json ou scores. Pour json et scores, output_schema suit JSON Schema Draft 2020-12 embarqué. Aucun chargement de référence externe. Les scores multiples sont des champs nommés d’un objet, avec échelle et contraintes par champ. Un score simple est un number.
- rules contient au moins une règle. Chaque règle possède id unique, op, pointer JSON Pointer RFC 6901 (racine = chaîne vide), weight strictement positif, required booléen et options selon op. pass_threshold appartient à [0,1]. Le même pointeur lit la valeur obtenue et la référence. Une clé absente diffère d’une clé présente de valeur null.
- Import transactionnel limité par défaut à 10 Mio et 10 000 cas. Contrôler types, règles, poids, pointeurs sur les attendus, schéma et bornes avant publication. Aucune insertion partielle. Pour chaque erreur donner numéro de ligne ou chemin JSON et cause. Interdire les valeurs non finies et les clés dupliquées. Détecter un doublon de contenu sans fusionner des cas volontairement répétés.
- Un brouillon est éditable. Toute modification d’un élément publié produit une nouvelle version. SHA-256 du JSON canonique UTF-8, clés triées, séparateurs compacts, sans NaN, ordre des cas conservé. Figer aussi la version du moteur de notation.

Exemple autonome complet à importer :

```json
{
  "schema_version": 1,
  "slug": "addition",
  "version": 1,
  "kind": "task",
  "system_prompt": "Réponds uniquement par le résultat numérique.",
  "output_format": "number",
  "pass_threshold": 1,
  "rules": [
    {"id":"somme","op":"abs_tol","pointer":"","weight":1,"required":true,"tolerance":0}
  ],
  "cases": [
    {"id":"01","input":"47 + 18","expected":65},
    {"id":"02","input":"-5 + 2","expected":-3}
  ]
}
```

## 5.2 Algorithme V1

1. Conserver la sortie finale intacte. Pour text prendre le texte tel quel. Pour les autres formats, parser une unique valeur JSON stricte. Refuser commentaire, bloc Markdown, explication périphérique et conversion de chaîne en nombre. Un booléen n’est pas un nombre. Valider le type et le schéma avant toute comparaison. Format invalide = score 0, échec et motif détaillé.
2. Chaque règle produit 0 ou 1. exact compare types et valeurs, ordre des clés ignoré, ordre des listes conservé. normalized applique Unicode NFC, casefold, retrait des blancs extérieurs et compression des espaces. abs_tol valide une distance absolue inférieure ou égale à tolerance, positive ou nulle, calcul décimal. between vérifie les bornes min et max incluses. contains_all exige chaque fragment d’une liste de chaînes attendue dans le texte obtenu. regex applique un motif fourni dans la règle sur le texte complet avec moteur et durée limités. Aucun eval.
3. Score de cas = somme des poids des règles réussies divisée par somme de tous les poids. Réussite = sortie valide ET toutes les règles required satisfaites ET score au moins égal au seuil. Ne jamais arrondir avant décision. Afficher les résultats par règle, leur poids, valeur attendue, valeur reçue et raison. Toute erreur interne d’évaluateur est une erreur technique distincte.
4. Enregistrer la version de l’évaluateur. Autoriser une nouvelle notation des mêmes réponses sans réinterroger les modèles. Créer une évaluation liée distincte sans écraser l’ancienne. Changer les entrées ou le système requiert une nouvelle inférence.

**Exemple chiffré.** Deux notes tolérées à ±1, poids 4 chacune, plus un statut exact obligatoire de poids 2. Au seuil de 80 %, deux notes correctes et un statut faux donnent 8/10 et un échec. Une note hors tolérance avec le reste correct donne 6/10 et un échec. Les trois bonnes valeurs donnent 10/10 et une réussite.

## 5.3 Extensions

Similarité sémantique avec modèle d’embedding et seuil versionnés, note humaine, juge LLM indépendant et assertions de confiance isolées. Les activer séparément. Éviter la similarité seule pour les dates, montants et identifiants. Les imports de données ne peuvent jamais déclarer une commande exécutable. Les validations personnalisées sont installées par le propriétaire dans une image de test.

# 6. Mesures et comparaison

## 6.1 Indicateurs par cible

| Mesure | Définition |
|---|---|
| Couverture | évalués / planifiés. Une sortie invalide reste évaluée. |
| Réussite de bout en bout | réussis / planifiés. Indiquer « provisoire » avant clôture. Les campagnes annulées restent hors classement. |
| Qualité conditionnelle | réussis / évalués. Afficher toujours les deux effectifs et les erreurs techniques. |
| Score moyen | moyenne des scores des cas évalués, exprimée en %. Les échecs de format valent zéro. |
| Temps utilisateur | durée monotone de l’envoi à la réception complète. Pour un agent, de son démarrage à sa fin, outils inclus. |
| Temps campagne | fin moins départ, dont file et préparation. Ne pas additionner des tâches simultanées pour le mesurer. |
| Débit de génération | médiane des tokens/s fournis par le serveur, avec effectif documenté. Ne pas diviser la sortie par le temps total pour reproduire ce débit. |
| TTFT | temps serveur avant premier token. Afficher la source et l’unité. Le chargement peut être inclus dans d’autres durées. |
| Tokens par réussite | somme des entrées + sorties de toutes les tentatives mesurées / réussites. Montrer aussi les sorties seules. |
| Secondes par réussite | somme des temps actifs des tentatives y compris les échecs / réussites. Hors file, préchauffage et notation externe. |
| Fiabilité | taux d’erreur technique, d’échec format, de première réussite, de relance et de désaccord entre répétitions. |

Dénominateur nul = non disponible. Token manquant sur une tentative = coût complet inconnu, afficher couverture des compteurs. P50 par médiane et P95 par rang plafond de 0,95 × n, avertissement si n < 20. Détailler latences des réponses terminées et timeouts à part. Garder millisecondes et nombres bruts, arrondir seulement à l’écran. Les tokeniseurs pouvant différer, privilégier les secondes par réussite pour comparer deux familles.

**Oracle d’agrégation.** Sur 4 essais prévus, 2 réussites à 1, un échec à 0,6 et un timeout donnent couverture 75 %, réussite globale 50 %, réussite conditionnelle 66,67 %, score moyen 86,67 %. Durées 2, 4, 6, 8 s, sans reprise, donnent 10 s par réussite. Le timeout ne devient pas une réponse fausse dans la moyenne conditionnelle.

## 6.2 Lecture des résultats

- Tableau par cible et détail par cas. Afficher machine, serveur, modèle, format, quantification, profil, taille de contexte, date, charge, versions et indicateurs. Filtres « un seul modèle échoue », « tous échouent », « JSON invalide » et « écart de durée ». Colonnes triables et export de la sélection.
- Comparaison stricte sur mêmes cas, versions, évaluateurs, politiques de reprise, budgets et conditions de charge. Expliciter l’axe qui varie. Pour comparer le matériel fixer le modèle et les paramètres. Pour comparer la quantification fixer machine, famille et tâches. Pour comparer les agents figer les outils et le dépôt. Sinon afficher les différences et ne pas attribuer causalement un gain au modèle.
- Par défaut critère d’éligibilité configurable de réussite globale, puis classement croissant en secondes par réussite. Afficher aussi meilleur taux brut et candidats non dominés en qualité/temps. Ne pas fusionner des échelles de tâches incompatibles.
- V3 facultative : qualité Q = 100 × réussis / prévus. Efficacité E = 100 × min(1, temps de référence fixé / secondes par réussite). Score de profil = w × Q + (1 − w) × E. Figer référence positive et poids w avant départ. Aucune note composite si données insuffisantes ou zéro réussite. Afficher Q, E et les valeurs brutes. Profils initiaux modifiables : coding 0,85, scoring 0,60, agent 0,70, créativité 0,90.
- Fournir résultats appariés par cas, égalités et écarts sur cas communs avec effectif. Signaler les données manquantes et l’écart de couverture. Répétitions groupées par cas pour les intervalles via bootstrap en V3. Pas de conclusion de supériorité sur trois exemples.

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

# 9. Architecture et persistance

## 9.1 Socle technique proposé

Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, SQLite sur disque local avec WAL, clés étrangères et busy_timeout, HTTPX Async, Jinja2 avec échappement, HTMX servi localement, CSS et JavaScript minimal. ECharts local à partir des graphiques de comparaison. Tests pytest, pytest-asyncio, faux transport HTTP, Ruff et un parcours navigateur Playwright. Versions compatibles verrouillées, pas de chargement externe au runtime. Makefile ou commandes équivalentes documentées. Le stockage persiste après redémarrage.

Démarrage Mac natif sur 127.0.0.1:8765 par défaut. Docker Compose facultatif pour le web, distinct des environnements de coding. Depuis un conteneur, 127.0.0.1 désigne le conteneur. Documenter l’accès explicite au Mac hôte si ce mode est choisi. Séparer le superviseur de conteneurs du serveur web. Aucun accès Docker offert à l’agent évalué.

Structure indicative :

```text
app/
  main.py                 démarrage et arrêt propres
  api/                    routes JSON et SSE
  web/                    vues, templates, ressources
  core/                   configuration et erreurs
  db/                     sessions et modèles
  providers/              lmstudio, fake, passerelle
  benchmarks/             contrats, parsing et évaluateurs
  runs/                   file, réservations, mesures et reprise
  runners/                tâches, puis OpenCode et outils
  reports/                agrégats, comparaison et export
migrations/
tests/                    unit, integration, e2e, fixtures
```

Le cœur de notation ne dépend pas de HTTP, de la base ou des templates. Une interface d’adaptateur propose inventaire, précontrôle, inférence et gestion optionnelle des instances. Un runner exécute une tentative. Un évaluateur reçoit référence, réponse et configuration immuables. Tous renvoient des objets typés. Une abstraction d’horloge permet de tester les durées sans attendre.

## 9.2 Schéma logique minimal

Chaque entité porte un identifiant stable et des dates UTC. Les documents JSON sont validés à leur frontière. Conserver les clés utiles aux filtres en colonnes indexées.

| Entité | Champs et invariants |
|---|---|
| machines | label, chip, ram_gib, os, resource_group, archived_at |
| servers | machine_id, label, base_url unique normalisée, secret_ref, enabled, health, last_seen_at, last_error |
| models | server_id, model_key, variant_key, metadata_json, available, selected_default. Unicité du triplet. |
| instances | model_id, remote_id, config_json, observed_at, active. Conserver la dernière observation et gérer sa disparition. |
| profiles | name, version, settings_json, fingerprint. Pas de modification en place après usage. |
| datasets, dataset_versions, cases | identité, numéro, empreinte, cas ordonnés et JSON attendu. Unicité (dataset_version_id, external_id). |
| benchmarks, benchmark_versions | kind, dataset_version_id, system_prompt, format, rules, threshold, budgets, spec_json, hash |
| campaigns | benchmark_version_id, parent_id, status, snapshot_json, seed_order, idempotency_key unique, temps |
| targets | campaign_id, model_id, profile_snapshot, machine_snapshot, server_snapshot sans secret, état et variante |
| trials | target_id, case_id, repetition, status, final_attempt_id. Unicité (target_id, case_id, repetition). |
| attempts | trial_id, ordinal, phase, status, timestamps, elapsed_ms, request_filtered, response_final, stats_json, error_code |
| evaluations | attempt_id, evaluator_version, rules_hash, score, passed, details_json, provenance et statut |
| events, leases | séquence SSE ordonnée par campagne, réservation exclusive par ressource matérielle et propriétaire |
| artifacts, scenarios | V2, empreinte, chemin relatif validé, taille, type, commit, image, plan et configuration du runner |

Pour B à G un cas peut référencer un scénario. Les préchauffages sont des enregistrements hors essais mesurés, liés à la cible. Indexer les états en file, les relations d’historique et l’ordre des événements. Utiliser transactions courtes et unicité en base pour résister aux doubles soumissions. L’archivage d’une machine ne casse jamais une comparaison historique.

## 9.3 Contrat HTTP de ModelBench

Préfixe /api, indépendant des URL LM Studio. Publier OpenAPI et une réponse d’erreur stable avec code, message, field facultatif, retryable et request_id. Répondre 201 à la création, 202 au travail asynchrone, 404 si absent, 409 pour conflit d’état, 422 pour donnée invalide. Listes paginées et tri stable. Les routes de lecture ne déclenchent aucune mutation métier.

| Méthodes et chemin | Fonction |
|---|---|
| GET /health | version, disponibilité DB et worker |
| GET, POST /machines et /servers | lister, créer |
| PATCH /machines/{id} et /servers/{id} | modifier ou archiver |
| POST /servers/{id}/test et /servers/{id}/sync | connectivité et inventaire |
| GET /servers/{id}/models, PUT /servers/{id}/defaults | catalogue et remplacement atomique de la sélection pour ce serveur |
| GET, POST /datasets et /benchmarks | lister, créer un brouillon |
| PATCH /datasets/{id} et /benchmarks/{id} | enregistrer un brouillon |
| POST /datasets/{id}/versions et /benchmarks/{id}/versions | valider et publier |
| POST /packages/validate et /packages/import, GET /packages/{version_id} | contrôle, import et export intégral |
| POST /evaluations/preview | tester une sortie manuelle sans LLM |
| POST /campaigns/preview | produire le manifeste, les exclusions et une empreinte de précontrôle |
| GET, POST /campaigns | liste ou lancement avec empreinte et en-tête Idempotency-Key |
| GET /campaigns/{id}, /campaigns/{id}/events et /campaigns/{id}/trials | détail, SSE et cas |
| POST /campaigns/{id}/{action} | action parmi pause, resume, cancel, rerun, rescore |
| GET /trials/{id} et /campaigns/{id}/export | tentative, diagnostics et export CSV ou JSON |
| GET /compare et /leaderboard | agrégats filtrés par identifiants de campagne et version |
| GET, POST /scenarios et GET /artifacts/{id} | V2, scénarios et pièces autorisées |

Le corps de lancement contient benchmark_version_id, targets avec model_id et profile_id, repetitions, warmup_count, load_policy, timeout_s et retries. La prévisualisation renvoie ces valeurs résolues, planned_trials, exclusions et manifest_hash. À la soumission vérifier à nouveau les dépendances. Même clé et même contenu renvoient la campagne existante. Même clé et contenu différent donnent 409.

# 10. Exploitation et qualité

- L’interface locale valide Host et Origin, protège les mutations par jeton CSRF, n’active pas de CORS permissif et ne répond qu’en local par défaut. L’accès LAN concerne les serveurs d’inférence. Pour eux préférer un réseau privé de confiance avec authentification, un tunnel chiffré ou HTTPS vérifié. Afficher l’avertissement de transport en clair sur HTTP distant.
- Secrets résolus côté backend depuis environnement ou trousseau macOS. Conserver la référence uniquement. Proscrire les secrets dans logs, exports, erreurs, événements, URL, snapshots et Git. Tester avec une chaîne sentinelle. Rendre les sorties comme texte non fiable et désactiver les formules CSV issues de textes commençant par =, +, -, @ ou caractères de contrôle.
- Stockage local des prompts et réponses finales nécessaire à la revue. Export synthétique par défaut. Export détaillé de données utilisateur sur choix explicite. Purge manuelle par campagne avec aperçu et confirmation. Pas de purge automatique par défaut. Sauvegarder via l’API backup SQLite et copier les artefacts correspondants. Documenter et tester une restauration sur base neuve.
- Opérations sans réseau avec fournisseur fictif. Jeu synthétique séparé et marqué DEMO, jamais mélangé aux mesures réelles. Prévoir simulation des latences, pertes de connexion, réponses partielles, erreurs d’authentification, données sans stats et modèles absents.
- Cibles de performance locales à mesurer sur machine documentée : liste paginée de 50 essais sur 10 000 en moins de 500 ms au P95 hors inférence sur 30 lectures chaudes, affichage de progression sous 2 s sur réseau local sain. Prévenir les requêtes N+1, limiter chaque réponse et journal, paginer les sorties. Ne déclarer aucun objectif atteint sans mesure.
- Vérification continue : migrations depuis zéro et version précédente, lint, tests hors réseau, contrôle de fuite de secrets, parcours navigateur et recette réelle facultative isolée par marqueur. Les tests live demandent une URL et un modèle explicitement configurés. Ne jamais présenter un test ignoré comme passé.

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
