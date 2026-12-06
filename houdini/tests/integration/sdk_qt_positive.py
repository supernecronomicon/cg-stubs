from typing import assert_type
import hou
from hutil.Qt import QtCore, QtWidgets
from pdg.hda.savehda import QCreateSaveNodeDialog


def check_dialog(node: hou.OpNode, dialog: QCreateSaveNodeDialog) -> None:
    assert_type(dialog.op_name_le, QtWidgets.QLineEdit)
    assert_type(dialog.op_label_le, QtWidgets.QLineEdit)
    assert_type(dialog.op_tab_le, QtWidgets.QLineEdit)
    assert_type(dialog.op_name_le.text(), str)
    assert_type(dialog.op_name_le.setText("saved_name"), None)
    assert_type(QtCore.QSize(20, 30).width(), int)
    assert_type(QCreateSaveNodeDialog(node, None, False), QCreateSaveNodeDialog)
