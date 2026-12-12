#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

export VAULT_ADDR="http://127.0.0.1:8200"

DEMO="${1:-investigate}"

case "$DEMO" in
    investigate|permissions)
        ROLE="sre-agent"
        ;;
    expiry)
        ROLE="sre-agent-short"
        ;;
    unauthorized|audit)
        exec env -u VAULT_TOKEN -u ROLE_ID -u SECRET_ID \
            .venv/bin/python demo.py "$DEMO"
        ;;
    *)
        echo "Usage: $0 {investigate|permissions|unauthorized|expiry|audit}"
        exit 1
        ;;
esac

: "${VAULT_TOKEN:?Administrator token required for provisioning}"

export ROLE_ID=$(vault read -field=role_id \
    "auth/approle/role/$ROLE/role-id")

export SECRET_ID=$(vault write -f -field=secret_id \
    "auth/approle/role/$ROLE/secret-id")

if [[ -z "$ROLE_ID" || -z "$SECRET_ID" ]]; then
    echo "Credential provisioning failed."
    exit 1
fi

exec env -u VAULT_TOKEN \
    .venv/bin/python demo.py "$DEMO"
