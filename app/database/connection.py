from sqlalchemy.ext.asyncio import create_async_engine, AsyncAttrs, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import DATABASE_URL

# Создаем асинхронный движок
engine = create_async_engine(url=DATABASE_URL)

# Подключение к движку
async_session = async_sessionmaker(engine)

# Создаем базовый класс моделей
class Base(AsyncAttrs, DeclarativeBase):
    pass