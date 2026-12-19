# Pytest plugin for Pogo migrate - asyncpg migration tooling
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![image](https://img.shields.io/pypi/v/pytest-pogo.svg)](https://pypi.org/project/pytest-pogo/)
[![image](https://img.shields.io/pypi/l/pytest-pogo.svg)](https://pypi.org/project/pytest-pogo/)
[![image](https://img.shields.io/pypi/pyversions/pytest-pogo.svg)](https://pypi.org/project/pytest-pogo/)
![style](https://github.com/NRWLDev/pytest-pogo/actions/workflows/style.yml/badge.svg)
![tests](https://github.com/NRWLDev/pytest-pogo/actions/workflows/tests.yml/badge.svg)
[![codecov](https://codecov.io/gh/NRWLDev/pytest-pogo/branch/main/graph/badge.svg)](https://codecov.io/gh/NRWLDev/pytest-pogo)


Provides `pogo_engine` fixture which will apply local migrations at the start
of the test session, and roll them back at the end. Migrations from installed
pogo plugins are included, as `pogo apply` does. It is an async fixture
provided through `pytest-asyncio`, running on a session scoped event loop
whatever `asyncio_default_fixture_loop_scope` the project configures.

The `pogo_config` fixture provides the project's pogo configuration, loaded once
per test session. `pogo_engine` takes the migrations location, database and
schema from it.

## Using your own connection

By default `pogo_engine` opens its own connection to the configured
`database_config`. To apply the migrations on a connection your tests already
manage, override the `pogo_connection` fixture; the configured database is then
not needed. The override must be session scoped and run on the session event
loop. For example, to apply the migrations inside a transaction that is never
committed:

```python
import asyncpg
import pytest_asyncio


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def pogo_connection():
    db = await asyncpg.connect("postgres://...")
    transaction = db.transaction()
    await transaction.start()
    yield db
    await transaction.rollback()
    await db.close()
```

## Logs

`pytest-pogo` sets the level of pogo's migration logs from pytest's verbosity,
the same way `pogo -v` does, including verbosity set in `addopts`:

| Verbosity | Level |
|---|---|
| default, `-q` | `ERROR` |
| `-v` | `WARNING` (each migration applied or rolled back) |
| `-vv` | `INFO` |
| `-vvv` | `DEBUG` |

The logs go through pytest's own log handling. They are captured with the test
whose setup applies the migrations (the first test using `pogo_engine`) and the
one whose teardown rolls them back (the last), and shown when that test fails or
with `-rP`. With live logging (`log_cli = true`) they are shown as they happen;
pytest raises verbosity to at least `-v` for live logging, so each migration
applied or rolled back is shown.

If migrations don't appear to be applying correctly, run with `-vv -rP` (or
more `v`s) to see more.

## pytest-xdist

With [pytest-xdist](https://pypi.org/project/pytest-xdist/) each worker runs its
own test session, so each one applies the migrations at its start and rolls them
back at its end. Concurrent applies are safe, pogo serialises migration runs with
a database lock, but the first worker to finish rolls the migrations back while
the others are still running tests. Until this is handled, don't use
`pogo_engine` with xdist unless each worker has its own database.
