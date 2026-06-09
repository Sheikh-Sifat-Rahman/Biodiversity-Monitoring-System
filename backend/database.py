import logging
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = f"sqlite+aiosqlite:///{BASE_DIR / 'wildlife.db'}"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        yield session


MIGRATION_COLUMNS: list[tuple[str, str]] = [
    ("generic_type", "VARCHAR(64)"),
    ("specific_species", "VARCHAR(128)"),
    ("confidence_score", "FLOAT"),
]


LEGACY_COLUMN_MAP: list[tuple[str, str, str]] = [
    ("animal_group", "generic_type", "VARCHAR(64)"),
    ("species_name", "specific_species", "VARCHAR(128)"),
    ("confidence", "confidence_score", "FLOAT"),
]


async def _rebuild_wildlife_logs_table(conn) -> None:
    await conn.execute(
        text(
            """
            CREATE TABLE wildlife_logs_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                generic_type VARCHAR(64) NOT NULL,
                specific_species VARCHAR(128) NOT NULL,
                confidence_score FLOAT NOT NULL,
                timestamp DATETIME NOT NULL,
                image_path VARCHAR(512) NOT NULL
            )
            """
        )
    )
    await conn.execute(
        text(
            """
            INSERT INTO wildlife_logs_new (
                id, generic_type, specific_species, confidence_score, timestamp, image_path
            )
            SELECT
                id,
                COALESCE(generic_type, animal_group, 'Unknown'),
                COALESCE(specific_species, species_name, 'Unknown'),
                COALESCE(confidence_score, confidence, 0.0),
                timestamp,
                image_path
            FROM wildlife_logs
            """
        )
    )
    await conn.execute(text("DROP TABLE wildlife_logs"))
    await conn.execute(text("ALTER TABLE wildlife_logs_new RENAME TO wildlife_logs"))
    logger.info("Rebuilt wildlife_logs table with v3 schema.")


async def migrate_db() -> None:
    async with engine.begin() as conn:
        table_check = await conn.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='wildlife_logs'"
            )
        )
        if table_check.fetchone() is None:
            return

        column_result = await conn.execute(text("PRAGMA table_info(wildlife_logs)"))
        existing_columns = {row[1] for row in column_result.fetchall()}

        legacy_columns = {
            "species_name",
            "confidence",
            "scientific_name",
            "animal_group",
            "description",
        }
        has_legacy_schema = bool(existing_columns & legacy_columns)

        if has_legacy_schema:
            for column_name, column_type in MIGRATION_COLUMNS:
                if column_name not in existing_columns:
                    await conn.execute(
                        text(
                            f"ALTER TABLE wildlife_logs "
                            f"ADD COLUMN {column_name} {column_type}"
                        )
                    )
                    logger.info("Migrated database: added column '%s'.", column_name)

            column_result = await conn.execute(text("PRAGMA table_info(wildlife_logs)"))
            existing_columns = {row[1] for row in column_result.fetchall()}

            for legacy_column, new_column, _column_type in LEGACY_COLUMN_MAP:
                if legacy_column in existing_columns and new_column in existing_columns:
                    await conn.execute(
                        text(
                            f"UPDATE wildlife_logs "
                            f"SET {new_column} = {legacy_column} "
                            f"WHERE ({new_column} IS NULL OR {new_column} = '') "
                            f"AND {legacy_column} IS NOT NULL"
                        )
                    )

            await _rebuild_wildlife_logs_table(conn)


async def init_db() -> None:
    from models import WildlifeLog  # noqa: F401 — registers model metadata

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await migrate_db()
