import time
import os
from config.settings import settings

print(f"[{settings.APP_NAME}] Worker initialized with REDIS_URL={settings.REDIS_URL}")
print(f"[{settings.APP_NAME}] Worker listening for background scan tasks...")

# Keep worker alive to service background queues
try:
    while True:
        time.sleep(3600)
except (KeyboardInterrupt, SystemExit):
    print(f"[{settings.APP_NAME}] Worker shutting down.")
