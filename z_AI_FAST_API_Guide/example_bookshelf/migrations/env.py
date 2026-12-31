"""Alembic runs this file for every command. It answers two questions:

which database, and what should the tables look like?
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection, create_engine, pool

from bookshelf.config import get_settings
from bookshelf.db import models

config = context.config


def migrate(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=models.Base.metadata,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not set up in this example")

# The tests hand over their own connection; on the command line there is none.
given_connection = config.attributes.get("connection")
if given_connection is not None:
    migrate(given_connection)
else:
    fileConfig(config.config_file_name)
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        migrate(connection)
