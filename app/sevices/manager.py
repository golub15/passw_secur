import datetime
import typing
import uuid

from tortoise.expressions import Q
from tortoise.functions import Count
from tortoise.transactions import in_transaction
from app.sevices.password_generator import generate_password

from app.db.models import *


# изначально будет 2 группы - main и shared

class UserSettings:
    def __init__(self, user):
        self.user: User = user
        self.data: dict = user.settings

    async def save(self):
        await self.user.save()

    @property
    def login(self):
        return self.data.get("login", "your_login")

    @login.setter
    def login(self, value):
        self.data["login"] = value


class PasswordManager:
    def __init__(self, user: User):
        self.user: User = user
        self.settings = UserSettings(user)

    @staticmethod
    async def by_telegram_id(telegram_id):
        user, _ = await User.get_or_create(telegram_id=telegram_id)
        return PasswordManager(user)

    async def create_group(self, description=None) -> str:
        # assert not await AccountGroup.exists(description=description,
        #                                      user=self.user), "Папка с таким именем уже существует"
        if description is None:
            count = await self.user.account_groups.all().count()
            description = f"Новая папка №{count + 1}"
        group = await AccountGroup.create(description=description, user=self.user)
        return group.uid

    async def count_new_accounts(self):
        return await self.user.accounts.filter(group_id=None).count()

    async def get_group_info(self, uid):
        group = await self.user.account_groups.all().get(uid=uid)
        accounts = await self.user.accounts.filter(group=group).values_list("description", "uid")

        return {
            "description": group.description,
            "is_pin": group.is_pin,
            "items": accounts
        }

    async def get_all_groups(self):
        return await (self.user.account_groups
                      .all()
                      .annotate(accounts_count=Count("accounts"))
                      .order_by("-is_pin", "description", "uid")
                      .values_list("description", "uid", "accounts_count")
                      )

    async def update_group(self, uid, **kwargs):
        group = await AccountGroup.get(user=self.user, uid=uid)
        for k, v in kwargs.items():
            setattr(group, k, v)
        await group.save()

    async def delete_group(self, uid):
        async with in_transaction() as connection:
            group = await self.user.account_groups.all().get(uid=uid)
            await self.user.accounts.filter(group=group).delete()
            await group.delete()

    async def get_accounts_in_group(self, group_uid):
        records = await AccountRecord.filter(user=self.user, group_id=group_uid).values_list("description", "uid")
        return records

    async def get_account_info(self, uid: str) -> dict:
        result = (await self.user.accounts
                  .all()
                  .get(uid=uid)
                  .values("description",
                          "login",
                          "url",
                          "modified",
                          group_uid="group__uid",
                          group_description="group__description"
                          )
                  )
        print(result)
        result["modified_time_str"] = result["modified"].strftime("%H:%M:%S %D")
        result["group_uid"] = str(result["group_uid"])
        return result

    async def get_account_password(self, uid: str) -> str:
        password = (await self.user.accounts
                    .all()
                    .get(uid=uid)).password
        return password

    async def update_account(self, uid, **kwargs):
        account = await AccountRecord.get(user=self.user, uid=uid)
        for k, v in kwargs.items():
            setattr(account, k, v)
        await account.save()

    # todo make better
    async def create_account(self, group_uid=None) -> str:
        login = self.settings.login
        if group_uid is not None:
            group = await self.user.account_groups.all().get(uid=group_uid)
            group_uid = group.uid
            count = await group.accounts.all().count()
        else:
            count = await self.user.accounts.all().count()

        description = "Новый аккаунт №{count}".format(count=count + 1)

        password = generate_password()

        account = AccountRecord(description=description, login=login, password=password, user=self.user,
                                group_id=group_uid)
        await account.save()
        return account.uid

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
Здесь есть несколько вещей, которые можно улучшить:

В методе get_accounts_in_group можно использовать get_or_none вместо создания нового объекта AccountGroup, если group_uid не был передан.

В методе create_account можно использовать default в качестве значения по умолчанию для login и description.

Метод get_user_groups не имеет смысла, так как объект user уже связан с его группами через user.account_groups.

Метод get_user_records не реализован и его нужно дописать.

Метод welcome можно улучшить, используя return сразу после сохранения флага welcome.

Ниже приведен улучшенный код:

python
Copy code
import typing

from app.db.models import *


class PasswordManager:
    def __init__(self, user: User):
        self.user: User = user

    @staticmethod
    async def by_telegram_id(telegram_id):
        user, _ = await User.get_or_create(telegram_id=telegram_id)
        return PasswordManager(user)

    async def get_group(self, **kwargs) -> AccountGroup:
        return await AccountGroup.get(user=self.user, **kwargs)

    # группа без имени
    async def get_default_group(self, **kwargs) -> AccountGroup:
        return await self.get_group(description="default", **kwargs)

    async def get_groups(self):
        return await AccountGroup.filter(user=self.user).values_list("description", "uid")

    async def get_accounts_in_group(self, group_uid=None):
        group = await self.get_default_group() if group_uid is None else await AccountGroup.get_or_none(uid=group_uid)
        records = await AccountRecord.filter(user=self.user, group=group).values_list("description", "uid")
        return records

    async def create_group(self, description):
        assert not await AccountGroup.exists(description=description, user=self.user), "Папка с таким именем уже существует"
        group = await AccountGroup.create(description=description, user=self.user)
        return group.uid

    async def create_account(self, login="your_login", description="Новая запись №{count + 1}", group_uid=None) -> str:
        count = await self.user.accounts.all().count()
        if group_uid is None:
            group = await self.get_default_group()
        else:
            group = await self.get_group(uid=group_uid)

        import uuid
        password = uuid.uuid4().hex[:6]

        account = AccountRecord(description=description, login=login, password=password, user=self.user, group=group)
        await account.save()
        return str(account.uid)

    async def get_account(self, uid: str) -> AccountRecord:
        return await AccountRecord.get(user=self.user, uid=uid)

    async def get_user_records(self, group_id: str):
        # TODO: Implement this method
        pass

    async def welcome(self, flag=False) -> bool:
        if flag and not self.user.welcome:
            self.user.welcome = True
            await self.user.save()
            return True
        return self.user.welcome
Для повышения конфиденциальности есть возможность задать мастер пароль, служащий для шифрования базы записей пользователя по стандарту AES, он будет запрашиваться при попытке получения доступа """
