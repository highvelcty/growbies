import unittest
import uuid

from sqlalchemy import Integer, String, Uuid
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


from growbies.db.models.device import Device, ConnectionState
from growbies.db.models.gateway import Gateway
from growbies.service.protocol.base.device import DeviceBase


def make_device(**overrides):
    data = {
        "gateway": uuid.uuid4(),
        "serial": "test-device-001",
        "vid": 0x1234,
        "pid": 0x5678,
        "path": "/dev/test",
        "name": "Test Device",
    }
    data.update(overrides)
    return Device(**data)


class TestDeviceModel(unittest.TestCase):

    def test_inherits_device_base(self):
        self.assertTrue(issubclass(Device, DeviceBase))

    def test_defaults(self):
        device = make_device()

        self.assertIsInstance(device.id, uuid.UUID)
        self.assertEqual(device.name, "Test Device")
        self.assertEqual(device.state, ConnectionState.INITIAL)

    def test_default_name(self):
        device = make_device(name="")

        self.assertEqual(device.name, str(device.id))

    def test_columns(self):
        table = Device.__table__

        expected = {
            "id", "name", "gateway", "serial",
            "vid", "pid", "path", "state",
        }

        self.assertEqual(set(table.columns.keys()), expected)

        # Primary key
        self.assertTrue(table.c.id.primary_key)

        self.assertIsInstance(table.c.id.type, Uuid)
        self.assertIsInstance(table.c.gateway.type, PG_UUID)

        # Gateway foreign key
        gateway = table.c.gateway
        self.assertIsInstance(gateway.type, PG_UUID)
        self.assertFalse(gateway.nullable)

        fk = next(iter(gateway.foreign_keys))
        self.assertEqual(
            fk.target_fullname,
            f"{Gateway.__tablename__}.{Gateway.Key.ID}"
        )
        self.assertEqual(fk.ondelete, "CASCADE")

        # Serial
        serial = table.c.serial
        self.assertIsInstance(serial.type, String)
        self.assertTrue(serial.unique)
        self.assertTrue(serial.index)

        # VID / PID
        self.assertIsInstance(table.c.vid.type, Integer)
        self.assertIsInstance(table.c.pid.type, Integer)

        # Path
        self.assertTrue(table.c.path.nullable)

        # State
        state = table.c.state
        self.assertIsInstance(state.type, Integer)
        self.assertFalse(state.nullable)
        self.assertEqual(state.default.arg, ConnectionState.INITIAL)

    def test_relationships(self):
        relationships = Device.__mapper__.relationships

        self.assertIn("gateways", relationships)
        self.assertIn("sessions", relationships)

        self.assertEqual(
            relationships["gateways"].back_populates,
            "devices"
        )
        self.assertEqual(
            relationships["sessions"].back_populates,
            "devices"
        )


class TestDeviceTransport(unittest.TestCase):

    def test_orm_to_transport(self):
        device = make_device(state=ConnectionState.ACTIVE)

        transport = DeviceBase.model_validate(device)

        self.assertEqual(transport.id, device.id)
        self.assertEqual(transport.name, device.name)
        self.assertEqual(transport.gateway, device.gateway)
        self.assertEqual(transport.serial, device.serial)
        self.assertEqual(transport.vid, device.vid)
        self.assertEqual(transport.pid, device.pid)
        self.assertEqual(transport.path, device.path)
        self.assertEqual(transport.state, device.state)

    def test_transport_serialization(self):
        device = make_device(state=ConnectionState.ACTIVE)
        transport = DeviceBase.model_validate(device)

        payload = transport.model_dump(mode="json")

        self.assertIsInstance(payload["id"], str)
        self.assertIsInstance(payload["gateway"], str)

        restored = DeviceBase.model_validate(payload)

        self.assertEqual(restored.model_dump(), transport.model_dump())

        self.assertEqual(
            DeviceBase.model_validate(device).model_dump(mode='json'),
            device.model_dump(mode='json')
        )

    def test_transport_to_orm(self):
        transport = DeviceBase(
            gateway=uuid.uuid4(),
            serial="test-device-002",
            vid=0x1234,
            pid=0x5678,
            path=None,
            name="Transport Device",
            state=ConnectionState.ACTIVE,
        )

        device = Device(**transport.model_dump())

        self.assertEqual(device.id, transport.id)
        self.assertEqual(device.gateway, transport.gateway)
        self.assertEqual(device.serial, transport.serial)
        self.assertEqual(device.state, transport.state)
        self.assertEqual(device.name, transport.name)


if __name__ == "__main__":
    unittest.main()
