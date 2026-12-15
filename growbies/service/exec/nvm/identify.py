from typing import Any, Optional
import logging

from growbies.service.protocol.cmd import ServiceCmd, ServiceOp
from growbies.service.protocol.exc import ServiceCmdError
from growbies.cli.common import Param as CommonParam
from growbies.cli.nvm.identify import Param
from growbies.common.utils.types import DeviceID
from growbies.device.protocol.cmd import (GetIdentifyDeviceCmd, SetIdentifyDeviceCmd1,
                                          SetIdentifyDeviceCmd2, SetIdentifyDeviceCmd3,
                                          SetIdentifyDeviceCmd4, SetIdentifyDeviceCmd5,
                                          SetIdentifyDeviceCmd6, SetIdentifyDeviceCmd7)
from growbies.device.protocol.common.identify import TNvmIdentify, Identify
from growbies.service.exec.ls import get_device_monitor_singleton
from growbies.device.worker.pool import get_pool

logger = logging.getLogger(__name__)

class IdentifyCmd(ServiceCmd):
    def __init__(self, device_id: DeviceID):
        kw = {
            CommonParam.FUZZY_ID: device_id
        }
        super().__init__(ServiceOp.NVM, kw)

def _init(worker):
    cmd = SetIdentifyDeviceCmd1(init=True)
    cmd.init = True
    _ = worker.cmd(cmd)

def get(device_id: DeviceID) -> TNvmIdentify:
    return execute(IdentifyCmd(device_id))

def update(device_id: DeviceID, identify_fields: dict[Identify.Field, Any]):
    cmd = IdentifyCmd(device_id)
    for field, value in identify_fields.items():
        cmd.kw[field.public_name] = value
    return execute(cmd)

def execute(cmd: ServiceCmd) -> Optional[TNvmIdentify]:
    pool = get_pool()
    init = cmd.kw.pop(Param.INIT, None)

    device = get_device_monitor_singleton().devices.get(cmd.kw.pop(CommonParam.FUZZY_ID))
    worker = pool.get_if_active_only(device.id)

    if init:
        _init(worker)
        return None

    ident: TNvmIdentify = worker.cmd(GetIdentifyDeviceCmd())

    if all(value is None for value in cmd.kw.values()):
        return ident

    for key, val in cmd.kw.items():
        if val is not None:
            try:
                getattr(ident.payload, key)
            except AttributeError:
                raise ServiceCmdError(f'Identify version {ident.VERSION} does not support the '
                                      f'"{key}" field.')
            setattr(ident.payload, key, val)

    if ident.hdr.version == SetIdentifyDeviceCmd1.VERSION:
        cmd = SetIdentifyDeviceCmd1()
    elif ident.hdr.version == SetIdentifyDeviceCmd2.VERSION:
        cmd = SetIdentifyDeviceCmd2()
    elif ident.hdr.version == SetIdentifyDeviceCmd3.VERSION:
        cmd = SetIdentifyDeviceCmd3()
    elif ident.hdr.version == SetIdentifyDeviceCmd4.VERSION:
        cmd = SetIdentifyDeviceCmd4()
    elif ident.hdr.version == SetIdentifyDeviceCmd5.VERSION:
        cmd = SetIdentifyDeviceCmd5()
    elif ident.hdr.version == SetIdentifyDeviceCmd6.VERSION:
        cmd = SetIdentifyDeviceCmd6()
    elif ident.hdr.version >= SetIdentifyDeviceCmd7.VERSION:
        cmd = SetIdentifyDeviceCmd7()
    cmd.identify = ident
    _ = worker.cmd(cmd)
    return None
