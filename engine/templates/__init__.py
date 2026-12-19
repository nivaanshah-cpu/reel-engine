"""Template registry. A template = a module exposing:
  validate(ep) -> [errors]          voice_script(ep) -> [{key, text, pause}]
  fact_refs(ep) -> [fact ids]       hook_voice(ep) / voice_lines(ep)
  number_lines(ep), line_fact(ep, where), numbers_need_facts
  Renderer(ep, niche, timeline, background) with .frame(t) -> PIL.Image and .cover() -> PIL.Image
Add a new format by dropping a module here and listing it in REGISTRY.
"""
import importlib

REGISTRY = {
    "age_chart": "engine.templates.age_chart",
    "age_chart_2d": "engine.templates.age_chart_2d",
    "story_2d": "engine.templates.story_2d",
    "list_cards": "engine.templates.list_cards",
    "swap_cards": "engine.templates.swap_cards",
    "quiz": "engine.templates.quiz",
    "myth_fact": "engine.templates.myth_fact",
}


def get(name):
    if name not in REGISTRY:
        return None
    return importlib.import_module(REGISTRY[name])
