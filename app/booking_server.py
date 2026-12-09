"""HTTP layer of the booking service. For testing only; do not deploy.

Usage (from the project root):
    .\\.venv\\Scripts\\python.exe -m app.booking_server --port 8000
"""

import argparse
import json
import logging
import re
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.booking_service import BookingError, BookingStore

HOST = "127.0.0.1"  # local connections only
MAX_BODY_BYTES = 10_000
# At most 18 digits, so the value always fits in an SQLite integer.
BOOKING_PATH = re.compile(r"/bookings/([0-9]{1,18})")

logger = logging.getLogger("booking_server")


class BookingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok"})
            return
        self._with_booking_id(lambda booking_id: (200, self.server.store.get_booking(booking_id)))

    def do_POST(self):
        if self.path != "/bookings":
            self._send(404, {"error": "not found"})
            return
        self._handle(lambda: (201, self.server.store.create_booking(self._read_json())))

    def do_PUT(self):
        self._with_booking_id(
            lambda booking_id: (
                200,
                self.server.store.update_booking(booking_id, self._read_json()),
            )
        )

    def do_DELETE(self):
        def delete(booking_id):
            self.server.store.delete_booking(booking_id)
            return 204, None

        self._with_booking_id(delete)

    def _with_booking_id(self, action):
        match = BOOKING_PATH.fullmatch(self.path)
        if match is None:
            self._send(404, {"error": "not found"})
            return
        self._handle(lambda: action(int(match.group(1))))

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= MAX_BODY_BYTES:
                raise ValueError("body size out of range")
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, RecursionError):
            raise BookingError(400, "the request body must be valid JSON") from None

    def _handle(self, action):
        try:
            status, body = action()
        except BookingError as error:
            status, body = error.status, {"error": error.message}
        except Exception:
            logger.exception("Unhandled error")
            status, body = 500, {"error": "internal error"}
        self._send(status, body)

    def _send(self, status, body):
        data = b"" if body is None else json.dumps(body).encode("utf-8")
        self.send_response(status)
        if body is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        logger.info(format, *args)


class BookingServer(ThreadingHTTPServer):
    # The default backlog (5) is too small for the concurrency test.
    request_queue_size = 50

    def __init__(self, address, store):
        super().__init__(address, BookingHandler)
        self.store = store


@contextmanager
def running_server(db_path):
    """Run the service on a free local port and yield its base URL."""
    server = BookingServer((HOST, 0), BookingStore(db_path))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://{}:{}".format(HOST, server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main():
    parser = argparse.ArgumentParser(description="Meeting room booking service (testing only).")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="bookings.db", help="SQLite database file")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    server = BookingServer((HOST, args.port), BookingStore(args.db))
    print("Listening on http://{}:{} (Ctrl+C to stop)".format(HOST, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
