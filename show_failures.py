"""Affiche les questions échouées avec la requête de référence et la requête générée.
    python show_failures.py                      # configuration few_shot
    python show_failures.py zero_shot            # une autre configuration"""
import json
import sys

cfg = sys.argv[1] if len(sys.argv) > 1 else "few_shot"
for r in json.load(open(f"results_{cfg}.json", encoding="utf-8")):
    if r["statut"] != "correct":
        print(f"Q{r['id']} [{r['statut']}] {r['question']}")
        print(f"  REF: {r['sql_ref']}")
        print(f"  GEN: {r['sql_gen']}")
        print(f"  {r['detail'][:150]}\n")
