from __future__ import annotations

from alembic import command


def test_models_and_migrations_agree(alembic_config) -> None:
    """alembic check raises if the models differ from the migrated schema."""
    command.check(alembic_config)
