import pdg

def check(item: pdg.WorkItem) -> None:
    item.setLabel(7)
    item.setFrame("invalid")
    item.setFrame(1.0, "invalid")
    item.setCommand(7)
    item.setPlatformCommands("linux", 7, "windows")
    item.platformCommand("Linux")
