from typing import assert_type
import pdg


def create_default_item(holder: pdg.WorkItemHolder) -> None:
    item = holder.addWorkItem(typeName=None, name='named_probe', index=7, priority=13)
    assert_type(item, pdg.WorkItem)
    assert_type(item.name, str)
    assert_type(item.index, int)
    assert_type(item.priority, int)
