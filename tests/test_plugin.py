import asyncio
import logging
import os
from pathlib import Path
from unittest import mock

import asyncpg
import pytest
from pogo_core.util import plugins

import pogo_migrate.config
import pytest_pogo


@pytest.fixture
def postgres_dsn():
    return os.environ["POSTGRES_DSN"]


def test_config_fixture(pogo_config):
    assert pogo_config == pogo_migrate.config.Config(
        migrations=Path.cwd() / "tests/migrations",
        database_config="{POSTGRES_DSN}",
        root_directory=Path.cwd(),
    )


@pytest.mark.usefixtures("pogo_engine")
async def test_engine_applies_migrations(pogo_config):
    db = await asyncpg.connect(pogo_config.database_dsn)
    stmt = """
    SELECT tablename
    FROM pg_tables
    WHERE  schemaname = 'public'
    ORDER BY tablename
    """
    results = await db.fetch(stmt)

    assert [r["tablename"] for r in results] == ["_pogo_migration", "_pogo_version", "table_one", "table_two"]


MIGRATION_ID = "20240101_01_abcde-pytester-migration"
PLUGIN_MIGRATION_ID = "20240101_01_fghij-pytester-plugin"


def write_migration(directory: Path, migration_id: str, table: str) -> None:
    directory.mkdir(exist_ok=True)
    (directory / f"{migration_id}.sql").write_text(
        f"-- {table}\n-- depends:\n\n-- migrate: apply\nCREATE TABLE {table} ();\n"
        f"-- migrate: rollback\nDROP TABLE {table};\n",
    )


@pytest.fixture
def project(pytester):
    """A project using pytest-pogo, with one migration, run through pytester.

    Its tests check `tables` exist while the session runs, on `pogo_connection` when the project overrides it.
    """

    def make(
        addopts: str = "",
        tables: tuple[str, ...] = ("pytester_one",),
        database_config: str = "{POSTGRES_DSN}",
    ) -> pytest.Pytester:
        pytester.makepyprojecttoml(
            f"""
            [tool.pogo]
            migrations = "./migrations"
            database_config = "{database_config}"

            [tool.pytest.ini_options]
            asyncio_default_fixture_loop_scope = "function"
            addopts = "{addopts}"
            """,
        )
        write_migration(pytester.path / "migrations", MIGRATION_ID, "pytester_one")
        pytester.makepyfile(
            f"""
            import logging
            import os

            import asyncpg
            import pytest

            first = {{}}


            @pytest.mark.asyncio(loop_scope="session")
            async def test_tables_created(pogo_engine, pogo_connection):
                db = pogo_connection or await asyncpg.connect(os.environ["POSTGRES_DSN"])
                try:
                    for table in {tables!r}:
                        assert await db.fetchval("SELECT to_regclass($1)", f"public.{{table}}") is not None, table
                finally:
                    if pogo_connection is None:
                        await db.close()


            def test_migrated(pogo_engine, pogo_config):
                # The pogo log level is only changed while migrations apply or roll back.
                assert logging.getLogger("pogo_core").level == logging.NOTSET
                first["config"] = pogo_config


            def test_config_loaded_once(pogo_engine, pogo_config):
                assert pogo_config is first["config"]
            """,
        )
        return pytester

    return make


def database_state(postgres_dsn: str, tables: tuple[str, ...], migration_ids: tuple[str, ...]) -> tuple:
    """The given tables that exist, and how many of the given migrations are recorded as applied."""

    async def state():
        db = await asyncpg.connect(postgres_dsn)
        try:
            existing = [t for t in tables if await db.fetchval("SELECT to_regclass($1)", f"public.{t}") is not None]
            # pogo's own tables are missing when the only run applied them in a transaction that was rolled back.
            if await db.fetchval("SELECT to_regclass('public._pogo_migration')") is None:
                return existing, 0
            stmt = "SELECT count(*) FROM public._pogo_migration WHERE migration_id = any($1::text[])"
            return existing, await db.fetchval(stmt, list(migration_ids))
        finally:
            await db.close()

    # Synchronous: the inner pytest runs start their own event loop, which can't run inside a test's.
    return asyncio.run(state())


