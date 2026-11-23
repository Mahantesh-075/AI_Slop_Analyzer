# Celery application placeholder for worker jobs
import os
from config.settings import settings

# Note: Full worker tasks (fetch, clone, analyze, score, report) are implemented in Phase 2 & 3.
print(f"[{settings.APP_NAME}] Worker initialized with REDIS_URL={settings.REDIS_URL}")
