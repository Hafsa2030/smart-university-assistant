### Retrieval (liste des 10 premiers passages, sans seuil)

| Configuration | chunk | top_k | seuil | exécution | chunks | Hit@1 strict | Hit@3 strict | Hit@5 strict | Hit@1 doc | Hit@5 doc | MRR strict | MRR doc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `cs500_k3_ms0.80` | 500 | 3 | 0.80 | run1 | 404 | 75.0 % | 92.5 % | 92.5 % | 82.5 % | 100.0 % | 0.840 | 0.904 |
| `cs500_k5_ms0.80` | 500 | 5 | 0.80 | run1 | 404 | 75.0 % | 92.5 % | 92.5 % | 82.5 % | 100.0 % | 0.840 | 0.904 |
| `cs1000_k3_ms0.80` | 1000 | 3 | 0.80 | run1 | 186 | 75.0 % | 85.0 % | 90.0 % | 85.0 % | 97.5 % | 0.817 | 0.909 |
| `cs1000_k5_ms0.80` | 1000 | 5 | 0.80 | run1 | 186 | 75.0 % | 85.0 % | 90.0 % | 85.0 % | 97.5 % | 0.817 | 0.909 |
| `cs1500_k3_ms0.80` | 1500 | 3 | 0.80 | run1 | 123 | 75.0 % | 87.5 % | 90.0 % | 85.0 % | 97.5 % | 0.824 | 0.909 |
| `cs1500_k5_ms0.80` | 1500 | 5 | 0.80 | run1 | 123 | 75.0 % | 87.5 % | 90.0 % | 85.0 % | 97.5 % | 0.824 | 0.909 |
| `cs1000_k5_ms0.77` | 1000 | 5 | 0.77 | run1 | 186 | 75.0 % | 85.0 % | 90.0 % | 85.0 % | 97.5 % | 0.817 | 0.909 |
| `cs1000_k5_ms0.83` | 1000 | 5 | 0.83 | run1 | 186 | 75.0 % | 85.0 % | 90.0 % | 85.0 % | 97.5 % | 0.817 | 0.909 |
| `cs1000_k5_ms0.80_run2` | 1000 | 5 | 0.80 | run2 | 186 | 75.0 % | 85.0 % | 90.0 % | 85.0 % | 97.5 % | 0.817 | 0.909 |

### Filtre du seuil seul (avant tout appel au LLM, déterministe)

| Configuration | seuil | refus par seuil (sans réponse) | faux refus par seuil (avec réponse) |
|---|---|---|---|
| `cs500_k3_ms0.80` | 0.80 | 30.0 % | 0.0 % |
| `cs500_k5_ms0.80` | 0.80 | 30.0 % | 0.0 % |
| `cs1000_k3_ms0.80` | 0.80 | 20.0 % | 0.0 % |
| `cs1000_k5_ms0.80` | 0.80 | 20.0 % | 0.0 % |
| `cs1500_k3_ms0.80` | 0.80 | 50.0 % | 0.0 % |
| `cs1500_k5_ms0.80` | 0.80 | 50.0 % | 0.0 % |
| `cs1000_k5_ms0.77` | 0.77 | 0.0 % | 0.0 % |
| `cs1000_k5_ms0.83` | 0.83 | 70.0 % | 20.0 % |
| `cs1000_k5_ms0.80_run2` | 0.80 | 20.0 % | 0.0 % |

### Génération, refus et latence

| Configuration | refus correct | faux refus | refus par seuil | refus par LLM | latence médiane | latence p95 | latence médiane (LLM appelé) | erreurs | complète |
|---|---|---|---|---|---|---|---|---|---|
| `cs500_k3_ms0.80` | 100.0 % | 25.0 % | 3 | 17 | 6794 ms | 10153 ms | 6831 ms | 0 | oui |
| `cs500_k5_ms0.80` | 100.0 % | 21.6 % | 3 | 8 | 6900 ms | 9047 ms | 6914 ms | 10 | NON |
| `cs1000_k3_ms0.80` | — | 0.0 % | 0 | 0 | 3167 ms | 3167 ms | 3167 ms | 49 | NON |
| `cs1000_k5_ms0.80` | — | — | 0 | 0 | — | — | — | 50 | NON |
| `cs1500_k3_ms0.80` | — | — | 0 | 0 | — | — | — | 50 | NON |
| `cs1500_k5_ms0.80` | — | — | 0 | 0 | — | — | — | 50 | NON |
| `cs1000_k5_ms0.77` | — | — | 0 | 0 | — | — | — | 50 | NON |
| `cs1000_k5_ms0.83` | — | — | 0 | 0 | — | — | — | 50 | NON |
| `cs1000_k5_ms0.80_run2` | — | — | 0 | 0 | — | — | — | 50 | NON |

Retrieval calculé sur toutes les questions avec réponse (mesuré avant l'appel au LLM, donc aussi pour les lignes en erreur) ; refus correct sur les questions sans réponse et faux refus sur les questions avec réponse, lignes en erreur exclues (50 questions sans erreur dans la première configuration). Fichier généré par `python -m evaluation.run_eval --report` à partir de `evaluation/results/results_*.csv`.
