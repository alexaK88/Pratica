"""On-demand AI language assistance for curated learning content only."""
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from google.genai import types
from backend.core.config import settings
from backend.autopilot.gateway import session

Language = Literal['it','es','fr','uk','ru','ar','de']
LANGUAGES = {'it':'Italian','es':'Spanish','fr':'French','uk':'Ukrainian','ru':'Russian','ar':'Arabic','de':'German'}

class ExplainRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['node','service']
    target_id: str = Field(min_length=1,max_length=150)
    language: Language
    consent: Literal[True]

class Explanation(BaseModel):
    model_config = ConfigDict(extra='forbid',str_strip_whitespace=True)
    why: str = Field(min_length=1,max_length=700)
    avoid: str = Field(min_length=1,max_length=700)


def explain(note, language):
    # Do not transmit case data, source URLs, node IDs, document text,
    # or the graph. Only translate two vetted explanatory strings.
    contents = json.dumps({'language':LANGUAGES[language], 'why':note['why'], 'avoid':note['avoid']},ensure_ascii=False)
    with session('learning_translation') as client:
        response = client.models.generate_content(
            model=settings.gemini_model, contents=contents,
            config=types.GenerateContentConfig(system_instruction='Translate the supplied why and avoid fields into the requested language in concise plain language. Preserve uncertainty and any Italian administrative term. Do not add legal claims, requirements, dates, fees, contact details, links, or instructions. Return only the two translated fields.',response_mime_type='application/json',response_json_schema=Explanation.model_json_schema(),max_output_tokens=2048))
    if not response.text: raise ValueError('Empty translation')
    return Explanation.model_validate_json(response.text)
