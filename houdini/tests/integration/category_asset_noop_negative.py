import hou

def exercise(category: hou.OpNodeTypeCategory, owned_file: str) -> None:
    omitted: hou.OpNodeType = category.createDigitalAsset(hda_file_name=owned_file, description=None)
    explicit: hou.OpNodeType = category.createDigitalAsset(name=None, hda_file_name=owned_file, description=None)
