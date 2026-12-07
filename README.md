# Подбор навыка по запросу: навык, выращенный на арене

Тема (согласована при регистрации): [AR-04. Подбор навыка по запросу (Н2-08)](https://github.com/deeppavlov/agentic-course-itmo/blob/main/projects/arena-registry.md#ar-04-подбор-навыка-по-запросу-н2-08), вариант **AR-04а — улучшение алгоритма подбора навыков**: каталог и описания навыков фиксированы, эволюционирует алгоритм поиска (BM25, эмбеддинги, переранжирование, обучаемый ранжировщик). Baseline — BM25 по исходным описаниям. ТЗ трека: [B-arena-skill.md](https://github.com/deeppavlov/agentic-course-itmo/blob/main/projects/B-arena-skill.md), общие требования: [projects/README.md](https://github.com/deeppavlov/agentic-course-itmo/blob/main/projects/README.md).

## Итог в одной таблице

| | Train (`train_curve`, 200) | Public (380) | Private (376) |
|---|---|---|---|
| Baseline (BM25) | 0.488 | 0.537 | 0.608 |
| Выращенное решение r9-02 (1-е место) | — ¹ | 0.8225 | **0.856** |
| Выращенное решение r10-01 (2-е место) | 0.813 ² | 0.8267 | 0.853 |

Метрика `0.7·acc@1 + 0.3·nP@3`. Самый трудный срез — косвенные запросы без ключевых слов (`indirect`): на private BM25 0.156, r9-02 0.624.

Лимит предложенных решений: 30 ([ADR-0005](docs/adr/0005-campaign-limit.md)). Предложено 27, поиск остановлен командой оператора на плато (кампания `c1`, 2026-11-06). AUC кривой до горизонта 30 — 22.39, `mean_quality` 0.746.

¹ Замер на `train_curve` сорван инфраструктурным сбоем, повторить его train-сервис не дал. Локальный пересчёт тем же кодом ([skill/](skill/SKILL.md)) даёт 0.832, в журнал арены он не входит.
² Запросы `train_curve` входили в обучение r10-01, поэтому это не независимая проверка.

![Кривая поиска c1: лучший score на train_curve по числу предложенных решений](results/campaign-1/curve.png)

## Отчёт, результаты прогонов и трейсы

**Отчёт**
- [docs/evolution.md](docs/evolution.md) — разбор эволюции: кривая и AUC, родословная, ключевые мутации и тупики, абляции, переобучение, что пошло не по плану.
- [docs/solution.md](docs/solution.md) — итоговое решение: алгоритм, почему работает и где ломается, путь арены к нему.
- [docs/domain.md](docs/domain.md) — обзор домена; [docs/arena.md](docs/arena.md) — как устроена арена; решения — [docs/adr/](docs/adr/).

**Результаты прогонов**

| Что | Где |
|---|---|
| Кампания c1 на арене: журнал, кривая, родословная, снимки 27 кандидатов, итог private | [results/campaign-1/](results/campaign-1/README.md) |
| Условия кампании и отбор финалистов | [campaign.md](case/campaigns/c1/campaign.md), [selection.md](case/campaigns/c1/selection.md) |
| Private по стилям запросов, вместе с BM25 | [private/slices.md](results/campaign-1/private/slices.md), [private/summary.json](results/campaign-1/private/summary.json) |
| Навык в агенте (opencode 1.19.4 + DeepSeek V4.1 Flash): задачи, проверка, итоги | [skill/tests/README.md](skill/tests/README.md); прогоны [run1](results/skill-harness/2026-11-14T1415Z-run1/check.txt) и [run2](results/skill-harness/2026-11-14T1421Z/check.txt) |
| Дополнительно, вне арены (2026-12-07): r9-02 на описаниях, дополненных LLM | [results/enriched-catalog/](results/enriched-catalog/README.md) |
| Подготовка: smoke арены, изоляция, проверка данных, замер моделей | [results/smoke/](results/smoke/), [data-review](results/data-review/accept-review.md), [models/bench.md](results/models/bench.md) |

**Трейсы**
- Поиск: оркестратор — [traces/search/](results/campaign-1/traces/search/); 10 исследователей и 4 ревьюера — [traces/search/subagents/](results/campaign-1/traces/search/subagents/).
- Подготовка, 2 сессии — [traces/preparation/](results/campaign-1/traces/preparation/); пробный запуск в контейнере — [traces/setup/](results/campaign-1/traces/setup/).
- Агент в opencode: `transcript-t1.jsonl` и `transcript-t2.jsonl` в папках прогонов [run1](results/skill-harness/2026-11-14T1415Z-run1/) и [run2](results/skill-harness/2026-11-14T1421Z/).

## Структура

```
docs/domain.md      обзор домена и классических подходов
docs/arena.md       как устроена арена (или своя методология и сравнение с ареной)
docs/evolution.md   разбор эволюции: кривая, родословная, ключевые мутации, переобучение
docs/solution.md    итоговое решение своими словами
docs/talk.md        план рассказа
docs/adr/           решения: методология, split, метрика, лимит
case/               кейс арены (по cases/template): задача, данные, метрика, кампания, стартовый способ
skill/              итоговый навык: SKILL.md + scripts/ + tests/
results/            выгрузки журнала, замеры, графики
```

## Как воспроизвести

Арена используется из GitLab без изменений, закреплена на коммите `a28eee3`. Код арены в этот репозиторий не копируется: кейс подключается к ней ссылкой `cases/ar04a-skill-select → case/`.

```bash
# зависимости, модели, арена
uv sync --frozen && uv run python case/assets/fetch_models.py
bash scripts/setup_arena.sh                                    # ~/arena @ a28eee3 + ссылка на кейс

# каталог и данные (каталог закоммичен; public/private — только у оператора)
python case/dataset/build_catalog.py build                      # пересборка из реестра MCP по закреплённым версиям
# эталон — закоммиченный case/assets/catalog.jsonl: после снимка 2026-11-02 из реестра удалён
# io.github.reinartz/gannet-mcp 0.1.0, поэтому сейчас build падает на нём с 404 (остальные 188 версий на месте)
python case/dataset/generate.py split --seed 1                  # нужен пул у оператора
python case/dataset/curve_subset.py                             # train_curve

# метрика и baseline
uv run --no-project --with pytest==8.4.2 python -m pytest case/metric/tests
python case/eval_local.py --way case/ways/baseline --split case/dataset/train_curve.jsonl   # 0.488 (train целиком: 0.508)

# развёртывание, подготовка и поиск — case/deploy/README.md (prompts/prepare.md и prompts/start.md арены)

# кривая и AUC штатной командой арены по журналу кампании (выгрузка уже лежит в results/campaign-1)
J=$PWD/results/campaign-1/search.sqlite3; (cd ~/arena && uv run --frozen python -m evaluator.search --journal $J curve \
  --split train --dataset ar04a-skill-select-v1 --subset 37f62d06aad1d4255526dfeecdc7ad60a56d13b2449c10f48d9dee1193af61ab \
  --conditions ar04a-metric-v1-runner-d4e3f8799ccc --direction maximize --baseline 0.488 --horizon 30)
# графики: кривая, родословная, private по срезам
uv run --no-project --with matplotlib==3.9.2 python results/plot.py results/campaign-1

# навык (победитель r9-02): тесты CLI и запрос
uv run --no-project --with-requirements skill/scripts/requirements.txt --with pytest==8.4.2 python -m pytest skill/tests
uv run --no-project --with-requirements skill/scripts/requirements.txt python skill/scripts/select_skill.py \
  --catalog case/assets/catalog.jsonl --models-dir case/assets/models --query "check my excel for errors"

# навык в агенте: opencode 1.19.4 + DeepSeek V4.1 Flash в контейнере (нужны docker и ~/.config/routerai/env
# со строкой ROUTERAI_API_KEY=...); задачи и проверка — skill/tests/README.md
bash skill/tests/harness/run.sh                                  # результат в results/skill-harness/<время>/

# вне арены: r9-02 на дополненных описаниях — команды в results/enriched-catalog/README.md
```

## Модели

| Роль | Модель | Версия | AA Intelligence Index | Дата проверки |
|---|---|---|---|---|
| Исследователи, ревьюер, подготовка (Claude Code 2.1.318) | Claude Sonnet 5.5, effort high | `claude-sonnet-5-5` | 41 (effort high, проверено на странице AA) | 2026-11-03 |
| Решатель | без LLM: BM25 и локальные модели из [models.toml](case/assets/models.toml) | ревизии HF закреплены | — | — |
| Метрика | без модели | — | — | — |
| Агент для проверки навыка (opencode 1.19.4) | DeepSeek V4.1 Flash через RouterAI | `deepseek/deepseek-v4.1-flash` | 32 (Max) — это и есть порог правила 0-1 | 2026-11-03 |
| Дополнения описаний, вне арены | Claude Sonnet 5.5 (Claude Code 2.1.318) | `claude-sonnet-5-5` | 41 (effort high) | 2026-11-03 |

Порог правила 0-1 — индекс DeepSeek Flash: у DeepSeek V4.1 Flash 1017 (Max) — 32, у Sonnet 5.5 (High) — 41 ([Artificial Analysis](https://artificialanalysis.ai/models/claude-sonnet-5-5-high), проверено 2026-11-03). Модель и уровень effort фиксируются на всю кампанию ([ADR-0001](docs/adr/0001-methodology.md)).
