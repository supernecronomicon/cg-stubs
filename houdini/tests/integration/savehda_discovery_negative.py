import hou
from pdg.hda.savehda import (
    QCreateSaveNodeDialog,
    createSaveHDADialog,
    createSavePythonNodeDialog,
)


def check_owners(node: hou.OpNode, dialog: QCreateSaveNodeDialog) -> None:
    QCreateSaveNodeDialog("not a node", None, False)
    dialog.createUI(node)
    createSaveHDADialog("not a node")
    createSavePythonNodeDialog("not a node")
