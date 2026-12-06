import hou


def check(model: hou.qt.AbstractAttributeModel, proxy: hou.qt.MixerFilterProxyModel) -> None:
    model.columnUiType("zero")
    proxy.columnUiType("zero")
    model.setCollectionsPrimPath(3)
    proxy.setCollectionsPrimPath(3)
    text: str = proxy.selectionProperties([])
    number: int = model.collectionsPrimPath()
    hou.qt.AbstractAttributeModel("parent")
    hou.qt.MixerFilterProxyModel("parent")
