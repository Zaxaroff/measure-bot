from app.database.connection import async_session
from app.database.models import User, Day_name, Exercise, Training, TrainingSession, TrainingResult
from sqlalchemy import and_, select, exists, update, desc, func
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone
      
# Добавление нового пользователя в БД
async def create_user(telegram_id, username, firstname, lastname):
    async with async_session() as session:
        existing_user = await session.scalar(
            select(User).where(
                and_(User.telegram_id == telegram_id, User.deleted_at.is_(None))
            ))
        if existing_user:
            return existing_user
        
        new_user = User(       
            telegram_id=telegram_id,
            username=username,
            firstname=firstname,
            lastname=lastname)
        
        session.add(new_user) # Добавление пользователя в БД
        await session.commit() # Обновление базы
        await session.refresh(new_user) # Чтобы объекты был актуальным из БД
        
        return new_user # Новый пользователь добавлен

# Получение пользователя    
async def get_user(telegram_id):
    async with async_session() as session:
        user = await session.scalar(
            select(User).where(
                and_(User.telegram_id == telegram_id, User.deleted_at.is_(None))
            )
        )
        return user

# Получение тренировочных дней пользователя  
async def get_days(user_id):
    async with async_session() as session:
        days = await session.scalars(
            select(Day_name)
            .where(
                and_(Day_name.user_id==user_id, Day_name.deleted_at.is_(None)))
            .order_by(Day_name.id))
        
        return days.all() # Возврат всех имеющихся дней по пользователю
    
# Получение тренировочного дня пользователя
async def get_day(day_id, user_id):
    async with async_session() as session:
        day = await session.scalar(
            select(Day_name)
            .where(
                and_(Day_name.user_id==user_id, Day_name.deleted_at.is_(None), Day_name.id==day_id)))
        
        return day

# Добавление дня в БД
async def add_day_name(day_name, user_id):
    async with async_session() as session:
        
        #Проверка на уже существующее имя
        exists_day = await session.scalar(
            select(Day_name)
            .where(and_(
                Day_name.user_id==user_id,
                Day_name.name.ilike(day_name),
                Day_name.deleted_at.is_(None)
            ))
        )
        
        if exists_day:
            return None
        
        new_day = Day_name(user_id=user_id, name=day_name)
        session.add(new_day) # Добавление дня в базу
        await session.commit() # Обновление базы
        await session.refresh(new_day) # Чтобы объекты был актуальным из БД
        return new_day
        
# Получение тренировочных упражнений
async def get_exercises(day_id):
    async with async_session() as session:
        exercises = await session.scalars(
            select(Exercise).where(
                and_(Exercise.day_name_id==day_id, Exercise.deleted_at.is_(None)))) # Поиск упражнений по ИД дня
        
        return exercises.all() # Возврат всех имеющихся упражнений по ИД дня
    
# Получение упражнения по ид
async def get_exercise(exercise_id):
    async with async_session() as session:
        exercise = await session.scalar(
            select(Exercise)
            .where(and_(
                Exercise.id==exercise_id, Exercise.deleted_at.is_(None)
                ))
            )
        
        return exercise

# Добавление упражнения в БД
async def add_exercise(name, day_name_id, user_id):
    async with async_session() as session:
        
        #Проверка на уже существующее имя
        exists_exercise = await session.scalar(
            select(Exercise)
            .where(and_(
                Exercise.user_id==user_id,
                Exercise.day_name_id==day_name_id,
                Exercise.name.ilike(name),
                Exercise.deleted_at.is_(None)
            ))
        )
        
        if exists_exercise:
            return None
        
        new_exercise = Exercise(user_id=user_id, name=name, day_name_id=day_name_id)
        session.add(new_exercise) # Добавление упражнения в базу
        await session.commit() # Обновление базы
        await session.refresh(new_exercise) # Чтобы объекты был актуальным из БД
        return new_exercise
    
