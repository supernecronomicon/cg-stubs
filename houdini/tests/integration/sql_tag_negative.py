from pdg.types.utils.sql import get_by_data_tag


def unchecked() -> None:
    get_by_data_tag("typing_scalar", None).unsupported_typing_member()
