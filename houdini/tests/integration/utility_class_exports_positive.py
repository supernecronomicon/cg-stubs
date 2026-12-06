from typing import assert_type
import pdg
import pdgutils
import pdg.types.utils.attribute as attribute
import pdg.types.utils.genericfile as genericfile
import pdg.types.utils.usdfile as usdfile


def contracts(v0: attribute.TypeRegistry,
              v1: genericfile.attribFlag,
              v2: usdfile.AttributeInfo,
              v3: usdfile.CookError,
              v4: usdfile.File,
              v5: usdfile.TypeRegistry,
              v6: usdfile.attribOrigin,
              v7: usdfile.nodeType,
              v8: usdfile.result) -> None:
    assert_type(v0, pdg.TypeRegistry)
    assert_type(v1, pdg.attribFlag)
    assert_type(v2, pdg.AttributeInfo)
    assert_type(v3, pdg.CookError)
    assert_type(v4, pdg.File)
    assert_type(v5, pdg.TypeRegistry)
    assert_type(v6, pdg.attribOrigin)
    assert_type(v7, pdg.nodeType)
    assert_type(v8, pdg.result)
