import os
import socket
import tempfile
import unittest

import inventory


def write_csv(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return f.name


class InventoryTests(unittest.TestCase):
    def test_load_valid(self):
        path = write_csv("name,ip,type,location,port\nsw1,10.0.0.1,switch,HQ,22\n")
        devices = inventory.load_devices(path)
        os.remove(path)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].port, 22)

    def test_invalid_ip_rejected(self):
        path = write_csv("name,ip,type,location\nsw1,999.1.1.1,switch,HQ\n")
        with self.assertRaises(ValueError):
            inventory.load_devices(path)
        os.remove(path)

    def test_missing_column_rejected(self):
        path = write_csv("name,ip\nsw1,10.0.0.1\n")
        with self.assertRaises(ValueError):
            inventory.load_devices(path)
        os.remove(path)

    def test_summary_counts(self):
        devices = [
            inventory.Device("a", "10.0.0.1", "switch", "HQ"),
            inventory.Device("b", "10.0.0.2", "server", "HQ"),
            inventory.Device("c", "10.0.1.1", "server", "DR"),
        ]
        s = inventory.summarize(devices)
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["by_type"]["server"], 2)
        self.assertEqual(s["by_subnet"]["10.0.0.0/24"], 2)

    def test_check_open_and_closed_port(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        up = inventory.check_device(inventory.Device("x", "127.0.0.1", "t", "l", port))
        server.close()
        down = inventory.check_device(inventory.Device("x", "127.0.0.1", "t", "l", port))
        self.assertEqual(up["status"], "UP")
        self.assertEqual(down["status"], "DOWN")


if __name__ == "__main__":
    unittest.main()
