"""slowapi hız sınırları. İstemci IP'si Caddy'nin X-Forwarded-For başlığından gelir
(uvicorn/gunicorn `--forwarded-allow-ips` ile yalnızca Caddy'ye güvenilir)."""

from slowapi import Limiter
from slowapi.util import get_remote_address

LOGIN = "5/minute"
REGISTER = "3/hour"
REFRESH = "30/hour"
SUBMISSION = "10/minute"
REPORT = "10/hour"
TABLE_CREATE = "10/hour"
TABLE_JOIN = "20/hour"  # davet kodu tahminine karşı

# `enabled` değeri create_app() içinde ayarlardan atanır.
limiter = Limiter(key_func=get_remote_address)
