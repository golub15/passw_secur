from typing import Union

from tortoise.contrib.pydantic import pydantic_model_creator
from tortoise.exceptions import DoesNotExist
from tortoise.models import Model
from tortoise import fields


class User(Model):
    id = fields.BigIntField(pk=True)
    telegram_id = fields.BigIntField()
    settings = fields.JSONField(default={})
    welcome = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)

    public_key = fields.BinaryField(max_length=1024, null=True)
    private_master_key = fields.BinaryField(max_length=1024, null=True)
    # private_guest_key = fields.BinaryField(max_length=1024, null=True)

    accounts: fields.ReverseRelation["AccountRecord"]
    shared_accounts: fields.ReverseRelation["AccountShared"]
    account_groups: fields.ReverseRelation["AccountGroup"]


class AccountGroup(Model):
    # Defining `id` field is optional, it will be defined automatically
    # if you haven't done it yourself
    # id = fields.IntField(pk=True)

    uid = fields.UUIDField(pk=True)
    description = fields.CharField(max_length=255)
    is_pin = fields.BooleanField(default=False)

    user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="account_groups", to_field="id"
    )

    accounts: fields.ReverseRelation["AccountRecord"]

    class PydanticMeta:
        exclude = ["user"]

    # @classmethod
    # async def get_default_grou(cls, ) -> Union[Model, bool]:
    #     try:
    #         return await cls.get(telegram_id=telegram_id)
    #     except DoesNotExist:
    #         return False

    # Defining ``__str__`` is also optional, but gives you pretty
    # represent of model in debugger and interpreter
    def __str__(self):
        return self.description


class AccountRecord(Model):
    # Defining `id` field is optional, it will be defined automatically
    # if you haven't done it yourself
    # id = fields.IntField(pk=True)
    uid = fields.UUIDField(pk=True)
    description = fields.CharField(max_length=255)
    login = fields.CharField(max_length=255, default="")
    url = fields.CharField(max_length=255, default="")
    modified = fields.DatetimeField(auto_now=True)
    encrypted_password = fields.BinaryField(max_length=1024)

    group: fields.ForeignKeyRelation[AccountGroup] = fields.ForeignKeyField(
        "models.AccountGroup", related_name="accounts", to_field="uid", null=True
    )
    user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="accounts", to_field="id"
    )
    shared: fields.ReverseRelation["AccountShared"]

    # Defining ``__str__`` is also optional, but gives you pretty
    # represent of model in debugger and interpreter


class AccountShared(Model):
    uid = fields.UUIDField(pk=True)
    origin: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.AccountRecord", related_name="shared", to_field="uid"
    )
    to_user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="shared_accounts", to_field="id"
    )
    encrypted_password = fields.BinaryField(max_length=1024, null=True)


AccountGroup_Pydantic = pydantic_model_creator(AccountGroup)
AccountRecord_Pydantic = pydantic_model_creator(AccountRecord)
