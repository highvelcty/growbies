from unittest import TestCase
from growbies.device.protocol.common.read import DataPoint

class Test(TestCase):
    def test_unknown_endpoint(self):
        buf = bytearray(b'\xfe\x01\x00\xfd\x01\x00')
        datapoint = DataPoint(buf)
        self.assertEqual(2, len(datapoint.unknown))
        for entry in datapoint.unknown:
            self.assertEqual(3, len(entry))
            self.assertTrue(isinstance(entry, bytearray))
