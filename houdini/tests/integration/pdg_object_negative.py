import pdg


def unchecked_results(item: pdg.WorkItem, attribute: pdg.AttributePyObject) -> None:
    item.attribValue('python').missing_typing_method()
    item.attribArray('python').missing_typing_method()
    item.pyObjectAttribValue('python').missing_typing_method()
    attribute.value().missing_typing_method()
