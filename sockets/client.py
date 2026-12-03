"""TCP client for server.py.

Usage:
    python sockets/client.py <server_ip> [message]
Example:
    python sockets/client.py 127.0.0.1 hello
"""
import socket
import sys

PORT = 9000


def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <server_ip> [message]")
        sys.exit(1)

    server_ip = sys.argv[1]
    message = " ".join(sys.argv[2:]) or "hello"

    try:
        with socket.create_connection((server_ip, PORT), timeout=5) as sock:
            local_ip, local_port = sock.getsockname()
            print(f"Connected from {local_ip}:{local_port} to {server_ip}:{PORT}")
            sock.sendall(message.encode())
            reply = sock.recv(1024).decode()
            print(f"Server replied: {reply}")
    except ConnectionRefusedError:
        print(f"Connection refused by {server_ip}:{PORT} (nothing is listening there).")
    except TimeoutError:
        print(f"Timed out reaching {server_ip}:{PORT} (a firewall may be blocking port 9000).")
    except OSError as error:
        print(f"Connection failed: {error}")


if __name__ == "__main__":
    main()