import pdg


def rejected(item: pdg.WorkItem) -> None:
    with item.makeActive():
        pdg.attrib("typing_integer", index=object())
