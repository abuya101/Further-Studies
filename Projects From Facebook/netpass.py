import subprocess

ssid = input("Wi-Fi network name: ").strip()

if not ssid:
    raise SystemExit("Enter a Wi-Fi network name.")

result = subprocess.run(
    ["nmcli", "--ask", "device", "wifi", "connect", ssid]
)

raise SystemExit(result.returncode)