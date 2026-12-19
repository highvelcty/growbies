import configparser
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from growbies.constants import APPNAME
from growbies.common.utils.paths import InstallPaths
from growbies.common.utils.environment import EnvironmentKey, get


@dataclass
class Account:
    """Account configuration."""
    name: str = 'Default'


@dataclass
class Database:
    """Database configuration."""
    address: str = ''


@dataclass
class Gateway:
    """Gateway configuration."""
    name: str = 'Default'


@dataclass
class Django:
    """Django configuration."""
    debug: bool = False
    allowed_hosts: list[str] = field(default_factory=lambda: ['localhost', '127.0.0.1'])


@dataclass
class Cfg:
    class Section(StrEnum):
        ACCOUNT = 'account'
        DATABASE = 'database'
        GATEWAY = 'gateway'
        DJANGO = 'django'

    class AccountSectionKey(StrEnum):
        NAME = 'name'

    class DatabaseSectionKey(StrEnum):
        ADDRESS = 'address'

    class GatewaySectionKey(StrEnum):
        NAME = 'name'

    class DjangoSectionKey(StrEnum):
        DEBUG = 'debug'
        ALLOWED_HOSTS = 'allowed_hosts'

    account: Account = field(default_factory=Account)
    database: Database = field(default_factory=Database)
    gateway: Gateway = field(default_factory=Gateway)
    django: Django = field(default_factory=Django)

    @property
    def path(self) -> Path:
        """Return the configuration file path."""
        return InstallPaths.ETC_GROWBIES_CFG.value

    def __post_init__(self):
        """Load configuration from file and environment."""
        if self.path.exists():
            cfg = configparser.ConfigParser()
            cfg.read(self.path)

            self.account.name = cfg.get(
                self.Section.ACCOUNT,
                self.AccountSectionKey.NAME,
                fallback=self.account.name
            )
            self.database.address = cfg.get(
                self.Section.DATABASE,
                self.DatabaseSectionKey.ADDRESS,
                fallback=self.database.address
            )
            self.gateway.name = cfg.get(
                self.Section.GATEWAY,
                self.GatewaySectionKey.NAME,
                fallback=self.gateway.name
            )
            self.django.debug = cfg.getboolean(
                self.Section.DJANGO,
                self.DjangoSectionKey.DEBUG,
                fallback=self.django.debug
            )
            self.django.allowed_hosts = [
                host.strip()
                for host in cfg.get(
                    self.Section.DJANGO,
                    self.DjangoSectionKey.ALLOWED_HOSTS,
                    fallback=','.join(self.django.allowed_hosts)
                ).split(',')
                if host.strip()
            ]

        self.account.name = get(
            EnvironmentKey.ACCOUNT_NAME,
            self.account.name
        )
        self.database.address = get(
            EnvironmentKey.DATABASE_ADDRESS,
            self.database.address
        )
        self.gateway.name = get(
            EnvironmentKey.GATEWAY_NAME,
            self.gateway.name
        )

        debug = get(EnvironmentKey.DJANGO_DEBUG)
        if debug is not None:
            try:
                self.django.debug = configparser.ConfigParser.BOOLEAN_STATES[
                    debug.strip().lower()
                ]
            except KeyError:
                raise ValueError(
                    f'Invalid boolean value for {EnvironmentKey.DJANGO_DEBUG}: {debug!r}'
                ) from None

        allowed_hosts = get(EnvironmentKey.DJANGO_ALLOWED_HOSTS)
        if allowed_hosts is not None:
            self.django.allowed_hosts = [
                host.strip()
                for host in allowed_hosts.split(',')
                if host.strip()
            ]

    def save(self):
        """Save configuration to file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        cfg = configparser.ConfigParser()

        cfg[self.Section.ACCOUNT] = {
            self.AccountSectionKey.NAME: self.account.name
        }
        cfg[self.Section.DATABASE] = {
            self.DatabaseSectionKey.ADDRESS: self.database.address
        }
        cfg[self.Section.GATEWAY] = {
            self.GatewaySectionKey.NAME: self.gateway.name
        }
        cfg[self.Section.DJANGO] = {
            self.DjangoSectionKey.DEBUG: str(self.django.debug).lower(),
            self.DjangoSectionKey.ALLOWED_HOSTS: ','.join(self.django.allowed_hosts)
        }

        with self.path.open('w') as f:
            cfg.write(f)

    def __str__(self):
        parts = [
            f"# {APPNAME.capitalize()} configuration.\n",
            f"[{self.Section.ACCOUNT}]\n"
            f"{self.AccountSectionKey.NAME} = {self.account.name}\n",
            f"[{self.Section.DATABASE}]\n"
            f"{self.DatabaseSectionKey.ADDRESS} = {self.database.address}\n",
            f"[{self.Section.GATEWAY}]\n"
            f"{self.GatewaySectionKey.NAME} = {self.gateway.name}\n",
            f"[{self.Section.DJANGO}]\n"
            f"{self.DjangoSectionKey.DEBUG} = {str(self.django.debug).lower()}\n"
            f"{self.DjangoSectionKey.ALLOWED_HOSTS} = {','.join(self.django.allowed_hosts)}\n"
        ]
        return ''.join(parts)


_cfg = None


def get_cfg() -> Cfg:
    global _cfg
    if _cfg is None:
        _cfg = Cfg()
    return _cfg
