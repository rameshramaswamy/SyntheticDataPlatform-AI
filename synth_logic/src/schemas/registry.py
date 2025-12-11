from typing import Type, Dict, Any
from pydantic import BaseModel
from functools import lru_cache
from synth_logic.src.schemas.definitions import CustomerProfile, Transaction

class SchemaRegistry:
    _registry: Dict[str, Type[BaseModel]] = {
        "banking_customer_v1": CustomerProfile,
        "banking_transaction_v1": Transaction,
    }

    @classmethod
    def get_schema(cls, schema_name: str) -> Type[BaseModel]:
        return cls._registry[schema_name]

    @classmethod
    @lru_cache(maxsize=32)
    def get_optimized_json_schema(cls, schema_name: str) -> Dict[str, Any]:
        """
        OPTIMIZATION:
        1. Caches the schema so we don't regenerate it every call.
        2. Strips 'title' and 'description' to save tokens unless necessary.
        """
        model = cls.get_schema(schema_name)
        schema = model.model_json_schema()
        
        # Helper to recursively strip unnecessary keys to save tokens
        def clean_schema(node):
            if isinstance(node, dict):
                # Remove keys that consume tokens but don't help grammar enforcement strictly
                # Keep 'description' if you want the LLM to read it, remove 'title' usually
                node.pop('title', None) 
                # node.pop('description', None) # Keep description for context
                for key, value in node.items():
                    clean_schema(value)
            elif isinstance(node, list):
                for item in node:
                    clean_schema(item)
            return node

        return clean_schema(schema)