"""Static callers only; neither the checker nor this fixture opens a UI."""
from typing import assert_type
import hou
from pdg.hda.savehda import (
    QCreateSaveNodeDialog,
    createSaveHDADialog,
    createSavePythonNodeDialog,
)


def check_owners(node: hou.OpNode, dialog: QCreateSaveNodeDialog) -> None:
    assert_type(QCreateSaveNodeDialog(node, None, False), QCreateSaveNodeDialog)
    assert_type(dialog.createUI(), None)
    assert_type(createSaveHDADialog(node), None)
    assert_type(createSavePythonNodeDialog(node), None)
