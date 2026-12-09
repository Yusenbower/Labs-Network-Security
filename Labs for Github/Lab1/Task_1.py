import socket
import threading

store = {}
store_lock = threading.Lock()


def process_command(raw_line):
    line = raw_line.rstrip('\r\n')

    if line == "PING":
        return "PONG"
    elif line.startswith("ECHO "):
        return line[5:]
    elif line.startswith("GET "):
        key = line[4:]
        if not key or ' ' in key:
            return "ERR"
        with store_lock:
            return store.get(key, "NOT_FOUND")
    elif line.startswith("SET "):
        rest = line[4:]
        parts = rest.split(' ', 1)
        if len(parts) < 2 or not parts[0] or not parts[1]:
            return "ERR"
        key, value = parts[0], parts[1]
        with store_lock:
            store[key] = value
        return "OK"
    else:
        return "ERR"


def handle_client(conn, addr):
    try:
        with conn, conn.makefile('r', encoding='ascii', newline='\n') as reader:
            for line in reader:
                response = process_command(line)
                conn.sendall((response + "\n").encode('ascii'))
    except Exception as e:
        print(f"Error with client {addr}: {e}")


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 9001))
    server.listen()
    print("Server listening on port 9001...")

    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        t.start()


if __name__ == "__main__":
    start_server()