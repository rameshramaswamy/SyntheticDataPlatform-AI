import json
import aiofiles
import os
from datetime import datetime

class AuditLogger:
    """
    OPTIMIZATION: Asynchronous audit logging for compliance and model tuning.
    """
    LOG_DIR = "logs/audit"

    @classmethod
    async def log_failure(cls, category: str, content: str, reason: str):
        os.makedirs(cls.LOG_DIR, exist_ok=True)
        filename = f"{cls.LOG_DIR}/{category}_{datetime.now().strftime('%Y-%m-%d')}.jsonl"
        
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "content_hash": hash(content),
            "content_snippet": content[:200], # Don't store huge blobs if not needed
            "reason": reason
        }
        
        async with aiofiles.open(filename, mode='a') as f:
            await f.write(json.dumps(entry) + "\n")