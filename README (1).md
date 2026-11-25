# Text-to-SQL sur la base Chinook

Interroger une base de données **en français**, sans écrire de SQL.

Le projet transforme une question en langage naturel (« Quels sont les 5 clients qui ont le plus dépensé ? ») en requête **SQLite**, la vérifie, l'exécute en **lecture seule** et affiche le résultat. Il contient aussi un **banc d'évaluation** de 40 questions pour mesurer objectivement la qualité des requêtes générées, et une **préparation de fine-tuning** (jeu d'entraînement vérifié par exécution).

> Base utilisée : [Chinook](https://github.com/lerocha/chinook-database), une boutique de musique en ligne fictive (artistes, albums, pistes, clients, factures...).

---

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Comment ça marche](#comment-ça-marche)
3. [Structure du projet](#structure-du-projet)
4. [Installation](#installation)
5. [Configuration du modèle](#configuration-du-modèle)
6. [Utilisation](#utilisation)
7. [Évaluation](#évaluation)
8. [Fine-tuning (QLoRA)](#fine-tuning-qlora)
9. [Sécurité](#sécurité)
10. [Limites connues](#limites-connues)
11. [Pistes d'amélioration](#pistes-damélioration)
12. [Licence et crédits](#licence-et-crédits)

---

## Fonctionnalités

- **Question en français → SQL SQLite**, via un modèle de langage (LLM).
- **Deux fournisseurs interchangeables** :
  - **Local** : [Ollama](https://ollama.com) avec `qwen2.5-coder:7b` (gratuit, hors ligne, aucune donnée envoyée).
  - **En ligne** : [Groq](https://groq.com) avec `llama-3.3-70b-versatile` (pour le site hébergé).
  - Le choix est automatique : si la variable d'environnement `GROQ_API_KEY` existe, Groq est utilisé, sinon Ollama.
- **Prompt avec schéma** : le schéma de la base est extrait automatiquement et injecté dans le prompt.
- **Few-shot** : des exemples question/SQL peuvent être ajoutés au prompt.
- **Boucle de correction** : si la requête échoue, l'erreur SQLite est renvoyée au modèle pour qu'il se corrige.
- **Garde-fou SQL** : seule une instruction `SELECT` est acceptée (voir [Sécurité](#sécurité)).
- **Base en lecture seule** et **délai maximal** par requête.
- **Évaluation automatique** sur 40 questions réparties en 3 niveaux (simple, jointure, agrégat), avec comparaison **des résultats** et non du texte SQL.
- **Mode `--mock`** pour tester le projet sans modèle installé.
- **Fine-tuning** : scripts qui fabriquent un jeu d'entraînement dont chaque paire est exécutée sur la base avant d'être gardée.

## Comment ça marche

```
Question (français)
        │
        ▼
 generator.py ── schéma (db.py) + consignes + exemples few-shot ──► LLM (Ollama ou Groq)
        │
        ▼
 guard.py ── nettoyage (balises ```sql) + refus de tout ce qui n'est pas un SELECT
        │
        ▼
 executor.py ── exécution en lecture seule (timeout 10 s)
        │
        ├── erreur SQL ──► (optionnel) renvoi de l'erreur au modèle ──► nouvelle tentative
        ▼
 Résultat (tableau)
```

**Comment on juge une requête correcte :** on exécute la requête générée et la requête de référence, puis on compare les **résultats**. Les alias de colonnes, l'ordre des lignes et l'ordre des colonnes sont ignorés, et les nombres sont arrondis à 2 décimales (`executor.same_result`). Deux requêtes SQL différentes qui renvoient les mêmes données sont donc considérées comme équivalentes.

## Structure du projet

```
text2sql/
├── app.py                    Interface utilisateur (application web)
├── pipeline.py               Enchaîne génération → garde-fou → exécution → correction
├── generator.py              Prompt, appel du LLM (Ollama / Groq), few-shot, correction
├── guard.py                  Nettoyage du SQL + validation « SELECT uniquement »
├── executor.py               Exécution lecture seule, timeout, comparaison de résultats
├── db.py                     Connexion en lecture seule + extraction automatique du schéma
├── examples.py               Exemples few-shot injectés dans le prompt
├── evaluate.py               Évalue le système sur les 40 questions
├── build_questions.py        Construit / vérifie le jeu de questions
├── questions.json            Les 40 questions de test + SQL de référence
├── report.py                 Génère le rapport et les graphiques de comparaison
├── show_failures.py          Affiche les questions ratées et pourquoi
├── results_*.json            Résultats bruts de chaque configuration testée
├── rapport.md                Rapport du projet
├── comparaison.png           Graphique de comparaison des configurations
├── requirements.txt          Dépendances Python
├── data/
│   └── chinook.sqlite        Base de données Chinook
├── training/                 Préparation du fine-tuning (voir plus bas)
│   ├── generate_pairs.py
│   ├── validate_pairs.py
│   └── build_dataset.py
├── v1/, v2/                  Anciennes versions conservées
└── .gitignore
```

## Installation

**Prérequis :** Python 3.10 ou plus récent, et (pour le mode local) [Ollama](https://ollama.com/download).

```bash
# 1. Récupérer le projet
git clone https://github.com/<ton-utilisateur>/<ton-depot>.git
cd <ton-depot>

# 2. Créer un environnement virtuel
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

Vérifier que la base est bien là et que le schéma s'extrait (le test de lecture seule doit afficher `[OK] écriture refusée`) :

```bash
python db.py
```

## Configuration du modèle

### Option A : local avec Ollama (par défaut)

```bash
ollama pull qwen2.5-coder:7b
ollama list          # vérifier que le modèle est présent
```

Rien d'autre à configurer. Le modèle tourne sur ta machine, sans clé API.

### Option B : en ligne avec Groq

1. Créer une clé gratuite sur [console.groq.com](https://console.groq.com).
2. La définir dans une variable d'environnement (**jamais dans le code**) :

```bash
# Windows (PowerShell), pour la session en cours
$env:GROQ_API_KEY = "ta_cle"
# Linux / macOS
export GROQ_API_KEY="ta_cle"
```

3. (Facultatif) changer de modèle : `GROQ_MODEL=<nom>`. Les noms de modèles gratuits changent souvent : voir [console.groq.com/docs/models](https://console.groq.com/docs/models).

> Si tu déploies le site, saisis la clé dans les **secrets / variables d'environnement** de l'hébergeur, pas dans un fichier du dépôt.

## Utilisation

### Tester la génération sur une question

```bash
python generator.py
```

### Lancer l'application

```bash
# selon le framework utilisé par app.py, par exemple :
streamlit run app.py
# ou
python app.py
```

### Mode sans modèle (`--mock`)

Les scripts d'évaluation et de rapport acceptent `--mock` pour fonctionner sans Ollama ni clé API, par exemple pour vérifier que tout est branché.

## Évaluation

Le jeu de test, `questions.json`, contient **40 questions** avec leur SQL de référence :

| Niveau | Nombre | Exemples |
|---|---|---|
| `simple` | 15 | comptages, filtres, `IS NULL`, `LIKE`, dates |
| `jointure` | 15 | jointures simples et multiples, auto-jointure (`Employee`) |
| `agrégat` | 10 | `GROUP BY`, `HAVING`, classements `ORDER BY ... LIMIT` |

Configurations comparées (un fichier `results_*.json` par configuration) :

| Configuration | Description |
|---|---|
| `zero_shot` | question + schéma, sans exemple |
| `few_shot` | + exemples question/SQL dans le prompt |
| `zero_shot_correction` | zéro exemple + boucle de correction sur erreur |
| `few_shot_correction` | few-shot + boucle de correction |

```bash
python evaluate.py        # voir les options disponibles avec : python evaluate.py --help
python report.py          # génère rapport.md et comparaison.png
python show_failures.py   # détail des questions ratées
```

### Résultats

| Configuration | Score /40 |
|---|---|
| zero-shot | _à compléter_ |
| few-shot | _à compléter_ |
| zero-shot + correction | _à compléter_ |
| few-shot + correction | _à compléter_ |

Les meilleures configurations atteignent **34/40 et 35/40** (environ 88 %). Les erreurs restantes sont surtout :

- la **confusion d'alias de tables** (ex. dans les auto-jointures sur `Employee`) ;
- la confusion **`NULL` / texte vide** ;
- les questions dont l'**interprétation est ambiguë**.

> Avec seulement 40 questions, une différence d'une ou deux questions entre deux configurations n'est **pas statistiquement significative**. Voir `rapport.md` pour l'analyse complète.

## Fine-tuning (QLoRA)

Objectif : vérifier si un petit modèle entraîné sur des paires Chinook corrige les erreurs ci-dessus.

**Étape 1 : jeu d'entraînement vérifié** (dossier `training/`, depuis la racine du projet) :

```bash
python training/generate_pairs.py     # génère ~300 paires candidates à partir de modèles de questions
python training/validate_pairs.py     # garde seulement les paires qui s'exécutent et renvoient des lignes
python training/build_dataset.py      # écrit train.jsonl et val.jsonl au format chat
```

Garanties du pipeline :

- Chaque paire passe par `guard.py`, est **exécutée** sur la base, et rejetée si elle plante ou renvoie 0 ligne.
- **Aucune fuite vers le test :** les entités citées dans `questions.json` sont exclues, les questions trop proches (similarité ≥ 0,85) et les SQL identiques sont supprimés, et les modèles voisins du test sont retirés par défaut.
- Les exemples réutilisent exactement `generator.build_messages()` : le modèle est entraîné dans les conditions où il sera interrogé.

**Étape 2 : entraînement.** Une carte RTX 3050 (4 Go de VRAM) est trop petite pour entraîner un modèle 3B/7B en local. L'entraînement se fait donc sur un GPU gratuit (Google Colab ou Kaggle) avec QLoRA, puis le modèle est importé dans Ollama et évalué avec le **même protocole** (`evaluate.py`, mêmes 40 questions). _(En cours.)_

**Limites à garder en tête :** le jeu est petit et généré par modèles, donc répétitif ; un modèle entraîné uniquement sur Chinook ne sera pas meilleur sur d'autres bases ; et 40 questions ne permettent pas de prouver un petit gain.

## Sécurité

- **SELECT uniquement.** `guard.py` refuse tout ce qui n'est pas une seule instruction `SELECT`, et interdit `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `ATTACH`, `PRAGMA`, etc., même dans une sous-requête ou un CTE.
- **Base ouverte en lecture seule** (`mode=ro`) : même si le garde-fou était contourné, toute écriture échoue.
- **Délai maximal de 10 s** par requête (évite un produit cartésien accidentel).
- **Aucun secret dans le dépôt** : la clé Groq vient d'une variable d'environnement.
- **Le modèle ne s'entraîne pas sur les questions des visiteurs.** Ses poids sont fixes. Si tu ajoutes un journal de feedback (👍 / 👎), préviens les utilisateurs, ne stocke aucune donnée personnelle, limite la taille et le nombre d'entrées, et ne transforme jamais une paire en exemple d'entraînement sans l'avoir vérifiée.

## Limites connues

- Les performances dépendent fortement du modèle et du prompt ; les noms de modèles gratuits sur Groq changent régulièrement.
- Les valeurs textuelles de la base sont **en anglais** (`'Brazil'`, `'USA'`), alors que les questions sont en français : le prompt le précise, mais c'est une source d'erreurs.
- Évaluation limitée à **une seule base** (Chinook) et à **40 questions**.
- Seul le dialecte **SQLite** est géré.

## Pistes d'amélioration

- Few-shot **dynamique** : choisir, pour chaque question, les exemples vérifiés les plus proches.
- Boutons 👍 / 👎 et journal des erreurs pour enrichir le jeu d'entraînement après vérification.
- Évaluer sur d'autres bases (par exemple Spider) pour mesurer la généralisation.
- Augmenter la taille du jeu de test pour des comparaisons statistiquement solides.

## Licence et crédits

- Base de données : [Chinook](https://github.com/lerocha/chinook-database) (licence libre, voir son dépôt).
- Modèles : Qwen2.5-Coder (Alibaba Cloud) via Ollama, Llama 3.3 (Meta) via Groq.
- Code du projet : à toi de choisir une licence (par exemple MIT) et d'ajouter un fichier `LICENSE`.
