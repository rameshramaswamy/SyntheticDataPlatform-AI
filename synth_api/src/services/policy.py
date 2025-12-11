import requests
import json
from synth_api.config.settings import api_settings
from synth_api.src.models.schemas import User, JobCreateRequest
from fastapi import HTTPException
from synth_api.src.services.audit import AuditService
from fastapi import BackgroundTasks

class LegalPolicyService:
    # Hardcoded metadata for models (In prod, this comes from a Model Registry DB)
    MODEL_METADATA = {
        "llama-3-8b": {"license": "community", "provider": "meta"},
        "mistral-large": {"license": "apache-2.0", "provider": "mistral"},
        "nemotron-4": {"license": "nvidia-open", "provider": "nvidia"}
    }

    @staticmethod
    async def enforce_compliance(user: User, request: JobCreateRequest, bg_tasks: BackgroundTasks):
        """
        Queries OPA to check allow/deny.
        """
        model_meta = LegalPolicyService.MODEL_METADATA.get(request.model_selection)
        if not model_meta:
             raise HTTPException(status_code=400, detail="Unknown Model ID")

        # 1. Prepare Input for OPA
        opa_input = {
            "input": {
                "user": {"tier": user.tier},
                "request": {
                    "model": request.model_selection,
                    "intent": request.intent
                },
                "model_meta": model_meta
            }
        }

        # 2. Check Policy (Remote or Local Fallback)
        allowed = False
        
        if api_settings.ENABLE_LOCAL_OPA_FALLBACK:
            allowed = LegalPolicyService._local_python_fallback(opa_input["input"])
        else:
            try:
                response = requests.post(api_settings.OPA_URL, json=opa_input)
                result = response.json()
                allowed = result.get("result", {}).get("allow", False)
            except Exception:
                raise HTTPException(status_code=500, detail="Policy Engine Unavailable")

        # 3. Enforce
        if not allowed:
            # Construct a helpful legal error message
            msg = f"Compliance Blocked: User Tier '{user.tier}' cannot use model '{request.model_selection}' for '{request.intent}' purposes."
            if request.intent == "commercial" and model_meta['license'] != "apache-2.0":
                msg += " (Commercial use requires Apache-2.0 models)."
            
            raise HTTPException(status_code=403, detail=msg)
        
        tier_ok = (user.tier == "enterprise") or \
                  (user.tier == "free" and request.model_selection == "llama-3-8b")
        
        license_ok = (request.intent == "research") or \
                     (request.intent == "commercial" and model_meta['license'] == "apache-2.0")

        allowed = tier_ok and license_ok
        reason = None
        
        if not allowed:
            reason = f"Tier '{user.tier}' + Intent '{request.intent}' incompatible with Model '{request.model_selection}'"

        bg_tasks.add_task(
            AuditService.log_decision_bg, 
            user.id, user.tier, f"model:{request.model_selection}", allowed, reason
        )

        if not allowed:
            raise HTTPException(status_code=403, detail=f"Policy Violation: {reason}")

    @staticmethod
    def _local_python_fallback(inp: dict) -> bool:
        """
        Simulates the Rego policy in Python for standalone testing.
        Matching logic from policies/compliance.rego
        """
        user = inp['user']
        req = inp['request']
        meta = inp['model_meta']

        # Tier Check
        tier_ok = False
        if user['tier'] == "enterprise":
            tier_ok = True
        elif user['tier'] == "free" and req['model'] == "llama-3-8b":
            tier_ok = True

        # License Check
        license_ok = False
        if req['intent'] == "research":
            license_ok = True
        elif req['intent'] == "commercial" and meta['license'] == "apache-2.0":
            license_ok = True
            
        return tier_ok and license_ok