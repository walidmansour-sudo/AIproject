# 🎵 Text-to-SQL : interroger une base de données en français

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-lecture%20seule-003B57?logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Interface-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Ollama](https://img.shields.io/badge/LLM%20local-Ollama-000000)
![Tests](https://img.shields.io/badge/tests-45%20automatiques-brightgreen)

Un système qui transforme une **question en français** (*« Quels sont les 5 clients qui ont le plus dépensé ? »*) en **requête SQL**, la **vérifie**, l'**exécute** sur la base d'exemple **Chinook** (un magasin de musique) et affiche le **résultat**, le SQL généré et un graphique.

Projet de validation, **sujet 8 : Questions en français vers requêtes SQL (Text-to-SQL)**, réalisé en binôme.

<!-- Ajouter ici une capture d'écran de l'application : ![Capture de l'application](docs/capture.png) -->

---

## Sommaire

1. [Fonctionnalités](#1-fonctionnalités)
2. [Comment ça marche](#2-comment-ça-marche)
3. [Structure du dépôt](#3-structure-du-dépôt)
4. [Installation](#4-installation)
5. [Utilisation](#5-utilisation)
6. [Les données : base Chinook et 40 questions de test](#6-les-données--base-chinook-et-40-questions-de-test)
7. [Méthode d'évaluation](#7-méthode-dévaluation)
8. [Résultats](#8-résultats)
9. [Sécurité](#9-sécurité)
10. [Mettre l'application en ligne (gratuit)](#10-mettre-lapplication-en-ligne-gratuit)
11. [Fine-tuning (en préparation)](#11-fine-tuning-en-préparation)
12. [Tests automatiques](#12-tests-automatiques)
13. [Limites connues](#13-limites-connues)
14. [Pistes d'amélioration](#14-pistes-damélioration)
15. [Dépannage](#15-dépannage)
16. [Crédits et licence](#16-crédits-et-licence)

---

## 1. Fonctionnalités

| Domaine | Ce que fait le projet |
|---|---|
| **Génération** | Traduit une question en français en requête SQLite avec un modèle de langage (`qwen2.5-coder:7b` via Ollama en local, ou un modèle en ligne via une API compatible OpenAI : Gemini, OpenRouter, Groq…). |
| **Sécurité** | Base ouverte en **lecture seule** ; seule une instruction `SELECT` est acceptée (analyse avec `sqlparse`) ; délai maximal de 10 s par requête. |
| **Auto-correction** | Si la requête est refusée ou échoue, le message d'erreur est renvoyé au modèle, qui propose une version corrigée (**2 corrections maximum**). |
| **Few-shot** | 3 exemples (un par niveau de difficulté) ajoutés au prompt. |
| **Évaluation** | 40 questions avec requête de référence ; **exactitude d'exécution** (le résultat obtenu est comparé à celui de la référence avec pandas) ; 4 configurations comparées. |
| **Rapport** | Tableaux par niveau de difficulté, catégories d'erreurs, liste des échecs, graphique (`report.py`). |
| **Interface** | Application Streamlit **en mode conversation** : tableau de résultats, SQL générée, graphique automatique, historique des corrections, comparaison avec la référence. |
| **Déploiement** | Mode en ligne gratuit (Streamlit Community Cloud + API de modèle hébergé), avec limite de questions par visiteur. |
| **Qualité** | 45 tests automatiques, exécutables **sans modèle**. |
| **Fine-tuning** | Jeu de 506 paires question/SQL vérifiées par exécution, prêt pour un entraînement (voir [section 11](#11-fine-tuning-en-préparation)). |

---

## 2. Comment ça marche

```mermaid
flowchart LR
    A["Question en français"] --> B["Prompt<br/>règles + schéma + exemples"]
    B --> C["Modèle de langage<br/>Ollama (local) ou API en ligne"]
    C --> D{"Garde SELECT-only<br/>(sqlparse)"}
    D -- "refusée" --> F["Message d'erreur<br/>renvoyé au modèle"]
    D -- "valide" --> E["Exécution SQLite<br/>lecture seule, 10 s max"]
    E -- "erreur SQL" --> F
    F -- "2 corrections max" --> C
    E -- "succès" --> G["Résultat : tableau,<br/>SQL, graphique"]
```

**Détail des étapes**

1. **Schéma automatique** (`db.py`) : la base est ouverte en lecture seule et son schéma (tables, colonnes, clés primaires et étrangères) est extrait avec `PRAGMA`, sous forme de `CREATE TABLE` compacts.
2. **Prompt** (`generator.py`) : des règles (« une seule requête SELECT SQLite », « les valeurs textuelles sont en anglais », « utilise ORDER BY … LIMIT pour un classement »), le schéma, puis éventuellement les 3 exemples (`examples.py`).
3. **Génération** : le modèle répond à température 0 avec une graine fixe (`seed = 42`) pour des résultats reproductibles.
4. **Nettoyage et garde** (`guard.py`) : retrait des balises ```` ```sql ````, du texte superflu, puis refus de tout ce qui n'est pas **une seule** instruction `SELECT` (ou `WITH … SELECT`), y compris `DROP`, `DELETE`, `UPDATE`, `INSERT`, `PRAGMA`, `ATTACH`, ou une instruction cachée dans une sous-requête.
5. **Exécution** (`executor.py`) : la requête s'exécute en lecture seule ; au-delà de 10 s elle est interrompue (protection contre un produit cartésien accidentel).
6. **Boucle de correction** (`pipeline.py`) : en cas de refus ou d'erreur SQLite, la requête fautive et le message d'erreur sont renvoyés au modèle. `MAX_RETRIES = 2` correspond à 2 corrections, soit 3 tentatives au maximum.
7. **Comparaison** (`executor.py`, `evaluate.py`) : le résultat est comparé à celui de la requête de référence.

---

## 3. Structure du dépôt

```
.
├── app.py                    # Interface Streamlit (conversation)
├── db.py                     # Connexion lecture seule + extraction du schéma
├── guard.py                  # Nettoyage du SQL + garde SELECT-only
├── generator.py              # Prompt + appel au modèle (Ollama local ou API en ligne)
├── pipeline.py               # Génération + exécution + boucle de correction
├── executor.py               # Exécution avec délai maximal + comparaison des résultats
├── examples.py               # Les 3 exemples few-shot
├── evaluate.py               # Évaluation des 40 questions (4 configurations)
├── report.py                 # Tableaux, catégories d'erreurs, graphique
├── show_failures.py          # Affiche les questions échouées (SQL de référence vs généré)
├── build_questions.py        # Génère et valide questions.json
├── tests.py                  # 45 tests automatiques (sans modèle)
├── make_training_data.py     # Génère les paires d'entraînement (fine-tuning)
│
├── questions.json            # Les 40 questions de test et leur requête de référence
├── train_pairs.json          # 455 paires d'entraînement vérifiées
├── val_pairs.json            # 51 paires de validation
├── data/
│   └── chinook.sqlite        # Base Chinook (SQLite, ~1 Mo)
│
├── results_<config>.json     # Résultats détaillés de chaque configuration
├── rapport.md                # Rapport généré par report.py
├── comparaison.png           # Graphique généré par report.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 4. Installation

### Prérequis

- **Python 3.10 ou plus récent**
- Pour utiliser le modèle **en local** : [Ollama](https://ollama.com/download) et environ **8 Go de RAM** (16 Go confortable) + 5 Go de disque pour le modèle de 7 milliards de paramètres
- Pour la version **en ligne** : un compte GitHub et une clé d'API gratuite d'un fournisseur compatible OpenAI (voir [section 10](#10-mettre-lapplication-en-ligne-gratuit))

### 4.1 Récupérer le projet et installer les dépendances

**Windows (PowerShell)**

```powershell
git clone https://github.com/<votre-compte>/<votre-depot>.git
cd <votre-depot>
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**Linux / macOS**

```bash
git clone https://github.com/<votre-compte>/<votre-depot>.git
cd <votre-depot>
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

> 💡 Utiliser `python -m pip` (et non `pip` seul) garantit que les paquets sont installés dans le même Python que celui qui exécute les scripts.

### 4.2 La base de données

`data/chinook.sqlite` est incluse dans le dépôt. Si le fichier manque, le télécharger :

```powershell
mkdir data -Force
Invoke-WebRequest -Uri "https://github.com/lerocha/chinook-database/releases/download/v1.4.5/Chinook_Sqlite.sqlite" -OutFile "data\chinook.sqlite"
```

```bash
mkdir -p data && curl -L -o data/chinook.sqlite https://github.com/lerocha/chinook-database/releases/download/v1.4.5/Chinook_Sqlite.sqlite
```

Le fichier doit s'appeler exactement `chinook.sqlite` et peser environ 1 Mo (1 067 008 octets).

### 4.3 Le modèle local (Ollama)

1. Installer Ollama depuis https://ollama.com/download (Windows : installeur, puis redémarrer le terminal).
2. Télécharger le modèle (environ 4,7 Go) :

```bash
ollama pull qwen2.5-coder:7b
ollama list          # le modèle doit apparaître
```

3. Vérification de bout en bout :

```bash
python generator.py
```

Le script envoie une question au modèle et affiche la requête SQL générée. La première réponse prend 30 à 60 s (chargement du modèle en mémoire), les suivantes sont plus rapides.

Sur une machine peu puissante, un modèle plus petit (`qwen2.5-coder:3b`) fonctionne aussi : changer `MODEL` dans `generator.py` (ou le nom du modèle dans la barre latérale de l'application). Il faut alors relancer l'évaluation, les scores seront différents.

---

## 5. Utilisation

### 5.1 L'application web

```bash
python -m streamlit run app.py
```

L'application s'ouvre sur **http://localhost:8501**.

- Au démarrage, 4 questions d'exemple sont proposées en un clic.
- Chaque réponse affiche le nombre de lignes, le tableau de résultats, le temps de réponse, le nombre de tentatives et, pour une question de test, « ✅ identique à la référence ».
- Trois blocs repliables : **Requête SQL générée**, **Graphique** (seulement si le résultat contient une colonne numérique) et **Historique des corrections** (seulement si une correction a eu lieu).
- La barre latérale permet de choisir le modèle, d'activer ou non les 3 exemples, de régler le nombre de corrections (0 à 2), de poser l'une des 40 questions de test, d'effacer la conversation et de consulter les résultats de l'évaluation.
- Une demande de modification (« Supprime tous les clients ») est refusée : seul `SELECT` est exécuté.

### 5.2 Les scripts en ligne de commande

| Commande | Rôle | Nécessite le modèle ? |
|---|---|---|
| `python db.py` | Affiche le schéma extrait et vérifie que l'écriture est refusée | Non |
| `python guard.py` | 11 cas de test du garde SELECT-only | Non |
| `python examples.py` | Vérifie que les 3 exemples s'exécutent | Non |
| `python build_questions.py` | Génère `questions.json` et valide les 40 requêtes de référence | Non |
| `python tests.py` | Lance les 45 tests automatiques | Non |
| `python generator.py` | Génère le SQL d'une question (test du modèle) | **Oui** |
| `python evaluate.py --mock --config all` | Évaluation avec un **faux modèle** (test du code uniquement) | Non |
| `python evaluate.py --config all` | Évaluation réelle des 4 configurations (160 questions) | **Oui** |
| `python evaluate.py --config few_shot` | Une seule configuration | **Oui** |
| `python evaluate.py --config few_shot --model qwen2.5-coder:3b` | Un autre modèle Ollama | **Oui** |
| `python report.py` | Génère `rapport.md` et `comparaison.png` | Non |
| `python show_failures.py few_shot` | Affiche les échecs d'une configuration (référence vs généré) | Non |
| `python make_training_data.py` | Génère les paires d'entraînement | Non |

### 5.3 Reproduire toute l'expérience

```bash
python build_questions.py                 # 1. génère et valide les 40 questions
python tests.py                           # 2. vérifie le code (45 tests)
python evaluate.py --mock --config all    # 3. (optionnel) teste la chaîne sans modèle
python evaluate.py --config all           # 4. évaluation réelle, 4 configurations
python report.py                          # 5. rapport.md + comparaison.png
python show_failures.py few_shot          # 6. analyse des erreurs
```

L'évaluation réelle demande de lancer Ollama et prend de 10 à 40 minutes sans carte graphique (160 appels au modèle).

---

## 6. Les données : base Chinook et 40 questions de test

### La base Chinook

Une base d'exemple de magasin de musique (SQLite, 11 tables) :

```
Artist ─┐
        └─< Album ─< Track >─ Genre
                       │  └──── MediaType
                       ├─< PlaylistTrack >─ Playlist
                       └─< InvoiceLine >─ Invoice >─ Customer >─ Employee (conseiller)
                                                                   └─ Employee (supérieur, auto-jointure)
```

Source : [lerocha/chinook-database](https://github.com/lerocha/chinook-database). Les valeurs textuelles sont en **anglais** (pays `Brazil`, `USA`, genres `Rock`, `Jazz`…) alors que les questions sont en français ; le prompt le précise au modèle.

### Les 40 questions de test (`questions.json`)

| Niveau | Nombre | Contenu | Exemple |
|---|---|---|---|
| **simple** | 15 | une seule table : `WHERE`, `COUNT`, `LIKE`, `IS NULL` | *Combien de clients habitent aux États-Unis ?* |
| **jointure** | 15 | 2 à 5 tables, auto-jointure | *Qui est le supérieur hiérarchique de Nancy Edwards ?* |
| **agrégat** | 10 | `GROUP BY`, `HAVING`, `strftime`, classements | *Quels sont les 5 clients qui ont le plus dépensé ?* |

Format d'une entrée :

```json
{
  "id": 33,
  "niveau": "agrégat",
  "question": "Quels sont les 5 clients qui ont le plus dépensé ?",
  "sql_ref": "SELECT c.FirstName, c.LastName, SUM(i.Total) AS depense FROM Customer c JOIN Invoice i ON i.CustomerId = c.CustomerId GROUP BY c.CustomerId ORDER BY depense DESC LIMIT 5;"
}
```

Toutes les requêtes de référence sont exécutées et validées par `build_questions.py` (aucune ne renvoie un résultat vide ; pas d'égalité au rang d'un `LIMIT`, qui rendrait la référence ambiguë). Les questions qui renvoient plusieurs colonnes précisent lesquelles (*« Donne le prénom, le nom et le total… »*), pour que la comparaison soit équitable.

### Les 3 exemples du prompt (`examples.py`)

Un par niveau, **absents** des 40 questions de test : comptage sur une table (employés de Calgary), jointure en chaîne sur 3 tables (artiste d'une piste) et regroupement avec agrégat (prix moyen par type de média).

---

## 7. Méthode d'évaluation

### Exactitude d'exécution

Une réponse est **correcte** si la requête générée renvoie **le même résultat** que la requête de référence, même si le SQL est écrit autrement. Les deux requêtes sont exécutées et comparées avec pandas :

- les **noms de colonnes** (alias) sont ignorés ;
- l'**ordre des lignes** est ignoré ;
- l'**ordre des colonnes** est ignoré (comparaison sur les permutations, jusqu'à 6 colonnes) ;
- les nombres sont **arrondis à 2 décimales** (`3` et `3.0` sont identiques) ;
- le **nombre de lignes et de colonnes** doit être identique : une colonne en trop ou en moins rend la réponse fausse.

### Statuts

| Statut | Signification |
|---|---|
| `correct` | Même résultat que la référence |
| `resultat_faux` | La requête s'exécute mais le résultat diffère |
| `erreur_sql` | SQLite rejette la requête (colonne inexistante, syntaxe…) |
| `refusee` | Le garde a refusé la requête (pas un `SELECT`) |

### Les 4 configurations comparées

| Configuration | 3 exemples dans le prompt | Boucle de correction |
|---|---|---|
| `zero_shot` | non | non |
| `zero_shot_correction` | non | oui (2 max) |
| `few_shot` | oui | non |
| `few_shot_correction` | oui | oui (2 max) |

Ce protocole isole l'effet de chaque mécanisme. Les résultats détaillés (question, requête de référence, requête générée, statut, nombre de tentatives, historique des erreurs) sont enregistrés dans `results_<configuration>.json`.

### Reproductibilité

Température 0, graine fixe (`seed = 42`), mêmes questions, même schéma. Avec Ollama en local, deux exécutions identiques donnent les mêmes résultats ; sur une autre machine (processeur ou carte graphique différents), de petites variations d'une question sont possibles.

---

## 8. Résultats

Modèle : `qwen2.5-coder:7b` (Ollama, local). Version 2 des questions (voir plus bas).

### Résultats finaux

| Configuration | Simple (15) | Jointure (15) | Agrégat (10) | **Total (40)** |
|---|---|---|---|---|
| Sans exemples | 14/15 (93 %) | 13/15 (87 %) | 7/10 (70 %) | **34/40 (85 %)** |
| Sans exemples + correction | 14/15 (93 %) | 13/15 (87 %) | 7/10 (70 %) | **34/40 (85 %)** |
| 3 exemples | 14/15 (93 %) | 13/15 (87 %) | 8/10 (80 %) | **35/40 (88 %)** |
| 3 exemples + correction | 14/15 (93 %) | 13/15 (87 %) | 8/10 (80 %) | **35/40 (88 %)** |

### Ce qu'il faut en retenir (et ce qu'il ne faut pas en conclure)

- **La difficulté compte** : 93 % sur une table, 87 % avec jointures, 70 à 80 % avec agrégats.
- **Les exemples apportent +1 question** (34 → 35) : les questions 21 et 35 sont corrigées, la question 25 est dégradée. Avec 40 questions, une question pèse 2,5 points et l'intervalle de confiance à 95 % d'un score de 35/40 va d'environ **74 % à 94 %** : la différence **n'est pas significative**.
- **La boucle de correction n'a sauvé aucune question.** Elle ne réagit qu'aux erreurs SQL et aux refus ; or la plupart des échecs sont des requêtes **valides mais fausses**, pour lesquelles le système n'a aucun signal d'erreur à renvoyer. Pour la seule question qui produit une erreur SQL persistante (Q38), le modèle de 7 milliards de paramètres a répété la même faute pendant les 3 tentatives.

### De la version 1 à la version 2 des questions

| Configuration | Version 1 | Version 2 |
|---|---|---|
| Sans exemples (avec ou sans correction) | 31/40 (78 %) | 34/40 (85 %) |
| 3 exemples (avec ou sans correction) | 32/40 (80 %) | 35/40 (88 %) |

La première analyse d'erreurs a révélé deux problèmes **de protocole**, pas du modèle :

1. La comparaison tenait compte de l'ordre des colonnes : la question 35 recevait la bonne information avec les colonnes inversées. La comparaison ignore désormais l'ordre des colonnes.
2. Cinq questions (Q7, Q11, Q20, Q37, Q38) ne précisaient pas les colonnes attendues et ont été reformulées. Les requêtes de référence n'ont pas changé.

> ⚠️ **Honnêteté méthodologique** : ces reformulations rendent ces questions plus faciles. Le gain de 3 questions entre les deux versions vient du **protocole**, pas d'une amélioration du modèle. La question 20 échoue toujours après reformulation et a été classée comme erreur du modèle.

### Analyse des erreurs (configuration « 3 exemples »)

| Question | Ce que fait le modèle | Type d'erreur |
|---|---|---|
| Q9 : clients sans société | `Company = ''` au lieu de `IS NULL` | confusion entre `NULL` et texte vide |
| Q20 : totaux des factures d'un client | renvoie une seule valeur (une somme) au lieu des 7 factures | mauvaise interprétation |
| Q25 : supérieur hiérarchique | auto-jointure correcte, mais sélectionne le nom de l'employée au lieu de celui du manager | mauvaise table sélectionnée (alias) |
| Q38 : ventes par conseiller | requête rejetée par SQLite (alias anonymes `T1`, `T2`) sur les 3 tentatives | erreur SQL persistante |
| Q40 : genre le plus vendu | sélectionne `T2.Name` (nom de la **piste**) au lieu du nom du genre | mauvaise table sélectionnée (alias) |

Sans exemples, s'ajoutent la Q21 (erreur SQL avec alias anonymes) et la Q35 (valeurs différentes).

**Tendance principale** : la confusion des **alias dans les jointures** (alias anonymes `T1/T2/T3`, auto-jointure). Viennent ensuite la gestion de `NULL` et l'interprétation de la question.

Pour régénérer cette analyse : `python report.py` puis `python show_failures.py <configuration>`.

---

## 9. Sécurité

| Protection | Où | Détail |
|---|---|---|
| Base en **lecture seule** | `db.py` | `sqlite3.connect("file:…?mode=ro", uri=True)` : toute écriture lève une erreur, même si le garde était contourné |
| Garde **SELECT-only** | `guard.py` | une seule instruction ; type `SELECT` ; mots-clés interdits même imbriqués (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `TRUNCATE`, `ATTACH`, `DETACH`, `PRAGMA`, `VACUUM`, `REINDEX`, `GRANT`, `REVOKE`) |
| **Délai maximal** | `executor.py` | une requête de plus de 10 s est interrompue |
| **Clé d'API** | `app.py` | `LLM_API_KEY`, lue dans les *Secrets* de Streamlit ou une variable d'environnement, jamais dans le code ; `.gitignore` exclut `.env` et `secrets.toml` |
| **Quota protégé** | `app.py` | en ligne, limite de 15 questions par session |

Tout est vérifié par des tests automatiques (`python tests.py`), y compris des tentatives d'injection (`SELECT 1; DROP TABLE Album;`).

> 🔑 Ne mettez **jamais** une clé d'API dans le dépôt. Si elle y apparaît par erreur, supprimez-la dans la console du fournisseur et créez-en une nouvelle.

---

## 10. Mettre l'application en ligne (gratuit)

Le modèle local (Ollama) ne peut pas tourner sur un hébergement gratuit (pas de carte graphique, peu de mémoire). La version en ligne utilise donc un **modèle hébergé**, via **n'importe quelle API compatible OpenAI**. Le choix est **automatique** : si la variable `LLM_API_KEY` (ou l'ancienne `GROQ_API_KEY`) existe, l'application appelle l'API ; sinon elle utilise Ollama.

### Réglages (variables d'environnement ou « Secrets » de Streamlit)

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `LLM_API_KEY` | clé de l'API (active le mode en ligne) | aucune |
| `LLM_BASE_URL` | adresse de l'API | `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | nom du modèle chez ce fournisseur | `llama-3.3-70b-versatile` |
| `LLM_FALLBACK_MODEL` | modèle de secours (facultatif), essayé si le premier est surchargé ou retiré | aucun |
| `LLM_TIMEOUT` | attente maximale par essai, en secondes (facultatif) | `45` |
| `LLM_REASONING_EFFORT` | `low` pour accélérer un modèle qui réfléchit (facultatif ; certains fournisseurs le refusent) | aucun |

### Fournisseurs gratuits possibles

> Les offres gratuites, leurs quotas et leurs noms de modèles **changent souvent** : vérifier la page du fournisseur avant de choisir.

| Fournisseur | Obtenir une clé | `LLM_BASE_URL` | `LLM_MODEL` (exemple) | Remarques |
|---|---|---|---|---|
| **Google Gemini** (AI Studio) | aistudio.google.com/apikey | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.5-flash` ou `gemini-2.5-flash-lite` | offre gratuite sans carte bancaire ; non disponible dans certaines régions (Union européenne, Royaume-Uni, Suisse) ; hors de ces régions, les requêtes de l'offre gratuite peuvent servir à améliorer les produits de Google |
| **OpenRouter** | openrouter.ai/keys | `https://openrouter.ai/api/v1` | un modèle dont le nom finit par `:free` (liste sur openrouter.ai/models) | les modèles gratuits changent régulièrement |
| **Groq** | console.groq.com/keys | *(défaut)* | nom actuel sur console.groq.com/docs/models | peut dépendre de la région et des modèles disponibles |
| **Mistral** | console.mistral.ai | `https://api.mistral.ai/v1` | `mistral-small-latest` | quota gratuit à vérifier |

### Étapes

1. **Pousser le projet sur GitHub** (avec `data/chinook.sqlite`, **sans** aucune clé).
2. **Créer une clé gratuite** chez l'un des fournisseurs ci-dessus.
3. Sur https://share.streamlit.io : **New app** → choisir le dépôt → fichier principal `app.py`.
4. Dans **Advanced settings → Secrets**, coller les trois réglages. Exemple avec Google Gemini :

   ```toml
   LLM_API_KEY = "AIza..."
   LLM_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
   LLM_MODEL = "gemini-2.5-flash"
   ```

   Exemple avec OpenRouter :

   ```toml
   LLM_API_KEY = "sk-or-..."
   LLM_BASE_URL = "https://openrouter.ai/api/v1"
   LLM_MODEL = "<un-modele>:free"
   ```

5. Cliquer sur **Deploy**. Le lien public (`<nom>.streamlit.app`) est accessible à tous. Chaque `git push` met le site à jour automatiquement en environ une minute.

Pour **changer de fournisseur** plus tard, il suffit de modifier les Secrets : aucun changement de code.

### Alternative sans aucune API : votre PC + un lien public

Pour montrer **exactement le modèle évalué** (`qwen2.5-coder:7b` via Ollama), l'application peut rester sur votre PC et être exposée par un tunnel gratuit (Cloudflare) :

```powershell
winget install --id Cloudflare.cloudflared
python -m streamlit run app.py
cloudflared tunnel --url http://localhost:8501     # dans un second terminal
```

Le lien `https://….trycloudflare.com` affiché fonctionne **tant que le PC, Ollama et les deux terminaux restent ouverts** ; il change à chaque redémarrage du tunnel. À réserver aux démonstrations (jury, enseignant), et à fermer ensuite : les visiteurs utilisent la puissance de votre machine.

### À savoir

- L'application gratuite **se met en veille après environ 12 h sans visite** et se réveille à la visite suivante (quelques secondes). Avant une démonstration, ouvrir le lien une fois.
- **Le modèle en ligne n'est pas le modèle évalué.** Les résultats de la [section 8](#8-résultats) concernent `qwen2.5-coder:7b` via Ollama. Le site est une **démonstration**. Pour mesurer le modèle en ligne, lancer `evaluate.py` avec les réglages définis (ajouter une pause entre les appels : les quotas gratuits sont limités par minute et par jour).
- Le quota gratuit est **partagé** entre tous les visiteurs, d'où la limite de 15 questions par session. S'il est épuisé, l'application demande de réessayer plus tard.
- Certains modèles « qui réfléchissent » renvoient un bloc `<think>…</think>` : il est ignoré automatiquement par le nettoyage du SQL.

---

## 11. Fine-tuning (en préparation)

**Objectif** : tester si un entraînement léger (QLoRA) sur des paires question/SQL propres à Chinook corrige les erreurs récurrentes du modèle (alias, `NULL`).

**État actuel** : le jeu de données est prêt ; **l'entraînement n'a pas encore été fait**.

`python make_training_data.py` produit **506 paires** (455 d'entraînement, 51 de validation) : 137 simples, 322 avec jointures, 47 avec agrégats. Garde-fous :

- chaque paire est **exécutée** sur Chinook : seules les requêtes valides qui renvoient un résultat sont gardées ;
- **aucune question ni requête** des 40 questions de test (vérifié par une assertion) ;
- **aucune entité** du test ni des exemples du prompt (AC/DC, Brazil, Aaron Mitchell…) n'est utilisée comme paramètre ;
- **jamais d'alias anonyme** `T1/T2` : noms de tables complets ou alias explicites (`Manager`, `Emp`) ;
- `NULL` traité explicitement (`IS NULL` / `IS NOT NULL`, jamais `= ''`) ;
- classements sans égalité au rang demandé.

**Plan** : entraîner un modèle Qwen coder avec QLoRA, l'importer dans Ollama, puis relancer `evaluate.py` avec le même protocole pour le comparer aux résultats actuels.

> ⚠️ **Précaution d'interprétation** : ce jeu d'entraînement a été conçu **après** avoir observé les erreurs sur les 40 questions de test. Une amélioration mesurée sur ces mêmes 40 questions serait donc **optimiste**. Il faudra la confirmer sur de nouvelles questions jamais utilisées pendant la conception, et rappeler qu'un modèle entraîné sur Chinook ne progresse pas forcément sur une autre base.

---

## 12. Tests automatiques

```bash
python tests.py
```

45 tests, sans modèle ni connexion Internet (le dernier prend environ 10 s) :

| Groupe | Ce qui est vérifié |
|---|---|
| Base de données (13) | 11 tables présentes, schéma complet, écriture refusée (lecture seule) |
| Garde SELECT-only (12) | requêtes valides acceptées (`WITH`, balises markdown, mot « drop » dans un texte) ; `DELETE`, `DROP`, `UPDATE`, `INSERT`, `PRAGMA`, `ATTACH`, requêtes empilées et requête vide refusés |
| Comparaison des résultats (8) | ordre des lignes et des colonnes ignoré, alias ignorés, `3 = 3.0`, arrondi, valeur différente / colonne ou ligne manquante détectée |
| 40 questions de référence (5) | 40 questions, répartition 15/15/10, ids uniques, toutes exécutables avec un résultat non vide, toutes des `SELECT` |
| Boucle de correction (3) | erreur corrigée à la 2ᵉ tentative, abandon après 3 tentatives, 1 seule tentative sans erreur (avec un **faux modèle**) |
| Sécurité (3) | `DROP TABLE` refusé sans exécution, requête empilée refusée, la table `Album` existe toujours |
| Délai maximal (1) | un produit cartésien est interrompu |

---

## 13. Limites connues

- **Jeu de test petit** (40 questions) : l'incertitude est d'environ ±10 points ; une question pèse 2,5 points.
- **Questions écrites par les auteurs**, et cinq reformulées après observation des erreurs : biais possible vers des scores optimistes.
- **Un seul modèle, une seule exécution** par configuration : la graine fixe garantit la reproductibilité mais ne mesure pas la variabilité.
- **Métrique stricte sur le nombre de colonnes** : une colonne supplémentaire rend la réponse fausse même si l'information demandée est présente.
- **Les résultats ne se transposent pas** à une autre base de données ni à un autre modèle sans nouvelle évaluation.
- **La version en ligne utilise un autre modèle** que celui évalué.
- La correction ne voit que les **erreurs SQL**, pas les résultats plausibles mais faux.

---

## 14. Pistes d'amélioration

- **Prompt** : imposer les noms de tables complets (pas de `T1`, `T2`) ; ajouter quelques lignes réelles de chaque table pour aider sur `NULL` et les valeurs en anglais. *(À valider sur de nouvelles questions : ces règles sont inspirées des erreurs observées.)*
- **Correction étendue** : déclencher aussi une correction sur un signal de plausibilité (résultat vide, une seule ligne pour une question « quels… »).
- **Sélection dynamique d'exemples** : choisir les exemples les plus proches de la question parmi des paires vérifiées.
- **Fine-tuning** : voir la [section 11](#11-fine-tuning-en-préparation).
- **Évaluation plus solide** : jeu de test plus grand, plusieurs graines, plusieurs modèles, jeu de test écrit par une personne qui n'a pas vu les erreurs.
- **Interface** : retour utilisateur 👍 / 👎 enregistré dans un stockage externe, bouton « copier le SQL », affichage du schéma.

---

## 15. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `sqlite3.OperationalError: unable to open database file` | chemin ou nom de fichier incorrect | Vérifier que `data/chinook.sqlite` existe. Sous Windows, activer l'affichage des extensions de fichiers : un fichier nommé `chinook.sqlite.sqlite` est un piège fréquent. |
| `FileNotFoundError: Base introuvable` | la base n'est pas au bon endroit | Voir la [section 4.2](#42-la-base-de-données). Éviter si possible un dossier synchronisé par OneDrive (fichier « en ligne seulement »). |
| `streamlit` n'est pas reconnu (Windows) | le dossier des scripts Python n'est pas dans le `PATH` | Utiliser `python -m streamlit run app.py`. |
| `ollama` n'est pas reconnu | terminal ouvert avant l'installation | Fermer et rouvrir le terminal (ou VS Code), vérifier l'icône Ollama dans la barre des tâches. |
| « Impossible de joindre ollama… » dans l'application | Ollama n'est pas lancé ou le modèle n'est pas installé | Lancer Ollama, vérifier `ollama list`, vérifier le nom du modèle dans la barre latérale. |
| `ModuleNotFoundError: No module named 'ollama'` | bibliothèque Python manquante | `python -m pip install ollama` (inutile avec `--mock`). |
| Première réponse très lente | chargement du modèle en mémoire | Normal : 30 à 60 s la première fois. |
| `unexpected keyword argument 'width'` | version de Streamlit trop ancienne | `python -m pip install -U streamlit`. |
| Erreur 404 « model not found » (version en ligne) | le modèle gratuit a été retiré ou son nom est faux | Choisir un modèle de la liste actuelle du fournisseur et mettre à jour `LLM_MODEL`. |
| Erreur 401 ou 403 (version en ligne) | clé refusée ou mal copiée, ou service non disponible dans votre région | Recréer la clé (sans espace ni guillemet en trop dans les Secrets) ; sinon essayer un autre fournisseur du tableau de la [section 10](#10-mettre-lapplication-en-ligne-gratuit). |
| « The read operation timed out » / « n'a pas répondu à temps » | le modèle gratuit est surchargé et ne répond pas | L'application réessaie une fois puis passe à `LLM_FALLBACK_MODEL`. Sinon, changer `LLM_MODEL` (un modèle `…lite…` est souvent plus rapide), ou essayer `LLM_REASONING_EFFORT = "low"`. |
| Erreur 503 « high demand » (version en ligne) | modèle gratuit temporairement surchargé | Rien à faire : l'application réessaie 3 fois (2, 5 puis 10 s) puis passe à `LLM_FALLBACK_MODEL` s'il est défini. Sinon, réessayer dans une minute ou changer `LLM_MODEL`. |
| Erreur 429 « exceeded your current quota » (version en ligne) | quota gratuit du modèle épuisé (par minute ou par jour) | Choisir un modèle plus léger (`…flash-lite…`), souvent plus généreux, comme `LLM_MODEL` et `LLM_FALLBACK_MODEL` ; attendre la remise à zéro du quota ; mettre « Corrections automatiques » à 0 pour économiser les appels. L'application ne réessaie pas un modèle dont le quota est épuisé : elle passe directement au modèle de secours. |
| « Service injoignable » (version en ligne) | `LLM_BASE_URL` incorrect ou fournisseur inaccessible | Vérifier l'adresse (elle se termine généralement par `/v1`, sauf Gemini : `…/v1beta/openai/`) et tester un autre fournisseur. |
| `FileNotFoundError: results_….json` en lançant `report.py` | l'évaluation n'a pas encore été faite | Lancer d'abord `python evaluate.py --config all`. |
| Les résultats diffèrent légèrement d'une machine à l'autre | calcul numérique différent (CPU / GPU) | Normal ; la graine fixe garantit la reproductibilité sur une même machine. |

---

## 16. Crédits et licence

- **Auteurs** : [noms du binôme à compléter], [établissement et année à compléter].
- **Base de données** : [Chinook](https://github.com/lerocha/chinook-database) (Luis Rocha).
- **Modèles et outils** : [Ollama](https://ollama.com), [Qwen2.5-Coder](https://github.com/QwenLM/Qwen2.5-Coder), [Groq](https://groq.com), [Streamlit](https://streamlit.io), [sqlparse](https://github.com/andialbrecht/sqlparse), [pandas](https://pandas.pydata.org).
- **Licence** : projet académique ; licence à préciser par les auteurs avant publication.
