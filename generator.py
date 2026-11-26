"""Étape 3 : génération d'une requête SQL à partir du schéma et d'une question en français."""
import json
import os
import time
import urllib.error
import urllib.request

from db import extract_schema, get_connection
from guard import UnsafeSQLError, safe_sql

MODEL = "qwen2.5-coder:7b"   # modèle ollama local (commande : ollama list)
# --- Service en ligne : n'importe quelle API compatible OpenAI (Groq, Google Gemini, OpenRouter, Mistral...) ---
# Réglages (variables d'environnement ou « Secrets » de Streamlit) :
#   LLM_API_KEY   clé de l'API                      (obligatoire pour activer le mode en ligne)
#   LLM_BASE_URL  adresse de l'API                  (défaut : Groq)
#   LLM_MODEL     nom du modèle chez ce fournisseur (défaut : llama-3.3-70b-versatile)
#   LLM_FALLBACK_MODEL  modèle de secours, essayé si le premier est surchargé ou retiré (facultatif)
#   LLM_TIMEOUT         attente maximale par essai, en secondes (défaut : 45)
#   LLM_REASONING_EFFORT  « low » pour accélérer les modèles qui réfléchissent (facultatif ; refusé par certains fournisseurs)
# Les anciens noms GROQ_API_KEY / GROQ_MODEL restent acceptés.
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_API_MODEL = "llama-3.3-70b-versatile"


def _api_settings():
    key = os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY")
    base = (os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = os.environ.get("LLM_MODEL") or os.environ.get("GROQ_MODEL") or DEFAULT_API_MODEL
    return key, base, model


def provider() -> str:
    """'api' si une clé d'API est définie (site en ligne), sinon 'ollama' (local)."""
    return "api" if _api_settings()[0] else "ollama"


def active_model_name() -> str:
    return _api_settings()[2] if provider() == "api" else MODEL


SYSTEM_PROMPT = """Tu es un expert SQLite. Tu traduis des questions en français en requêtes SQL.
Règles :
- Réponds UNIQUEMENT avec une requête SQL, sans explication ni commentaire.
- Écris une seule requête SELECT compatible SQLite.
- Utilise uniquement les tables et colonnes du schéma ci-dessous, avec leur orthographe exacte.
- Les valeurs textuelles de la base sont en anglais (ex : pays 'Brazil', 'USA', 'France').
- Pour un classement (« les N premiers »), utilise ORDER BY ... DESC LIMIT N.

Schéma de la base :
{schema}
"""


def build_messages(schema: str, question: str, examples=None, previous_sql=None, error=None):
    """Construit la conversation envoyée au modèle.
    - examples : liste de dicts {"question", "sql"} (few-shot, étape 5)
    - previous_sql / error : utilisés par la boucle de correction (étape 5)"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(schema=schema)}]
    for ex in examples or []:
        messages.append({"role": "user", "content": ex["question"]})
        messages.append({"role": "assistant", "content": ex["sql"]})
    messages.append({"role": "user", "content": question})
    if previous_sql and error:
        messages.append({"role": "assistant", "content": previous_sql})
        messages.append({
            "role": "user",
            "content": f"Cette requête a produit l'erreur suivante : {error}\n"
                       f"Corrige-la. Réponds uniquement avec la requête SQL corrigée.",
        })
    return messages


RETRY_CODES = {500, 502, 503, 504}        # surcharge ou panne passagère : on réessaie
# 429 = quota gratuit épuisé : réessayer ne sert à rien (et consomme du quota) -> modèle suivant
RETRY_DELAYS = (2, 5, 10)                  # secondes d'attente avant chaque nouvel essai


def _post_once(base: str, key: str, model: str, messages) -> str:
    payload = {"model": model, "messages": messages, "temperature": 0}
    if os.environ.get("LLM_REASONING_EFFORT"):
        payload["reasoning_effort"] = os.environ["LLM_REASONING_EFFORT"]
    if "groq.com" in base:
        payload["seed"] = 42   # reproductibilité (ce paramètre n'est pas accepté partout)
    req = urllib.request.Request(
        f"{base}/chat/completions", data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                 "User-Agent": "text2sql-chinook/1.0"})
    with urllib.request.urlopen(req, timeout=float(os.environ.get("LLM_TIMEOUT", "45"))) as r:
        data = json.load(r)
    return data["choices"][0]["message"]["content"] or ""


def _call_api(messages, model=None) -> str:
    """Appel d'une API compatible OpenAI, sans dépendance supplémentaire.
    Réessaie automatiquement en cas de surcharge (503...) puis passe au modèle de secours
    (LLM_FALLBACK_MODEL) s'il est défini. Un quota épuisé (429) ou une erreur définitive (clé refusée...)
    n'est pas réessayé sur le même modèle."""
    key, base, default_model = _api_settings()
    models = [model or default_model]
    fallback = os.environ.get("LLM_FALLBACK_MODEL")
    if fallback and fallback not in models:
        models.append(fallback)

    last_error = None
    for m in models:
        timeouts = 0
        for delay in (0,) + RETRY_DELAYS:
            if delay:
                time.sleep(delay)
            try:
                return _post_once(base, key, m, messages)
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")[:300]
                last_error = RuntimeError(f"Le service de génération a répondu {e.code} (modèle {m}) : {body}")
                if e.code not in RETRY_CODES:
                    break                      # erreur définitive pour ce modèle : essayer le suivant
            except TimeoutError:                   # le service ne répond pas : probablement surchargé
                timeouts += 1
                last_error = RuntimeError(f"Le service n'a pas répondu à temps (modèle {m}) : il est probablement surchargé.")
                if timeouts >= 2:
                    break                      # inutile d'attendre encore : essayer le modèle suivant
            except urllib.error.URLError as e:
                last_error = RuntimeError(f"Service injoignable ({e.reason}). Vérifie LLM_BASE_URL et ta connexion.")
            except (KeyError, IndexError, ValueError) as e:
                last_error = RuntimeError(f"Réponse inattendue du service de génération : {e}")
                break
    raise last_error


def call_llm(messages, model: str = None) -> str:
    """Envoie la conversation au modèle (température 0 : résultats reproductibles).
    En ligne (LLM_API_KEY défini) : API compatible OpenAI. En local : ollama."""
    if provider() == "api":
        return _call_api(messages, model)
    import ollama  # import ici : le reste du projet reste utilisable (mode --mock) sans ollama
    response = ollama.chat(
        model=model or MODEL,
        messages=messages,
        options={"temperature": 0, "seed": 42, "num_ctx": 8192},
    )
    return response["message"]["content"]


def generate_sql(question: str, schema: str, model: str = None, examples=None,
                 previous_sql=None, error=None) -> str:
    """Une génération simple (sans exécution) : retourne la requête nettoyée et validée SELECT-only."""
    raw = call_llm(build_messages(schema, question, examples, previous_sql, error), model)
    return safe_sql(raw)


if __name__ == "__main__":
    schema = extract_schema(get_connection())
    question = "Quels sont les 5 artistes qui ont le plus d'albums ?"
    print("Question :", question)
    try:
        print("SQL      :", generate_sql(question, schema))
    except UnsafeSQLError as e:
        print("Requête refusée :", e)
