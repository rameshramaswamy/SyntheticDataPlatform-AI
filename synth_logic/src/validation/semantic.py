from typing import List, Dict, Tuple
import asyncio
import logging

logger = logging.getLogger("semantic_validator")

class SemanticValidator:
    @staticmethod
    async def validate_batch(schema_name: str, data: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        OPTIMIZATION: Async execution allows concurrency if checks involve I/O.
        Returns: (Valid_Rows, Invalid_Rows_With_Reasons)
        """
        valid_rows = []
        invalid_rows = []

        # Validate rows in parallel if rules are heavy
        # For CPU-bound rules, we just loop, but async allows future I/O expansion
        for row in data:
            is_valid, reason = await SemanticValidator._check_row(schema_name, row)
            if is_valid:
                valid_rows.append(row)
            else:
                invalid_rows.append({"row": row, "reason": reason})
        
        return valid_rows, invalid_rows

    @staticmethod
    async def _check_row(schema_name: str, row: Dict) -> Tuple[bool, str]:
        if schema_name == "banking_customer_v1":
            # Rule 1: Logic Check
            if row.get("risk_score", 0) > 90:
                transactions = row.get("recent_transactions", [])
                for t in transactions:
                    if t.get("amount", 0) > 50000:
                        return False, "High Risk Score cannot have >50k transaction"
            
            # Rule 2: Syntax/Format Check
            if "@" not in row.get("email", ""):
                return False, "Invalid Email Format"

        return True, ""