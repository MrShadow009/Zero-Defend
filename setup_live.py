import subprocess, sys, secrets
from pathlib import Path
from cryptography.fernet import Fernet

if not Path(".env").exists():
    with open(".env", "x") as f:
        Path(".env").chmod(0o600)
        f.write(
            f"SECRET_KEY={secrets.token_hex(48)}\nFILE_KEY={Fernet.generate_key().decode()}\n"
        )
for task in ["migrate", "seed"]:
    subprocess.run([sys.executable, "manage.py", task], check=True)
