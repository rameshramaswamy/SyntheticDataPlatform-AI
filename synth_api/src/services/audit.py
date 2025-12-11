from sqlalchemy.ext.asyncio import AsyncSession
from synth_api.src.models.db_models import ComplianceAuditLog
from synth_api.src.database import AsyncSessionLocal

class AuditService:
    @staticmethod
    async def log_decision_bg(user_id: str, tier: str, resource: str, allowed: bool, reason: str):
        """
        OPTIMIZATION: Runs after response is sent. 
        Creates a new DB session to avoid 'Session Closed' errors.
        """
        async with AsyncSessionLocal() as db:
            try:
                log_entry = ComplianceAuditLog(
                    user_id=user_id,
                    user_tier=tier,
                    action="SUBMIT_JOB",
                    resource_requested=resource,
                    decision=allowed,
                    deny_reason=reason
                )
                db.add(log_entry)
                await db.commit()
            except Exception as e:
                # In prod, log this to a file/Sentry so we don't lose audit trails
                print(f"Audit Log Failed: {e}")