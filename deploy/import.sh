#!/usr/bin/env bash
# Spustí všetky importy na serveri. Zlyhanie jedného nezastaví ostatné.
cd /opt/grocery-tracker || exit 1
failed=0
for command in import_billa_flyer import_kaufland_flyer import_billa_dairy import_lidl_offers import_akcneletaky; do
    echo "$(date '+%F %T') $command"
    docker compose -f compose.prod.yaml exec -T web python manage.py "$command" </dev/null 2>&1 || failed=1
done
exit $failed
