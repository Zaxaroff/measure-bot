from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message, CallbackQuery
from app.state import SettingsTrainingPlan as STP
from aiogram.fsm.context import FSMContext

import app.keyboards as kb
import app.database.requests as rq
import app.utils.training_plan as tp

router = Router()

# Настройка тренировочного плана
@router.message(F.text == '✏️ Настроить тренировочный план')
async def setup_training_plan(message: Message, state: FSMContext):
    user = await rq.get_user(message.from_user.id) # Получение ИД пользователя
    days = await rq.get_days(user.id) # Получение дней
    
    if not user:
        await message.answer('Пользователь не найден. Введите /start.')
        return
    else:
        await state.update_data(user_id=user.id) # Сохранение user_id в памяти
    
    if not days:
        await state.update_data(action='add_day') # Создаем в памяти состояние добавления дня
        await message.answer('Введите наименование нового тренировочного дня ⬇️')
        await state.set_state(STP.add_day) # Перевод в состояние добавления дня
    
    else:
        all_days = await rq.get_days(user.id)
        training_plan = ['📋 <b>Ваш тренировочный план:</b>\n']
        for d in all_days:
            exercises_in_day = await rq.get_exercises(d.id)
            if exercises_in_day:
                ex_list = '\n'.join(f'• {ex.name}' for ex in exercises_in_day)
                training_plan.append(f'🏋️‍♂️ <b>{d.name}</b>\n{ex_list}\n')
            else:
                training_plan.append(f'🏋️‍♂️ <b>{d.name}</b>\n⚠️ Упражнения не добавлены\n')
        
        result_text = '\n'.join(training_plan)
        await message.answer(result_text)
        await message.answer('Вы хотите добавить тренировочный день или изменить существующие?', reply_markup=kb.add_or_edit_day_in_training_plan_keyboard)
        await state.set_state(STP.add_or_edit_day)

