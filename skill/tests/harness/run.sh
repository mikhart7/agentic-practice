#!/usr/bin/env bash
# Прогон задач навыка в opencode (B-8.3): каждая задача из tasks.json — отдельный запуск агента в свежем контейнере
# со своим чистым рабочим каталогом, затем программная проверка check.py.
# Ключ RouterAI берётся из файла окружения и в репозиторий не попадает.
#
#   bash skill/tests/harness/run.sh [OUT_DIR]
#
# Нужно: docker; веса моделей в case/assets/models (case/assets/fetch_models.py);
# файл ~/.config/routerai/env (chmod 600) со строкой ROUTERAI_API_KEY=...
set -euo pipefail

REPO=$(cd "$(dirname "$0")/../../.." && pwd)
HARNESS=$REPO/skill/tests/harness
OUT=${1:-$REPO/results/skill-harness/$(date -u +%Y-%m-%dT%H%MZ)}
ENV_FILE=${ROUTERAI_ENV_FILE:-$HOME/.config/routerai/env}
MODEL=routerai/deepseek/deepseek-v4.1-flash
IMAGE=ar04a-skill-harness:opencode-1.19.4

[ -f "$ENV_FILE" ] || { echo "нет $ENV_FILE со строкой ROUTERAI_API_KEY=..." >&2; exit 1; }
[ -f "$REPO/case/assets/models/bge-base-en-v1.5/model.safetensors" ] || { echo "нет весов: python case/assets/fetch_models.py" >&2; exit 1; }

docker build -q -t "$IMAGE" -f "$HARNESS/Dockerfile" "$REPO/skill/scripts" >/dev/null

mkdir -p "$OUT"
STATE=$(mktemp -d)   # служебное: задачи, кэш эмбеддингов, журнал вызовов; агенту виден только свой work-<id>
# файлы внутри создаёт root контейнера, поэтому удаляем их тем же образом
trap 'docker run --rm -v "$STATE:/s" "$IMAGE" sh -c "rm -rf /s/* /s/.[!.]*" >/dev/null 2>&1; rm -rf "$STATE"' EXIT
mkdir -p "$STATE/cache" "$STATE/log"

python3 - "$REPO/skill/tests/tasks.json" > "$STATE/prompts.tsv" <<'EOF'
import json, sys
for t in json.load(open(sys.argv[1])):
    print(t["id"], t["answer_file"], t["prompt"], sep="\t")
EOF

while IFS=$'\t' read -r id answer prompt; do
  echo "== $id"
  WORK=$STATE/work-$id
  mkdir -p "$WORK/.opencode/skills/skill-selector" "$WORK/case/assets"
  cp "$HARNESS/opencode.json" "$WORK/opencode.json"
  touch "$WORK/case/assets/catalog.jsonl"
  git -C "$WORK" init -q
  docker run --rm --env-file "$ENV_FILE" \
    -e SELECT_SKILL_LOG=/log/skill-calls.jsonl -e SELECT_SKILL_MODELS=/models -e SELECT_SKILL_CACHE=/cache \
    -v "$WORK:/work" -v "$STATE/cache:/cache" -v "$STATE/log:/log" \
    -v "$REPO/skill:/work/.opencode/skills/skill-selector:ro" \
    -v "$REPO/case/assets/catalog.jsonl:/work/case/assets/catalog.jsonl:ro" \
    -v "$REPO/case/assets/models:/models:ro" \
    "$IMAGE" opencode run --auto -m "$MODEL" --format json "$prompt" < /dev/null > "$OUT/transcript-$id.jsonl" \
    || echo "opencode exited with $? on $id" >&2
  cp "$WORK/$answer" "$OUT/" 2>/dev/null || echo "$id: агент не создал $answer" >&2
done < "$STATE/prompts.tsv"

cp "$STATE/log/skill-calls.jsonl" "$OUT/" 2>/dev/null || true
python3 "$REPO/skill/tests/check.py" --workdir "$OUT" --log "$OUT/skill-calls.jsonl" | tee "$OUT/check.txt"
