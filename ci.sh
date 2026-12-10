#!/usr/bin/env bash
set -euo pipefail
SHA="$(git rev-parse --short HEAD 2>/dev/null || echo 'local')"
IMAGE_TAG="sentra:${SHA}"
SMOKE_NAME="sentra-smoke"
REDIS_UJI_AKTIF=0
PORT_REDIS="${PORT_REDIS:-16379}"
PYTHON_BIN="python3"
if [ -x ".venv/bin/python" ]; then
  PYTHON_BIN=".venv/bin/python"
fi
declare -a HASIL_STAGE=()
bersihkan() {
  docker rm -f "$SMOKE_NAME" >/dev/null 2>&1 || true
  if [ "$REDIS_UJI_AKTIF" = "1" ]; then
    docker compose -f compose.test.yaml down -v >/dev/null 2>&1 || true
  fi
}
trap bersihkan EXIT
jalankan_stage() {
  local nama="$1"
  local mulai selesai durasi
  mulai="$(date +%s)"
  echo ""
  echo "==> [${nama}]"
  if "stage_${nama}"; then
    selesai="$(date +%s)"
    durasi=$((selesai - mulai))
    HASIL_STAGE+=("$(printf '%-12s LULUS  %ss' "$nama" "$durasi")")
  else
    selesai="$(date +%s)"
    durasi=$((selesai - mulai))
    HASIL_STAGE+=("$(printf '%-12s GAGAL  %ss' "$nama" "$durasi")")
    cetak_ringkasan
    echo "Pipeline GAGAL pada stage: ${nama}"
    exit 1
  fi
}
cetak_ringkasan() {
  echo ""
  echo "===== RINGKASAN PIPELINE (${IMAGE_TAG}) ====="
  local baris
  for baris in "${HASIL_STAGE[@]}"; do
    echo "$baris"
  done
}

stage_lint() {
  if command -v shellcheck >/dev/null 2>&1; then
    shellcheck ci.sh
  fi
  "$PYTHON_BIN" -m py_compile src/app.py
}

stage_test() {
  "$PYTHON_BIN" -m pytest -q -m "not integration" \
    --cov=src --cov-report=term-missing \
    --cov-report=xml:coverage.xml \
    --junitxml=laporan-test.xml
}
stage_integration() {
  REDIS_UJI_AKTIF=1
  docker compose -f compose.test.yaml up -d --wait
  REDIS_HOST=127.0.0.1 REDIS_PORT="$PORT_REDIS" REDIS_DB=15 \
    "$PYTHON_BIN" -m pytest -v -m integration \
    --junitxml=laporan-integrasi.xml
}

stage_build() {
  docker build -t "$IMAGE_TAG" .
}

stage_smoke() {
  docker rm -f "$SMOKE_NAME" >/dev/null 2>&1 || true
  docker run -d --name "$SMOKE_NAME" -p 127.0.0.1:18080:5000 "$IMAGE_TAG" >/dev/null
  sleep 3
  curl -fsS http://127.0.0.1:18080/health
  echo ""
}
if [ $# -gt 0 ]; then
  for arg in "$@"; do
    jalankan_stage "$arg"
  done
else
  for s in lint test integration build smoke; do
    jalankan_stage "$s"
  done
fi

cetak_ringkasan
echo "Pipeline LULUS."
