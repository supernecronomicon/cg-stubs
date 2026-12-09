from typing import assert_type
import hou

def exercise(category: hou.OpNodeTypeCategory, owned_file: str, name: str, optional_name: str | None) -> None:
    assert_type(category.createDigitalAsset(hda_file_name=owned_file, description=None), None)
    assert_type(category.createDigitalAsset(name=None, hda_file_name=owned_file, description=None), None)
    assert_type(category.createDigitalAsset(name=name, hda_file_name=owned_file, description=None), hou.OpNodeType)
    assert_type(category.createDigitalAsset(name=optional_name, hda_file_name=owned_file, description=None), hou.OpNodeType | None)
