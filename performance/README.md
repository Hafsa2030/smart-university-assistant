# Tests de performance (JMeter)

Auteure : Hafsa (interface Streamlit, intégration frontend/backend, tests de performance)

Application de la **partie 5 du TP intégrateur** (« Validation des performances ») au Smart University Assistant.

## Ce qu'on teste

L'interface Streamlit ne fait aucun calcul : elle envoie des requêtes HTTP à l'API FastAPI (`frontend/api_client.py`).
JMeter simule donc **plusieurs étudiants qui envoient les mêmes requêtes que l'interface** :

| Étape de l'interface | Requête simulée |
|---|---|
| Connexion (`app.py`) | `POST /auth/login`, puis extraction du token JWT (`$.access_token`) |
| Vérification de la session | `GET /auth/me` avec `Authorization: Bearer <token>` |
| Barre latérale « Mes conversations » (`1_Chat.py`) | `GET /conversations` |
| Poser une question (`1_Chat.py`) | `POST /chat` |
| État du serveur | `GET /health/db` |

Chaque utilisateur virtuel se connecte **une fois**, puis répète le parcours (`Loop Count`).

## Pourquoi une question « hors corpus » pour la charge

Le LLM (Groq) a un quota gratuit de **100 requêtes par jour**. 20 utilisateurs × 10 boucles = 200 questions : le quota serait épuisé et l'API renverrait des 503.

Une question hors corpus (« Quel est le menu de la cafétéria demain ? ») est refusée par le **seuil de similarité (0,80) sans appel au LLM**. On teste quand même tout le chemin coûteux côté serveur : le calcul de l'embedding, la recherche pgvector et l'enregistrement en base.
Une assertion JSON vérifie `answered = false`. Si elle échoue, la question a été acceptée : il faut la changer, sinon on consomme le quota.

La vraie latence du LLM est mesurée à part, avec peu d'utilisateurs (groupe « vraie question », 0 utilisateur par défaut).

## Plan JMeter (`test_plan.jmx`)

