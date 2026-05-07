# chat_server.py
# Ibrahim Chatila
# shared chat server for all games in the arcade
# run this once on one machine, all games connect to it on port 9000
# usage: python chat_server.py

import socket
import threading

HOST = '0.0.0.0'
PORT = 9000

# all connected chat clients stored as {conn: player_name}
clients = {}
clients_lock = threading.Lock()


def broadcast(sender, message):
    """send a chat message to every connected client"""
    full_msg = f"CHAT|{sender}|{message}\n"
    with clients_lock:
        dead = []
        for conn in clients:
            try:
                conn.send(full_msg.encode('utf-8'))
            except Exception:
                dead.append(conn)
        for conn in dead:
            del clients[conn]


def handle_client(conn, addr):
    player_name = "Unknown"
    buffer = ""
    try:
        while True:
            data = conn.recv(1024).decode('utf-8', errors='ignore')
            if not data:
                break
            buffer += data
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                line = line.strip()
                if line.startswith("JOIN|"):
                    # player joining: JOIN|playername
                    player_name = line.split('|', 1)[1]
                    with clients_lock:
                        clients[conn] = player_name
                    broadcast("Server", f"{player_name} joined the chat")
                    print(f"{player_name} joined from {addr}")
                elif line.startswith("CHAT|"):
                    # chat message: CHAT|playername|message
                    parts = line.split('|', 2)
                    if len(parts) == 3:
                        broadcast(parts[1], parts[2])
    except Exception:
        pass
    finally:
        with clients_lock:
            if conn in clients:
                del clients[conn]
        conn.close()
        broadcast("Server", f"{player_name} left the chat")
        print(f"{player_name} disconnected")


def start():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(32)
    print(f"Chat server running on port {PORT}")
    print(f"All games connect to this for cross-game chat")
    print(f"Find your IP: hostname -I (linux) or ipconfig (windows)")
    while True:
        conn, addr = server.accept()
        thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        thread.start()


if __name__ == '__main__':
    start()
