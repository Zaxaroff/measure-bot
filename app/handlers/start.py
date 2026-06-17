from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from app.state import SettingsTrainingPlan as STP

import app.keyboards as kb
import app.database.requests as rq


router = Router()

# Хендлер проверки пользователя в БД при старте и стартовое сообщение
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    # Проверка на нового пользователя
    user = await rq.get_user(message.from_user.id)
       
    # Если пользователь отсутствует
    if not user:
        user = await rq.create_user(message.from_user.id, 
                      message.from_user.username, 
                      message.from_user.first_name, 
                      message.from_user.last_name)
        
        await message.answer('Привет! Я помогаю записывать результаты тренировок и следить за прогрессом. Для начала необходимо настроить тренировочный план.\n\n'
                        'Нажмите кнопку <b>"Настроить тренировочный план"</b>', reply_markup=kb.start_keyboard)
        return
    
    # Если пользователь уже существует
    days = await rq.get_days(user.id) # Проверка на имеющиеся дни у пользователя
        
    if not days: # Если дней нет, то обычная настройка тренировчного плана
        await message.answer('Привет! Я помогаю записывать результаты тренировок и следить за прогрессом. Для начала необходимо настроить тренировочный план.\n\n'
                    'Нажмите кнопку <b>"Настроить тренировочный план"</b>', reply_markup=kb.start_keyboard)
        return
    
    # Проверяем пустые дни
    days_empty = await rq.get_days_without_exercises(user.id)

    if days_empty:
        # Готовим состояние, чтобы после выбора дня бот понял: добавляем упражнения
        await state.update_data(user_id=user.id, action='add_day')
        await state.set_state(STP.add_exercise)

        kb_empty_days = kb.get_days_selection_buttons(days_empty, 'add_day')
        await message.answer(
            'Привет! Обнаружены дни без упражнений. Вы не закончили настройку тренировочного плана\n'
            'Добавьте упражнения в незаполненные дни',
            reply_markup=kb_empty_days
        )
        return
            
    await message.answer('Привет! Выберите действие ⬇️', reply_markup=kb.main_menu_keyboard)

