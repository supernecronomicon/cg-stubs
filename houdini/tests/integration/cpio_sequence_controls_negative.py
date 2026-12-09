import hou

def check() -> None:
    hou.saveCPIODataToString([(1, b'x')])
    hou.saveCPIODataToString(1)
    hou.saveCPIODataToString(record for record in [('alpha', b'A')])
