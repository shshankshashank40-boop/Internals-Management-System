from app import create_app
import socket
import subprocess

app = create_app()

def get_local_ip():
    """Returns the machine's LAN IP (for phone/laptop access)."""
    try:
        # macOS Wi-Fi interface
        ip = subprocess.check_output(["ipconfig", "getifaddr", "en0"]).decode().strip()
        return ip
    except Exception:
        return "127.0.0.1"

if __name__ == '__main__':
    ip = get_local_ip()

    print("-------------------------------------------------")
    print("   INTERNALS MANAGEMENT SYSTEM RUNNING")
    print("-------------------------------------------------")
    print(f"   Local Access   : http://127.0.0.1:5002")
    print(f"   LAN Access     : http://{ip}:5002")
    print("   (Use LAN link on your phone / other laptop)")
    print("-------------------------------------------------")

    app.run(
        host="0.0.0.0",
        port=5002,
        debug=True
    )
