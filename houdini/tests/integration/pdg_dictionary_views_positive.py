from typing import assert_type
import pdg
import _pdg


def consume_views(dictionary: pdg.Dictionary) -> None:
    assert_type(dictionary.items(), _pdg._DictionaryItemView)
    assert_type(next(iter(dictionary.items())), tuple[str, _pdg._DictValue])
    assert_type(dictionary.keys(), _pdg._DictionaryKeyView)
    assert_type(next(iter(dictionary.keys())), str)
    assert_type(dictionary.values(), _pdg._DictionaryValueView)
    assert_type(next(iter(dictionary.values())), _pdg._DictValue)
    assert_type(iter(dictionary), _pdg._DictionaryKeyIter)
    assert_type(next(iter(dictionary)), str)
