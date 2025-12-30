from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters.callback_data import CallbackData

#Клавиатура для первого запуска бота (первичный вход)
start_button = [[KeyboardButton(text="✏️ Настроить тренировочный план")]]

start_keyboard = ReplyKeyboardMarkup(
    keyboard=start_button, 
    resize_keyboard=True, 
    input_field_placeholder='Нажмите на кнопку')

#Клавиатура для повторного запуска
main_menu_buttons = [
                [KeyboardButton(text="🏋️ Начать тренировку")],
                [KeyboardButton(text="✏️ Настроить тренировочный план")],
                [KeyboardButton(text="📊 Записи тренировок")]
]

main_menu_keyboard = ReplyKeyboardMarkup(keyboard=main_menu_buttons, resize_keyboard=True)


#Клавиатура для инлайн кнопок с днями
def get_days_selection_buttons(days, action):
    
    buttons = [
        [InlineKeyboardButton(text=f'📅 {day.name}', callback_data=f'select_day:{day.id}')]
        for day in days
    ]
    
    if action == 'edit_day':
        buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='back_edit_training_plan')])
        
    elif action == 'start_training':
        buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='cancel_training_start')])
    
    elif action == 'training_records':
        buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='cancel_view_training_records')])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

#Клавиатура для инлайн кнопок с упражнениями
def get_exercises_selection_buttons(exercises, action, is_training_started):
    
    buttons = [
        [InlineKeyboardButton(text=f'🏋️{exercise.name}', callback_data=f'select_exercise:{exercise.id}')]
        for exercise in exercises
    ]
    
    if action == 'edit_exercises':
        buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_edit_day')])

    elif action == 'start_training' and not is_training_started:
        buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_days_start_training')])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Клавиатура для новых дней
add_day_buttons = [
    [InlineKeyboardButton(text='✅ Готово', callback_data='done_days')]]

add_day_keyboards = InlineKeyboardMarkup(inline_keyboard=add_day_buttons)


# Клавиатура для новых упражнений
add_exercise_buttons = [
    [InlineKeyboardButton(text='✅ Готово', callback_data='done_ex')]]

add_exercise_keyboards = InlineKeyboardMarkup(inline_keyboard=add_exercise_buttons)

# Клавиатура изменения тренировочного плана
edit_training_plan_buttons = [
    [InlineKeyboardButton(text='✏️ Наименование', callback_data='rename_day')],
    [InlineKeyboardButton(text='➕ Добавить упражнение', callback_data='add_exercise')],
    [InlineKeyboardButton(text='🏋️‍♂️ Изменить упражнения', callback_data='edit_exercises')], 
    [InlineKeyboardButton(text='🗑️ Удалить', callback_data='delete_day')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_days')]
    ]

edit_training_plan_keyboard = InlineKeyboardMarkup(inline_keyboard=edit_training_plan_buttons)

# Клавиатура для удаления дней
deleted_day_buttons = [
    [InlineKeyboardButton(text='❌ Удалить', callback_data='deleted_day_confirm')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='deleted_day_cancel')]
    ]

deleted_day_keyboards = InlineKeyboardMarkup(inline_keyboard=deleted_day_buttons)

# Клавиатура изменения упражнений в дне
edit_exercise_in_day_buttons = [
    [InlineKeyboardButton(text='✏️ Наименование', callback_data='rename_exercise')],
    [InlineKeyboardButton(text='🗑️ Удалить', callback_data='delete_exercise')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_exercises')]
    ]

edit_exercise_in_day_keyboard = InlineKeyboardMarkup(inline_keyboard=edit_exercise_in_day_buttons)

# Клавиатура для удаления упражнений
deleted_exercise_buttons = [
    [InlineKeyboardButton(text='✅ Да', callback_data='deleted_exercise_confirm')],
    [InlineKeyboardButton(text='❌ Нет', callback_data='deleted_exercise_cancel')]
    ]

deleted_exercise_keyboard = InlineKeyboardMarkup(inline_keyboard=deleted_exercise_buttons)

# Клавиатура для добавления или изменения дня в плане тренировок

add_or_edit_day_in_training_plan_buttons = [
    [InlineKeyboardButton(text='➕ Добавить', callback_data='add_day')],
    [InlineKeyboardButton(text='📝 Изменить', callback_data='edit_day')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='cancel_day')],
    ]

