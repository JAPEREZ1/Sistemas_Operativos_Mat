#!/usr/bin/env bash
# Ejecuta ESCAPE OS en local (Linux / macOS).
# Uso: bash scripts/run_local.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Se creó .env a partir de .env.example."
  echo "Edita .env y define SECRET_KEY y ADMIN_PASSWORD (o ADMIN_PASSWORD_HASH) antes de desplegar."
fi

exec .venv/bin/python app.py
