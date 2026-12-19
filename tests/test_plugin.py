import asyncio
import logging
import os
from pathlib import Path
from unittest import mock

import asyncpg
import pytest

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


@pytest.fixture
def project(pytester):
    """A project using pytest-pogo, with one migration, run through pytester."""

    def make(addopts: str = "") -> pytest.Pytester:
        pytester.makepyprojecttoml(
            f"""
            [tool.pogo]
            migrations = "./migrations"
            database_config = "{{POSTGRES_DSN}}"

            [tool.pytest.ini_options]
            asyncio_default_fixture_loop_scope = "function"
            addopts = "{addopts}"
            """,
        )
        migrations = pytester.mkdir("migrations")
        (migrations / f"{MIGRATION_ID}.sql").write_text(
            "-- pytester\n-- depends:\n\n-- migrate: apply\nCREATE TABLE pytester_one ();\n"
            "-- migrate: rollback\nDROP TABLE pytester_one;\n",
        )
        pytester.makepyfile(
            """
            import asyncio
            import logging

            import asyncpg

            first = {}


            def test_table_created(pogo_engine, pogo_config):
                async def tables():
                    db = await asyncpg.connect(pogo_config.database_dsn)
                    try:
                        return await db.fetchval("SELECT to_regclass('public.pytester_one') IS NOT NULL")
                    finally:
                        await db.close()

                assert asyncio.run(tables())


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


def test_migrations_rolled_back(project, postgres_dsn):
    # Synchronous: the inner run starts its own event loop, which can't run inside this test's.
    result = project().runpytest("-p", "no:random_order")

    result.assert_outcomes(passed=3)

    async def state():
        db = await asyncpg.connect(postgres_dsn)
        try:
            table = await db.fetchval("SELECT to_regclass('public.pytester_one')")
            stmt = "SELECT count(*) FROM public._pogo_migration WHERE migration_id = $1"
            return table, await db.fetchval(stmt, MIGRATION_ID)
        finally:
            await db.close()

    assert asyncio.run(state()) == (None, 0)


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
