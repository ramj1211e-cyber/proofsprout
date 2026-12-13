import os
import secrets
from pathlib import Path

with os.fdopen(os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
    for key in ["POSTGRES_PASSWORD", "APP_PASSWORD", "ADMIN_TOKEN"]:
        print(key + "=" + secrets.token_hex(32), file=f)
Path("backups").mkdir(mode=0o700, exist_ok=True)