# Получение дней без упражнений
async def get_days_without_exercises(user_id):
    async with async_session() as session:
        
        subq = (select(Exercise.id)
                .where(and_(Exercise.day_name_id == Day_name.id, Exercise.deleted_at.is_(None))))
        
        days_list = await session.scalars(
             select(Day_name)
            .join(User, Day_name.user_id == User.id)
            .where(and_(
                User.id == user_id, 
                User.deleted_at.is_(None),
                Day_name.deleted_at.is_(None)))
            .where(
                ~exists(subq)
                )
                .order_by(Day_name.id)
            )
        return days_list.all()
    
# Изменение наименования дня
async def update_day_name(day_id, new_name):
    async with async_session() as session:
        
        day = await session.scalar(
            select(Day_name)
            .where(and_(
                Day_name.id==day_id,
                Day_name.deleted_at.is_(None))
        ))
        
        if not day:
            return None
        
        duplicate = await session.scalar(
            select(Day_name)
            .where(and_(
                Day_name.user_id==day.user_id,
                Day_name.name.ilike(new_name),
                Day_name.deleted_at.is_(None),
                Day_name.id != day_id
            ))
        )
        
        if duplicate:
            return None
        
        day.name = new_name # Присваивание нового имени дню
        await session.commit() # Обновление имени
        await session.refresh(day) # Получение нового имени
        return day
    
# Удаление дня, вместе с упражнениями
async def deleted_day(day_id):
    async with async_session() as session:
        # Получение дня
        day = await session.scalar(
            select(Day_name)
            .where(and_(
                Day_name.id == day_id, Day_name.deleted_at.is_(None))
                   )
            )
        if not day:
            return False # День уже удален или не найден
        
        now = datetime.now(timezone.utc)
        
        # Проверяем есть ли упражнения в дне
        exercises_exist = await session.scalar(
            select(Exercise.id)
            .where(Exercise.day_name_id == day_id, Exercise.deleted_at.is_(None))
            )
             
        day.deleted_at = now # Удаление дня

        # Удаление упражнений в дне       
        if exercises_exist:
            await session.execute(
                update(Exercise)
                .where(and_(Exercise.day_name_id==day_id, Exercise.deleted_at.is_(None)))
                .values(deleted_at=now)
            )
       
        await session.commit()
        return True

# Изменение наименования упражнения
async def update_exercise_name(exercise_id, new_name):
    async with async_session() as session:
        exercise = await session.scalar(
            select(Exercise)
            .where(and_(
                Exercise.id==exercise_id,
                Exercise.deleted_at.is_(None))
                )
        )

        if not exercise:
            return None
        
        duplicate = await session.scalar(
            select(Exercise)
            .where(and_(
                Exercise.user_id==exercise.user_id,
                Exercise.name.ilike(new_name),
                Exercise.deleted_at.is_(None),
                Exercise.id != exercise_id
            ))
        )
        
        if duplicate:
            return None
        
        exercise.name = new_name # Присваивание нового имени упражнению
        await session.commit() # Обновление имени
        await session.refresh(exercise) # Получение нового имени
        return exercise

# Удаление упражнения
async def deleted_exercise(exercise_id):
    async with async_session() as session:
        # Получение упражнения
        exercise = await session.scalar(
            select(Exercise)
            .where(and_(
                Exercise.id == exercise_id, Exercise.deleted_at.is_(None))
                   )
        )
        if not exercise:
            return False # Упражнение уже удалено или не найдено
        
        # Удаление упражнения
        now = datetime.now(timezone.utc)
        exercise.deleted_at = now
                
        await session.commit()
        return True

