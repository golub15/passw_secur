from aiogram.fsm.state import StatesGroup, State


class MainSG(StatesGroup):
    HELLO_STATE = State()
    MAIN_STATE = State()


class AccountSG(StatesGroup):
    MAIN_STATE = State()
    EDIT_LOGIN_STATE = State()
    EDIT_PASSWORD_STATE = State()
    EDIT_GROUP_STATE = State()
    EDIT_DESCRIPTION_STATE = State()

