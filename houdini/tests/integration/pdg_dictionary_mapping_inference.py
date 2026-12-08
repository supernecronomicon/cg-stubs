import pdg

def check(dictionary: pdg.Dictionary, union_values: dict[str, int | str], objects: dict[str, object]) -> None:
    pdg.Dictionary({"answer": 42, "label": "ok"})
    pdg.Dictionary({"answer": 42, "array": [1, 2]})
    pdg.Dictionary(union_values)
    pdg.Dictionary({})
    pdg.Dictionary(objects, skip_invalid=True)
    dictionary.fromDictionary({"answer": 42, "label": "ok"})
    dictionary.fromDictionary({"answer": 42, "array": [1, 2]})
    dictionary.fromDictionary(union_values)
    dictionary.fromDictionary({})
    dictionary.fromDictionary(objects, skip_invalid=True)
