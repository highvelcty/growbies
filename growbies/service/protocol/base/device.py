from enum import IntFlag
import uuid

from pydantic import BaseModel, ConfigDict, Field

from growbies.common.utils.types import Serial_t

__all__ = ['ConnectionState', 'DeviceBase']


class ConnectionState(IntFlag):
    INITIAL = 0x00
    ACTIVE = 0x02


class DeviceBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    name: str = ''
    gateway: uuid.UUID
    serial: Serial_t
    vid: int
    pid: int
    path: str | None = None
    state: ConnectionState = ConnectionState.INITIAL