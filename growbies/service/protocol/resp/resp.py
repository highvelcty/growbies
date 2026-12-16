from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from ..base import DeviceBase


class RespType(StrEnum):
    DEVICE = "device"
    DEVICES = "devices"


class RespHdr(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: RespType
    version: int = Field(default=1, ge=1)


class Device(RespHdr, DeviceBase):
    type: RespType = RespType.DEVICE


class Devices(RespHdr):
    type: RespType = RespType.DEVICES
    devices: list[DeviceBase]
