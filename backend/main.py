from http.server import BaseHTTPRequestHandler, HTTPServer
import json

profile = {
    "name": "John Doe",
    "age": 30,
    "location": "New York"
} 
class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        print(self.headers)
        print(self.client_address)
        if self.path == "/profile":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(profile).encode())
        elif self.path == "/hello":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
    
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Hello, World!</h1></body></html>")
        else:
            self.send_response(404)
            self.end_headers()
print("http://localhost:8000/profile")
HTTPServer(("", 8000), RequestHandler).serve_forever()
