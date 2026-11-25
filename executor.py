"""Exécution des requêtes (lecture seule, avec délai maximal) et comparaison des résultats."""
import itertools
import sqlite3
import time

import pandas as pd

TIMEOUT_S = 10  # coupe les requêtes trop lourdes (ex : produit cartésien généré par erreur)


def run_query(conn: sqlite3.Connection, sql: str):
    """Exécute une requête. Retourne (DataFrame, None) ou (None, message_d_erreur)."""
    start = time.time()
    conn.set_progress_handler(lambda: 1 if time.time() - start > TIMEOUT_S else 0, 100000)
    try:
        return pd.read_sql_query(sql, conn), None
    except Exception as e:  # sqlite3.Error, pandas.errors.DatabaseError...
        return None, str(e)
    finally:
        conn.set_progress_handler(None, 0)


def _norm_cell(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "NULL"
    if isinstance(x, (int, float)):
        return f"{round(float(x), 2):.2f}"   # 3 et 3.0 identiques ; flottants arrondis
    return str(x).strip()


def normalize(df: pd.DataFrame, col_order=None) -> list:
    """Lignes normalisées et triées. Les noms de colonnes et l'ordre des lignes sont ignorés."""
    cols = col_order if col_order is not None else range(df.shape[1])
    rows = [tuple(_norm_cell(row[i]) for i in cols)
            for row in df.itertuples(index=False, name=None)]
    return sorted(rows)


def same_result(df_gen: pd.DataFrame, df_ref: pd.DataFrame) -> bool:
    """Même résultat, quels que soient les alias, l'ordre des lignes ET l'ordre des colonnes
    (SELECT nom, moyenne  équivaut à  SELECT moyenne, nom). Le nombre de colonnes doit être identique."""
    if df_gen.shape != df_ref.shape:
        return False
    ref = normalize(df_ref)
    n = df_ref.shape[1]
    if n > 6:                                   # trop de permutations : comparaison stricte
        return normalize(df_gen) == ref
    return any(normalize(df_gen, p) == ref for p in itertools.permutations(range(n)))