# Создание или получение активной сессии
async def get_or_create_active_session(user_id, day_id):
    async with async_session() as session:
        existing = await session.scalar(
            select(TrainingSession)
            .where(
                TrainingSession.user_id == user_id,
                TrainingSession.day_name_id == day_id,
                TrainingSession.is_active == True
            )
        )
        
        if existing:
            return existing
        
        new_session = TrainingSession(
            user_id=user_id, 
            day_name_id=day_id, 
            started_at=datetime.now(timezone.utc), 
            is_active=True
        )

        session.add(new_session)
        
        await session.commit()
        await session.refresh(new_session) # Чтобы объекты был актуальным из БД
        return new_session

# Закрытие сессии
async def finish_session(session_id):
    async with async_session() as session:
        session_obj = await session.get(TrainingSession, session_id)

        if not session_obj:
            return None
        
        if not session_obj.is_active:
            return True
            
        session_obj.is_active = False
        session_obj.finished_at = datetime.now(timezone.utc) 
        
        await session.commit()
        return True

# Функция вывода номера подхода
async def get_next_set_number(session_id, exercise_id):
    async with async_session() as session:
        result = await session.scalar(
            select(func.max(Training.set_number))
            .where(
                Training.session_id == session_id,
                Training.exercise_id == exercise_id,
                Training.deleted_at.is_(None)
            )
        )
        return (result or 0) + 1

# Функция создания записи Training с весом, без reps (или reps=0)
async def add_weight(session_id, exercise_id, weight, user_id, day_name_id):
    async with async_session() as session:
        set_number = await get_next_set_number(session_id, exercise_id)
        new_training = Training(
            user_id=user_id,
            day_name_id=day_name_id,
            exercise_id=exercise_id,
            weight=weight,
            reps=0,  # пока повторения не заданы
            set_number=set_number,
            session_id=session_id
        )
        session.add(new_training)
        await session.commit() # Зафиксировать изменения
        await session.refresh(new_training) # Обновить объект
        return new_training  # объект с id

# Функция добавления reps в запись Training
async def add_reps(training_id, repetitions):
    async with async_session() as session:
        training = await session.scalar(
            select(Training)
            .where(Training.id == training_id))

        if not training:
            return False

        training.reps = repetitions
        training.updated_at = datetime.now(timezone.utc)

        await session.commit()
        return True

# Функция получения результатов тренировки
async def save_training_result(user_id, day_name_id, session_id):
    async with async_session() as session:
        result = await session.execute(
            select(func.sum(Training.weight * Training.reps))
            .where(Training.session_id == session_id, Training.deleted_at.is_(None))
        )

        total_weight = result.scalar() or 0

        new_result = TrainingResult(
            user_id=user_id,
            day_name_id=day_name_id,
            total_weight=total_weight,
            session_id=session_id
        )

        session.add(new_result)
        await session.commit()
        await session.refresh(new_result)
        return new_result

# Функция получения результата последней тренировки по выбранному дню
async def last_training(user_id, day_name_id):
    async with async_session() as session:
        last_result = await session.scalar(
            select(TrainingResult)
            .where(
                TrainingResult.user_id == user_id,
                TrainingResult.day_name_id == day_name_id,
                TrainingResult.deleted_at.is_(None)
            )
            .order_by(desc(TrainingResult.created_at))
        )

        return last_result

# Функция получения записанной тренировки
async def get_training_by_session(session_id):
    async with async_session() as session:
        results = await session.scalars(
            select(Training)
            .where(Training.session_id == session_id, Training.deleted_at.is_(None))
            .options(selectinload(Training.trainings_to_exercises))
            .order_by(Training.created_at)
        )
        return results.all()
    
# Функция получения записанных тренировок по дню
async def get_result_trainings_by_day(user_id, day_id):
    async with async_session() as session:
        results = await session.scalars(
            select(TrainingResult)
            .where(TrainingResult.user_id == user_id, TrainingResult.day_name_id == day_id, TrainingResult.deleted_at.is_(None))
            .order_by(TrainingResult.created_at)
        )
        return results.all()
    
# Функция удаления записи тренировки

