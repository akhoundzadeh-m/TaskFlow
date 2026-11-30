from telebot.states import State, StatesGroup

class AddTaskStates(StatesGroup):
    title = State()
    description = State()
    priority = State()
    deadline = State()

class EditTaskStates(StatesGroup):
    title = State()
    description = State()
    priority = State()
    deadline = State()

class EditSettingStates(StatesGroup):
    timezone = State()