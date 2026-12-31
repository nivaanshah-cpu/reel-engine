"""Drop-in props: every .py file in this folder is loaded automatically by toon2d_props.

A file defines PROPS = {"type": draw_fn(cv, p, t, sc, W, H)} and, optionally,
EVENTS = {"type": fn(p) -> [(t, sound_kind, x), ...]} for its sound cues.
One file per new prop, so two reels made on the same day never edit the same lines.
"""
import importlib, pkgutil


def load():
    props, events = {}, {}
    for m in sorted(x.name for x in pkgutil.iter_modules(__path__)):
        mod = importlib.import_module(f"{__name__}.{m}")
        props.update(mod.PROPS); events.update(getattr(mod, "EVENTS", {}))
    return props, events
