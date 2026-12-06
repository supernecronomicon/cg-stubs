from typing import assert_type
import pdg.utils


def callback(value: int, *, label: str) -> dict[str, object]:
    return {"value": value, "label": label}


def checked() -> None:
    arguments: tuple[int] = (7,)
    keywords: dict[str, str] = {"label": "checked"}
    timer = pdg.utils.TickTimer(0.5, callback, arguments, keywords)
    assert_type(timer, pdg.utils.TickTimer)
    pdg.utils.TickTimer(interval=1, function=lambda: None)
    pdg.utils.TickTimer(0, callback, [7], keywords)
    pdg.utils.TickTimer(0, lambda: object(), None, None)
