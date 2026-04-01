# europeya.matrix-call-notifier

Python-сервис для серверного отслеживания Matrix-звонков и отправки `server notice`
локальным пользователям, чтобы разбудить клиент `Element X` и повысить шанс увидеть
входящий звонок.

Текущая версия проекта:

- читает новые call-события напрямую из БД `Synapse`;
- поддерживает `MatrixRTC` (`org.matrix.msc3401.call.member`) и legacy `m.call.invite`;
- хранит локальный cursor и активные звонки в собственной SQLite state DB;
- отправляет уведомления через `POST /_synapse/admin/v1/send_server_notice`.

Быстрый старт:

1. Скопируйте `.env.example` в `.env`.
2. Заполните параметры доступа к `Synapse`.
3. Запустите `docker compose up --build`.

Основная документация:

- [Обзор](docs/README.md)
- [Архитектура](docs/architecture.md)
- [Поток обработки звонка](docs/call-flow.md)
- [Запуск и сопровождение](docs/setup.md)
