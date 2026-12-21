"""Load a niche pack: niches/<slug>/{niche.yaml, topics.yaml, watch.yaml} merged over engine/defaults.yaml."""
import copy, json, os
from pathlib import Path
import yaml
from . import ROOT, NICHES, DATA


def _merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _yaml(p):
    return yaml.safe_load(open(p, encoding="utf-8")) if Path(p).exists() else {}


class Niche:
    def __init__(self, slug):
        self.slug = slug
        self.dir = NICHES / slug
        if not (self.dir / "niche.yaml").exists():
            raise SystemExit(f"no niche pack at {self.dir}")
        self.cfg = _merge(_yaml(ROOT / "engine/defaults.yaml"), _yaml(self.dir / "niche.yaml"))
        self.cfg.update(local_switches(slug))
        self.topics = _yaml(self.dir / "topics.yaml").get("topics", [])
        self.watch = _yaml(self.dir / "watch.yaml")
        self.data = DATA / slug
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "scout").mkdir(exist_ok=True)

    def __getitem__(self, k):
        return self.cfg[k]

    def get(self, k, d=None):
        return self.cfg.get(k, d)

    @property
    def episodes_dir(self):
        d = self.dir / "episodes"; d.mkdir(exist_ok=True); return d

    def episodes(self):
        return [load_episode(p) for p in sorted(self.episodes_dir.glob("*.json"))]

    def rules(self):
        r = _yaml(ROOT / "engine/rules/global.yaml")
        if self.get("brand_link"):
            r = _merge_rules(r, _yaml(ROOT / f"engine/rules/{self['brand_link']}.yaml"))
        return _merge_rules(r, _yaml(self.dir / "rules.yaml"))

    def secret(self, name):
        """IG_TOKEN etc. Looks for <NAME>_<PREFIX> in env or in SECRETS_JSON (GitHub Actions toJSON(secrets))."""
        pre = self.get("secrets_prefix") or self.slug.upper().replace("-", "_")
        key = f"{name}_{pre}"
        if os.environ.get(key):
            return os.environ[key]
        js = json.loads(os.environ.get("SECRETS_JSON") or "{}")
        return js.get(key)


def local_switches(slug):
    """pages.yaml (repo root, optional) decides which pages THIS copy of the repo runs and posts.
    The original repo has no pages.yaml, so each niche.yaml's own enabled/publish apply. A fork or
    copy run by someone else adds one, e.g. {run: [the-parent-project], publish: [the-parent-project]},
    and never has to edit (or conflict on) the shared niche.yaml files. See pages.example.yaml."""
    pages = _yaml(ROOT / "pages.yaml")
    out = {}
    if "run" in pages: out["enabled"] = slug in (pages.get("run") or [])
    if "publish" in pages: out["publish"] = slug in (pages.get("publish") or [])
    return out


def _merge_rules(a, b):
    out = dict(a or {})
    for k, v in (b or {}).items():
        out[k] = (out.get(k) or []) + v if isinstance(v, list) else v
    return out


def all_niches(enabled_only=True):
    out = []
    for p in sorted(NICHES.glob("*/niche.yaml")):
        if p.parent.name.startswith("_"):
            continue
        n = Niche(p.parent.name)
        if n.get("enabled") or not enabled_only:
            out.append(n)
    return out


def load_episode(path):
    ep = json.load(open(path, encoding="utf-8"))
    ep["_path"] = str(path)
    return ep


def save_episode(ep):
    p = ep.pop("_path")
    json.dump(ep, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ep["_path"] = p
