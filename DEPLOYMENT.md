# Lab Equipment Request Portal — Two-Tier VM Deployment (Phase 2)

## Network Topology (`192.168.24.0/24` Host-Only Subnet)
- **Windows Host:** `192.168.24.1`
- **VM1 (`bsai25024-web`):** `192.168.24.10` — Nginx static Vue 3 SPA + `/api/` reverse proxy to `http://api.lab.local:8000` (`22/tcp`, `80/tcp` open)
- **VM2 (`bsai25024-api`):** `192.168.24.20` — Gunicorn/Uvicorn FastAPI (`192.168.24.20:8000`) + PostgreSQL (`127.0.0.1:5432`) (`22/tcp` open; `8000/tcp` restricted to `192.168.24.10`)

## Verification Evidence
- Portal verified end-to-end at `http://192.168.24.10` (registration, JWT HttpOnly cookie auth, AES-256 Fernet-encrypted Student Roll Numbers, equipment request CRUD).
- `/api/v1/whoami` confirmed Nginx reverse-proxy forwarding (`client_ip: 192.168.24.10`, `x_real_ip: 192.168.24.1`).
- Direct requests from `192.168.24.1` to `192.168.24.20:8000` blocked by VM2 UFW firewall; `tcpdump` verified private inter-VM traffic on `enp0s8`.
