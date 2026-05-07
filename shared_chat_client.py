# shared_chat_client.py
# Ibrahim Chatila
# shared chat client that any game can import to connect to the chat server
# usage: from shared_chat_client import ChatClient

import socket
import threading
from queue import Queue


class ChatClient:
    def __init__(self, player_name, host='localhost', port=9000):
        self.player_name = player_name
        self.host = host
        self.port = port
        self.sock = None
        self.connected = False
        self.incoming = Queue()

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            self.connected = True
            self.sock.send(f"JOIN|{self.player_name}\n".encode('utf-8'))
            thread = threading.Thread(target=self._receive_loop, daemon=True)
            thread.start()
            print(f"Connected to chat server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Chat server not available: {e}")
            self.connected = False
            return False

    def _receive_loop(self):
        buffer = ""
        try:
            while self.connected:
                data = self.sock.recv(1024).decode('utf-8', errors='ignore')
                if not data:
                    break
                buffer += data
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()
                    if line.startswith("CHAT|"):
                        parts = line.split('|', 2)
                        if len(parts) == 3:
                            self.incoming.put((parts[1], parts[2]))
        except Exception:
            pass
        self.connected = False

    def send(self, message):
        if self.connected:
            try:
                self.sock.send(f"CHAT|{self.player_name}|{message}\n".encode('utf-8'))
            except Exception:
                self.connected = False

    def get_messages(self):
        """return list of (sender, message) received since last call"""
        messages = []
        while not self.incoming.empty():
            messages.append(self.incoming.get())
        return messages

    def disconnect(self):
        self.connected = False
        if self.sock:
            self.sock.close()
