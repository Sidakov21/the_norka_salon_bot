from aiogram.fsm.state import State, StatesGroup


class ClientRegistration(StatesGroup):
    waiting_for_name = State()
    waiting_for_service = State()


class CareHaircutFlow(StatesGroup):
    viewing_info = State()


class ColoringFlow(StatesGroup):
    waiting_returning_choice = State()
    waiting_for_photos = State()
    waiting_for_history = State()
    waiting_for_returning_procedures = State()


class SpecificMasterFlow(StatesGroup):
    waiting_for_master_name = State()
    waiting_for_procedure = State()


class AdminState(StatesGroup):
    waiting_for_text_key = State()
    waiting_for_text_value = State()
