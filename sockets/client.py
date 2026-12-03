

import socket
import sys

PORT = 9000


def main():
    hold = "--hold" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--hold"]

    if len(args) == 0:
        print("Usage: python client.py <server_ip> [message] [--hold]")
        return

    server_ip = args[0]
    message = " ".join(args[1:]) or "hello"

    try:
        sock = socket.create_connection((server_ip, PORT), timeout=5)
    except ConnectionRefusedError:
        print(f"Connection refused by {server_ip}:{PORT} (nothing is listening there).")
        return
    except TimeoutError:
        print(f"Timed out reaching {server_ip}:{PORT} (a firewall may be blocking port 9000).")
        return
    except OSError as error:
        print(f"Connection failed: {error}")
        return

    my_ip, my_port = sock.getsockname()
    print(f"Connected from {my_ip}:{my_port} to {server_ip}:{PORT}")

    sock.sendall(message.encode())
    reply = sock.recv(1024).decode()
    print(f"Server replied: {reply}")

    if hold:
        input("Connection is open. Run netstat now, then press Enter to close... ")

    sock.close()


if __name__ == "__main__":
    main()