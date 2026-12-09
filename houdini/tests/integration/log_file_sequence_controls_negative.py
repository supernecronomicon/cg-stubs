import hou

def check(values: list[hou.logging.LogEntry], path: str) -> None:
    hou.logging.saveLogsToFile([1], path)
    hou.logging.saveLogsToFile(1, path)
    hou.logging.saveLogsToFile(values, 1)
    hou.logging.saveLogsToFile((v for v in values), path)