# Ввод нового дня    
@router.message(STP.add_day)
async def add_training_day(message: Message, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id') # Получаем ИД пользователя
    
    new_day = await rq.add_day_name(message.text, user_id) # Добавление дня
    days_list = data.get('days', []) # Пустой список или заполненные дни
    
    #Если имя дня занято
    if new_day is None:
        await message.answer(f'⚠️ День с названием <b>{message.text}</b> уже существует.\n'
                             'Введите другое название.'
        )
        return

    days_list.append(new_day) #Добавление нового дня
    await state.update_data(days=days_list) # Обновляем список
    
    await message.answer(f'<b>🎉 Готово! День "{message.text}" успешно добавлен</b>.\n\n'
                         'Добавьте еще один день или нажмите на кнопку <b>Готово</b>,\n'
                         'чтобы перейти к упражнениям.', reply_markup=kb.add_day_keyboards)

# Добавление упражнений в день
@router.message(STP.add_exercise)
async def enter_exercise_name(message: Message, state: FSMContext):
    data = await state.get_data() # Обращение к данным, сохранённым в контексте состояния пользователя
    day_id = data.get('select_day_id') # Получаем из состояния ранее сохранённый идентификатор дня
    user_id = data.get('user_id') # Получаем из состояния идентификатор пользователя
    
    if not day_id:
        await message.answer('День не выбран. Пожалуйста, выберите день снова.')
        
    new_exercise = await rq.add_exercise(message.text, day_id, user_id) # Добавление нового упражнения
    
    #Если имя упражнения уже занято
    if new_exercise is None:
        await message.answer(f'⚠️ Упражнение <b>{message.text}</b> уже существует в этом дне.\nВведите другое название.')
        return
    
    exercises = data.get('exercises', []) # Создаем список или получаем данные списка
    exercises.append(new_exercise.name) # Добавляем новое упражнение в список
    await state.update_data(exercises=exercises) # Обновляем список
    
    await message.answer(f'<b>🎉 Готово! Упражнение "{new_exercise.name}" добавлено.</b>\n\n'
                         'Добавьте еще одно упражнение или нажмите <b>Готово</b>.', reply_markup=kb.add_exercise_keyboards)

# Callback на завершение добавления дней (кнопка 'Готово')
@router.callback_query(F.data == 'done_days')
async def callback_done_days(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data() # Обращение к данным, сохранённым в контексте состояния пользователя
    user_id = data.get('user_id')
    
    await tp.show_days(callback.message, state, user_id)
    await callback.answer()
    
# Callback на завершение добавления упражнений в день (кнопка 'Готово')
@router.callback_query(F.data == 'done_ex')
async def callback_done_exercise(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data() # Обращение к данным, сохранённым в контексте состояния пользователя
    exercises = data.get('exercises', []) # Извлекаем значения по ключу 'exercises', если ключ пустой, то exercises = []
    user_id = data.get('user_id') # Получаем ИД пользователя
    day_name = data.get('select_day_name') # Получаем имя дня
    action = data.get('action')
    
    # Вывод упражнения в чат
    if exercises:
        text = f'✅ Вы добавили упражнения в день:\n\n🏋️‍♂️<b>{day_name}:</b>\n' + '\n'.join(f'• {ex}' for ex in exercises)
    else:
        text = f'⚠️ В день <b>{day_name}</b> пока не добавлено ни одного упражнения.'
        
    await callback.message.answer(text)
    
    await state.update_data(exercises=[]) # Очищаем список упражнений
    
    # Проверка на пустые дни без упражнений
    remaining_day = await rq.get_days_without_exercises(user_id)

    if remaining_day:
        kb_days = kb.get_days_selection_buttons(remaining_day, action)
        await callback.message.answer('Выберите следующий день для добавления упражнений ⬇️', reply_markup=kb_days)
    else:
    # Вывод итогового результата в чат по тренировочному плану
        all_days = await rq.get_days(user_id)
        result = ['✅ <b>Ваш тренировочный план готов!</b>\n']
        for d in all_days:
            exercises_in_day = await rq.get_exercises(d.id)
            if exercises_in_day:
                ex_list = '\n'.join(f'• {ex.name}' for ex in exercises_in_day)
                result.append(f'🏋️‍♂️ <b>{d.name}</b>\n{ex_list}\n')
            else:
                result.append(f'🏋️‍♂️ <b>{d.name}</b>\n⚠️ Упражнения не добавлены\n')
        
        
        result_text = '\n'.join(result)
        result_text += ('\n➡️ Вы можете <b>начать тренировку</b>, изменить <b>тренировочный план</b> или посмотреть на текущий <b>прогресс тренировок</b>.')
        
        await callback.message.answer(result_text, reply_markup=kb.main_menu_keyboard)
        await state.clear() # Очищаем состояния
    
    await callback.answer()

# Callback на добавление или изменение дня в тренировочном плане
@router.callback_query(STP.add_or_edit_day)
async def callback_add_or_edit_day(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    callback_data = callback.data
    
    if callback_data == 'add_day':
        await state.update_data(days=[], action='add_day') # Создаем в памяти временный список для хранения названий дней и сохраняем состояние action = add_day
        await callback.message.answer('Введите наименование нового тренировочного дня ⬇️')
        await state.set_state(STP.add_day) # Перевод в состояние добавления дня
        
    elif callback_data == 'edit_day':
        await state.update_data(action='edit_day')
        await tp.show_days(callback.message, state, user_id)
        
    elif callback_data == 'cancel_day':
        await callback.message.answer('➡️ Вы можете <b>начать тренировку</b>, изменить <b>тренировочный план</b> или посмотреть на текущий <b>прогресс тренировок</b>.')        
        await state.clear()
    
    await callback.answer()

# Callback на выбор дня при добавлении упражнений и изменении дня
@router.callback_query(F.data.startswith('select_day:'))
async def callback_select_day(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    # Извлечь ид дня из callback data
    payload = callback.data.split(':', 1) # Разбиваем 'select_day:1' на ['select_day', '1']
    if len(payload) != 2:
        await callback.answer('Неверные данные. Попробуйте снова.')
        return

    try:
        day_id = int(payload[1]) # ИД дня из инлайн кнопки
    except:
        await callback.answer('Неверный идентификатор дня.')
        return
        
    # Получаем ид дня
    day = await rq.get_day(day_id, user_id)

    if not day:
        await callback.message.answer('⚠️ День не найден!')
        await callback.answer()
        return
    
    data = await state.get_data() # Получение состояния
    action = data.get('action')
    await state.update_data(select_day_id=day.id, select_day_name=day.name) # Сохраняем выбранный день в FSM 
    
    if action == 'add_day':
        # Просим ввести название упражнения
        await callback.message.answer(f'Вы выбрали день:\n🏋️‍♂️<b>{day.name}</b>\n\n'
                                    'Введите название упражнения, которое хотите добавить ⬇️')
    
    elif action == 'edit_day':
        # Отображаем список доступных изменений
        await callback.message.answer(f'Вы выбрали день: <b>{day.name}</b>\n'
            'Что вы хотите изменить?', reply_markup=kb.edit_training_plan_keyboard)
    
    elif action == 'start_training':
        # Отображаем список упражнений для начала тренировки
        session = await rq.get_or_create_active_session(user_id, day.id) # Открытие сессии или получени уже созданной
        await state.update_data(session_id=session.id)    
        await callback.message.answer(f'Вы выбрали день: <b>{day.name}</b>')
        await tp.show_exercises(callback.message, state, day.id)
    
    elif action == 'training_records':
        # Отображаем список записанных дат тренировок по дню тренировки
        await callback.message.answer(f'Вы выбрали день: <b>{day.name}</b>')
        await tp.show_training_records_dates(callback.message, state, user_id, day.id)
            
    await callback.answer()

# Callback на изменение дня   
@router.callback_query(STP.edit_day)
async def callback_edit_day_action(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    day_id = data.get('select_day_id')
    callback_data = callback.data
    
    if callback_data == 'rename_day': # Переименование дня
        await callback.message.answer('Введите новое наименование дня ⬇️')
        await state.update_data(action_type='rename_day')
        await state.set_state(STP.waiting_new_name)
        
    elif callback_data == 'delete_day': # Удаление дня
        await callback.message.answer('Вы уверены, что хотите удалить день?\nВсе упражнения в нем будут удалены.', reply_markup=kb.deleted_day_keyboards)
        await state.set_state(STP.confirm_delete)
        
    elif callback_data == 'back_to_days': # Кнопка назад к списку дней
        await state.update_data(action='edit_day')
        await tp.show_days(callback.message, state, user_id)
    
    elif callback_data == 'edit_exercises': # Изменение упражнений в дне
        await state.update_data(action='edit_exercises')
        await state.set_state(STP.edit_exercise)
        await tp.show_exercises(callback.message, state, day_id)
        
    elif callback_data == 'add_exercise':
        await state.update_data(action='add_exercise')
        await callback.message.answer('Введите название упражнения, которое хотите добавить ⬇️')
        await state.set_state(STP.add_exercise)
    
    elif callback_data == 'back_edit_training_plan': # При завершении настройки тренировочного плана
        await callback.message.answer('Вы хотите добавить тренировочный день или изменить существующие?', reply_markup=kb.add_or_edit_day_in_training_plan_keyboard)
        await state.set_state(STP.add_or_edit_day)
        
    await callback.answer()
    
@router.message(STP.waiting_new_name) # Хэндлер на переименование дня или упражнения
async def waiting_new_name(message: Message, state: FSMContext):
    data = await state.get_data()
    day_id = data.get('select_day_id')
    user_id = data.get('user_id')
    exercise_id = data.get('select_exercise_id')
    action_type = data.get('action_type')
    
    new_name = message.text.strip()
    
    if action_type == 'rename_day': # Если событие изменения наименования дня
            
            updated = await rq.update_day_name(day_id, new_name) # Обновление в базе нового наименования
            
            if updated:
                await message.answer(f'✅ День успешно переименован в <b>{new_name}</b>.')
            else:
                await message.answer('⚠️ Ошибка при изменении. Попробуйте другое название.')

            await state.update_data(action_type=None, action='edit_day') # Очищение action_type и проставление action='edit_day'
            await tp.show_days(message, state, user_id) # Отображение списка дней для изменений
    
    elif action_type == 'rename_exercise': # Если событие изменения наименования упражнения
            
            updated = await rq.update_exercise_name(exercise_id, new_name) # Обновление в базе нового наименования
            
            if updated:
                await message.answer(f'🎉 <b>Готово! Упражнение успешно переименовано в "{new_name}"</b>.')
            else:
                await message.answer('⚠️ Ошибка при изменении. Попробуйте другое название.')
            
            await state.update_data(action_type=None) # Очищение action_type
            await state.set_state(STP.edit_exercise)
            await tp.show_exercises(message, state, day_id) # Отображение списка упражнений для изменений
    
@router.callback_query(STP.confirm_delete) # Подтверждение удаления дня или упражнения
async def callback_delete_day(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    day_id = data.get('select_day_id')
    exercise_id = data.get('select_exercise_id')
    user_id = data.get('user_id')
    session_id = data.get('session_id')
    action = callback.data

    if action == 'deleted_day_confirm': # Удаление дня
        deleted = await rq.deleted_day(day_id)
        if deleted:
            await callback.message.answer('✅ День и все упражнения в нём удалены.')
        else:
            await callback.message.answer('⚠️ Не удалось удалить день. Возможно, он уже был удалён.')
       
        await state.update_data(action='edit_day')
        await tp.show_days(callback.message, state, user_id)
    
    elif action == 'deleted_day_cancel': # Отмена удаления дня
        await state.update_data(action='edit_day')
        await tp.show_days(callback.message, state, user_id)
    
    elif action == 'deleted_exercise_confirm': # Удаление упражнения
        deleted = await rq.deleted_exercise(exercise_id)
        if deleted:
            await callback.message.answer('✅ Упражнение удалено.')
        else:
            await callback.message.answer('⚠️ Не удалось удалить упражнение. Возможно, оно уже было удалёно.')
            
        await state.set_state(STP.edit_exercise) 
        await tp.show_exercises(callback.message, state, day_id)

    elif action == 'deleted_exercise_cancel': # Отмена удаления упражнения
        await state.set_state(STP.edit_exercise)
        await tp.show_exercises(callback.message, state, day_id)    
        
    elif action == 'deleted_training_record': # Удаление записи тренировки
        deleted = await rq.deleted_training_record(session_id)
        if deleted:
            await callback.message.answer('✅ Запись тренировки удалена!')
            await state.set_state(STP.view_training_records)
            await tp.show_training_records_dates(callback.message, state, user_id, day_id)
        else:
            await callback.message.answer('⚠️ Запись тренировки не найдена. Попробуйте снова!')
            
    elif action == 'deleted_training_record_cancel': # Отмена удаления записи тренировки
        training_data = data.get("training_data")  
        training_date = data.get("training_date")
        
        text = tp.render_training_text(training_data, training_date)
        await state.set_state(STP.view_training_records)
        await callback.message.answer(text, reply_markup=kb.edit_training_records_keyboard)
        await callback.answer()
        
    elif action == 'deleted_set_training': # Удаления подхода в записи тренировки
        set_info = data.get("edit_set")  # тут должны лежать данные выбранного подхода
        if not set_info:
            await callback.message.answer("⚠️ Ошибка: не выбрана запись для удаления.")
            await callback.answer()
            return

        training_set = set_info["training_id"]
        # Сначала удаляем подход, и только потом пересчитываем тоннаж,
        # иначе в итог попадёт вес уже удаляемого подхода
        deleted = await rq.deleted_set_training(training_set)
        if not deleted:
            await callback.message.answer('⚠️ Подход не найден. Попробуйте снова.')
            await callback.answer()
            return

        await rq.update_training_result(session_id)

        # Обновляем отображение записи тренировки
        training = await rq.get_training_by_session(session_id)
        
        if not training:
            await callback.message.answer('✅ Все подходы по выбранной тренировке удалены!')
            await tp.show_training_records_dates(callback.message, state, user_id, day_id)
            await callback.answer()
            return
        
        training_date = training[0].created_at        
        state_training = tp.build_training_state(training)
        await state.update_data(training_data=state_training, training_date=training_date)
        text = tp.render_training_text(state_training, training_date)
        await callback.message.answer(text, reply_markup=kb.edit_training_records_keyboard)
        await state.set_state(STP.view_training_records)
        
    elif action == 'deleted_set_training_cancel': # Отмена удаления подхода     
        data = await state.get_data()
        training_data = data.get("training_data")
        exercise_id = data.get("edit_exercise_id")

        if not training_data or not exercise_id:
            await callback.message.answer("⚠️ Не удалось восстановить список подходов. Попробуйте снова.")
            await callback.answer()
            return

        exercise = training_data.get(exercise_id)
        if not exercise:
            await callback.message.answer("⚠️ Упражнение не найдено. Попробуйте снова.")
            await callback.answer()
            return

        await callback.message.answer(
            f'Упражнение: <b>{exercise["exercise_name"]}</b>\n'
            f'Выберите подход для изменения ⬇️',
            reply_markup=kb.get_sets_keyboard(exercise["sets"])
        )

        # Возвращаемся в состояние просмотра записи тренировки
        await state.set_state(STP.view_training_records)
    
    await callback.answer()

# Callback на выбор упражнения пользователем при его изменении
@router.callback_query(F.data.startswith('select_exercise:'))
async def callback_select_exercise(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data() # Получение состояния
    action = data.get('action') # Получение параметра состояния упражнения: изменение или начало записи тренировки
    
    # Извлечь ид упражнения из callback data
    payload = callback.data.split(':', 1) # Разбиваем 'select_exercise:1' на ['select_exercise', '1']
    if len(payload) != 2:
        await callback.answer('Неверные данные. Попробуйте снова.')
        return
    
    try:
        exercise_id = int(payload[1]) # ИД упражнения из инлайн кнопки
    except:
        await callback.answer('Неверный идентификатор упражнения.')
        return
        
    # Получаем объект упражнения
    exercise = await rq.get_exercise(exercise_id)
    
    if not exercise:
        await callback.answer('Упражнение не найдено.')
        return
    
    if action == 'edit_exercises':
        # Сохраняем выбранное упражнение в FSM и переводим в состояние изменения упражнений
        await state.update_data(select_exercise_id=exercise.id)
        await callback.message.answer(f'Вы выбрали упражнение: <b>{exercise.name}</b>.\n'
            'Что вы хотите изменить?', reply_markup=kb.edit_exercise_in_day_keyboard) 

    elif action == 'start_training':
        # Сохраняем выбранное упражнение в FSM и переводим в состояние начала тренировки
        await state.update_data(select_exercise_id=exercise.id, exercise_name=exercise.name)
        await callback.message.answer(f'Вы выбрали упражнение: <b>{exercise.name}</b>.\n'
            'Введите поднятый вес ⬇️')
        await state.set_state(STP.input_weight)
    
    elif action == 'edit_training_records':
        await state.update_data(edit_exercise_id=exercise.id)

        training_data = data.get("training_data")
        sets = training_data[exercise.id]["sets"]

        await callback.message.answer(
            f'Вы выбрали упражнение: <b>{exercise.name}</b>\nВыберите подход для изменения ⬇️',
            reply_markup=kb.get_sets_keyboard(sets)
        )

    await callback.answer()

# Callback на получение состояния действия с упражнением (выбор пользователя)
@router.callback_query(STP.edit_exercise)
async def callback_edit_exercise(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    day_id = data.get('select_day_id')
    day_name = data.get('select_day_name') # Получаем имя дня
    callback_data = callback.data

    if callback_data == 'rename_exercise': # Переименование упражнения
        await callback.message.answer('Введите новое наименование упажнения ⬇️')
        await state.update_data(action_type='rename_exercise')
        await state.set_state(STP.waiting_new_name)
        
    elif callback_data == 'delete_exercise': # Удаление упражнения
        await callback.message.answer('Вы уверены, что хотите удалить упражнение?', reply_markup=kb.deleted_exercise_keyboard)
        await state.set_state(STP.confirm_delete)
        
    elif callback_data == 'back_to_exercises': # Кнопка назад к списку упражнений
        await tp.show_exercises(callback.message, state, day_id)
        
    elif callback_data == 'back_to_edit_day':
        await state.set_state(STP.edit_day)
        await callback.message.answer(f'Вы выбрали день: <b>{day_name}</b>\n'
            'Что вы хотите изменить?', reply_markup=kb.edit_training_plan_keyboard)
    
    await callback.answer()
    

# Начало тренировки
@router.message(F.text == '🏋️ Начать тренировку')
async def start_training(message: Message, state: FSMContext):
    
    user = await rq.get_user(message.from_user.id) # Получение ИД пользователя
    await state.update_data(user_id=user.id, action='start_training')
    await tp.show_days(message, state, user.id) # Получение дней

@router.callback_query(F.data == "back_to_days_start_training")
async def back_to_days_training(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')

    # Возвращаем список дней
    await tp.show_days(callback.message, state, user_id)
    await callback.answer()
    
@router.callback_query(F.data == "cancel_training_start")
async def cancel_training(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer('⚠️ Отмена начала тренировки.')
    await state.clear()   
    await callback.answer()

# Хэндлер на ввод веса
@router.message(STP.input_weight)
async def input_weight(message: Message, state: FSMContext):
    data = await state.get_data()
    exercise_id = data.get('select_exercise_id')
    day_id = data.get('select_day_id')
    user_id = data.get('user_id')
    session_id = data.get('session_id')

    try:
        weight = float(message.text.strip().replace(",", "."))
    except ValueError:
        await message.answer(f'⚠️ Введите корректный вес. Например: 45.5.')
        return

    if weight <= 0:
        await message.answer('⚠️ Вес должен быть больше нуля!')
        return

    training = await rq.add_weight(session_id, exercise_id, weight, user_id, day_id) # Запись повторения

    if not training:
        await message.answer(f'⚠️ Не удалось записать данные. Начните заново или попробуйте.')
        return

    await state.update_data(training_id=training.id)
    await message.answer(f'Введите количество повторений ⬇️')
    await state.set_state(STP.input_reps)

# Хандлер на ввод повторений
@router.message(STP.input_reps)
async def input_reps(message: Message, state: FSMContext):
    data = await state.get_data()
    training_id = data.get('training_id')
    exercise_name = data.get('exercise_name')
    session_id = data.get('session_id')

    try:
        reps = int(message.text)
    except ValueError:
        await message.answer(f'⚠️ Введите целое число, например: 8.')
        return

    if reps <= 0:
        await message.answer('⚠️ Количество повторений должно быть больше нуля!')
        return

    add_reps = await rq.add_reps(training_id, reps)

    if not add_reps:
        await message.answer('⚠️ Ошибка при сохранении повторений.')
        return

    training = await rq.get_training_by_session(session_id)
    if not training:
        await message.answer('⚠️ Не удалось получить данные о тренировке!')
        return
    
    grouped = {}
    
    for set in training:
        grouped.setdefault(set.exercise_id, []).append(set)
        
    text = '<b>Список выполненных упражнений ⬇️</b>\n\n'
    
    for exercise_id, sets in grouped.items():
        # получаем название упражнения через relationship
        exercise_name = sets[0].trainings_to_exercises.name
        
        text += f'🏋️‍♂️ <b>{exercise_name}</b>\n'
        
        #сортируем по номеру подхода
        sets_sorted = sorted(sets, key=lambda x: x.set_number)
        for set in sets_sorted:
            text += (f'{set.set_number}. {set.weight} кг × {set.reps} повторений\n')
        text += '\n'
        
    await message.answer(text)
    
    await message.answer('Хотите добавить <b>новый подход</b>, выбрать <b>следующее упражнение</b> или <b>завершить тренировку</b>❓', reply_markup=kb.get_keyboard_for_continue_add_training)
    await state.set_state(STP.confirm_next)

# Callback на обработку событий при добавлении тренировки: добавить подход, выбрать следующее упражнение, завершить тренировку
@router.callback_query(STP.confirm_next)
async def callback_confirm_next(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    day_id = data.get('select_day_id')
    callback_data = callback.data

    if callback_data == 'add_more_sets':
        await callback.message.answer('Введите поднятый вес ⬇️')
        await state.set_state(STP.input_weight)

    elif callback_data == 'next_exercise':
        await state.update_data(is_training_started=True)
        await tp.show_exercises(callback.message, state, day_id)

    elif callback_data == 'finish_training':
        await callback.message.answer('Вы действительно хотите завершить тренировку?', reply_markup=kb.confirm_finish_training_keyboard)
        await state.set_state(STP.confirm_finish_training)
    
    await callback.answer()

# Callback на обработку событий при завершении тренировки  
@router.callback_query(STP.confirm_finish_training)
async def callback_confirm_finish_training(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    day_id = data.get('select_day_id')
    session_id = data.get('session_id')
    callback_data = callback.data
    
    # Завершение тренировки
    if callback_data == 'confirm_finish_training':
        finish_session = await rq.finish_session(session_id)
        if not finish_session:
            await callback.message.answer('⚠️ Не удалось завершить тренировку!\n'
                                'Возможно, она уже была завершена ранее.')
            await state.clear()
            return

        last_training = await rq.last_training(user_id, day_id)
        
        saved_training = await rq.save_training_result(user_id, day_id, session_id)

        if last_training:
            diff = saved_training.total_weight - last_training.total_weight
            if diff > 0:
                progress = f'<b>+{diff}</b> кг ✅'
            elif diff < 0:
                progress = f'<b>{diff}</b> кг ❌'
            else:
                progress = '<b>без изменений</b> ➖'

            await callback.message.answer('<b>Тренировка завершена</b> 💪\n\n'
                                        f'На прошлой тренировке вы подняли: <b>{last_training.total_weight}</b> кг.\n'
                                        f'На этой тренировке вы подняли: <b>{saved_training.total_weight}</b> кг.\n\n'
                                        f'Прогресс: {progress}')
            await state.clear()
                       
        else:
            await callback.message.answer('<b>Тренировка завершена!</b> 💪\n\n'
                                        f'В течение тренировки вы подняли: <b>{saved_training.total_weight}</b> кг.')
            await state.clear()
            
    # Отмена завершения тренировки
    elif callback.data == 'cancel_finish_training':
        await callback.message.answer(f'Хотите добавить <b>новый подход</b>, выбрать <b>следующее упражнение</b> или <b>завершить тренировку</b>?', reply_markup=kb.get_keyboard_for_continue_add_training)
        await state.set_state(STP.confirm_next)
    
    await callback.answer()

# Записи тренировок
@router.message(F.text == '📊 Записи тренировок')
async def view_training_records(message: Message, state: FSMContext):
    
    user = await rq.get_user(message.from_user.id) # Получение ИД пользователя
    await state.update_data(user_id=user.id, action='training_records')
    await tp.show_days(message, state, user.id)
    
# Выход из процесса "Записи тренировок"
@router.callback_query(F.data == "cancel_view_training_records")
async def callback_cancel_view_training_records(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer('➡️ Вы можете <b>начать тренировку</b>, изменить <b>тренировочный план</b> или посмотреть на текущий <b>прогресс тренировок</b>.')
    await callback.answer()
    await state.clear()

# Возврат к списку дней в процессе "Записи тренировок"
@router.callback_query(F.data == "back_to_days_training_records")
async def callback_back_to_days_training_records(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    await state.update_data(action='training_records')
    await tp.show_days(callback.message, state, user_id)
    await callback.answer()
    
# Callback на выбор записи тренировки
@router.callback_query(F.data.startswith('select_training_session:'))
async def callback_select_training(callback: CallbackQuery, state: FSMContext):
    
    # Извлечь ид тренировки из callback data
    payload = callback.data.split(':', 1) # Разбиваем 'select_training:1' на ['select_training', '1']
    if len(payload) != 2:
        await callback.answer('⚠️ Неверные данные. Попробуйте снова.')
        return
    
    session_id = int(payload[1])
    await state.update_data(session_id=session_id) # Сохранение session_id в памяти
        
    # Вывод выбранной тренировки
    training = await rq.get_training_by_session(session_id)
    
    if not training:
        await callback.message.answer('⚠️ Тренировка не найдена. Попробуйте снова!')
        await callback.answer()
        return

    training_date = training[0].created_at
    state_training = tp.build_training_state(training)
    await state.update_data(training_data=state_training, training_date=training_date)
    text = tp.render_training_text(state_training, training_date) 
    await callback.message.answer(text, reply_markup=kb.edit_training_records_keyboard)

    await callback.answer()
    
# Возврат к списку упражнений в выбранной тренировке
@router.callback_query(F.data == "back_to_list_exercises", STP.view_training_records)
async def callback_back_to_list_exercises(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    training_data = data.get("training_data")

    # Вывод списка упражнений для изменения записей по выбранному дню
    await callback.message.answer('Выберите упражнение для изменения ⬇️', reply_markup=kb.get_exercises_for_edit_training_records(training_data))
    await callback.answer()
    
@router.callback_query(F.data == 'back_to_selected_training_records', STP.view_training_records)
async def callback_back_to_selected_training_records(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    training_data = data.get("training_data")  
    training_date = data.get("training_date")
    
    text = tp.render_training_text(training_data, training_date)
    await callback.message.answer(text, reply_markup=kb.edit_training_records_keyboard)
    await callback.answer()
    
# Callback на изменение записи тренировки
@router.callback_query(StateFilter(STP.view_training_records), F.data.in_({"edit_training_record", "delete_training_record", "back_to_training_records"}))
async def callback_view_training_records(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = data.get('user_id')
    day_name = data.get('select_day_name')
    day_id = data.get('select_day_id')
    training_data = data.get('training_data')
    callback_data = callback.data
    
    if callback_data == 'edit_training_record':
        await state.update_data(action="edit_training_records")
        
        # Вывод списка упражнений для изменения записей по выбранному дню
        await callback.message.answer('Выберите упражнение для изменения ⬇️', reply_markup=kb.get_exercises_for_edit_training_records(training_data))
    
    elif callback_data == 'delete_training_record':
        await callback.message.answer('Вы действительно хотите удалить запись тренировки?', reply_markup=kb.deleted_training_record_keyboard)
        await state.set_state(STP.confirm_delete)      
        
    elif callback_data == 'back_to_training_records':
        # Отображаем список записанных дат тренировок по дню тренировки
        await callback.message.answer(f'Вы выбрали день: <b>{day_name}</b>')
        await tp.show_training_records_dates(callback.message, state, user_id, day_id)

    await callback.answer()

# Обработчик выбора подхода
@router.callback_query(F.data.startswith("select_set:"), STP.view_training_records)
async def callback_select_set(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    training_data = data.get("training_data")   
    payload = callback.data.split(':', 1)
    if len(payload) != 2:
        await callback.answer("⚠️ Неверные данные. Попробуйте снова.")
        return

    try:
        training_id = int(payload[1])
    except:
        await callback.answer("⚠️ Ошибка идентификатора подхода.")
        return

    selected_set = None

    for exercise in training_data.values():
        for s in exercise["sets"]:
            if s["training_id"] == training_id:
                selected_set = s
                break

    if not selected_set:
        await callback.message.answer("⚠️ Подход не найден. Попробуйте снова.")
        await callback.answer()
        return
    
    await state.update_data(edit_set={"training_id": training_id})

    await callback.message.answer(
        f"Выбран подход: <b>{selected_set['set_number']}. "
        f"{selected_set['weight']} кг × {selected_set['reps']}</b>\n"
        "Вы хотите изменить или удалить этот подход?",
        reply_markup=kb.edited_or_deleted_set_values_keyboard
    )

    # переводим в состояние выбора действия над подходом
    await state.set_state(STP.edited_or_deleted_set_values)

    await callback.answer()

# Callback выбора изменения подхода
@router.callback_query(STP.edited_or_deleted_set_values)
async def callback_edited_or_deleted_set_values(callback: CallbackQuery, state: FSMContext):
    callback_data = callback.data
    
    if callback_data == 'edited_set_values':
        await callback.message.answer("Введите новый вес и количество повторений через пробел ⬇️\nНапример: <b>50 8</b>")
        await state.set_state(STP.edited_set_values)
    
    elif callback_data == 'deleted_set_values':
        await state.set_state(STP.confirm_delete)
        await callback.message.answer('Вы действительно хотите удалить подход?', reply_markup=kb.deleted_set_training_keyboard)
    
    elif callback_data == 'back_to_edit_training_sets':
        data = await state.get_data()

        training_data = data.get("training_data")
        exercise_id = data.get("edit_exercise_id")

        if not training_data or not exercise_id:
            await callback.message.answer("⚠️ Не удалось восстановить список подходов. Попробуйте снова.")
            await callback.answer()
            return

        exercise = training_data.get(exercise_id)
        if not exercise:
            await callback.message.answer("⚠️ Упражнение не найдено. Попробуйте снова.")
            await callback.answer()
            return

        await callback.message.answer(
            f'Упражнение: <b>{exercise["exercise_name"]}</b>\n'
            f'Выберите подход для изменения ⬇️',
            reply_markup=kb.get_sets_keyboard(exercise["sets"])
        )

        # Возвращаемся в состояние просмотра записи тренировки
        await state.set_state(STP.view_training_records)
        
    await callback.answer()

# Обработчик изменения подхода
@router.message(STP.edited_set_values)
async def edit_set_values(message: Message, state: FSMContext):
    data = await state.get_data()
    session_id = data.get('session_id')

    set_info = data.get("edit_set")  # тут должны лежать данные выбранного подхода
    if not set_info:
        await message.answer("⚠️ Ошибка: не выбрана запись для редактирования.")
        return

    text = message.text.strip().replace(",", ".")
    parts = text.split()

    if len(parts) != 2:
        await message.answer("⚠️ Введите через пробел: вес и повторения.\nНапример: <b>50 8</b>")
        return

    try:
        weight = float(parts[0])
        reps = int(parts[1])
    except:
        await message.answer("⚠️ Вес должен быть числом, повторы — целым числом.\nНапример: <b>50 8</b>")
        return

    if weight <= 0 or reps <= 0:
        await message.answer("⚠️ Значения должны быть больше нуля!")
        return

    training_id = set_info["training_id"]

    # Обновляем в БД
    await rq.update_training_set(training_id, weight, reps)

    new_result = await rq.update_training_result(session_id)
    if not new_result:
        await message.answer("⚠️ Тренировка не найдена. Попробуйте снова.")
        return

    await message.answer(
        f"✅ Подход обновлён!\n\n"
        f"Вес: <b>{weight} кг</b>\n"
        f"Повторы: <b>{reps}</b>"
    )

    # Обновляем отображение записи тренировки
    training = await rq.get_training_by_session(session_id)
    
    if not training:
        await message.answer('⚠️ Тренировка не найдена. Попробуйте снова!')
        return
    
    training_date = training[0].created_at
    state_training = tp.build_training_state(training)
    await state.update_data(training_data=state_training, training_date=training_date)
    text = tp.render_training_text(state_training, training_date)
    await message.answer(text, reply_markup=kb.edit_training_records_keyboard)
    
    await state.set_state(STP.view_training_records)
    