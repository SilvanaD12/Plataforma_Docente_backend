"""MAT-P2: el repositorio de referentes crea su tabla en SQLite, que no corre migraciones.

Antes, guardar o leer referentes en una base SQLite nueva fallaba con «no such table: ep004_referentes».
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from platform5e.domain.generation.generation_plan import Referent
from platform5e.infrastructure.persistence.repositories import sqlalchemy_referent_repository as module
from platform5e.infrastructure.persistence.repositories.sqlalchemy_referent_repository import (
    SQLAlchemyReferentRepository,
)


@pytest.fixture
def engine(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'referents.db'}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(module, "engine", engine)
    monkeypatch.setattr(module, "SessionLocal", sessionmaker(autocommit=False, autoflush=False, bind=engine))
    yield engine
    engine.dispose()


def test_a_new_sqlite_database_gets_the_table_and_keeps_the_referents(engine):
    assert not inspect(engine).has_table("ep004_referentes")

    repository = SQLAlchemyReferentRepository()
    assert inspect(engine).has_table("ep004_referentes")

    referents = [
        Referent(name="Modelo OSI", description="Capas y funciones", fragment_ids=("frag-1", "frag-2")),
        Referent(name="TCP/IP", description="", fragment_ids=()),
    ]
    repository.replace_unit_referents("docente-1", "unidad-1", referents, document_id="doc-1")

    # Los de un mismo guardado comparten created_at y se desempatan por un id aleatorio: el orden no es fijo.
    saved = repository.get_unit_referents("docente-1", "unidad-1")
    assert sorted(saved, key=lambda r: r.name) == sorted(referents, key=lambda r: r.name)
    assert repository.get_unit_referents("docente-1", "otra-unidad") == []


def test_a_second_instance_reuses_the_existing_table(engine):
    first = SQLAlchemyReferentRepository()
    first.replace_unit_referents("docente-1", "unidad-1", [Referent(name="Subredes", description="CIDR")])

    second = SQLAlchemyReferentRepository()
    assert [r.name for r in second.get_unit_referents("docente-1", "unidad-1")] == ["Subredes"]
