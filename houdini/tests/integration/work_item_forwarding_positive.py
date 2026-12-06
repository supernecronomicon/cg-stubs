from typing import assert_type
import pdg


def forwarded(holder: pdg.WorkItemHolder, opaque: object) -> None:
    item = holder.addWorkItem(typeName="owned_custom", opaque=opaque, named={"answer": 23})
    assert_type(item, pdg.WorkItem)
