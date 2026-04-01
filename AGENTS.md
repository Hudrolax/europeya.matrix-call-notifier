# europeya.matrix-call-notifier

## Назначение

Сервис отслеживает серверные Matrix-события звонков и отправляет `server notice`
локальным пользователям, которым нужен дополнительный wake-up push.

## Локальная структура

- основной код лежит в `app/`;
- runtime-документация лежит в `docs/`;
- контейнерный entrypoint лежит в `scripts/run.sh`.

## Практика сопровождения

- изменения в detection-логике фиксировать в `docs/call-flow.md`;
- если меняется deploy-схема на сервере, обновлять `docs/setup.md`;
- production wrapper в `/srv` должен жить отдельно от git-репозитория.
