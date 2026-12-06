import pdg


def misuse_search(item: pdg.WorkItem) -> None:
    # The helpers preserve arbitrary supported results.
    pdg.findData(item, 'value').not_a_search_value_method()
    pdg.findDirectData(item, 'value').not_a_search_value_method()
