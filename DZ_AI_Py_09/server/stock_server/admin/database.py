from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

# Путь к базе данных
BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE_URL = f"sqlite:///{BASE_DIR / 'ab_testing.db'}"

# Подключение к SQLite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Фабрика сессий
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Базовый класс моделей
Base = declarative_base()


# Получение сессии базы данных
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

def create_tables():
    # Импорт моделей нужен для регистрации таблиц в Base
    from . import models

    Base.metadata.create_all(bind=engine)