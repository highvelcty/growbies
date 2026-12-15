from typing import Optional
import logging

from growbies.service.protocol.cmd import ServiceCmd
from growbies.service.protocol.exc import ServiceCmdError
from growbies.cli.common import Param as CommonParam
from growbies.cli.nvm.tare import Param
from growbies.device.protocol.common import tare as tare_mod
from growbies.device.protocol.cmd import GetTareDeviceCmd, SetTareDeviceCmd
from growbies.service.exec.ls import get_device_monitor_singleton
from growbies.device.worker.pool import get_pool

logger = logging.getLogger(__name__)

def _init(worker):
    cmd = SetTareDeviceCmd()
    cmd.init = True
    _ = worker.cmd(cmd)

def execute(cmd: ServiceCmd) -> Optional[tare_mod.Tares]:
    pool = get_pool()

    init = cmd.kw.pop(Param.INIT)
    slot = cmd.kw.pop(Param.SLOT)
    value = cmd.kw.pop(Param.VALUE)
    display_units = cmd.kw.pop(Param.DISPLAY_UNITS)

    device = get_device_monitor_singleton().devices.get(cmd.kw.pop(CommonParam.FUZZY_ID))
    try:
        worker = pool.workers[device.id]
    except KeyError:
        raise ServiceCmdError(f'Device "{device.name}" is inactive.')

    if init:
        _init(worker)
        return None

    tare: tare_mod.NvmTare = worker.cmd(GetTareDeviceCmd())

    if slot is None:
        return tare.payload

    if (value is not None or display_units is not None) and slot is None:
        raise ServiceCmdError('Slot must be provided to set attributes.')

    if slot >= len(tare.payload.tares) or slot < 0:
        raise ServiceCmdError(f'Slot index must be within range '
                              f'[0, {len(tare.payload.tares) - 1}].')
    if value is not None:
        tare.payload.tares[slot].value = value
    if display_units is not None:
        tare.payload.tares[slot].display_units = display_units

    cmd = SetTareDeviceCmd(tare=tare)

    _ = worker.cmd(cmd)
    return None
