import ctypes
import logging
from ctypes import sizeof
from datetime import datetime
from enum import IntEnum
from math import nan, isnan

from prettytable import PrettyTable

from .common import BaseStructure
from growbies.constants import UINT8_MAX
from growbies.service.protocol.exc import ServiceCmdError
from growbies.common.utils.report import format_dropped_bytes, INDENT, list_str_wrap
from growbies.common.utils.timestamp import get_utc_iso_ts_str, get_utc_dt, TS_t

logger = logging.getLogger(__name__)

class TLVHdr(BaseStructure):
    class EndpointType(IntEnum):
        MASS_SENSORS = 0
        MASS = 1
        MASS_ERRORS = 2
        TEMPERATURE_SENSORS = 3
        TEMPERATURE = 4
        TEMPERATURE_ERRORS = 5
        TARE = 6
        UNKNOWN = UINT8_MAX

        @property
        def type(self):
            if self.value in (self.MASS_SENSORS, self.MASS, self.TARE,
                              self.TEMPERATURE_SENSORS, self.TEMPERATURE):
                return ctypes.c_float
            elif self.value in (self.MASS_ERRORS, self.TEMPERATURE_ERRORS):
                return ctypes.c_uint32
            else:
                return bytes

        def __str__(self):
            return self.name

    TYPE_FIELD_CTYPE = ctypes.c_uint8
    class Field(BaseStructure.Field):
        TYPE = '_type'
        LENGTH = '_length'

    _fields_ = [
        (Field.TYPE, TYPE_FIELD_CTYPE),
        (Field.LENGTH, ctypes.c_uint8)
    ]

    @property
    def type(self) -> EndpointType | int:
        val = getattr(self, self.Field.TYPE)
        try:
            return self.EndpointType(getattr(self, self.Field.TYPE))
        except ValueError:
            return val

    @type.setter
    def type(self, value: EndpointType):
        setattr(self, self.Field.TYPE, value)

    @property
    def length(self) -> int:
        return getattr(self, self.Field.LENGTH)

    @length.setter
    def length(self, value: int):
        setattr(self, self.Field.LENGTH, value)

