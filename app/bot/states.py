from aiogram.fsm.state import StatesGroup, State


class MainSG(StatesGroup):
    HELLO_STATE = State()
    MAIN_STATE = State()
    DEFAULT_GROUP_STATE = State()
    SETTINGS_STATE = State()
    HELP_STATE = State()


class GroupSG(StatesGroup):
    MAIN_STATE = State()
    EDIT_DESCRIPTION_STATE = State()
    DELETE_CONFIRM_STATE = State()


class AccountSG(StatesGroup):
    MAIN_STATE = State()
    EDIT_LOGIN_STATE = State()
    EDIT_PASSWORD_STATE = State()
    EDIT_URL_STATE = State()
    EDIT_GROUP_STATE = State()
    EDIT_DESCRIPTION_STATE = State()
