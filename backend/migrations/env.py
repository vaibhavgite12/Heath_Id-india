from logging.config import fileConfig

from alembic import context

from app.core.config import get_settings
from app.database.session import make_engine
from app.models import Base

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _url():
    # Tests pass their own URL; otherwise use .env. The password is never written to alembic.ini.
    return config.attributes.get("url") or get_settings().database_url()


if context.is_offline_mode():
    context.configure(dialect_name="mysql", target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
