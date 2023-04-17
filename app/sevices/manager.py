from app.db.models import *


# изначально будет 2 группы - main и shared


class PasswordManager:
    def __init__(self, user: User):
        self.user: User = user

    @staticmethod
    async def by_telegram_id(telegram_id):
        user, _ = await User.get_or_create(telegram_id=telegram_id)
        return PasswordManager(user)

    async def get_default_group(self):
        group, _ = await AccountGroup.get_or_create(user=self.user, description="default")
        return group

    async def create_account(self, login=None, description=None, group=None):
        if login is None:
            login = "your_login"
        if description is None:
            count = await self.user.accounts.all().count()
            description = f"Новая запись №{count + 1}"
        import uuid
        password = uuid.uuid4().hex[:6]
        await AccountRecord(description=description, login=login, password=password, user=self.user,
                            group=await self.get_default_group()).save()

    async def get_account(self, uid: str) -> AccountRecord:
        return await AccountRecord.get(user=self.user, uid=uid)

    async def get_user_groups(self, user_id: str):
        return self.user.account_groups.all().values()

    async def get_user_records(self, group_id: str):
        pass

    async def welcome(self, flag=False) -> bool:
        if flag and not self.user.welcome:
            self.user.welcome = True
            await self.user.save()
        return self.user.welcome


"""я делаю проект  "сетевой менеджер паролей с взаимодействием через Telegram бота" на языке python. Помоги сделать прототипы классов и функций, организуй структуру  файлов, выполняющие функционал:
Запись - набор данных о пароле, то есть - логин от сервиса, наименование сервиса, дата создания пароля, к какой группе записей он принадлежит.
- Создание/ Редактирование / Удаление записей
- Генерация надежного пароля для записи
- Возможность группировать/систематизировать записи

Для хранения данных я буду использовать mongo db.

Для повышения конфиденциальности есть возможность задать мастер пароль, служащий для шифрования базы записей пользователя по стандарту AES, он будет запрашиваться при попытке получения доступа """
