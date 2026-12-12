#!/usr/bin/env bash

set -euo pipefail

export VAULT_ADDR="http://127.0.0.1:8200"

: "${VAULT_TOKEN:?Vault administrator token required}"

echo "[SETUP] Checking Vault"
vault status

echo "[SETUP] Configuring synthetic secrets"

vault kv put secret/sre/logs \
    endpoint="http://localhost:8001/logs" \
    api_key="demo-logs-key"

vault kv put secret/sre/metrics \
    endpoint="http://localhost:8001/metrics" \
    api_key="demo-metrics-key"

vault kv put secret/admin/database \
    username="db-admin" \
    password="fake-admin-password"

echo "[SETUP] Creating least-privilege policy"

vault policy write sre-agent - <<'HCL'
path "secret/data/sre/logs" {
  capabilities = ["read"]
}

path "secret/data/sre/metrics" {
  capabilities = ["read"]
}
HCL

echo "[SETUP] Configuring AppRole"

if ! vault auth list -format=json | \
    python3 -c 'import json,sys; sys.exit(0 if "approle/" in json.load(sys.stdin) else 1)'
then
    vault auth enable approle
fi

configure_role() {
    local role="$1"
    local ttl="$2"

    vault write "auth/approle/role/$role" \
        token_policies="sre-agent" \
        token_ttl="$ttl" \
        token_max_ttl="$ttl" \
        token_explicit_max_ttl="$ttl" \
        secret_id_ttl=10m \
        secret_id_num_uses=1
}

configure_role sre-agent 5m
configure_role sre-agent-short 15s

echo "[SETUP] Configuring audit logging"

if ! vault audit list -format=json | \
    python3 -c 'import json,sys; sys.exit(0 if "file/" in json.load(sys.stdin) else 1)'
then
    vault audit enable file \
        file_path=/tmp/vault-agent-audit.log
fi

echo "[SUCCESS] Vault demo environment configured"
