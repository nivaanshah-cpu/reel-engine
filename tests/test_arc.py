import datetime as dt
from engine.config import Niche
from engine.plan import arc_topic


def test_week1_arc_days():
    n = Niche("kids-body-club")
    days = n["arc"]["days"]
    assert len(days) == 7
    ids = {t["id"] for t in n.topics}
    assert set(days) <= ids
    start = dt.date.fromisoformat(n["arc"]["start"])
    assert arc_topic(n, start + dt.timedelta(days=4))["id"] == "protein-myth"
    assert arc_topic(n, start - dt.timedelta(days=1)) is None
    assert arc_topic(n, start + dt.timedelta(days=4), used={"protein-myth"}) is None
