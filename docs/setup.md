# Запуск и сопровождение

## Требования

- Docker и Docker Compose для контейнерного запуска;
- Python 3.13 для локального запуска;
- доступ к PostgreSQL `Synapse`;
- включённые `server_notices` в `homeserver.yaml`.

## Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `SYNAPSE_DB_DSN` | DSN до БД Synapse. |
| `SYNAPSE_BASE_URL` | Базовый URL homeserver, например `https://chat.hudnet.xyz`. |
| `LOCAL_SERVER_NAME` | Локальный homeserver domain, например `chat.hudnet.xyz`. |
| `SYNAPSE_ADMIN_USER` / `SYNAPSE_ADMIN_PASSWORD` | Учётные данные admin-пользователя для login и `send_server_notice`. |
| `SYNAPSE_ADMIN_ACCESS_TOKEN` | Необязательный готовый admin token вместо логина по паролю. |
| `POLL_INTERVAL_SECONDS` | Пауза между poll-итерациями. |
| `BATCH_SIZE` | Сколько событий читать за одну итерацию. |
| `REQUEST_TIMEOUT_SECONDS` | Таймаут HTTP-запросов к Synapse. |
| `APP_STATE_DB_PATH` | Путь к SQLite state DB. |
| `NOTICE_BODY_TEMPLATE` | Шаблон тела notice. Поддерживает `{caller}` и `{room_id}`. |
| `BOOTSTRAP_FROM_STREAM_ORDERING` | Необязательная начальная позиция для исторического теста. |

## Команды

```bash
python app/main.py run
python app/main.py run-once
python app/main.py run-once --bootstrap-from-stream-ordering 5325
python app/main.py send-test-notice --user-id @hudro:chat.hudnet.xyz
python app/main.py healthcheck
```

## Production wrapper

Для production лучше использовать отдельный runtime-каталог в `/srv`, например:

```text
/srv/europeya.matrix-call-notifier/
├── .env
├── docker-compose.yml
├── var/
└── europeya.matrix-call-notifier/   # git clone репозитория
```

То есть git-репозиторий и runtime-state должны быть разведены.
