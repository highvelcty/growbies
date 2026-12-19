import configparser
import secrets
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
    N_BYTES = 50
    PERMISSIONS = 0o600

    class Section(StrEnum):
        DJANGO = 'django'

    class DjangoSectionKey(StrEnum):
        SECRET_KEY = 'secret_key'

    django: Django = field(default_factory=Django)

    @property
    def path(self) -> Path:
        """Return the secrets file path."""
        return InstallPaths.ETC_GROWBIES_SECRETS_CFG.value

    def generate_secret(self):
        return secrets.token_urlsafe(self.N_BYTES)

    def save(self, generate_secret = False):
        """Save secrets to the configuration file."""
        cfg = configparser.ConfigParser(interpolation=None)

        if generate_secret:
            cfg[self.Section.DJANGO] = {
                self.DjangoSectionKey.SECRET_KEY: self.generate_secret()
            }

        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.path.open('w') as f:
            cfg.write(f)

        # Restrict access to the secrets file.
        self.path.chmod(self.PERMISSIONS)

    def load(self):
        # interpolation None allows "%" in the secret key to be read literally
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