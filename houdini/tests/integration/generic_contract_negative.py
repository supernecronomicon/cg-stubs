import haio


def unchecked(loop: haio.HoudiniEventLoop) -> None:
    unknown = loop.create_future()
    unknown.set_result(23)
    unknown.result().upper()
