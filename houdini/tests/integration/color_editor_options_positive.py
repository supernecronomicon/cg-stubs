"""Static callers only: never execute this file or open a graphical editor."""
from typing import assert_type
import hou

def changed(color: hou.Color, alpha: float) -> None:
    pass

options: hou._ColorEditorOptionsArg = {'show_alpha': True, 'ocio_show_info': False}
assert_type(hou.ui.openColorEditor(changed), None)
assert_type(hou.ui.openColorEditor(changed, True, None, 0.5), None)
assert_type(hou.ui.openColorEditor(changed, options={}), None)
assert_type(hou.ui.openColorEditor(changed, options={'show_alpha': True}), None)
assert_type(hou.ui.openColorEditor(changed, True, None, 0.5, {}), None)
assert_type(hou.ui.openColorEditor(changed, options=options), None)
