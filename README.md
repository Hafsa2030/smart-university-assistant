# 🎓 Smart University Assistant

Assistant de questions-réponses sur les documents d'une école d'ingénieurs, fondé sur une
architecture **RAG** (Retrieval-Augmented Generation) : chaque réponse est construite à partir des
documents officiels, cite ses sources, et le système **refuse de répondre** quand l'information
n'y figure pas.

![Interface de l'assistant](docs/img/chat.png)

## Problématique

Les informations utiles aux étudiants (filières, cursus, frais, financement, vie étudiante) sont
dispersées dans une brochure et plusieurs fiches. Les retrouver prend du temps, et un chatbot
généraliste répond avec assurance… y compris quand il invente. Il faut un assistant qui réponde
**uniquement** à partir des documents de l'école et qui le prouve.

## Objectifs

- Répondre en langage naturel, en français, aux questions des étudiants.
- Rendre chaque réponse **traçable** : document et page cités, extraits consultables.
- **Refuser plutôt qu'inventer** lorsque l'information est absente des documents.
- Permettre à un administrateur de gérer les documents, et automatiser l'ingestion et le suivi.
- **Mesurer** la qualité du système sur un jeu de questions dédié.

## Fonctionnalités

| Pour qui | Fonctionnalité |
|---|---|
| Étudiant | Inscription, connexion ; questions en langage naturel ; réponses avec sources (document, page, extrait, pertinence) ; questions de suivi (« Et pour le cycle ingénieur ? ») ; historique des conversations |
| Administrateur | Import de documents PDF / TXT (plusieurs à la fois), liste, suppression confirmée |
| Système | Refus explicite hors corpus (seuil de similarité + garde-fou du LLM) ; message clair si le fournisseur du LLM est indisponible |
| Automatisation (n8n) | Ingestion automatique d'un fichier déposé dans un dossier ; rapport hebdomadaire des questions restées sans réponse (lundi 08:00) |
| Évaluation | 50 questions, plan de 9 exécutions (taille des chunks, `top_k`, seuil, variabilité du LLM) ; page *Évaluation* dans l'interface |

## Architecture

```
            ┌────────────────────┐
            │  Streamlit (8501)  │  étudiants + administrateur + évaluation
            └─────────┬──────────┘
                      │ HTTP/JSON (jeton JWT)
            ┌─────────▼──────────┐        ┌──────────────────┐
            │   FastAPI (8000)   │───────►│ Groq — LLM Qwen  │
            │ auth • chat • docs │        └──────────────────┘
            │ RAG : embeddings   │
            │ locaux + retrieval │
            └───▲──────────┬─────┘
   /internal    │          │ SQL
   (clé API)    │   ┌──────▼───────────────────────┐
         ┌──────┴───┤ PostgreSQL + pgvector         │
         │   n8n    │ users • documents • chunks    │
         │  (5678)  │ conversations • messages      │
         └──────────┴───────────────────────────────┘
```

**Ingestion** : PDF/TXT → texte page par page → découpage en chunks de 1 000 caractères
(chevauchement 150) → embeddings `multilingual-e5-base` (768 dimensions) → PostgreSQL/pgvector
(index HNSW, similarité cosinus).

**Question** : (réécriture si question de suivi) → embedding → 5 passages les plus proches →
seuil de similarité 0.80 (sinon refus sans appel au LLM) → prompt contraint avec les extraits →
LLM → réponse citée, ou refus si le LLM juge les extraits insuffisants (`[[NO_ANSWER]]`).

Détails : [docs/architecture.md](docs/architecture.md) · évaluation : [docs/evaluation.md](docs/evaluation.md).

## Technologies

| Couche | Technologie |
|---|---|
| Interface | Streamlit, pandas |
| API | FastAPI, Pydantic, JWT (python-jose), bcrypt |
| Données | PostgreSQL 16 + pgvector (HNSW, cosinus), SQLAlchemy |
| IA | Embeddings locaux `intfloat/multilingual-e5-base` (sentence-transformers) ; LLM `qwen/qwen3.8-27b` via l'API Groq |
| Documents | PyMuPDF (extraction PDF page par page) |
| Automatisation | n8n (workflows versionnés dans `n8n/workflows/`) |
| Qualité | pytest, ruff, GitHub Actions (lint + tests à chaque PR) |
| Exécution | Docker Compose |

## Installation

Prérequis : Docker et Docker Compose, une clé API Groq, environ 4 Go de RAM pour le conteneur
backend (le modèle d'embeddings, environ 1,1 Go, est téléchargé au premier lancement).

```bash
git clone <url-du-depot>
cd smart-university-assistant
cp .env.example .env        # renseigner GROQ_API_KEY et changer les secrets
docker compose up --build
```

Créer le compte administrateur, puis ingérer le corpus fourni :

```bash
docker compose exec backend python /scripts/seed_admin.py
docker compose exec backend python /scripts/ingest_folder.py /data/raw
```

## Exécution

| Service | URL |
|---|---|
| Interface Streamlit | http://localhost:8501 |
| Documentation de l'API (Swagger) | http://localhost:8000/docs |
| n8n | http://localhost:5678 (importer les JSON de `n8n/workflows/`) |

Tests et qualité :

```bash
docker compose exec backend pytest -q -m "not slow"         # tests rapides (sans LLM)
docker compose exec backend pytest -q -m "slow and llm"     # tests réels (clé Groq requise)
ruff check .
```

Évaluation (base dédiée `sua_eval`, la base de l'application n'est jamais modifiée) :

```bash
docker compose exec backend python -m evaluation.run_eval --all        # plan d'expériences complet
docker compose exec backend python -m evaluation.run_eval --followups  # conversations à 2 tours
docker compose exec backend python -m evaluation.run_eval --report     # régénère tableaux et graphiques
```

## Résultats

Mesurés sur 50 questions nouvelles (40 avec réponse, 10 sans), sur une base dédiée. Méthode,
chiffres complets et limites : [docs/evaluation.md](docs/evaluation.md).

| Indicateur (configuration de l'application : chunks de 1000, seuil 0.80) | Résultat |
|---|---|
| Bon passage (document + page) dans les 5 premiers — Hit@5 strict | 90,0 % (36/40) |
| Bon document dans les 5 premiers — Hit@5 assoupli | 97,5 % |
| MRR strict | 0,817 |
| Questions avec réponse arrêtées à tort par le seuil | 0/40 |

Génération mesurée sur la configuration complète (chunks de 500, `top_k` 3) : **10/10 refus
corrects** (aucune réponse inventée hors corpus), **10/40 faux refus** (le LLM refuse des extraits
qui contiennent la réponse), latence médiane de 6,8 s. Le quota gratuit du fournisseur
(100 requêtes par jour) n'a pas permis de terminer la génération des autres configurations.

![Retrieval par configuration](evaluation/results/plot_retrieval_par_configuration.png)

## Structure du dépôt

```
backend/      API FastAPI, services RAG (ingestion, chunking, embeddings, retrieval, rag, llm), tests
frontend/     Interface Streamlit (accueil, chat, administration, évaluation)
evaluation/   Script d'évaluation, métriques, graphiques, résultats
data/         Corpus (data/raw) et jeux de questions (data/eval)
n8n/          Workflows d'automatisation
scripts/      Initialisation de la base, ingestion, compte admin, calibrage du seuil
docs/         Architecture, évaluation, captures
```
