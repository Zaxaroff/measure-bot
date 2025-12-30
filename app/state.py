from aiogram.fsm.state import State, StatesGroup

# Группа состояний для настройки тренировочного плана
class SettingsTrainingPlan(StatesGroup):
    
    add_day = State() # Состояние для ввода названия дня
    done_days = State() # Состояние для подтверждения списка наименований дней
    add_exercise = State() # Состояние для ввода названий упражнения

    add_or_edit_day = State() # Состояние добавления или изменения дня в плане тренировок
    edit_day = State() # Состояние выбора дня для изменения
    confirm_delete = State() # Состояние подтверждения удаления
    waiting_new_name = State() # Состояние ожидания ввода нового наименования дня
    
    edit_exercise = State() # Состояние изменения упражнений
    start_training = State() # Состояние начала тренировки
    input_weight = State() # Состояние ввода веса
    input_reps = State() # Состояние ввода повторов
    finished_training = State() # Состояние завершения тренировки
    confirm_next = State() # Состояние выбора: добавить подход, выбрать следующее упражнение, заврешить тренировку
    confirm_finish_training = State() # Состояние подтверждения завершения тренировки
    
    view_training_records = State() # Состояние просмотра записей тренировок
    
    edited_set_values = State() # Изменение подхода
    edited_or_deleted_set_values = State() # Выбор действия над подходом