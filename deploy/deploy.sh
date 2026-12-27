#!/usr/bin/env bash
# Nasadí aktuálny pracovný strom na server. SSH a SSH_KEY sa dajú prepísať.
set -euo pipefail
cd "$(dirname "$0")/.."
SSH=${SSH:-ssh}
SSH_KEY=${SSH_KEY:-$HOME/.ssh/id_hetzner}
HOST=${HOST:-root@2.28.79.172}

git ls-files -z --cached --others --exclude-standard -- . ':!.idea' \
    | tar --null -czf - -T - \
    | "$SSH" -i "$SSH_KEY" "$HOST" 'set -e
        mkdir -p /opt/grocery-tracker && cd /opt/grocery-tracker
        tar -xzf -
        [ -f .env ] || (umask 077; echo "DJANGO_SECRET_KEY=$(openssl rand -hex 32)" > .env)
        docker compose -f compose.prod.yaml up -d --build'
