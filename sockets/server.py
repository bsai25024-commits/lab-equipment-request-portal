"""TCP server that tells each client whether it is LOCAL or REMOTE.

Usage:
    python sockets/server.py             # binds to 127.0.0.1 (this PC only)
    python sockets/server.py 0.0.0.0     # binds to every interface
"""
import socket
import sys

PORT = 9000


def get_server_ips():
    """Return the set of IP addresses that belong to this machine."""
    ips = {"127.0.0.1"}

    # Addresses registered for this computer's hostname
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except socket.gaierror:
        pass

    # The address the OS would use to reach the network (the LAN IP).
    # A UDP "connect" sends no packet; it only picks the outgoing interface.
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("8.8.8.8", 80))
        ips.add(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass

    return ips


def classify(client_ip, server_ips):
    """LOCAL if the client is on this machine, otherwise REMOTE."""
    return "LOCAL" if client_ip in server_ips else "REMOTE"


def main():
    bind_host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    server_ips = get_server_ips()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((bind_host, PORT))
        listener.listen()
        listener.settimeout(1.0)  # lets Ctrl+C work on Windows

        print(f"Server listening on {bind_host}:{PORT}")
        print(f"This machine's IPs: {sorted(server_ips)}")
        print("Press Ctrl+C to stop.\n")

        try:
            while True:
                try:
                    conn, (client_ip, client_port) = listener.accept()
                except socket.timeout:
                    continue

                with conn:
                    conn.settimeout(5)
                    print(f"Connection from {client_ip}:{client_port}")
                    data = conn.recv(1024)
                    label = classify(client_ip, server_ips)
                    print(f"  message: {data.decode(errors='replace')!r} -> {label}")
                    conn.sendall(label.encode())
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nServer stopped.")