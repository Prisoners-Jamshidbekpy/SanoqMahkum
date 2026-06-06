import os
from http.server import BaseHTTPRequestHandler, HTTPServer

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8222
DEFAULT_OUTPUT_FILE = "hikvision_last_event.bin"


class HikvisionHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        print("\n" + "=" * 80)
        print("NEW REQUEST")
        print("Client:", self.client_address)
        print("Method:", self.command)
        print("Path:", self.path)
        print("Headers:\n", self.headers)

        content_type = self.headers.get("Content-Type", "")
        print("Content-Type:", content_type)

        print("\nRAW BODY (first 5000 bytes):")
        print(body[:5000].decode("utf-8", errors="ignore"))

        output_file = os.getenv("FACEID_EVENTS_OUTPUT_FILE", DEFAULT_OUTPUT_FILE)
        with open(output_file, "wb") as f:
            f.write(body)

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    host = os.getenv("FACEID_EVENTS_HOST", DEFAULT_HOST)
    port = int(os.getenv("FACEID_EVENTS_PORT", str(DEFAULT_PORT)))
    server = HTTPServer((host, port), HikvisionHandler)
    print(f"Listening on http://{host}:{port}/hikvision/events/")
    server.serve_forever()
