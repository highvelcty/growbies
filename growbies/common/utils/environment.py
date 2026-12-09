import os
from enum import StrEnum
from typing import overload


class EnvironmentKey(StrEnum):
    CONFIG_DIR = 'GROWBIES_CONFIG_DIR'

    ACCOUNT_NAME = 'GROWBIES_ACCOUNT_NAME'
    DATABASE_ADDRESS = 'GROWBIES_DATABASE_ADDRESS'
    GATEWAY_NAME = 'GROWBIES_GATEWAY_NAME'

    DJANGO_SECRET_KEY = 'GROWBIES_DJANGO_SECRET_KEY'


@overload
def get(key: EnvironmentKey, default: str) -> str: ...


@overload
def get(key: EnvironmentKey, default: None = None) -> str | None: ...


def get(key: EnvironmentKey, default: str | None = None) -> str | None:
    """Return an environment variable, falling back to the supplied default."""
    return os.environ.get(key, default)
