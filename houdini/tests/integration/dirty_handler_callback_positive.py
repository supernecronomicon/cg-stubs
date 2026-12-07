"""Finite typed registration callers; registration result stays None, callback result stays object."""
from typing import assert_type
import pdg

def per_item(item: pdg.WorkItem, files: list[pdg.File]) -> str:
    assert_type(item, pdg.WorkItem)
    assert_type(files, list[pdg.File])
    return 'callback result deliberately not narrowed'

def global_handler(item: None, files: list[pdg.File]) -> None:
    assert_type(item, None)
    assert_type(files, list[pdg.File])

def changing_mode(item: pdg.WorkItem | None, files: list[pdg.File]) -> object:
    assert_type(item, pdg.WorkItem | None)
    return files

def registrations(flag: bool) -> None:
    registry = pdg.TypeRegistry.types()
    assert_type(registry.registerDirtyHandler(per_item), None)
    assert_type(registry.registerDirtyHandler(per_item, is_global=False), None)
    assert_type(registry.registerDirtyHandler(per_item, pdg.dirtyHandlerType.Any, [], [], False, False), None)
    assert_type(registry.registerDirtyHandler(global_handler, is_global=True), None)
    assert_type(registry.registerDirtyHandler(global_handler, pdg.dirtyHandlerType.Any, [], [], False, True), None)
    assert_type(registry.registerDirtyHandler(changing_mode, is_global=flag), None)
    assert_type(registry.registerDirtyHandler(changing_mode, pdg.dirtyHandlerType.Any, [], [], False, flag), None)
