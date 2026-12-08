from typing import assert_type
import pdg
from hrecipes import rtypes

def check(item: pdg.WorkItem, platform: pdg.platform) -> None:
    assert_type(item.setLabel("checked label"), None)
    assert_type(item.setFrame(12.5), bool)
    assert_type(item.setFrame(13.25, 0.25), bool)
    assert_type(item.setCommand("typing_metadata", False), bool)
    assert_type(item.setPlatformCommands("typing_linux", "typing_mac", "typing_windows", False), bool)
    assert_type(item.platformCommand(), str)
    assert_type(item.platformCommand(platform), str)
