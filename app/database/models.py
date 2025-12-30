from app.database.connection import Base, engine

from typing import Optional
from sqlalchemy import BigInteger, String, Integer, ForeignKey, Float, DateTime, Boolean
from sqlalchemy.orm import mapped_column, Mapped, relationship
from datetime import datetime, timezone

"""Модель пользователя"""

class User(Base):
    
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    telegram_id: Mapped[int] = mapped_column(BigInteger) # Телеграм ИД
    username: Mapped[Optional[str]] = mapped_column(String(150), nullable=True) # Никнейм в телеграме
    firstname: Mapped[Optional[str]] = mapped_column(String(150), nullable=True) # Имя
    lastname: Mapped[Optional[str]] = mapped_column(String(150), nullable=True) # Фамилия
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)) # Дата создания записи
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)) # Дата обновления записи
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True) # Дата удаления записи
    
    users_to_days_name: Mapped[list['Day_name']] = relationship(back_populates='days_name_to_users') # Связь с таблицей days_name
    users_to_exercises: Mapped[list['Exercise']] = relationship(back_populates='exercises_to_users') # Связь с таблице exersize
    users_to_trainings: Mapped[list['Training']] = relationship(back_populates='trainings_to_users') # Связь с таблицей trainings
    users_to_results: Mapped[list['TrainingResult']] = relationship(back_populates='results_to_users') # Связь с таблицей results
    users_to_training_sessions: Mapped[list['TrainingSession']] = relationship(back_populates='training_sessions_to_users') # Связь с таблицей training_sessions

    
"""Модель наименования тренировочных дней"""

class Day_name(Base):
    
    __tablename__ = 'days_name'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id')) # ИД пользователя
    name: Mapped[str] = mapped_column(String(150)) # Наименование тренировочного дня
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)) # Дата создания записи
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)) # Дата обновления записи
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True) # Дата удаления записи
    
    days_name_to_users: Mapped['User'] = relationship(back_populates='users_to_days_name') # Связь с таблицей users
    days_name_to_results: Mapped['TrainingResult'] = relationship(back_populates='results_to_days_name') # Связь с таблицей results
    days_name_to_trainings: Mapped[list['Training']] = relationship(back_populates='trainings_to_days_name') # Связь с таблицей trainings    
    days_name_to_training_sessions: Mapped[list['TrainingSession']] = relationship(back_populates='training_sessions_to_days_name') # Связь с таблицей training_sessions


"""Модель наименования упражнений"""

class Exercise(Base):
    
    __tablename__ = 'exercises'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id')) # ИД пользователя
    name: Mapped[str] = mapped_column(String(150)) # Наименование упражнения
    day_name_id: Mapped[int] = mapped_column(Integer, ForeignKey('days_name.id')) # ИД тренировочного дня
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc)) # Дата создания записи
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)) # Дата обновления записи
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True) # Дата удаления записи
    
    exercises_to_users: Mapped['User'] = relationship(back_populates='users_to_exercises') # Связь с таблицей users
    exercises_to_trainings: Mapped[list['Training']] = relationship(back_populates='trainings_to_exercises') # Связь с таблицей training
    
    
"""Модель выполнения тренировок"""

class Training(Base):
    
    __tablename__ = 'trainings'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id')) # ИД пользователя
    day_name_id: Mapped[int] = mapped_column(Integer, ForeignKey('days_name.id')) # ИД тренировочного дня
    exercise_id: Mapped[int] = mapped_column(Integer, ForeignKey('exercises.id')) # ИД упражнения
    weight: Mapped[float] = mapped_column(Float) # Вес снаряда
    reps: Mapped[int] = mapped_column(Integer) # Количество повторений
    set_number: Mapped[int] = mapped_column(Integer) # Номер подхода
    session_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey('training_sessions.id'), nullable=True) # ИД сессии
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc)) # Дата создания записи
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)) # Дата обновления записи
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True) # Дата удаления записи
    
    trainings_to_users: Mapped['User'] = relationship(back_populates='users_to_trainings') # Связь с таблицей users
    trainings_to_days_name: Mapped['Day_name'] = relationship(back_populates='days_name_to_trainings') # Связь с таблицей days_name
    trainings_to_exercises: Mapped['Exercise'] = relationship(back_populates='exercises_to_trainings') # Связь с таблицей exercises
    trainings_to_training_sessions: Mapped['TrainingSession'] = relationship(back_populates='training_sessions_to_trainings') # Связь с таблицей training_sessions


"""Результат за тренировку"""

class TrainingResult(Base):

    __tablename__ = 'results'

    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id')) # ИД пользователя
    day_name_id: Mapped[int] = mapped_column(Integer, ForeignKey('days_name.id')) # ИД дня
    total_weight: Mapped[float] = mapped_column(Float) # Общий тоннаж поднятый за тренировку
    session_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey('training_sessions.id'), nullable=True) # ИД сессии за тренировку
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc)) # Дата создания записи
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)) # Дата обновления записи
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True) # Дата удаления записи

    results_to_users: Mapped['User'] = relationship(back_populates='users_to_results') # Связь с таблицей users
    results_to_days_name: Mapped['Day_name'] = relationship(back_populates='days_name_to_results') # Связь с таблицей days_name
    results_to_training_sessions: Mapped['TrainingSession'] = relationship(back_populates='training_sessions_to_results') # Связь с таблицей results

"""Тренировочная сессия"""
class TrainingSession(Base):

    __tablename__ = 'training_sessions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True) # ИД таблицы
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id')) # ИД пользователя
    day_name_id: Mapped[int] = mapped_column(Integer, ForeignKey('days_name.id')) # ИД дня
    
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc)) # Дата создания сессии
    
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), 
        nullable=True) # Дата завершения сессии

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False) # Активность сессии

    training_sessions_to_users: Mapped['User'] = relationship(back_populates='users_to_training_sessions') # Связь с таблицей users
    training_sessions_to_trainings: Mapped[list['Training']] = relationship(back_populates='trainings_to_training_sessions') # Связь с таблицей trainings
    training_sessions_to_days_name: Mapped['Day_name'] = relationship(back_populates='days_name_to_training_sessions') # Связь с таблицей days_name
    training_sessions_to_results: Mapped['TrainingResult'] = relationship(back_populates='results_to_training_sessions') # Связь с таблицей 

async def create_table():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)