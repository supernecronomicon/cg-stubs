"""Checker-only rejected inputs and incompatible component destinations."""
import pdg


def rejected(file: pdg.File) -> None:
    file['path']
    file[0:2]
    path_as_int: int = file[0]
    hash_as_str: str = file[2]
    tag_as_bool: bool = file[1]
