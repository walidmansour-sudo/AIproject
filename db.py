"""Étape 1 : connexion en lecture seule + extraction automatique du schéma."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "chinook.sqlite"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Ouvre la base en lecture seule (mode=ro) : toute écriture lève une erreur."""
    db_path = Path(db_path).resolve()
    if not db_path.exists():
        raise FileNotFoundError(f"Base introuvable : {db_path}")
    uri = db_path.as_uri() + "?mode=ro"   # file:///C:/Users/... (valide sous Windows et Linux)
    return sqlite3.connect(uri, uri=True)


def extract_schema(conn: sqlite3.Connection) -> str:
    """Retourne le schéma sous forme de CREATE TABLE compacts (tables, colonnes, clés)."""
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    blocks = []
    for t in tables:
        cols = conn.execute(f'PRAGMA table_info("{t}")').fetchall()
        # cid, name, type, notnull, dflt_value, pk
        lines = []
        pk_cols = [c[1] for c in cols if c[5]]
        for c in cols:
            line = f'  "{c[1]}" {c[2]}'
            if len(pk_cols) == 1 and c[5]:
                line += " PRIMARY KEY"
            lines.append(line)
        if len(pk_cols) > 1:
            lines.append("  PRIMARY KEY (" + ", ".join(f'"{c}"' for c in pk_cols) + ")")
        for fk in conn.execute(f'PRAGMA foreign_key_list("{t}")'):
            # id, seq, table, from, to, ...
            lines.append(f'  FOREIGN KEY ("{fk[3]}") REFERENCES "{fk[2]}"("{fk[4]}")')
        blocks.append(f'CREATE TABLE "{t}" (\n' + ",\n".join(lines) + "\n);")
    return "\n\n".join(blocks)


if __name__ == "__main__":
    conn = get_connection()
    print(extract_schema(conn))
    # Test lecture seule : doit échouer
    try:
        conn.execute("DELETE FROM Artist")
    except sqlite3.OperationalError as e:
        print("\n[OK] écriture refusée :", e)
