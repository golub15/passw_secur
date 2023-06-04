import asyncio
import datetime
import logging
import time

from tortoise.functions import Count
from tortoise.transactions import in_transaction, atomic
from app.sevices.password_generator import generate_password
from app.sevices.encryption import *

from app.db.models import *
from app.sevices.exceptions import *

logger = logging.getLogger(__name__)


class MasterPasswordsCached:
    def __init__(self):
        self.MP_cached_data = {}

    async def delayed_task_clear_mp(self, tg_id):
        await asyncio.sleep(420)
        if tg_id in self.MP_cached_data:
            logger.debug(f"Reset MP tg={tg_id}")
            del self.MP_cached_data[tg_id]

    async def add_MP(self, tg_id, master_password):
        if tg_id not in self.MP_cached_data:
            logger.debug(f"Set MP tg={tg_id}")
            self.MP_cached_data[tg_id] = {"MP": master_password, "time_created": time.time()}
            asyncio.create_task(self.delayed_task_clear_mp(tg_id))

    async def get_MP(self, tg_id) -> str:
        try:
            return self.MP_cached_data[tg_id]["MP"]
        except KeyError:
            raise MasterPasswordExpired


class UserSettings:
    def __init__(self, user):
        self.user: User = user
        self.data: dict = user.settings

    async def save(self):
        await self.user.save()

    @property
    def tz(self):
        return self.data.get("tz", 3)

    @tz.setter
    def tz(self, value: int):
        self.data["tz"] = value

    @property
    def login(self):
        return self.data.get("login", "your_login")

    @login.setter
    def login(self, value):
        self.data["login"] = value


