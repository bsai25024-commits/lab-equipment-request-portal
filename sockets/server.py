
import socket
import sys

PORT = 9000


def check_client(client_ip, server_ip):
    # same PC if the client is on loopback or comes from the server's own IP
    if client_ip == "127.0.0.1" or client_ip == server_ip:
        return "LOCAL"
    return "REMOTE"


def handle_client(conn, address):
    client_ip, client_port = address
    # the address the client used to reach us (this is the server's own IP)
    server_ip = conn.getsockname()[0]
    conn.settimeout(30)

    print(f"Connection from {client_ip}:{client_port}")
    print(f"  client reached the server on {server_ip}")

    try:
        message = conn.recv(1024).decode()
        answer = check_client(client_ip, server_ip)
        print(f"  message: {message} -> {answer}")
        conn.sendall(answer.encode())

        # wait for the client to close, so the connection stays open
        # long enough to see it with netstat
        conn.recv(1024)
    except OSError:
        pass

    conn.close()
    print("  connection closed\n")


def main():
    host = "127.0.0.1"
    if len(sys.argv) > 1:
        host = sys.argv[1]

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, PORT))
        server.listen()
        server.settimeout(1)  # so Ctrl+C works on Windows

        print(f"Server listening on {host}:{PORT}")
        print("Press Ctrl+C to stop.\n")

        while True:
            try:
                conn, address = server.accept()
            except socket.timeout:
                continue
            handle_client(conn, address)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nServer stopped.")