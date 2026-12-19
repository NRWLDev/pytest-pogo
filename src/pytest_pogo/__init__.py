from __future__ import annotations

import contextlib
import logging
import typing as t

import pytest
import pytest_asyncio

import pogo_migrate.config
import pogo_migrate.testing
from pogo_migrate.context import VERBOSITY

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


# Declare the loop scope, so the fixture does not depend on the project's asyncio_default_fixture_loop_scope.
@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def pogo_engine(request: pytest.FixtureRequest) -> t.AsyncIterator[None]:
    level = log_level(request.config)
    with pogo_log_level(level):
        await pogo_migrate.testing.apply()

    yield

    # Rollback all migrations
    with pogo_log_level(level):
        await pogo_migrate.testing.rollback()
