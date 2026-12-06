import hou
from pdg.hda.savehda import QCreateSaveNodeDialog


def check_dialog(node: hou.OpNode, dialog: QCreateSaveNodeDialog) -> None:
    dialog.op_name_le.setText(12)
    dialog.op_name_le = "not a widget"
    QCreateSaveNodeDialog(node, "not a parent", False)
    QCreateSaveNodeDialog("not a node", None, False)
