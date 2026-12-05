import pdg


def invalid_scalar_reads(item: pdg.WorkItem) -> None:
    item.attribArray(object())
    item.attribValue('integer', 'wrong')
