from http.server import BaseHTTPRequestHandler, HTTPServer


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

        with open("hikvision_last_event.bin", "wb") as f:
            f.write(body)

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), HikvisionHandler)
    print("Listening on http://0.0.0.0:8000/hikvision/events/")
    server.serve_forever()
