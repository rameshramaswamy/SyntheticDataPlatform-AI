import time
import httpx
from openai import AsyncOpenAI, APIConnectionError, RateLimitError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.config.settings import settings
from src.utils.telemetry import logger, measure_time

class AsyncInferenceEngine:
    def __init__(self):
        # : Tuned HTTP Transport for High Concurrency
        # Prevents "OS Error: Too many open files" and reduces handshake latency
        http_client = httpx.AsyncClient(
            limits=httpx.Limits(max_keepalive_connections=100, max_connections=200),
            timeout=settings.INFERENCE_TIMEOUT_SEC,
            transport=httpx.AsyncHTTPTransport(retries=3)
        )

        self.client = AsyncOpenAI(
            base_url=settings.VLLM_ENDPOINT,
            api_key=settings.VLLM_API_KEY,
            http_client=http_client
        )
        self.model = settings.MODEL_NAME

    @retry(
        retry=retry_if_exception_type((APIConnectionError, RateLimitError)),
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def generate(self, prompt: str, system_prompt: str = "You are a helpful assistant.", json_schema: dict = None):
        """
        OPTIMIZATION 6: Native Guided Decoding
        If json_schema is provided, vLLM guarantees the output matches it strictly.
        """
        logger.debug("Sending request", extra={"model": self.model})
        
        # Prepare parameters
        params = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1024,
            "temperature": 0.7,
        }

        # Inject vLLM specific constrained decoding params
        if json_schema:
            # vLLM/OpenAI-compatible extra_body for guided decoding
            params["extra_body"] = {
                "guided_json": json_schema
            }

        start_time = time.time()
        
        with measure_time("llm_inference"):
            response = await self.client.chat.completions.create(**params)

        end_time = time.time()
        latency = (end_time - start_time) * 1000
        
        content = response.choices[0].message.content
        tokens = response.usage.completion_tokens
        
        return {
            "content": content,
            "metrics": {
                "latency_ms": latency,
                "tokens_generated": tokens,
                "tps": tokens / (end_time - start_time) if tokens > 0 else 0
            }
        }