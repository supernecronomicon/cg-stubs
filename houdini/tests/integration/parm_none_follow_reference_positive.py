import hou
from typing import assert_type

def accepted(parm: hou.Parm, geometry: hou.Geometry, flag: bool | None,
             value: str | None) -> None:
    assert_type(parm.set(None), None)
    assert_type(parm.set(None, follow_parm_reference=None), None)
    assert_type(parm.set(None, None, None), None)
    # Preserve the separate SDK language branch; this is a typing control only.
    assert_type(parm.set(None, language=hou.exprLanguage.Python), None)
    assert_type(parm.set(geometry), None)
    assert_type(parm.set(geometry, follow_parm_reference=None), None)
    assert_type(parm.set(geometry, follow_parm_reference=True), None)
    assert_type(parm.set(geometry, follow_parm_reference=False), None)
    assert_type(parm.set(geometry, None, flag), None)
    assert_type(parm.set(value, follow_parm_reference=None), None)
