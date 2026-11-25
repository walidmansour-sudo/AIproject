"""Étape 5 : génération + exécution + boucle de correction.
En cas d'erreur (requête refusée ou erreur SQLite), le message d'erreur est renvoyé au modèle,
qui propose une version corrigée. MAX_RETRIES = nombre maximal de corrections (2 selon le sujet)."""
from executor import run_query
from generator import build_messages, call_llm
from guard import UnsafeSQLError, safe_sql

MAX_RETRIES = 2


def solve(question, schema, conn, llm_fn=None, examples=None, max_retries=MAX_RETRIES, model=None):
    """Retourne un dict :
      sql       requête finale (None si toutes les tentatives ont été refusées)
      df        résultat (None en cas d'erreur)
      error     dernier message d'erreur (None si succès)
      attempts  nombre de tentatives utilisées (1 = pas de correction)
      history   liste {attempt, sql, error} pour chaque tentative"""
    llm_fn = llm_fn or (lambda messages: call_llm(messages, model))
    history, prev_sql, error, last_sql = [], None, None, None

    for attempt in range(1, max_retries + 2):
        raw = llm_fn(build_messages(schema, question, examples, prev_sql, error))
        try:
            sql = safe_sql(raw)
        except UnsafeSQLError as e:                      # requête refusée par le garde
            prev_sql, error = raw.strip()[:500], str(e)
            history.append({"attempt": attempt, "sql": raw.strip()[:500], "error": error})
            continue
        last_sql = sql
        df, err = run_query(conn, sql)
        history.append({"attempt": attempt, "sql": sql, "error": err})
        if err is None:
            return {"sql": sql, "df": df, "error": None, "attempts": attempt, "history": history}
        prev_sql, error = sql, err

    return {"sql": last_sql, "df": None, "error": error, "attempts": len(history), "history": history}