def test_migrations_rolled_back(project, postgres_dsn):
    result = project().runpytest("-p", "no:random_order")

    result.assert_outcomes(passed=3)
    assert database_state(postgres_dsn, ("pytester_one",), (MIGRATION_ID,)) == ([], 0)


def test_plugin_migrations_applied(project, postgres_dsn, pytester, monkeypatch):
    write_migration(pytester.path / "plugin_migrations", PLUGIN_MIGRATION_ID, "pytester_plugin_one")
    plugin = plugins.Plugin(pytester.path / "plugin_migrations")
    monkeypatch.setattr(plugins, "discover_migrations", mock.Mock(return_value=[("pytester-plugin", plugin)]))

    result = project(tables=("pytester_one", "pytester_plugin_one")).runpytest("-p", "no:random_order")

    result.assert_outcomes(passed=3)
    tables, migration_ids = ("pytester_one", "pytester_plugin_one"), (MIGRATION_ID, PLUGIN_MIGRATION_ID)
    assert database_state(postgres_dsn, tables, migration_ids) == ([], 0)


def test_connection_override(project, postgres_dsn):
    # database_config names an unset variable: with an overriding connection it is not needed.
    pytester = project(database_config="{PYTEST_POGO_UNSET_DSN}")
    pytester.makeconftest(
        """
        import os

        import asyncpg
        import pytest_asyncio


        @pytest_asyncio.fixture(scope="session", loop_scope="session")
        async def pogo_connection():
            # Migrations applied inside one transaction, never committed.
            db = await asyncpg.connect(os.environ["POSTGRES_DSN"])
            transaction = db.transaction()
            await transaction.start()
            yield db
            await transaction.rollback()
            await db.close()
        """,
    )
    pytester.makepyfile(
        test_uncommitted="""
        import os

        import asyncpg
        import pytest


        @pytest.mark.asyncio(loop_scope="session")
        async def test_not_visible_elsewhere(pogo_engine):
            db = await asyncpg.connect(os.environ["POSTGRES_DSN"])
            try:
                assert await db.fetchval("SELECT to_regclass('public.pytester_one')") is None
            finally:
                await db.close()
        """,
    )

    result = pytester.runpytest("-p", "no:random_order")

    result.assert_outcomes(passed=4)
    assert database_state(postgres_dsn, ("pytester_one",), (MIGRATION_ID,)) == ([], 0)


@pytest.mark.parametrize("args", [("-v",), ("-v", "-v"), ("-vv",), ("--verbose",)])
def test_verbose_shows_migration_logs(project, args):
    # -rP shows the logs captured while the first test set up, and the last tore down, the session fixture.
    result = project().runpytest("-p", "no:random_order", "-rP", *args)

    result.assert_outcomes(passed=3)
    result.stdout.fnmatch_lines([f"*Applying {MIGRATION_ID}*", f"*Rolling back {MIGRATION_ID}*"])


@pytest.mark.parametrize("args", [(), ("-q",)])
def test_quiet_hides_migration_logs(project, args):
    result = project().runpytest("-p", "no:random_order", "-rP", *args)

    result.assert_outcomes(passed=3)
    result.stdout.no_fnmatch_line("*Applying*")
    result.stdout.no_fnmatch_line("*Rolling back*")


def test_verbosity_from_addopts(project):
    result = project(addopts="-v").runpytest("-p", "no:random_order", "-rP")

    result.assert_outcomes(passed=3)
    result.stdout.fnmatch_lines([f"*Applying {MIGRATION_ID}*"])


def test_live_logging_shows_migration_logs(project):
    # pytest raises verbosity to 1 for live logging, so migration progress shows with it.
    result = project().runpytest("-p", "no:random_order", "-o", "log_cli=true")

    result.assert_outcomes(passed=3)
    result.stdout.fnmatch_lines([f"*Applying {MIGRATION_ID}*", f"*Rolling back {MIGRATION_ID}*"])


@pytest.mark.parametrize(
    ("verbosity", "level"),
    [
        (-1, logging.ERROR),
        (0, logging.ERROR),
        (1, logging.WARNING),
        (2, logging.INFO),
        (3, logging.DEBUG),
        (5, logging.DEBUG),
    ],
)
def test_log_level(verbosity, level):
    config = mock.Mock(get_verbosity=mock.Mock(return_value=verbosity))

    assert pytest_pogo.log_level(config) == level
