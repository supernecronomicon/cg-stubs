import hou

def check(cpio_text: list[tuple[str, str]], cpio_mixed: list[tuple[str, bytes | str]], index_text: dict[str, str], index_mixed: dict[str, bytes | str], cpio_int: list[tuple[str, int]], index_int: dict[str, int]) -> None:
    hou.saveCPIODataToString(cpio_text)
    hou.saveCPIODataToString(cpio_mixed)
    hou.saveIndexDataToString(index_text)
    hou.saveIndexDataToString(index_mixed)
    hou.saveCPIODataToString(cpio_int)
    hou.saveIndexDataToString(index_int)
