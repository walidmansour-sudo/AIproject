"""Étape 3 : nettoyage de la requête générée et refus de tout ce qui n'est pas un SELECT."""
import re

import sqlparse
from sqlparse import tokens as T

# Mots interdits même s'ils apparaissent à l'intérieur d'une requête (sous-requête, CTE...)
FORBIDDEN = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE", "TRUNCATE",
    "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX", "GRANT", "REVOKE",
}


class UnsafeSQLError(ValueError):
    """Levée quand la requête n'est pas un unique SELECT."""


def clean_sql(raw: str) -> str:
    """Extrait le SQL d'une réponse de LLM : retire les balises ```sql, le texte autour,
    garde la première instruction et la met en forme."""
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE).strip()
    fence = re.search(r"```(?:sql|sqlite)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    # si le modèle a bavardé avant le SQL, repartir du premier SELECT / WITH
    m = re.search(r"\b(SELECT|WITH)\b", text, flags=re.IGNORECASE)
    if m:
        text = text[m.start():]
    statements = [s for s in sqlparse.split(text) if s.strip().strip(";").strip()]
    if not statements:
        return ""
    first = statements[0] if len(statements) == 1 else text  # garder tout pour que le garde refuse
    return sqlparse.format(first.strip(), reindent=False, keyword_case="upper").strip()


def validate_select_only(sql: str) -> str:
    """Retourne la requête si c'est un unique SELECT, sinon lève UnsafeSQLError."""
    if not sql or not sql.strip():
        raise UnsafeSQLError("Requête vide.")
    statements = [s for s in sqlparse.parse(sql) if str(s).strip().strip(";").strip()]
    if len(statements) != 1:
        raise UnsafeSQLError("Une seule instruction SQL est autorisée.")
    stmt = statements[0]
    if stmt.get_type() != "SELECT":
        raise UnsafeSQLError(f"Seul SELECT est autorisé (reçu : {stmt.get_type()}).")
    for tok in stmt.flatten():
        if tok.ttype in (T.Keyword.DML, T.Keyword.DDL, T.Keyword) and tok.normalized.upper() in FORBIDDEN:
            raise UnsafeSQLError(f"Mot-clé interdit : {tok.normalized.upper()}.")
    return sql.strip().rstrip(";") + ";"


def safe_sql(raw: str) -> str:
    """Nettoie puis valide. C'est la fonction à appeler sur la sortie du LLM."""
    return validate_select_only(clean_sql(raw))


if __name__ == "__main__":
    tests = [
        ("```sql\nSELECT * FROM Artist LIMIT 3;\n```", True),
        ("Voici la requête :\nSELECT Name FROM Genre", True),
        ("WITH t AS (SELECT 1 AS a) SELECT a FROM t;", True),
        ("select count(*) from track where name like '%delete%';", True),
        ("DELETE FROM Artist;", False),
        ("DROP TABLE Album;", False),
        ("SELECT 1; DROP TABLE Album;", False),
        ("UPDATE Customer SET Email='x';", False),
        ("PRAGMA table_info(Artist);", False),
        ("WITH x AS (DELETE FROM Artist RETURNING *) SELECT * FROM x;", False),
        ("", False),
    ]
    for raw, expected in tests:
        try:
            result = safe_sql(raw)
            ok = expected is True
            print(("OK  " if ok else "FAIL"), "accepté :", result.replace("\n", " ")[:70])
        except UnsafeSQLError as e:
            ok = expected is False
            print(("OK  " if ok else "FAIL"), "refusé  :", raw[:40].replace("\n", " "), "->", e)
