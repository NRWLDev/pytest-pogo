from __future__ import annotations

import contextlib
import logging
import typing as t

import pytest
import pytest_asyncio
from pogo_core.util import testing

import pogo_migrate.config
from pogo_migrate.context import VERBOSITY

if t.TYPE_CHECKING:
    import asyncpg

# pogo-core logs migration progress on loggers under this name.
POGO_LOGGER = "pogo_core"


@contextlib.contextmanager
def pogo_log_level(level: int) -> t.Generator[None]:
    """Set the pogo-core log level, restoring the previous level afterwards.

    The records go through pytest's own log handling: shown live with `log_cli`, otherwise captured
    with the logs of the test whose setup or teardown applies or rolls back the migrations.
    """
    logger = logging.getLogger(POGO_LOGGER)
    previous = logger.level
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(previous)


def log_level(config: pytest.Config) -> int:
    """Map pytest's verbosity (`-v`, `-vv`, ..., `addopts` included) to a pogo log level, as `pogo -v` does."""
    verbosity = min(max(config.get_verbosity(), 0), max(VERBOSITY))
    return VERBOSITY[verbosity]


@pytest.fixture(scope="session")
def pogo_config() -> pogo_migrate.config.Config:
    return pogo_migrate.config.load_config()


@pytest.fixture(scope="session")
def pogo_connection() -> asyncpg.Connection | None:
    """Connection `pogo_engine` applies and rolls back migrations with.

    `None` opens a connection from the configured `database_config`. Override this fixture to use the project's own
    connection, from a session scoped fixture running on the session event loop (`loop_scope="session"`).
    """
    return None


# Declare the loop scope, so the fixture does not depend on the project's asyncio_default_fixture_loop_scope.
@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def pogo_engine(
    request: pytest.FixtureRequest,
    pogo_config: pogo_migrate.config.Config,
    pogo_connection: asyncpg.Connection | None,
) -> t.AsyncIterator[None]:
    """Apply the project's migrations, plugin migrations included, for the session and roll them back at the end."""
    options: dict[str, t.Any] = {
        "db": pogo_connection,
        # The configured database is only needed when no connection is given.
        "database_dsn": pogo_config.database_dsn if pogo_connection is None else None,
        "schema_name": pogo_config.schema,
        "include_plugins": True,
    }
    level = log_level(request.config)
    with pogo_log_level(level):
        await testing.apply(pogo_config.migrations, **options)

    yield

    with pogo_log_level(level):
        await testing.rollback(pogo_config.migrations, **options)