async def deleted_training_record(session_id):
    async with async_session() as session:
        now = datetime.now(timezone.utc)
        
        # Сначала проверяем, есть ли вообще записи по этой сессии
        trainings_exist = await session.scalar(
            select(Training.id)
            .where(Training.session_id == session_id, Training.deleted_at.is_(None))
        )
        
        results_exist = await session.scalar(
            select(TrainingResult.id)
            .where(TrainingResult.session_id == session_id, TrainingResult.deleted_at.is_(None))
        )
        
        # Если нет ни одной записи — возвращаем False
        if not trainings_exist and not results_exist:
            return False
        
        # Проставляем у записей дату и время удаления в trainings
        await session.execute(
            update(Training)
            .where(Training.session_id == session_id, Training.deleted_at.is_(None))
            .values(deleted_at = now)
        )
        
        # Проставляем дату и время удаления у записей в results
        await session.execute(
            update(TrainingResult)
            .where(TrainingResult.session_id == session_id, TrainingResult.deleted_at.is_(None))
            .values(deleted_at = now)
        )
    
        await session.commit()
    
    return True
    
# Функция обновления подхода
async def update_training_set(training_id: int, weight: float, reps: int):
    async with async_session() as session:
        await session.execute(
            update(Training)
            .where(Training.id == training_id, Training.deleted_at.is_(None))
            .values(
                weight=weight,
                reps=reps,
                updated_at=datetime.now(timezone.utc)
            )
        )
        await session.commit()
        
# Функция записи и получения новых результатов тренировки
async def update_training_result(session_id):
    async with async_session() as session:
        # Считаем суммарный вес для данной сессии
        result = await session.execute(
            select(func.sum(Training.weight * Training.reps))
            .where(Training.session_id == session_id, Training.deleted_at.is_(None))
        )
        total_weight = result.scalar() or 0

        # Находим существующую запись TrainingResult
        existing_result = await session.scalar(
            select(TrainingResult).where(TrainingResult.session_id == session_id)
        )

        if not existing_result:
            # Если записи нет, просто возвращаем None
            return None

        # Обновляем total_weight
        existing_result.total_weight = total_weight

        await session.commit()
        await session.refresh(existing_result)
        return existing_result
    
# Функция удаления подхода в тренировке
async def deleted_set_training(training_id: int) -> bool:
    async with async_session() as session:

        training = await session.scalar(
            select(Training)
            .where(Training.id == training_id, Training.deleted_at.is_(None))
        )

        if not training:
            return False

        session_id = training.session_id
        now = datetime.now(timezone.utc)

        # Мягко удаляем выбранный подход
        await session.execute(
            update(Training)
            .where(Training.id == training_id)
            .values(deleted_at=now)
        )

        # Проверяем — остались ли ещё активные подходы
        remaining_sets = await session.scalars(
            select(Training)
            .where(
                Training.session_id == session_id,
                Training.deleted_at.is_(None)
            )
            .order_by(Training.set_number)
        )

        remaining_sets = list(remaining_sets)

        # Если подходов больше нет → удаляем TrainingResult
        if not remaining_sets:
            await session.execute(
                update(TrainingResult)
                .where(
                    TrainingResult.session_id == session_id,
                    TrainingResult.deleted_at.is_(None)
                )
                .values(deleted_at=now)
            )

            await session.commit()
            return True

        # Перенумеровываем оставшиеся подходы отдельно для каждого упражнения,
        # чтобы номера подходов разных упражнений не перемешивались
        next_number_by_exercise = {}
        for s in sorted(remaining_sets, key=lambda x: (x.exercise_id, x.set_number)):
            new_number = next_number_by_exercise.get(s.exercise_id, 1)
            await session.execute(
                update(Training)
                .where(Training.id == s.id)
                .values(set_number=new_number)
            )
            next_number_by_exercise[s.exercise_id] = new_number + 1

        await session.commit()
        return True