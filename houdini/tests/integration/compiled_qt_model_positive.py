from collections.abc import Sequence
from typing import assert_type

import hou
from _houqt import QT_AbstractAttributeModel, QT_MixerFilterProxyModel
from PySide6.QtCore import QAbstractItemModel, QModelIndex, QObject, QSortFilterProxyModel


class AttributeModel(hou.qt.AbstractAttributeModel):
    pass


class MixerModel(hou.qt.MixerFilterProxyModel):
    pass


def constructors(parent: QObject) -> None:
    model: QAbstractItemModel = hou.qt.AbstractAttributeModel()
    parented_model: QAbstractItemModel = hou.qt.AbstractAttributeModel(parent)
    proxy: QSortFilterProxyModel = hou.qt.MixerFilterProxyModel()
    parented_proxy: QSortFilterProxyModel = hou.qt.MixerFilterProxyModel(parent)
    subclass: QAbstractItemModel = AttributeModel(parent)
    subclass_proxy: QSortFilterProxyModel = MixerModel(parent)


def check(model: hou.qt.AbstractAttributeModel, proxy: hou.qt.MixerFilterProxyModel,
          indexes: Sequence[QModelIndex]) -> None:
    assert_type(model.collectionsPrimPath(), str)
    assert_type(model, QT_AbstractAttributeModel)
    assert_type(proxy, QT_MixerFilterProxyModel)
    assert_type(model.columnUiType(0), int)
    assert_type(model.selectionProperties(indexes), list[bool])
    assert_type(model.setCollectionsPrimPath("/World"), None)
    assert_type(proxy.collectionsPrimPath(), str)
    assert_type(proxy.columnUiType(0), int)
    assert_type(proxy.selectionProperties(indexes), list[bool])
    assert_type(proxy.setCollectionsPrimPath("/World"), None)
    assert_type(proxy.mapToSource(QModelIndex()), QModelIndex)
