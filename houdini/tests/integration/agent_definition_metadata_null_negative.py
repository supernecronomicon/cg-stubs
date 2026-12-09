import hou


def exercise(definition: hou.AgentDefinition) -> None:
    definition.setMetadata(7)
    definition.setMetadata('invalid_metadata')
