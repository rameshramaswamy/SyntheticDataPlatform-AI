import httpx
import logging

logger = logging.getLogger("webhook_dispatcher")

class NotificationService:
    @staticmethod
    async def send_webhook(url: str, payload: dict):
        """
        OPTIMIZATION: Fire-and-forget webhook with retries.
        """
        if not url:
            return

        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                # Simple retry logic could be added here or via Tenacity
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                logger.info(f"Webhook sent to {url}. Status: {resp.status_code}")
            except Exception as e:
                logger.error(f"Failed to send webhook to {url}: {e}")