from aiogram.types import Message, CallbackQuery
from app.state import SettingsTrainingPlan as STP
from aiogram.fsm.context import FSMContext

import app.keyboards as kb
import app.database.requests as rq

async def show_days(message: Message, state: FSMContext, user_id):

    days = await rq.get_days(user_id)
    data = await state.get_data()
    action = data.get('action')
    days_add = data.get('days', []) # Извлекаем значения по ключу 'days', если ключ пустой, то days = []

    if days:
        
        if action == 'add_day':
            days_list = kb.get_days_selection_buttons(days_add, action)
            await message.answer(f'Выберите день для добавления упражнений ⬇️:', reply_markup=days_list)
            await state.set_state(STP.add_exercise)
        
        elif action == 'edit_day':
            days_list = kb.get_days_selection_buttons(days, action)
            await message.answer('Выберите день, который хотите изменить ⬇️', reply_markup=days_list)
            await state.set_state(STP.edit_day)
        
        elif action == 'start_training':
            days_list = kb.get_days_selection_buttons(days, action)
            await message.answer('Выберите день для начала тренировки ⬇️', reply_markup=days_list)

        elif action == 'training_records':
            days_list = kb.get_days_selection_buttons(days, action)
            await message.answer('Выберите день для просмотра записей тренировок ⬇️', reply_markup=days_list)
            await state.set_state(STP.view_training_records)

    else:
    # Если дней нет, то переводим в состояние на добавление дня
        await message.answer('❗️ Пока дней нет. Добавьте новый день.')
        await state.set_state(STP.add_day)
    
async def show_exercises(message: Message, state: FSMContext, day_id):
    data = await state.get_data()   
    action = data.get('action')
    is_training_started = data.get('is_training_started')
    exercises = await rq.get_exercises(day_id)

    if exercises:
        
        exercises_list = kb.get_exercises_selection_buttons(exercises, action, is_training_started)
        
        if action == 'edit_exercises':
            await message.answer('Выберите упражнение, которое хотите изменить ⬇️', reply_markup=exercises_list)
            
        elif action == 'start_training':
            await message.answer('Выберите упражнение, по которому хотите записать результаты ⬇️', reply_markup=exercises_list)  
    else:
    # Если упражнений нет, то переводим в состояние на добавление упражнения
        await message.answer('Пока нет упражнений для редактирования. Добавьте новое упражнение 🏋️‍♂️')
        await state.set_state(STP.add_exercise)
        await message.answer(f'Введите название упражнения, которое хотите добавить ⬇️')
  
# Список дат тренировок      
async def show_training_records_dates(message: Message, state: FSMContext, user_id, day_id):
    trainings = await rq.get_result_trainings_by_day(user_id, day_id)

    if not trainings:
        await message.answer(f'❗️ Пока нет записей тренировок по выбранному дню.')
        await state.update_data(action="training_records")
        await show_days(message, state, user_id)
        return
    
    dates_list = kb.get_trainings_selection_buttons(trainings)
    await message.answer('Выберите дату для просмотра записей тренировок ⬇️', reply_markup=dates_list)

# Составление текста после выбора даты записанной тренировки        
def render_training_text(training_data: dict, training_date) -> str:
    
    date_str = training_date.strftime("%d.%m.%Y")
    
    text = f'📅 <b>Запись тренировки от {date_str}</b>\n\n'

    for exercise in training_data.values():
        text += f'🏋️‍♂️ <b>{exercise["exercise_name"]}</b>\n'
        for s in exercise["sets"]:
            text += f'{s["set_number"]}. {s["weight"]} кг × {s["reps"]} повторений\n'
        text += '\n'

    return text

# Формиование словаря с тренировкой
def build_training_state(training):
    grouped = {}

    for s in training:
        grouped.setdefault(s.exercise_id, {
            "exercise_id": s.exercise_id,
            "exercise_name": s.trainings_to_exercises.name,
            "sets": []
        })

        grouped[s.exercise_id]["sets"].append({
            "training_id": s.id,
            "set_number": s.set_number,
            "weight": s.weight,
            "reps": s.reps
        })

    # Сортировка сетов
    for x in grouped.values():
        x["sets"] = sorted(x["sets"], key=lambda s: s["set_number"])

    return grouped
