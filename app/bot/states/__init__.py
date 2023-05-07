from aiogram.fsm.state import StatesGroup, State


class MasterSG(StatesGroup):
    INPUT_STATE = State()


class ChangeMPSG(StatesGroup):
    OLD_MP_STATE = State()
    NEW_MP_STATE = State()
    CONFIRM_MP_STATE = State()


class HelpSG(StatesGroup):
    MAIN_STATE = State()


class SettingsSG(StatesGroup):
    MAIN_STATE = State()
    TZ_STATE = State()


class MainSG(StatesGroup):
    HELLO_STATE = State()
    MASTER_PASSWORD_STATE = State()

    MAIN_STATE = State()
    DEFAULT_GROUP_STATE = State()
    SHARED_FROM_USERS_STATE = State()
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
    DELETE_CONFIRM_STATE = State()


class AccountShareSG(StatesGroup):
    SHARE_STATE = State()
    SHARE_USER_ADD_STATE = State()
    SHARE_USER_INFO_STATE = State()
    MP_INPUT_STATE = State()