class PasswordManager:
    def __init__(self, user: User, mp_cached: MasterPasswordsCached):
        self.user: User = user
        self.master_passwords: MasterPasswordsCached = mp_cached
        self.settings = UserSettings(user)

    async def put_MP(self, master_password):
        await self.master_passwords.add_MP(self.user.telegram_id, master_password)

    async def get_MP(self) -> str:
        return await self.master_passwords.get_MP(self.user.telegram_id)

    @staticmethod
    async def by_telegram_id(telegram_id, mp_cached: MasterPasswordsCached):
        user, _ = await User.get_or_create(telegram_id=telegram_id)
        return PasswordManager(user, mp_cached)

    async def get_shared_accounts(self):
        records = await self.user.shared_accounts.all().values_list("origin__description", "uid")
        return records

    async def get_user_info(self):
        return {
            "accounts_count": await self.user.accounts.all().count(),
            "groups_count": await self.user.account_groups.all().count(),
            "users_shared_accounts_count": await self.user.shared_accounts.all().count(),
            "my_shared_accounts_count": await AccountShared.filter(origin__user=self.user).count(),
            "user_id": self.user.id,
        }

    async def get_shared_users(self, password_uid):
        # todo: check
        return await AccountShared.filter(origin=password_uid).values_list("to_user__id", "uid")

    async def add_shared_user(self, password_uid, to_user, master_password):
        try:
            account = await self.user.accounts.all().get(uid=password_uid)
            user = await User.get(id=to_user)

            if user.public_key is None:
                raise UserNotFound

            password = await self.get_account_password(password_uid, master_password)
            encrypted_password = encrypt_password(password, user.public_key)
            await AccountShared.create(origin=account, to_user=user, encrypted_password=encrypted_password)
        except DoesNotExist:
            raise UserNotFound

    async def delete_shared_user(self, password_uid, to_user):
        try:
            account = await self.user.accounts.all().get(uid=password_uid)
            user = await User.get(id=to_user)
            await AccountShared.filter(origin=account, to_user=user).delete()
        except DoesNotExist:
            raise UserNotFound

    async def create_or_update_MP(self, master_password, old_master_password=None):
        if self.user.public_key is None:
            public_key_pem, private_key_pem = generate_pairs_PEM_RSA()
            self.user.public_key = public_key_pem
        else:
            if old_master_password is None:
                return

            private_key_pem = decrypt_private_key(self.user.private_master_key, old_master_password)

        self.user.private_master_key = encrypt_private_key(private_key_pem, master_password)
        await self.user.save()

    async def create_group(self, description=None) -> str:
        # assert not await AccountGroup.exists(description=description,
        #                                      user=self.user), "Папка с таким именем уже существует"
        if description is None:
            count = await self.user.account_groups.all().count()
            description = f"Новая папка №{count + 1}"
        group = await AccountGroup.create(description=description, user=self.user)
        return str(group.uid)

    async def count_new_accounts(self):
        return await self.user.accounts.filter(group_id=None).count()

    async def get_group_info(self, uid):
        group = await self.user.account_groups.all().get(uid=uid)
        accounts = await self.user.accounts.filter(group=group).values_list("description", "uid")

        return {"description": group.description, "is_pin": group.is_pin, "items": accounts}

    async def get_all_groups(self):
        return await (
            self.user.account_groups.all()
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

    async def delete_account(self, uid):
        await self.user.accounts.filter(uid=uid).delete()

    async def get_accounts_in_group(self, group_uid):
        records = await self.user.accounts.filter(user=self.user, group_id=group_uid).values_list(
            "description", "uid"
        )
        return records

    async def get_account_info(self, uid: str) -> dict:
        try:
            result = (
                await self.user.shared_accounts.all()
                .get(uid=uid)
                .values(
                    description="origin__description",
                    login="origin__login",
                    url="origin__url",
                    modified="origin__modified",
                    from_user_id="origin__user__id",
                )
            )
            result["group_description"] = None
            result["is_shared"] = True

        except DoesNotExist:
            result = (
                await self.user.accounts.all()
                .get(uid=uid)
                .values(
                    "description",
                    "login",
                    "url",
                    "modified",
                    group_uid="group__uid",
                    group_description="group__description",
                )
            )
        if "group_uid" in result:
            result["group_uid"] = str(result["group_uid"])

        result["modified_time_str"] = (
                result["modified"] + datetime.timedelta(hours=self.settings.tz)
        ).strftime("%d.%m.%y %H:%M:%S")

        return result

    async def get_account_password(self, uid: str, master_password: str = None) -> str:
        try:
            account = await self.user.shared_accounts.all().get(uid=uid)
        except DoesNotExist:
            account = await self.user.accounts.all().get(uid=uid)
        encrypted_password = account.encrypted_password
        if master_password is None:
            master_password = await self.get_MP()
        private_key = decrypt_private_key(self.user.private_master_key, master_password)
        await self.put_MP(master_password)
        return decrypt_password(encrypted_password, private_key)

    async def check_master_password(self, mp):
        """
        if rise InvalidMasterPassword is invalid
        :param mp:
        :return:
        """
        if self.user.private_master_key is not None:
            decrypt_private_key(self.user.private_master_key, mp)
        else:
            raise InvalidMasterPassword

    async def update_account(self, uid, **kwargs):
        account = await AccountRecord.get(user=self.user, uid=uid)

        for k, v in kwargs.items():
            if k == "password":
                # todo : shared pasw
                encrypted_password = encrypt_password(v, self.user.public_key)
                for sh_ac in await account.shared.all():
                    user = await sh_ac.to_user.get()
                    sh_ac.encrypted_password = encrypt_password(v, user.public_key)
                    await sh_ac.save()
                setattr(account, "encrypted_password", encrypted_password)
                continue
            setattr(account, k, v)
        await account.save()

    # todo make better
    async def create_account(self, group_uid=None) -> str:
        if group_uid is not None:
            group = await self.user.account_groups.all().get(uid=group_uid)
            group_uid = group.uid
            count = await group.accounts.all().count()
        else:
            count = await self.user.accounts.all().count()

        description = "Новая запись №{count}".format(count=count + 1)

        password = generate_password()
        if self.user.public_key is None:
            raise ValueError("public_key is None")
        encrypted_password = encrypt_password(password, self.user.public_key)

        account = AccountRecord(
            description=description, encrypted_password=encrypted_password, user=self.user, group_id=group_uid
        )
        await account.save()
        return str(account.uid)

    async def welcome(self, flag=False) -> bool:
        if flag and not self.user.welcome:
            self.user.welcome = True
            await self.user.save()
        return self.user.welcome

    async def delete_app_account(self):
        await self.user.delete()
