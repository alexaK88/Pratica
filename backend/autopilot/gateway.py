"""Shared Gemini client, bounded concurrency and content-free operation metrics."""
from contextlib import contextmanager
import logging
from threading import Lock, BoundedSemaphore
from time import perf_counter
from google import genai
from google.genai import types
from backend.core.config import settings

log = logging.getLogger(__name__)
_lock = Lock()
_slots = BoundedSemaphore(2)
_client = None
_key = None

@contextmanager
def session(operation: str):
    """Lease the shared client for a bounded operation. No automatic AI retries."""
    global _client, _key
    if not settings.gemini_api_key:
        raise RuntimeError('AI not configured')
    if not _slots.acquire(timeout=2):
        raise TimeoutError('AI busy. Try again shortly.')
    started=perf_counter(); outcome='error'
    try:
        with _lock:
            if _client is None:
                _client=genai.Client(api_key=settings.gemini_api_key,http_options=types.HttpOptions(timeout=45_000))
                _key=settings.gemini_api_key
            if _key!=settings.gemini_api_key: raise RuntimeError('Restart the server after changing the AI key.')
            client=_client
        yield client
        outcome='ok'
    finally:
        _slots.release()
        log.info('gemini operation=%s outcome=%s duration_ms=%d',operation,outcome,int((perf_counter()-started)*1000))


def generate(*, contents, schema, instruction):
    with session('autopilot_intake') as client:
        response=client.models.generate_content(model=settings.gemini_model,contents=contents,config=types.GenerateContentConfig(system_instruction=instruction,response_mime_type='application/json',response_json_schema=schema.model_json_schema(),max_output_tokens=8192))
        if not response.text: raise ValueError('Empty AI response')
        result=schema.model_validate_json(response.text)
        usage=getattr(response,'usage_metadata',None)
        if usage is not None:
            log.info('gemini operation=autopilot_intake input_tokens=%s output_tokens=%s',getattr(usage,'prompt_token_count',None),getattr(usage,'candidates_token_count',None))
        return result


def close():
    global _client,_key
    with _lock:
        if _client is not None:
            _client.close()
            _client=None;_key=None