| Élément | Rôle |
|---|---|
| setUp Thread Group | Crée le compte `perf_user` (accepte 200 ou 409 s'il existe déjà) |
| Thread Group « Étudiants » | 20 utilisateurs, ramp-up 5 s, 10 boucles (comme le TP) |
| HTTP Request Defaults | Serveur `localhost`, port `8000` |
| HTTP Header Manager | `Content-Type: application/json` et `Authorization: Bearer ${token}` |
| Once Only Controller | Connexion une seule fois par utilisateur |
| JSON Extractor | Récupère le token JWT dans la réponse du login |
| Response Assertion | Code HTTP 200 |
| JSON Assertion | `answered = false` sur la question hors corpus |
| Summary Report, Aggregate Report | Résultats dans l'interface graphique |

Paramètres modifiables sans ouvrir JMeter : `-Jhost`, `-Jport`, `-Jusers`, `-Jrampup`, `-Jloops`, `-Jllm_users`, `-Jperf_user`, `-Jperf_pass`.

## Lancer les tests

Prérequis : l'application tourne (`docker compose up --build`, compte admin créé, documents ingérés), Java 17 et Apache JMeter 5.6.3.

```bash
# 1. Test de charge (sans LLM)
jmeter -n -t performance/test_plan.jmx -l results.jtl -e -o jmeter-report

# 2. Validation automatique
python performance/check_results.py results.jtl

# 3. (une fois) latence du LLM avec 3 utilisateurs
jmeter -n -t performance/test_plan.jmx -Jusers=0 -Jllm_users=3 -l results_llm.jtl
python performance/check_results.py results_llm.jtl
```

Sous Windows, remplacer `jmeter` par le chemin complet de `jmeter.bat` (par exemple `C:\apache-jmeter-5.6.3\bin\jmeter.bat`) si JMeter n'est pas dans le PATH.

Le rapport HTML est dans `jmeter-report/index.html`.
Pour supprimer les anciens résultats avant de relancer : `rm -rf results.jtl jmeter-report` (JMeter refuse d'écrire dans un dossier de rapport non vide).

## Critères de validation

| Indicateur | Seuil | Justification |
|---|---|---|
| Taux d'erreur | ≤ 1 % | Même critère que le TP |
| P95 `GET /auth/me`, `/conversations`, `/health/db` | ≤ 500 ms | Lecture simple en base, même critère que le TP |
| P95 `POST /auth/login` | ≤ 1 500 ms | bcrypt est volontairement lent pour protéger les mots de passe |
| P95 `POST /chat` (hors corpus) | ≤ 3 000 ms | Calcul d'embedding (modèle e5-base sur CPU) + recherche vectorielle |
| P95 `POST /chat` (LLM) | ≤ 15 000 ms | Appel au LLM distant (latence médiane mesurée par l'équipe : 6,8 s) |

Le script `check_results.py` lit `results.jtl`, calcule le taux d'erreur et le P95 **par route**, et renvoie un code d'erreur si un seuil est dépassé : il peut donc bloquer un pipeline CI/CD avant le déploiement, comme dans le TP.

## Automatisation dans GitHub Actions (partie 7 du TP)

Le fichier `.github/workflows/performance.yml` correspond au job `performance` du TP, adapté au projet :

1. Démarre PostgreSQL et l'API avec Docker Compose (sans clé Groq : la charge n'appelle pas le LLM).
2. Attend que `/health/db` réponde, puis ingère les documents de `data/raw`.
3. Préchauffe l'API avec une question, pour charger le modèle d'embeddings avant la mesure.
4. Installe JMeter, lance `test_plan.jmx`, puis `check_results.py`.
5. Sauvegarde `results.jtl`, le rapport HTML et les journaux de l'API comme artefacts.

Il se déclenche à chaque Pull Request vers `develop` ou `main`, ou à la main dans l'onglet **Actions → Performance → Run workflow** (nombre d'utilisateurs et de boucles modifiables).
Si `check_results.py` échoue, le job échoue : la Pull Request est marquée en rouge et la version n'est pas validée.

Les runners GitHub ont 2 processeurs : les temps de `/chat` y sont plus longs qu'en local. Si le job échoue alors que tout marche chez toi, baisse la charge (par exemple 10 utilisateurs) et note-le dans les limites.

## Expérimentations (partie 11 du TP)

| Modification | Résultat attendu | Résultat observé |
|---|---|---|
| Lancer le workflow avec `p95_override_ms = 10` (seuil impossible) | `check_results.py` affiche ÉCHEC, le job est rouge | |
| Relancer avec le champ vide (seuils normaux) | Validation OK, job vert | |
| Arrêter l'API pendant un test local (`docker compose stop backend`) | Taux d'erreur > 1 %, ÉCHEC | |
| Remplacer la question hors corpus par une question du corpus | L'assertion `answered = false` échoue (la question a appelé le LLM) | |
| Augmenter la charge (`users = 50`) | P95 de `/chat` en hausse, éventuel ÉCHEC : limite de capacité | |

En local, le même test se fait avec une variable d'environnement :

```bash
PERF_P95_OVERRIDE_MS=10 python performance/check_results.py results.jtl   # ÉCHEC attendu
python performance/check_results.py results.jtl                           # OK
```

Sous Windows (PowerShell) :

```powershell
$env:PERF_P95_OVERRIDE_MS = "10"; python performance/check_results.py results.jtl   # ÉCHEC attendu
Remove-Item Env:PERF_P95_OVERRIDE_MS; python performance/check_results.py results.jtl  # OK
```

Pour chaque expérimentation : faire la modification, observer le job (ou la sortie du script), noter le résultat, puis revenir à l'état normal.

## Résultats

Environnement : GitHub Codespaces (4 cœurs, 16 Go de RAM), API + PostgreSQL dans Docker Compose, 10 documents ingérés (186 chunks). Date : 20/12/2026.
Charge : 20 utilisateurs virtuels, ramp-up 5 s, 10 boucles. Au total, 821 requêtes en 16 s, soit environ 50 requêtes/s.

| Route | Requêtes | Erreurs | Moyenne | Médiane | P95 | Seuil P95 | Statut |
|---|---|---|---|---|---|---|---|
| POST /auth/login | 20 | 0 % | 454 ms | 474 ms | 589 ms | 1 500 ms | OK |
| GET /auth/me | 200 | 0 % | 79 ms | 64 ms | 187 ms | 500 ms | OK |
| GET /conversations | 200 | 0 % | 86 ms | 79 ms | 196 ms | 500 ms | OK |
| POST /chat (hors corpus) | 200 | 0 % | 877 ms | 964 ms | 1 183 ms | 3 000 ms | OK |
| GET /health/db | 200 | 0 % | 77 ms | 62 ms | 215 ms | 500 ms | OK |
| **Total** | **821** | **0 %** | **284 ms** | **94 ms** | **1 049 ms** | — | **OK** |

Valeurs du rapport HTML de JMeter. `check_results.py` calcule le P95 par rang exact, d'où de légers écarts (par exemple 1 178 ms au lieu de 1 183 ms pour `/chat`).

**Analyse**
- Aucune erreur sur 821 requêtes : l'API tient la charge de 20 utilisateurs simultanés.
- Les lectures simples (`/auth/me`, `/conversations`, `/health/db`) restent sous 220 ms au P95.
- `/chat` est la route la plus lente (P95 environ 1,2 s), car elle calcule un embedding sur le processeur et fait une recherche vectorielle. Elle reste bien sous son seuil.
- APDEX global : 0,887. Celui de `/chat` vaut 0,550, car la plupart de ses réponses sont entre 0,5 et 1,5 s (« tolérées »), mais aucune ne dépasse 1,5 s.
- La latence avec le LLM n'a pas été mesurée, faute de clé Groq dans l'environnement de test.

![Rapport JMeter : APDEX et résumé](captures/jmeter-dashboard.png)
![Rapport JMeter : statistiques par route](captures/jmeter-statistics.png)