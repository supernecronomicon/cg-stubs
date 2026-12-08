import pdg

def check(owner: pdg.AttributeOwner, integer: dict[str, int], floating: dict[str, float], mixed: dict[str, int | str], nested: dict[str, dict[str, int]], native: pdg.Dictionary) -> None:
    owner.setDictAttrib("payload", integer)
    owner.setDictAttrib("payload", floating)
    owner.setDictAttrib("payload", mixed)
    owner.setDictAttrib("payload", nested)
    owner.setDictAttrib("payload", {})
    owner.setDictAttrib("payload", {"answer": 42, "label": "ok"})
    owner.setDictAttrib("payload", native)
    owner.setDictAttrib("payload", [integer])
    owner.setDictAttrib("payload", [floating])
    owner.setDictAttrib("payload", [mixed])
    owner.setDictAttrib("payload", [nested])
    owner.setDictAttrib("payload", [{}])
    owner.setDictAttrib("payload", [{"answer": 42, "label": "ok"}])
    owner.setDictAttrib("payload", [native])
