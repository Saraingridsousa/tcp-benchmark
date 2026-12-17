from __future__ import annotations

import socket
import threading
import unittest

from benchmark import percentile
from protocol import ProtocolError, build_frame, receive_message
from server import make_server


class ProtocolTests(unittest.TestCase):
    def test_percentile(self) -> None:
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.assertEqual(percentile(values, 50), 3.0)
        self.assertAlmostEqual(percentile(values, 95), 4.8)

    def test_rejects_oversized_message(self) -> None:
        sender, receiver = socket.socketpair()
        try:
            sender.sendall(build_frame(b"12345"))
            with self.assertRaises(ProtocolError):
                receive_message(receiver, max_message_size=4)
        finally:
            sender.close()
            receiver.close()


class ServerIntegrationTests(unittest.TestCase):
    def test_server_echoes_complete_payload(self) -> None:
        server = make_server("127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = server.server_address
            payload = bytes(range(256)) * 4
            with socket.create_connection((host, port), timeout=2) as client:
                client.settimeout(2)
                client.sendall(build_frame(payload))
                self.assertEqual(receive_message(client), payload)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()

