"""A renderer can accept either homogeneous result without accepting mixtures."""
from typing import Protocol, assert_type, overload
import hou

class HomogeneousValuesConsumer(Protocol):
    @overload
    def __call__(self, values: tuple[float, ...], /) -> str: ...
    @overload
    def __call__(self, values: tuple[tuple[float, float, float], ...], /) -> str: ...

def exercise(ramp: hou.Ramp, consumer: HomogeneousValuesConsumer) -> None:
    values = ramp.values()
    assert_type(values, tuple[float, ...] | tuple[tuple[float, float, float], ...])
    rendered: str = consumer(values)
    broad: tuple[float | tuple[float, float, float], ...] = values
