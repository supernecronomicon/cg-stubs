import haio


def unchecked(transport: haio.AsyncioTransport) -> None:
    transport.get_extra_info("socket").bit_length()
    transport.get_extra_info("sockname", 7).upper()
