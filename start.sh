#!/bin/bash

# Move to the directory where this script is located
cd "$(dirname "$0")"

# Activate virtual environment (venv or venv_mac)
if [ -f venv/bin/activate ]; then
    source venv/bin/activate
elif [ -f venv_mac/bin/activate ]; then
    source venv_mac/bin/activate
else
    echo "No virtual environment found! Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt
fi

echo "---------------------------------------------"
echo "  Starting Internals Management System"
echo "---------------------------------------------"
echo "  Local   : http://127.0.0.1:5002"
LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || echo "127.0.0.1")
echo "  Network : http://$LAN_IP:5002"
echo "---------------------------------------------"

export FLASK_APP=run.py
export FLASK_DEBUG=1

python -m flask run --host=0.0.0.0 --port=5002
