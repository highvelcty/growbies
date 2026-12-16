import unittest
import uuid

from growbies.db.models.device import Device as ORMDevice
from growbies.db.models.device import Devices as ORMDevices
from growbies.service.protocol.base.device import ConnectionState
from growbies.service.protocol.resp.resp import (
    Device as ProtocolDevice,
    Devices as ProtocolDevices,
    RespType,
)


def make_device(**overrides):
    data = {
        'id': uuid.uuid4(),
        'name': 'Test Device',
        'gateway': uuid.uuid4(),
        'serial': 'TEST123',
        'vid': 0x1234,
        'pid': 0x5678,
        'path': '/dev/test',
        'state': ConnectionState.ACTIVE,
    }
    data.update(overrides)
    return ORMDevice(**data)


class TestDeviceResponse(unittest.TestCase):

    def setUp(self):
        self.device = make_device()

    def test_orm_to_protocol(self):
        response = ProtocolDevice.model_validate(self.device)

        self.assertEqual(response.type, RespType.DEVICE)
        self.assertEqual(response.version, 1)

        self.assertEqual(
            response.model_dump(exclude={'type', 'version'}),
            self.device.model_dump()
        )

    def test_protocol_to_orm(self):
        response = ProtocolDevice.model_validate(self.device)

        device = ORMDevice.model_validate(
            response.model_dump(exclude={'type', 'version'})
        )

        self.assertEqual(
            device.model_dump(),
            self.device.model_dump()
        )

    def test_json_serialization(self):
        response = ProtocolDevice.model_validate(self.device)

        json_data = response.model_dump_json()
        restored = ProtocolDevice.model_validate_json(json_data)

        self.assertEqual(
            restored.model_dump(mode='json'),
            response.model_dump(mode='json')
        )


class TestDevicesResponse(unittest.TestCase):

    def setUp(self):
        self.devices = ORMDevices(elements=[
            make_device(name='Device 1', serial='TEST001'),
            make_device(name='Device 2', serial='TEST002'),
            make_device(name='Device 3', serial='TEST003'),
        ])

    def test_orm_to_protocol(self):
        response = ProtocolDevices(devices=self.devices)

        self.assertEqual(response.type, RespType.DEVICES)
        self.assertEqual(response.version, 1)
        self.assertEqual(len(response.devices), len(self.devices))

        for protocol_device, orm_device in zip(response.devices, self.devices):
            self.assertEqual(
                protocol_device.model_dump(),
                orm_device.model_dump()
            )

    def test_protocol_to_orm(self):
        response = ProtocolDevices(devices=self.devices)

        devices = ORMDevices(elements=[
            ORMDevice.model_validate(device.model_dump())
            for device in response.devices
        ])

        self.assertEqual(len(devices), len(self.devices))

        for device, original in zip(devices, self.devices):
            self.assertEqual(
                device.model_dump(),
                original.model_dump()
            )

    def test_json_serialization(self):
        response = ProtocolDevices(devices=self.devices)

        json_data = response.model_dump_json()
        restored = ProtocolDevices.model_validate_json(json_data)

        self.assertEqual(
            restored.model_dump(mode='json'),
            response.model_dump(mode='json')
        )

        self.assertEqual(len(restored.devices), len(self.devices))


if __name__ == '__main__':
    unittest.main()
