import configparser
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from growbies.common.utils.environment import EnvironmentKey, get
from growbies.common.utils.paths import InstallPaths

@dataclass
class Django:
    """Django secrets."""
    secret_key: str = field(default='', repr=False)


@dataclass
class Secrets:
    class Section(StrEnum):
        DJANGO = 'django'

    class DjangoSectionKey(StrEnum):
        SECRET_KEY = 'secret_key'

    django: Django = field(default_factory=Django)

    @property
    def path(self) -> Path:
        """Return the secrets file path."""
        return InstallPaths.secrets_file()

    def __post_init__(self):
        """Load secrets from file and environment. Called after __init__, provided by dataclass"""
        if self.path.exists():
            cfg = configparser.ConfigParser(interpolation=None)
            cfg.read(self.path)

            self.django.secret_key = cfg.get(
                self.Section.DJANGO,
                self.DjangoSectionKey.SECRET_KEY,
                fallback=self.django.secret_key
            )

        self.django.secret_key = get(
            EnvironmentKey.DJANGO_SECRET_KEY,
            self.django.secret_key
        )

_secrets = None

def get_secrets() -> Secrets:
    global _secrets
    if _secrets is None:
        _secrets = Secrets()
    return _secrets