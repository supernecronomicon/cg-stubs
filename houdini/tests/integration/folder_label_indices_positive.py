from typing import assert_type
import hou

def check(group: hou.ParmTemplateGroup) -> None:
    assert_type(group.findIndicesForFolder('Outer'), tuple[int, ...])
    assert_type(group.findIndicesForFolder(('Outer', 'Inner')), tuple[int, ...])
    assert_type(group.findIndicesForFolder(['Outer', 'Inner']), tuple[int, ...])
    assert_type(group.findIndicesForFolder('Missing'), tuple[int, ...])
