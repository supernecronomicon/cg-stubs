"""Render one owned PythonCook section; never import or execute the SDK."""
import ast


def render_callback(template, helper, directory, type_name, node_paths):
    assert type(directory) is str and directory.startswith('/') and len(directory) <= 1024
    assert type(type_name) is str and type_name.startswith('cg_stubs_') and len(type_name) <= 128
    assert type(node_paths) is dict and set(node_paths) == {'bytes', 'array', 'memoryview', 'text'}
    assert len(set(node_paths.values())) == 4
    assert all(type(p) is str and p.startswith('/') and len(p) <= 256 for p in node_paths.values())
    configuration = {'FIXTURE_DIRECTORY': directory, 'EXPECTED_TYPE': type_name,
                     'EXPECTED_NODE_PATHS': node_paths}
    tree = ast.parse(template)
    selected = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
                and isinstance(n.targets[0], ast.Name) and n.targets[0].id in configuration]
    assert len(selected) == 3
    lines = template.splitlines(True)
    for n in reversed(selected):
        assert n.lineno == n.end_lineno and isinstance(n.value, ast.Constant) and n.value.value is None
        name = n.targets[0].id
        lines[n.lineno - 1] = name + ' = ' + repr(configuration[name]) + '\n'
    helper_tree = ast.parse(helper)
    functions = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'payload_bytes']
    assert len(functions) == 1
    rendered = ast.get_source_segment(helper, functions[0]) + '\n\n' + ''.join(lines)
    final = ast.parse(rendered)
    actual = {n.targets[0].id: ast.literal_eval(n.value) for n in final.body
              if isinstance(n, ast.Assign) and len(n.targets) == 1
              and isinstance(n.targets[0], ast.Name) and n.targets[0].id in configuration}
    assert actual == configuration
    return rendered
