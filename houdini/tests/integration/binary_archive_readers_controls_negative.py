import hou

def check() -> None:
    hou.loadCPIODataFromString(1)
    hou.loadIndexDataFromString('text')
    hou.loadIndexDataFromString(1)
