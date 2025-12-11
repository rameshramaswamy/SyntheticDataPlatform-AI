import logging
import multiprocessing
from typing import List, Dict, Any
from concurrent.futures import ProcessPoolExecutor
from presidio_analyzer import AnalyzerEngine, PatternRecognizer, RecognizerResult
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from synth_safety.config.settings import safety_settings
import re
from faker import Faker
import hashlib

logger = logging.getLogger("pii_scrubber")

# --- Global Initialization for Workers ---
# This ensures we load Spacy/Presidio models once per process, not per request.
_analyzer: AnalyzerEngine = None
_anonymizer: AnonymizerEngine = None

FAST_PATTERNS = {
      "EMAIL": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
      "PHONE": re.compile(r'\b(?:\+?1[-. ]?)?\(?([0-9]{3})\)?[-. ]?([0-9]{3})[-. ]?([0-9]{4})\b'),
      "SSN": re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
      "IPV4": re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
 }

def _init_worker():
    """Initializer for worker processes to load models."""
    global _analyzer, _anonymizer
    
    try:
        # 1. Init Engines
        _analyzer = AnalyzerEngine()
        _anonymizer = AnonymizerEngine()
        
        # 2. Register Custom Enterprise Recognizers
        for entity, patterns in safety_settings.CUSTOM_PII_PATTERNS.items():
            recognizer = PatternRecognizer(supported_entity=entity, denominations=patterns)
            _analyzer.registry.add_recognizer(recognizer)
            
    except Exception as e:
        logger.critical(f"Failed to initialize Presidio worker: {e}")

    def _process_text(self, text: str) -> str:
        """Updated Worker function using Replacements"""
        if not _analyzer: return text

        results = _analyzer.analyze(
            text=text,
            entities=safety_settings.PII_ENTITIES,
            language='en',
            score_threshold=safety_settings.PII_CONFIDENCE_THRESHOLD
        )
        
        # Sort results by index to handle replacements correctly
        results.sort(key=lambda x: x.start, reverse=True)
        
        # Perform replacement
        mutable_text = list(text)
        
        for result in results:
            original_val = text[result.start:result.end]
            # Generate fake value
            replacement = self._get_replacement(result.entity_type, original_val)
            
            # Slice replace
            mutable_text[result.start:result.end] = list(replacement)
            
        return "".join(mutable_text)

# --- Main Class ---
class PIIScrubber:
    def __init__(self):
        # Create a persistent pool
        self.executor = ProcessPoolExecutor(
            max_workers=safety_settings.PII_WORKER_COUNT,
            initializer=_init_worker
        )
        # OPTIMIZATION: Send a dummy task to force-spawn processes and load Spacy models immediately
        # This moves the 5-second "cold start" penalty to application boot time, not user request time.
        self.executor.submit(_process_text, "Warmup John Doe").result()
        self.faker = Faker()

    # OPTIMIZATION: Consistent Replacement Strategy
    def _get_replacement(self, entity_type: str, original_text: str) -> str:
        """
        Generates a deterministic fake value based on the hash of the original text.
        'John Doe' -> always becomes 'Michael Smith' across the whole dataset.
        """
        # Create a seed from the text
        text_hash = int(hashlib.sha256(original_text.encode('utf-8')).hexdigest(), 16) % 10**8
        Faker.seed(text_hash)
        
        if entity_type == "PERSON":
            return self.faker.name()
        elif entity_type == "EMAIL_ADDRESS":
            return self.faker.email()
        elif entity_type == "PHONE_NUMBER":
            return self.faker.phone_number()
        elif entity_type == "CREDIT_CARD":
            return self.faker.credit_card_number()
        else:
            return f"<{entity_type}>" # Fallback

    async def scrub_batch_async(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enterprise Scrubbing:
        1. Extract all string values.
        2. Send to ProcessPool for parallel NLP processing.
        3. Reconstruct Objects.
        """
        import asyncio
        
        # 1. Flatten Data to extract strings requiring redaction
        tasks = []
        map_indices = [] # Keep track of (row_index, key)

        for i, row in enumerate(data):
            for key, value in row.items():
                if isinstance(value, str):
                    tasks.append(value)
                    map_indices.append((i, key))
                # Note: For prod, add recursive handling for nested dicts

        if not tasks:
            return data

        # 2. Run Parallel Scrubbing
        loop = asyncio.get_running_loop()
        # chunk_size helps performance on large batches
        scrubbed_texts = await loop.run_in_executor(
            None, 
            self._map_process, 
            tasks
        )

        # 3. Reconstruct
        scrubbed_data = [row.copy() for row in data]
        for (row_idx, key), cleaned_text in zip(map_indices, scrubbed_texts):
            scrubbed_data[row_idx][key] = cleaned_text

        return scrubbed_data

    def _map_process(self, texts):
        """Helper to map the executor over a list"""
        return list(self.executor.map(_process_text, texts))

    def shutdown(self):
        self.executor.shutdown()