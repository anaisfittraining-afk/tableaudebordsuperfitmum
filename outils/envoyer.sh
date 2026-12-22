#!/bin/bash
# Range les données privées dans la zone fermée de Firebase (à lancer dans Cloud Shell). N'affiche aucune donnée.
set -euo pipefail
PJ=cooperation-familiale; CH=/superfitmum_private/donnees_v1; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
URL=https://cooperation-familiale-default-rtdb.europe-west1.firebasedatabase.app
git clone -q --depth 1 -b main https://github.com/anaisfittraining-afk/tableaudebordsuperfitmum.git "$W/r"
python3 -I "$(dirname "$0")/proteger.py" "$W/r" "$W/o"
firebase database:get "$CH" --project $PJ > "$W/avant.json"
if [ "$(tr -d '[:space:]' < "$W/avant.json")" != "null" ]; then echo "STOP : il y a deja quelque chose"; exit 1; fi
firebase database:set "$CH" "$W/o/donnees_privees.json" --project $PJ --force > "$W/log" 2>&1 || { tail -5 "$W/log"; exit 1; }
firebase database:get "$CH" --project $PJ > "$W/apres.json"
python3 -I -c "import json,sys;a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]));print('RELECTURE IDENTIQUE' if a==b else 'DIFFERENT')" "$W/o/donnees_privees.json" "$W/apres.json"
echo "Sans connexion : $(curl -s "$URL$CH.json?shallow=true")"
echo FINI
