#!/usr/bin/env bash
set -euo pipefail

JOB_NAME="${1:?Uso: run_agy_job.sh <job_name> <prompt_file> [model] [timeout]}"
PROMPT_FILE="${2:?Falta prompt_file}"
MODEL="${3:-Gemini Helium (Low)}"
TIMEOUT="${4:-15m}"

BASE_DIR="/home/julia/projetos-renda/01-preparatorio-cbm-pe/automacoes"
LOG_DIR="$BASE_DIR/logs"
mkdir -p "$LOG_DIR"

export PATH="/home/julia/.local/bin:/usr/local/bin:/usr/bin:/bin"
export HOME="/home/julia"
export DISPLAY="${DISPLAY:-:0}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/1000}"

unset ANTIGRAVITY_LS_ADDRESS ANTIGRAVITY_CSRF_TOKEN ANTIGRAVITY_CONVERSATION_ID ANTIGRAVITY_PROJECT_ID ANTIGRAVITY_SOURCE_METADATA || true

TS="$(date +%Y%m%d_%H%M%S)"
LOG_FILE="$LOG_DIR/${JOB_NAME}_${TS}.log"
LOCK_FILE="/tmp/cbmpe_agy_${JOB_NAME}.lock"

PROMPT_TEXT="$(cat "$PROMPT_FILE")"

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[$TS] Job $JOB_NAME ja esta em execucao, pulando." >> "$LOG_FILE"
  exit 0
fi

echo "[$TS] Iniciando job=$JOB_NAME model=$MODEL timeout=$TIMEOUT" >> "$LOG_FILE"
cd /home/julia/projetos-renda/01-preparatorio-cbm-pe

/home/julia/.local/bin/agy \
  -p "$PROMPT_TEXT" \
  --model "$MODEL" \
  --print-timeout "$TIMEOUT" \
  --dangerously-skip-permissions \
  >> "$LOG_FILE" 2>&1 || true

echo "[$(date +%Y%m%d_%H%M%S)] Finalizado job=$JOB_NAME" >> "$LOG_FILE"
