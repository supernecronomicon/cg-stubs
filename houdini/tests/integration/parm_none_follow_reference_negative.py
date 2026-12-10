import hou

def rejected(parm: hou.Parm, flag: bool) -> None:
    parm.set(None, follow_parm_reference=True)
    parm.set(None, follow_parm_reference=False)
    parm.set(None, None, True)
    parm.set(None, None, flag)
