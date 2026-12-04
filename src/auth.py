
"""
Autenticação da API de afiliados Shopee.
"""

import time
import hashlib

def gerar_authorization_header(app_id: str, secret: str, payload: str) -> str:

    timestamp = int(time.time())
    base = f"{app_id}{timestamp}{payload}{secret}"
    signature = hashlib.sha256( base.encode("utf-8") ).hexdigest()

    return (
        f"SHA256 Credential={app_id}, "
        f"Timestamp={timestamp}, "
        f"Signature={signature}"
    )
