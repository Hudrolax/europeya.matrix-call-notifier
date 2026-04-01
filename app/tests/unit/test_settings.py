import pytest

from config.settings import Settings


def test_settings_accept_access_token_without_password() -> None:
    settings = Settings(
        SYNAPSE_DB_DSN="postgresql://synapse:test@localhost/synapse",
        SYNAPSE_BASE_URL="https://chat.hudnet.xyz",
        LOCAL_SERVER_NAME="chat.hudnet.xyz",
        SYNAPSE_ADMIN_ACCESS_TOKEN="token",
    )

    assert settings.synapse_admin_access_token == "token"


def test_settings_require_admin_auth_configuration() -> None:
    with pytest.raises(ValueError):
        Settings(
            SYNAPSE_DB_DSN="postgresql://synapse:test@localhost/synapse",
            SYNAPSE_BASE_URL="https://chat.hudnet.xyz",
            LOCAL_SERVER_NAME="chat.hudnet.xyz",
        )
