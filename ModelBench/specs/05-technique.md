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
