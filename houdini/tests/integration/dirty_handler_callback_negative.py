"""Reject incorrect callback arities, file elements and item assumptions for the selected mode."""
import pdg

def no_arguments() -> None:
    pass

def extra_required(first: object, second: object, third: object) -> None:
    pass

def per_item(item: pdg.WorkItem, files: list[pdg.File]) -> None:
    pass

def global_handler(item: None, files: list[pdg.File]) -> None:
    pass

def wrong_files(item: pdg.WorkItem, files: list[str]) -> None:
    pass

def rejected_registrations(flag: bool) -> None:
    registry = pdg.TypeRegistry.types()
    registry.registerDirtyHandler(no_arguments)
    registry.registerDirtyHandler(extra_required)
    registry.registerDirtyHandler(per_item, is_global=True)
    registry.registerDirtyHandler(global_handler)
    registry.registerDirtyHandler(wrong_files)
    registry.registerDirtyHandler(per_item, is_global=flag)
