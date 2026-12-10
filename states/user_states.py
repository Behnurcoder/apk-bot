from aiogram.fsm.state import State, StatesGroup

class SearchStates(StatesGroup):
    waiting_for_query = State()
    showing_results = State()

class SupportStates(StatesGroup):
    waiting_for_subject = State()
    waiting_for_message = State()
