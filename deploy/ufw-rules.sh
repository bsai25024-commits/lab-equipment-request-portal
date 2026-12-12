#!/usr/bin/env bash
# VM1 (bsai25024-web - 192.168.24.10) UFW Rules
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw --force enable

# VM2 (bsai25024-api - 192.168.24.20) UFW Rules
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow from 192.168.24.10 to any port 8000 proto tcp
sudo ufw --force enable
