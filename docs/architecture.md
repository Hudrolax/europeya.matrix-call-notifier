# Архитектура

## Общая схема

```mermaid
flowchart LR
    SynapseDB["Synapse PostgreSQL"] --> Poller["SynapseCallEventRepository"]
    Poller --> Classifier["CallEventClassifier"]
    Classifier --> Service["CallNotifierService"]
    State["SQLite state DB"] --> Service
    Service --> Notices["SynapseAdminClient"]
    Notices --> SynapseAdmin["/_synapse/admin/v1/send_server_notice"]
```

## Слои

### `config`

- загрузка env-конфига;
- настройка логирования.

### `domain`

- доменные модели событий и уведомлений;
- classifier для `MatrixRTC` и legacy call events;
- orchestration-логика отправки notice только на переходе комнаты в активный звонок.

### `infrastructure`

- SQL poller к `Synapse PostgreSQL`;
- HTTP-клиент к `Synapse Admin API`;
- локальное SQLite-хранилище cursor и dedupe-состояния.
