import hou

def check(group: hou.ParmTemplateGroup, folder: hou.FolderParmTemplate) -> None:
    group.findIndicesForFolder(folder)
    group.findIndicesForFolder(('Outer', 17))
    group.findIndicesForFolder(17)
