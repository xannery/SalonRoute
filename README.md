# SalonRoute · помощник администратора салона

Локальный проект по пути В. Предлагает очередь обработки русскоязычных сообщений. Решение подтверждает администратор. Сервис не меняет календарь и не принимает оплату.

## Воспроизведение

Из корня клона на macOS или Linux, CPU, желательно 8 ГБ ОЗУ, свободный порт 8000, Git, uv, Docker Desktop. Сеть нужна для установки и базового образа. Платных ключей нет.

```bash
bash setup.sh
source .venv/bin/activate
bash verify.sh
python pipeline.py all baseline demo  # ожидаемый код 1
```

Без установки библиотек можно использовать Python 3.9+ для ядра. Запустить `python3 -m unittest test_gate`, затем `python3 pipeline.py all candidate local`. Третий аргумент — буквенно-цифровая метка запуска. Для новых входов задавайте новую метку.

## Данные и выпуск

30 авторских фраз в data/train.csv, по десять на тему. В data/eval.csv отдельно размечены 9 обычных, 6 пограничных и 3 недопустимых запроса. Для новой записи ожидается book, для цены или скидки price, для изменения или отмены существующей записи change. При равных баллах review считается ошибкой на валидной фразе. Для некорректного ввода обязателен reject. Смена данных требует нового коммита, описания изменения и повторной оценки всех версий.

prepare проверяет разметку и пересечение текстов, сохраняет inputs.json. evaluate учит мультиномиальный наивный Байес с одинаковыми априорными вероятностями и сглаживанием +1, пишет model.json и report.json. Текст приводится к нижнему регистру, ё заменяется на е, учитываются только русские слова. Случайности нет. validate создаёт approved.json с хешем отчёта. publish проверяет хеши и атомарно заменяет файл выбранной версии в runtime/releases. Выходы шагов расположены в runtime/jobs/МЕТКА/ВЕРСИЯ. Небольшие данные хранятся в Git с SHA-256 вместо отдельного DVC remote.

```bash
bash airflow.sh > runtime/airflow.log 2>&1
tail -30 runtime/airflow.log
mlflow ui --backend-store-uri sqlite:///runtime/mlflow.db --port 5001
```

В http://127.0.0.1:5001 открыть SalonRoute. DAG запускает отдельный Python из .venv. Ожидается успех stable, блокировка baseline и два успеха candidate. Сопоставьте идентификаторы из registry.json с report.json. Для отдельного запуска без планировщика выполните `TRACK=1 python pipeline.py all candidate manual`. Запуск без TRACK не записывает MLflow и заменяет локальный файл версии, поэтому демонстрацию с Registry проводите после verify.sh.

## HTTP и контейнер

```bash
uvicorn app:app --no-access-log > runtime/service.jsonl
# во втором терминале из корня проекта
bash smoke.sh candidate
curl -s http://127.0.0.1:8000/predict -H 'Content-Type: application/json' -d '{"text":"сколько стоит массаж"}'
```

GET /health проверяет запуск, GET /version отдаёт идентификатор, commit и run_id. POST /predict возвращает result, version и request_id. Пример выше должен дать price. Схема доступна в /docs. Для 422 проверьте наличие только поля text, кириллицы и длину до 500 символов. Угловые скобки и управляющие символы запрещены.

Остановите uvicorn через Ctrl+C. При ошибке сокета запустите Docker Desktop и дождитесь ответа docker info. При отсутствии файла модели повторите verify.sh.

```bash
bash container.sh
docker run --rm -p 127.0.0.1:8000:8000 -e MODEL_VERSION=candidate salonroute:1.0
```

container.sh собирает образ, последовательно проверяет candidate и stable, сохраняет логи в runtime. Для ручного отката остановите контейнер, замените candidate на stable в docker run и выполните bash smoke.sh stable. При отказе обеих версий направляйте все сообщения администратору. Workflow .github/workflows/ci.yml запускается при push или pull request на GitHub. Локальный эквивалент — verify.sh и container.sh.

## Наблюдение

`tail -f runtime/service.jsonl` показывает JSON без текста, тела ошибки и IP. Передавайте только обезличенные фразы. Не храните реальные обращения в Git. Ограничение относится к полю text, при внешнем доступе потребуется ограничить размер HTTP-тела и частоту запросов до приложения. Сервис рассчитан на локальную проверку.

## Проверка отчётов

После airflow.sh модуль evidence.py читает состояния задач из SQLite, находит соответствующие MLflow runs, загружает модели из Registry и проверяет совпадение прогнозов на 15 валидных фразах. Результат записывается в runtime/audit. Повторный запуск создаёт новые ID, исходные свидетельства остаются в artifacts. Для просмотра измерений выполните `python monitor.py artifacts/requests.jsonl` или после Docker `python monitor.py runtime/candidate.jsonl`.

При ошибке FallbackAsyncAdaptedQueuePool заново выполните bash setup.sh с зафиксированными версиями SQLAlchemy и Alembic. Предупреждение о Graphviz касается только графического представления DAG. Список зависимостей задач доступен в начале runtime/airflow.log.

После bash container.sh команда `python docker_report.py` проверяет логи обеих версий и обновляет artifacts/docker-*.json. При ошибке запуска проверьте runtime/candidate.stderr или runtime/stable.stderr.

## Передача

Для восстановления Git-репозитория из файла рядом с папкой проекта выполните `git clone SalonRoute.bundle SalonRoute-copy`, затем перейдите в SalonRoute-copy. Архив ZIP содержит исходники и отчёты для просмотра. Для воспроизведения с историей используйте bundle, поскольку pipeline.py запрашивает Git commit.