class DataPoint:
    def __init__(self, buf: bytearray | memoryview, timestamp:  TS_t | None = None):
        if timestamp is None:
            self._timestamp = get_utc_dt()
        else:
            self._timestamp = timestamp
        self._type_vals = dict()

        # Copy for queue passing safety across threads.
        if isinstance(buf, memoryview):
            buf = bytearray(buf)

        offset = 0
        while offset <= len(buf) - sizeof(TLVHdr):
            hdr = TLVHdr.from_buffer(buf, offset)
            offset += sizeof(hdr)

            try:
                etype = TLVHdr.EndpointType(hdr.type)
                if etype == TLVHdr.EndpointType.UNKNOWN:
                    etype = None
            except ValueError:
                etype = None


            if etype is None:
                offset -= sizeof(hdr)
                datalen = sizeof(hdr) + hdr.length
                if TLVHdr.EndpointType.UNKNOWN not in self._type_vals:
                    self._type_vals[TLVHdr.EndpointType.UNKNOWN] = list()
                self._type_vals[TLVHdr.EndpointType.UNKNOWN].append(buf[offset:offset+datalen])
                offset += datalen
            else:
                klass = etype.type
                required = sizeof(klass)

                if offset + required > len(buf):
                    raise ServiceCmdError(f'Buffer underflow while deserializing to '
                                          f'{DataPoint.__qualname__}. Endpoint type {hdr.type} '
                                          f'requires {required} bytes starting at offset '
                                          f'{offset}. Length of buffer is {len(buf)} bytes.')
                else:
                    if hdr.type not in self._type_vals:
                        self._type_vals[hdr.type] = list()
                    for ii in range(hdr.length // required):
                        self._type_vals[hdr.type].append(klass.from_buffer(buf, offset).value)
                        offset += required

    def _get_table(self) -> PrettyTable:
        def fmt(val: float) -> str:
            if isnan(val):
                return 'nan'
            return f'{val:.2f}'

        mass_sensors = list_str_wrap(self._type_vals.get(TLVHdr.EndpointType.MASS_SENSORS, []))
        mass_errors = list_str_wrap(self._type_vals.get(TLVHdr.EndpointType.MASS_ERRORS, []))
        total_mass = self._type_vals.get(TLVHdr.EndpointType.MASS, [nan])[0]
        total_mass = fmt(total_mass)
        temp_sensors = list_str_wrap(
            self._type_vals.get(TLVHdr.EndpointType.TEMPERATURE_SENSORS, []))
        temp_errors = list_str_wrap(self._type_vals.get(
            TLVHdr.EndpointType.TEMPERATURE_ERRORS, []))
        avg_temp = self._type_vals.get(TLVHdr.EndpointType.TEMPERATURE, [nan])[0]
        avg_temp = fmt(avg_temp)
        tare_values = list_str_wrap(self._type_vals.get(TLVHdr.EndpointType.TARE, []))

        table = PrettyTable(title = 'DataPoint')
        table.field_names = ['Field', 'Value']
        for field in table.field_names:
            table.align[field] = 'l'
        table.add_row(['Timestamp', get_utc_iso_ts_str(self._timestamp, timespec='seconds')])
        table.add_row(['Mass (g)', total_mass])
        table.add_row(['Mass Sensors (ADC)', mass_sensors])
        table.add_row(['Mass Errors', mass_errors])
        table.add_row(['Tare', tare_values])
        table.add_row(['Temperature (*C)', avg_temp])
        table.add_row(['Temperature Sensors (*C)', temp_sensors])
        table.add_row(['Temperature Errors', temp_errors])

        return table

    def _get_unknown_endpoint_str(self) -> str:
        unknown_bufs = self._type_vals.get(TLVHdr.EndpointType.UNKNOWN, [])
        str_list = list()
        if unknown_bufs:
            str_list.append('Unknown Endpoints:')
            for buf in unknown_bufs:
                str_list += [f'{INDENT}{format_dropped_bytes(buf)}']
        return '\n'.join(str_list)

    def __str__(self) -> str:
        str_list = [
            str(self._get_table()),
        ]
        unknown_endpoint_str = self._get_unknown_endpoint_str()
        if unknown_endpoint_str:
            str_list.append(unknown_endpoint_str)
        return '\n'.join(str_list)

    @property
    def mass_sensors(self) -> list[float]:
        return self._type_vals.get(TLVHdr.EndpointType.MASS_SENSORS, list())

    @property
    def mass(self) -> float:
        return self._type_vals.get(TLVHdr.EndpointType.MASS, [float('nan')])[0]

    @property
    def mass_errors(self) -> list[int]:
        return self._type_vals.get(TLVHdr.EndpointType.MASS_ERRORS, list())

    @property
    def temperature_sensors(self) -> list[int]:
        return self._type_vals.get(TLVHdr.EndpointType.TEMPERATURE_SENSORS, list())

    @property
    def temperature(self) -> float:
        return self._type_vals.get(TLVHdr.EndpointType.TEMPERATURE, [float('nan')])[0]

    @property
    def temperature_errors(self) -> list[int]:
        return self._type_vals.get(TLVHdr.EndpointType.TEMPERATURE_ERRORS, list())

    @property
    def tare(self) -> list[float]:
        return self._type_vals.get(TLVHdr.EndpointType.TARE, list())

    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    @property
    def unknown(self) -> list[bytes]:
        return self._type_vals.get(TLVHdr.EndpointType.UNKNOWN, list())

    def get_mass_error_at_idx(self, idx: int) -> int | None:
        if idx < len(self.mass_errors):
            return self.mass_errors[idx]
        elif idx >= len(self.mass_sensors):
            raise IndexError(f'Index {idx} must be less than {len(self.mass_sensors)}')
        return None

    def get_temperature_error_at_idx(self, idx: int) -> int | None:
        if idx < len(self.temperature_errors):
            return self.temperature_errors[idx]
        elif idx >= len(self.temperature_sensors):
            raise IndexError(f'Index {idx} must be less than {len(self.temperature_sensors)}')
        return None

