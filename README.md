# Text-to-SQL : interroger la base Chinook en français

Pose une question en français ; un modèle de langage génère la requête SQL, qui est vérifiée (SELECT uniquement),
exécutée sur la base Chinook (SQLite, lecture seule) et affichée avec son résultat.

## Lancer en local (avec ollama)

```bash
pip install -r requirements.txt
ollama pull qwen2.5-coder:7b
python -m streamlit run app.py
```

## Évaluation (40 questions, 4 configurations)

```bash
python evaluate.py --config all     # nécessite ollama
python report.py                    # rapport.md + comparaison.png
python tests.py                     # 45 tests automatiques, sans ollama
```

## Mettre en ligne (gratuit)

1. Pousser le dossier sur GitHub (avec `data/chinook.sqlite`, sans clé secrète).
2. Créer une clé gratuite sur console.groq.com/keys (pas de carte bancaire).
3. Sur share.streamlit.io : « New app », choisir le dépôt, fichier principal `app.py`.
4. Dans « Advanced settings » > « Secrets », coller :
   ```toml
   GROQ_API_KEY = "gsk_..."
   GROQ_MODEL = "llama-3.3-70b-versatile"
   ```
   (vérifier le nom du modèle sur console.groq.com/docs/models : les modèles gratuits changent souvent).
5. Déployer. En ligne, l'application utilise Groq ; en local, elle utilise ollama (le choix est automatique).

Remarques : l'application en ligne se met en veille après environ 12 h sans visite et se réveille à la visite suivante.
Les résultats d'évaluation du rapport correspondent au modèle local qwen2.5-coder:7b, pas au modèle en ligne.

## Perspective : fine-tuning

Le modèle n'est pas fine-tuné dans ce projet. Une extension possible serait d'entraîner un modèle sur plusieurs centaines à plusieurs milliers de paires « question en français / requête SQL vérifiée » adaptées à Chinook.

Cette démarche nécessiterait des données séparées en jeux d'entraînement, de validation et de test, une carte graphique compatible avec LoRA ou QLoRA, puis une nouvelle évaluation comparant le modèle fine-tuné au modèle de base avec les mêmes critères. Elle pourrait être envisagée comme amélioration future si l'échantillon actuel devenait insuffisant pour couvrir davantage de schémas et de formulations.
