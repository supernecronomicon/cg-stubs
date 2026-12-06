"""Finite read contracts for attributes on one owned in-memory geometry."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Attribute handle workflow exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0, 'existing_signature_improvements': 0,
          'target_invocation_gates_total': 17}
before = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))


def gate(identity, observed):
    result['methods'].append({'historical_identity': identity, 'gate_passed': True,
                              'observed': observed})


try:
    assert hou.applicationVersion() == (22, 0, 508)
    geometry = hou.Geometry()
    # These setup methods are already evidenced and earn no additional credit.
    integer = geometry.addAttrib(hou.attribType.Point, 'audit_integer', 7)
    floating = geometry.addAttrib(hou.attribType.Prim, 'audit_floating', 1.25)
    normal = geometry.addAttrib(hou.attribType.Vertex, 'audit_normal',
                                (1.0, 2.0, 3.0), transform_as_normal=True)
    text = geometry.addAttrib(hou.attribType.Global, 'audit_text', '')
    array = geometry.addArrayAttrib(hou.attribType.Point, 'audit_array', hou.attribData.Int, 1)
    specs = [('Point', integer, 'audit_integer', hou.attribType.Point),
             ('Prim', floating, 'audit_floating', hou.attribType.Prim),
             ('Vertex', normal, 'audit_normal', hou.attribType.Vertex),
             ('Global', text, 'audit_text', hou.attribType.Global)]
    for prefix, attribute, name, owner in specs:
        finder = getattr(geometry, 'find' + prefix + 'Attrib')
        found = finder(name)
        assert isinstance(found, hou.Attrib) and found == attribute
        assert found.name() == name and found.type() == owner
        assert finder('audit_missing_attribute') is None
        gate('hou.Geometry.find' + prefix + 'Attrib',
             {'present_name': name, 'handle_equal': True, 'missing_is_none': True})
    lists = [('pointAttribs', [integer, array], hou.attribType.Point),
             ('primAttribs', [floating], hou.attribType.Prim),
             ('vertexAttribs', [normal], hou.attribType.Vertex),
             ('globalAttribs', [text], hou.attribType.Global)]
    names_before = {}
    for method, owned, owner in lists:
        values = getattr(geometry, method)()
        assert type(values) is tuple and all(isinstance(value, hou.Attrib) for value in values)
        assert all(any(value == attribute for value in values) for attribute in owned)
        assert all(value.type() == owner for value in values)
        names = sorted(value.name() for value in values)
        names_before[method] = names
        gate('hou.Geometry.' + method, {'container': 'tuple', 'names': names,
                                      'owned_subset_present': True})
    attributes = [integer, floating, normal, text, array]
    names = [value.name() for value in attributes]
    assert names == ['audit_integer', 'audit_floating', 'audit_normal', 'audit_text', 'audit_array']
    gate('hou.Attrib.name', names)
    owners = [value.type() for value in attributes]
    assert owners == [hou.attribType.Point, hou.attribType.Prim, hou.attribType.Vertex,
                      hou.attribType.Global, hou.attribType.Point]
    gate('hou.Attrib.type', ['Point', 'Prim', 'Vertex', 'Global', 'Point'])
    data = [value.dataType() for value in attributes]
    assert data == [hou.attribData.Int, hou.attribData.Float, hou.attribData.Float,
                    hou.attribData.String, hou.attribData.Int]
    gate('hou.Attrib.dataType', ['Int', 'Float', 'Float', 'String', 'Int'])
    sizes = [value.size() for value in attributes]
    assert sizes == [1, 1, 3, 1, 1]
    gate('hou.Attrib.size', sizes)
    defaults = [value.defaultValue() for value in (integer, floating, normal, text)]
    assert defaults == [7, 1.25, (1.0, 2.0, 3.0), '']
    assert [type(value).__name__ for value in defaults] == ['int', 'float', 'tuple', 'str']
    gate('hou.Attrib.defaultValue', {'values': defaults, 'array_defaults_tested': False})
    array_flags = [value.isArrayType() for value in attributes]
    assert all(type(value) is bool for value in array_flags)
    assert array_flags == [False, False, False, False, True]
    gate('hou.Attrib.isArrayType', array_flags)
    normal_flags = [value.isTransformedAsNormal() for value in attributes]
    assert all(type(value) is bool for value in normal_flags)
    assert normal_flags == [False, False, True, False, False]
    gate('hou.Attrib.isTransformedAsNormal', normal_flags)
    qualifiers = [value.qualifier() for value in attributes]
    assert all(type(value) is str for value in qualifiers)
    gate('hou.Attrib.qualifier', {'values': qualifiers, 'exact_contents_claimed': False})
    tables = [value.strings() for value in attributes]
    assert all(type(table) is tuple and all(type(value) is str for value in table) for table in tables)
    assert tables[0] == ()
    gate('hou.Attrib.strings', {'values': tables, 'integer_table_empty': True})
    assert all(sorted(value.name() for value in getattr(geometry, method)()) == names
               for method, names in names_before.items())
    assert [value.defaultValue() for value in (integer, floating, normal, text)] == defaults
    result['owned_attribute_state_preserved'] = True
    result['target_invocation_gates_passed'] = len(result['methods'])
    assert len({row['historical_identity'] for row in result['methods']}) == 17
    result['complete'] = result['target_invocation_gates_passed'] == 17
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    result['target_invocation_gates_passed'] = len(result['methods'])
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
