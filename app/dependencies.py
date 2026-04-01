from __future__ import annotations

from dataclasses import dataclass

from config.settings import Settings, get_settings
from domain.services.call_event_classifier import CallEventClassifier
from domain.services.call_notifier_service import CallNotifierService
from infrastructure.db.synapse_repository import SynapseCallEventRepository
from infrastructure.http.synapse_admin_client import SynapseAdminClient
from infrastructure.state.sqlite_state_store import SQLiteStateStore


@dataclass(slots=True)
class AppRuntime:
    settings: Settings
    notifier_service: CallNotifierService
    notice_sender: SynapseAdminClient
    state_store: SQLiteStateStore

    def close(self) -> None:
        self.notice_sender.close()
        self.state_store.close()


def build_runtime(settings: Settings | None = None) -> AppRuntime:
    resolved_settings = settings or get_settings()

    repository = SynapseCallEventRepository(
        dsn=resolved_settings.synapse_db_dsn,
        local_server_name=resolved_settings.local_server_name,
    )
    notice_sender = SynapseAdminClient(
        base_url=resolved_settings.normalized_synapse_base_url,
        request_timeout_seconds=resolved_settings.request_timeout_seconds,
        admin_user=resolved_settings.synapse_admin_user,
        admin_password=resolved_settings.synapse_admin_password,
        access_token=resolved_settings.synapse_admin_access_token,
    )
    state_store = SQLiteStateStore(database_path=resolved_settings.app_state_db_path)
    classifier = CallEventClassifier()
    notifier_service = CallNotifierService(
        settings=resolved_settings,
        repository=repository,
        notice_sender=notice_sender,
        state_store=state_store,
        classifier=classifier,
    )
    return AppRuntime(
        settings=resolved_settings,
        notifier_service=notifier_service,
        notice_sender=notice_sender,
        state_store=state_store,
    )
