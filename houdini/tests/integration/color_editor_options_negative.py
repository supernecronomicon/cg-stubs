"""Static exclusions only; these are not native rejection observations."""
import hou

def changed(color: hou.Color, alpha: float) -> None:
    pass

hou.ui.openColorEditor(changed, options={'unknown_option': True})
hou.ui.openColorEditor(changed, options={'show_alpha': 'yes'})
hou.ui.openColorEditor(changed, options=None)
