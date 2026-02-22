from aiogram.fsm.state import State, StatesGroup


class ReminderStates(StatesGroup):
    waiting_chat = State()
    waiting_timezone = State()
    waiting_datetime = State()


class EditStates(StatesGroup):
    waiting_new_datetime = State()