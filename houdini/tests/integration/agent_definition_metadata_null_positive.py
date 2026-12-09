from typing import assert_type
import hou


def exercise(definition: hou.AgentDefinition, metadata: hou.AgentMetadata, optional_metadata: hou.AgentMetadata | None) -> None:
    assert_type(definition.setMetadata(metadata), None)
    assert_type(definition.setMetadata(None), None)
    assert_type(definition.setMetadata(optional_metadata), None)
