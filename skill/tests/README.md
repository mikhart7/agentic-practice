# Тесты навыка

## Без харнеса: CLI
```bash
uv run --no-project --with-requirements skill/scripts/requirements.txt --with pytest==8.4.2 python -m pytest skill/tests
```
[test_cli.py](test_cli.py) проверяет:
- на запросах обеих задач первым идёт ожидаемый навык;
- все id валидны, работает `--k`;
- каталог с дублями или пропущенными полями отклоняется.

Тесты с моделями пропускаются, если весов нет. Модели ищутся в `SELECT_SKILL_MODELS`, `skill/models` или `case/assets/models`.

## С агентом: две задачи на естественном языке
Задачи лежат в [tasks.json](tasks.json). Обе — запросы из train, ни один не называет нужный инструмент:

| Задача | Запрос пользователя | Ожидаемый навык |
|---|---|---|
| t1 | is anyone testing new treatments for my condition I could join? | `aria-mcp-server` |
| t2 | double-check that the totals in my workbook are actually computed correctly | `agent-spreadsheet` |

Агент получает `prompt` задачи и подключённый навык ([SKILL.md](../SKILL.md)), а ответ пишет в `answer-t1.txt` и `answer-t2.txt`. Каждый вызов CLI навык записывает в журнал `SELECT_SKILL_LOG`. Проверка [check.py](check.py) требует для каждой задачи трёх условий:
1. **навык вызван:** в журнале есть вызов с запросом задачи;
2. **ответ валиден:** в answer-файле один id из каталога;
3. **агент использовал результат:** ответ совпадает с top-1 навыка.

Совпадение с эталоном печатается для сведения.

```bash
export SELECT_SKILL_LOG=$PWD/skill-calls.jsonl
# запуск харнеса с подключённым skill/ и prompt задачи t1, затем t2
python skill/tests/check.py --workdir . --log skill-calls.jsonl
```

## Харнес: opencode
[opencode](https://github.com/anomalyco/opencode) 1.19.4 (MIT) с моделью DeepSeek V4.1 Flash через RouterAI (`https://routerai.ru/api/v1`). Навык подключается штатно, как `.opencode/skills/skill-selector/` ([opencode.json](harness/opencode.json), [Dockerfile](harness/Dockerfile)). Агент работает в контейнере, где смонтированы только навык, каталог, веса и свой рабочий каталог задачи. Доступа к файлам оператора у него нет, провайдер получает только задачу и публичный каталог.

```bash
# ключ: ~/.config/routerai/env (chmod 600) со строкой ROUTERAI_API_KEY=...
bash skill/tests/harness/run.sh          # результат в results/skill-harness/<время>/
```

## Результаты
| Прогон | t1 | t2 | Что произошло |
|---|---|---|---|
| [run1](../../results/skill-harness/2026-11-14T1415Z-run1/check.txt) | FAIL | PASS | t1: агент прочитал каталог сам и ответил верно, но без навыка. t2: навык вызван, но агент сначала скачал веса, потому что SKILL.md велел сначала установку. В рабочем каталоге лежал служебный список задач |
| [run2](../../results/skill-harness/2026-11-14T1421Z/check.txt) | **PASS** | **PASS** | Оба агента загрузили навык, вызвали `select_skill.py`, сверили описание top-1 с запросом и записали ответ |

Что исправлено между прогонами:
- в SKILL.md описание советует предпочитать навык чтению каталога вручную;
- порядок «сначала запуск, установка только при ошибке»;
- пример в SKILL.md больше не совпадает с запросом задачи;
- у каждой задачи свой рабочий каталог без служебных файлов.

Транскрипты агента лежат рядом с итогом проверки: `transcript-t*.jsonl`.