add_or_edit_day_in_training_plan_keyboard = InlineKeyboardMarkup(inline_keyboard=add_or_edit_day_in_training_plan_buttons)

# Клавиатура для добавления подхода в тренировку/выбор другого упражнения/завершение тренировки
get_buttons_for_continue_add_training = [
    [InlineKeyboardButton(text='➕ Добавить подход', callback_data='add_more_sets')],
    [InlineKeyboardButton(text='🔄 Другое упражнение', callback_data='next_exercise')],
    [InlineKeyboardButton(text='🏁 Завершить тренировку', callback_data='finish_training')]
    ]
get_keyboard_for_continue_add_training = InlineKeyboardMarkup(inline_keyboard=get_buttons_for_continue_add_training)

confirm_finish_training_buttons = [
    [InlineKeyboardButton(text='✅ Да', callback_data='confirm_finish_training')],
    [InlineKeyboardButton(text='❌ Нет', callback_data='cancel_finish_training')]
]

confirm_finish_training_keyboard = InlineKeyboardMarkup(inline_keyboard=confirm_finish_training_buttons)

# Клавиатура для выбора даты тренировки
def get_trainings_selection_buttons(trainings):
    
    buttons = [
        [InlineKeyboardButton(text=f'📅 {training.created_at.strftime("%d.%m.%Y")}', callback_data=f'select_training_session:{training.session_id}')]
        for training in trainings
    ]
    buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_days_training_records')])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

edit_training_records_buttons = [
    [InlineKeyboardButton(text='📝 Изменить', callback_data='edit_training_record')], 
    [InlineKeyboardButton(text='🗑️ Удалить', callback_data='delete_training_record')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_training_records')]
]

edit_training_records_keyboard = InlineKeyboardMarkup(inline_keyboard=edit_training_records_buttons)

# Клавиатура для удаления записей тренировки
deleted_training_record_buttons = [
    [InlineKeyboardButton(text='✅ Да', callback_data='deleted_training_record')],
    [InlineKeyboardButton(text='❌ Нет', callback_data='deleted_training_record_cancel')]
    ]

deleted_training_record_keyboard = InlineKeyboardMarkup(inline_keyboard=deleted_training_record_buttons)

# Клавиатура для выбора упражнений в записи тренировки во время реадактирования
def get_exercises_for_edit_training_records(training_data: dict):

    buttons = []

    for exercise_id, data in training_data.items():
        buttons.append([
            InlineKeyboardButton(
                text=data["exercise_name"],
                callback_data=f'select_exercise:{exercise_id}'
            )
        ])
    buttons.append([InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_selected_training_records')])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Клавиатура выбора подхода
def get_sets_keyboard(sets):
    buttons = []

    for s in sets:
        buttons.append([
            InlineKeyboardButton(
                text=f'{s["set_number"]}. {s["weight"]} кг × {s["reps"]}',
                callback_data=f'select_set:{s["training_id"]}'
            )
        ])

    buttons.append([InlineKeyboardButton(
        text="⬅️ Назад",
        callback_data="back_to_list_exercises"
    )])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Клавиатура для изменения или удаления записи тренировки
edited_or_deleted_set_values_buttons = [
    [InlineKeyboardButton(text='📝 Изменить', callback_data='edited_set_values')],
    [InlineKeyboardButton(text='🗑️ Удалить', callback_data='deleted_set_values')],
    [InlineKeyboardButton(text='⬅️ Назад', callback_data='back_to_edit_training_sets')]
    ]

edited_or_deleted_set_values_keyboard = InlineKeyboardMarkup(inline_keyboard=edited_or_deleted_set_values_buttons)

# Клавиатура для удаления записей тренировки
deleted_set_training_buttons = [
    [InlineKeyboardButton(text='✅ Да', callback_data='deleted_set_training')],
    [InlineKeyboardButton(text='❌ Нет', callback_data='deleted_set_training_cancel')]
    ]

deleted_set_training_keyboard = InlineKeyboardMarkup(inline_keyboard=deleted_set_training_buttons)
