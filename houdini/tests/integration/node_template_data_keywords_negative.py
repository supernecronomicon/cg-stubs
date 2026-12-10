import hou

def check(node: hou.OpNode) -> None:
    node.parmTemplatesAsData('typing_template_keywords', True, True)
    node.parmTemplateChildrenAsData('typing_template_keywords', True)
