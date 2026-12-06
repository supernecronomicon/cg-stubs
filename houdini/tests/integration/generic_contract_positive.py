import asyncio
from collections.abc import Coroutine
from typing import assert_type
import haio


async def value() -> int:
    return 23


def typed(loop: haio.HoudiniEventLoop, custom: Coroutine[bytes, str, int]) -> None:
    number: asyncio.Future[int] = loop.create_future()
    number.set_result(23)
    assert_type(number.result(), int)
    text: asyncio.Future[str] = loop.create_future()
    text.set_result("owned")
    assert_type(text.result(), str)
    assert_type(loop.create_task(value()), asyncio.Task[int])
    assert_type(loop.create_task(custom), asyncio.Task[int])
