# Lab Equipment Request Portal — Phase 1

A secure, LAN-accessible FastAPI and PostgreSQL backend for managing university lab equipment requests, featuring JWT authentication via `HttpOnly` cookies, role-based access control (RBAC), Fernet field-level encryption, and raw TCP socket diagnostics.

## Team
- Partner A: Mahad Yaser
- Partner B: Muhammad Hanzala

## Tech Stack
- **Backend Framework:** FastAPI (Python 3.12, Uvicorn)
- **Database:** PostgreSQL 16 (bound strictly to `127.0.0.1:5432`)
- **Authentication & Security:** JWT (`HttpOnly` cookies, HS256), bcrypt password hashing, RBAC, Fernet symmetric encryption
- **Network Diagnostics:** Python `socket` TCP client/server (`port 9000`) & `/api/v1/whoami`

---

## Setup & Installation

### 1. Clone & Create Virtual Environment
```bash
git clone [https://github.com/bsai25024-commits/lab-equipment-request-portal.git](https://github.com/bsai25024-commits/lab-equipment-request-portal.git)
cd lab-equipment-request-portal
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/WSL:
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the project root (excluded from Git via `.gitignore`):
```env
DATABASE_URL=postgresql://lab_user:lab_pass123@127.0.0.1:5432/lab_portal_db
JWT_SECRET_KEY=<YOUR_JWT_SECRET_KEY>
FERNET_KEY=<YOUR_FERNET_BASE64_KEY>
COOKIE_SECURE=false
SERVER_IP=10.246.114.106
```

### 3. Start the FastAPI Server (LAN-Accessible)
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4. Run TCP Socket Diagnostics (Port 9000)
Loopback-only mode (refuses remote clients):
```bash
python sockets/server.py 127.0.0.1
```

All-interfaces mode (accepts local & LAN clients):
```bash
python sockets/server.py 0.0.0.0
```

Client test (with optional `--hold` for `netstat` / `ss -tnp` inspection):
```bash
python sockets/client.py <SERVER_IP> hello --hold
```

---

## Key API Endpoints

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Returns hostname, `SERVER_IP`, and PostgreSQL connectivity (`true`/`false`) |
| `GET` | `/api/v1/whoami` | Public | Detects `client_ip`, `server_ip`, and `local` vs `remote` access |
| `POST` | `/api/v1/auth/register` | Public | Registers a new student account with bcrypt-hashed password |
| `POST` | `/api/v1/auth/login` | Public | Authenticates user and sets an `HttpOnly` JWT cookie |
| `POST` | `/api/v1/auth/logout` | Authenticated | Clears the `HttpOnly` authentication cookie |
| `POST` | `/api/v1/auth/change-password` | Authenticated | Verifies current password and updates hashed credentials |
| `GET` | `/api/v1/auth/me` | Authenticated | Returns the currently logged-in user and role |

---

## Two-Laptop LAN Test Results & Evidence

Testing was conducted across a shared Wi-Fi/hotspot network between Host PC (`10.246.114.106`) and Partner PC (`10.246.114.75`). All logs and screenshots are archived in `docs/evidence/`.

| Test Case | Server Bind / Target | Client Source & Target | Observed Result | Evidence File |
| :--- | :--- | :--- | :--- | :--- |
| Socket Test 1 | `127.0.0.1:9000` | Host → `127.0.0.1` | Connected; replied `LOCAL` (`client_ip = 127.0.0.1`) | `socket_local_tests.txt` |
| Socket Test 2 | `127.0.0.1:9000` | Partner (`10.246.114.75`) → `10.246.114.106` | Connection refused over LAN | `partner_remote_checks.txt` |
| Socket Test 3 | `0.0.0.0:9000` | Host → `10.246.114.106` (LAN IP) | Connected; replied `LOCAL` (`client_ip = 10.246.114.106`) + `netstat` | `socket_local_tests.txt`, `netstat_test3.txt` |
| Socket Test 4 | `0.0.0.0:9000` | Partner (`10.246.114.75`) → `10.246.114.106` | Connected; replied `REMOTE` (`client_ip = 10.246.114.75`) + `netstat` | `partner_remote_checks.txt`, `netstat_test4.txt`, `snap1_partner_socket_test4.jpg` |
| Remote API | `0.0.0.0:8000` | Partner (`10.246.114.75`) → `10.246.114.106` | `/health` OK; `/whoami` → `"remote"` | `partner_remote_checks.txt` |
| DB Isolation | `127.0.0.1:5432` | Partner (`10.246.114.75`) → `10.246.114.106` | TCP connection refused / blocked | `partner_remote_checks.txt` |
| Auth & Crypto | FastAPI + Postgres | Host (`127.0.0.1`) | `HttpOnly` cookie, RBAC & Fernet verified | `auth_cookie_proof.txt`, `jwt_and_encryption_proof.txt` |

---

## Phase 1 Conceptual Questions (Q1–Q5)

### Q1. What is a socket? Which 4 values identify one TCP connection?
A **socket** is one endpoint of a two-way network communication link, defined by the combination of an **IP address and a port number** (for example, `10.246.114.106:9000`). A single active **TCP connection** is uniquely identified by 4 values:
1. **Client IP address**
2. **Client port number** (ephemeral port)
3. **Server IP address**
4. **Server port number** (`9000`)

### Q2. What is the difference between a listening socket and a connected socket?
- **Listening socket:** Created by the server via `socket()`, `bind(host, 9000)`, and `listen()`. It stays open passively waiting for incoming client connection requests (TCP 3-way handshakes) and never sends or receives application data directly.
- **Connected socket:** Returned as a new socket object by `accept()` after a client completes the TCP 3-way handshake (`SYN`, `SYN-ACK`, `ACK`). It represents the dedicated session with that specific client and handles bidirectional data transfer (`recv()` / `send()`) until `close()` is called.

### Q3. Tests 1 and 3 both run on the same PC. Why does the server see `127.0.0.1` in one and your LAN IP in the other?
- In **Test 1**, the server binds to `127.0.0.1` and the client connects to `127.0.0.1`, so the operating system routes packets strictly over the internal loopback interface (`lo`), giving a source IP of `127.0.0.1`.
- In **Test 3**, the server binds to `0.0.0.0` (all interfaces) and the client explicitly connects to the **server's LAN IP** (`10.246.114.106`). Because the destination is the Wi-Fi/LAN interface address, the OS selects that same LAN interface IP as the source IP of the outgoing connection—so the server sees `10.246.114.106` (and still classifies it as `LOCAL` because `client_ip == server_ip`).

### Q4. Why was test 2 refused? What does binding to `127.0.0.1` vs `0.0.0.0` mean?
- **Why Test 2 was refused:** In Test 2, `server.py` was bound only to `127.0.0.1:9000`, so no process was listening on the host laptop's Wi-Fi/LAN IP (`10.246.114.106:9000`). When the partner's laptop sent a TCP `SYN` to `10.246.114.106:9000`, the OS immediately refused the connection.
- **`127.0.0.1` vs `0.0.0.0`:** Binding to `127.0.0.1` attaches the socket exclusively to the local loopback interface—traffic never leaves the machine and external PCs cannot reach it. Binding to `0.0.0.0` (`INADDR_ANY`) instructs the OS to listen on **all active IPv4 network interfaces** (both loopback and LAN/Wi-Fi), allowing both local and remote laptops on the network to connect.

### Q5. Why should the database accept connections only from `127.0.0.1`?
PostgreSQL stores all user credentials, password hashes, and sensitive records, and has no awareness of FastAPI's JWT authentication or RBAC rules. Restricting PostgreSQL to `127.0.0.1:5432` ensures that only the FastAPI backend running on the same host machine can communicate with the database over loopback, while blocking direct external connections from other devices on the network (`nc` / `Test-NetConnection` on port `5432` is refused) and minimizing exposure to brute-force or unauthorized database attacks.