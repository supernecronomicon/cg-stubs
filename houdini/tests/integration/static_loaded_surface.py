"""Inspect stored public bindings; never evaluate an API descriptor or signature."""
from collections import deque
from types import (BuiltinFunctionType, CodeType, FunctionType, GetSetDescriptorType,
                   MemberDescriptorType, ModuleType)

# Invoke only CPython's fixed metadata descriptors, bypassing custom metaclasses.
_TYPE_DICT = type.__dict__['__dict__']
_TYPE_MRO = type.__dict__['__mro__']
_TYPE_NAME = type.__dict__['__qualname__']
_TYPE_MODULE = type.__dict__['__module__']
_MODULE_DICT = ModuleType.__dict__['__dict__']
_FUNCTION_CODE = FunctionType.__dict__['__code__']
_CODE_METADATA = {name: CodeType.__dict__[name]
                  for name in ('co_filename', 'co_firstlineno', 'co_qualname')}
_FUNCTION_METADATA = {
    kind: {name: kind.__dict__[name] for name in ('__name__', '__qualname__')}
    for kind in (FunctionType, BuiltinFunctionType)
}


def class_namespace(value):
    return _TYPE_DICT.__get__(value)


def class_name(value):
    return _TYPE_NAME.__get__(value)


def defining_provider(value):
    """Additional provenance only; never use this to admit traversal."""
    provider = _TYPE_MODULE.__get__(value)
    return provider if type(provider) is str else ''


def function_metadata(value):
    """Known concrete CPython function types only, without invoking the function."""
    descriptors = _FUNCTION_METADATA[type(value)]
    values = {name: descriptor.__get__(value) for name, descriptor in descriptors.items()}
    code_metadata = {'status': 'builtin_unsupported'}
    if type(value) is FunctionType:
        code = _FUNCTION_CODE.__get__(value)
        if type(code) is not CodeType:
            raise InventoryLimit('unexpected Python code type')
        metadata = {name: descriptor.__get__(code) for name, descriptor in _CODE_METADATA.items()}
        if (type(metadata['co_filename']) is not str or type(metadata['co_firstlineno']) is not int
                or type(metadata['co_qualname']) is not str):
            raise InventoryLimit('unexpected Python code metadata')
        code_metadata = {'status': 'python_code', **metadata}
    return {'function_name': values['__name__'] if type(values['__name__']) is str else '',
            'function_qualname': values['__qualname__'] if type(values['__qualname__']) is str else '',
            'function_code': code_metadata}


def stored_type_is(value, *expected):
    # isinstance can evaluate an arbitrary object's __class__ property.
    return any(base is wanted for base in _TYPE_MRO.__get__(type(value))
               for wanted in expected)


def public(name):
    return not name.startswith('_') or name.startswith('__') and name.endswith('__')


class InventoryLimit(BaseException):
    """Escape ordinary per-binding error handlers, retaining partial output."""


def collect(roots, helpers, result, *, max_namespaces=128, max_classes=2048,
            max_members=100000, namespace_instances=()):
    """Only the observed loaded module/class closure, excluding singletons."""
    namespace_instances = frozenset(namespace_instances)
    selected_instances = set()
    bindings = helpers.BindingIndex()
    modules = {}
    classes = {}
    pending = deque((root, module, root) for root, module in roots.items())

    def append(row):
        if len(result['rows']) >= max_members:
            raise InventoryLimit('member cap reached')
        result['rows'].append(row)

    def origin(cls):
        value = class_namespace(cls).get('__module__')
        return value if type(value) is str else ''

    def visit_class(identity, cls, root):
        if id(cls) in classes:
            append({'identity': identity, 'kind': 'class_alias',
                    'canonical_binding': classes[id(cls)]})
            return
        provider = origin(cls)
        if not helpers.owned_provider(provider, root):
            append({'identity': identity, 'kind': 'excluded_foreign_class',
                    'provider': provider})
            return
        if len(classes) >= max_classes:
            raise InventoryLimit('class cap reached')
        classes[id(cls)] = bindings.canonical(identity, cls)
        append({'identity': identity, 'kind': 'class', 'provider': provider,
                'canonical_binding': classes[id(cls)]})
        members = {}
        for owner in _TYPE_MRO.__get__(cls):
            for name, raw in class_namespace(owner).items():
                if type(name) is str and public(name):
                    members.setdefault(name, (raw, owner))
        for name, (raw, owner) in sorted(members.items()):
            path = identity + '.' + name
            if stored_type_is(raw, type):
                visit_class(path, raw, root)
                continue
            kind = 'property' if stored_type_is(raw, property, GetSetDescriptorType,
                                                   MemberDescriptorType) else (
                'callable' if callable(raw) or stored_type_is(raw, staticmethod, classmethod)
                else 'constant_or_unbound_descriptor')
            owner_provider = defining_provider(owner)
            append({'identity': path, 'kind': kind,
                    'descriptor_kind': class_name(type(raw)),
                    'canonical_binding': bindings.canonical(path, raw),
                    'owner': owner_provider + '.' + class_name(owner),
                    'owner_provider': owner_provider,
                    'declared_here': owner is cls})

    while pending:
        identity, module, root = pending.popleft()
        if id(module) in modules:
            append({'identity': identity, 'kind': 'module_alias',
                    'canonical_binding': modules[id(module)]})
            continue
        if len(modules) >= max_namespaces:
            raise InventoryLimit('namespace cap reached')
        modules[id(module)] = bindings.canonical(identity, module)
        append({'identity': identity, 'kind': 'module',
                'canonical_binding': modules[id(module)]})
        namespace = _MODULE_DICT.__get__(module)
        for name in sorted(k for k in namespace if type(k) is str and public(k)):
            raw = namespace[name]
            path = identity + '.' + name
            if stored_type_is(raw, type):
                visit_class(path, raw, root)
            elif stored_type_is(raw, ModuleType):
                provider = _MODULE_DICT.__get__(raw).get('__name__', '')
                if type(provider) is str and (provider == root or provider.startswith(root + '.')
                        or provider in helpers.MODULE_ALIASES.get(path, ())):
                    pending.append((path, raw, root))
                else:
                    append({'identity': path, 'kind': 'excluded_foreign_module',
                            'provider': provider if type(provider) is str else ''})
            elif stored_type_is(raw, FunctionType, BuiltinFunctionType):
                # These fixed built-in types cannot override module metadata access.
                provider = raw.__module__
                append({'identity': path, 'kind': 'function',
                        'provider': provider if type(provider) is str else '',
                        **function_metadata(raw),
                        'canonical_binding': bindings.canonical(path, raw)})
            elif path in namespace_instances:
                # Never read an instance attribute: inspect only its fixed type metadata.
                cls = type(raw)
                provider = origin(cls)
                if not helpers.owned_provider(provider, root):
                    raise InventoryLimit('selected namespace has foreign type')
                selected_instances.add(path)
                append({'identity': path, 'kind': 'singleton_namespace',
                        'runtime_type': class_name(cls), 'provider': provider,
                        'canonical_binding': bindings.canonical(path, raw)})
                visit_class(path, cls, root)
            else:
                # Arbitrary callable objects and singleton namespaces stay unexpanded.
                append({'identity': path, 'kind': 'excluded_instance_or_constant',
                        'runtime_type': class_name(type(raw))})
    result['namespaces_inspected'] = len(modules)
    result['classes_inspected'] = len(classes)
    result['selected_namespace_instances'] = sorted(selected_instances)
    if selected_instances != namespace_instances:
        raise InventoryLimit('selected namespace absent or no longer an instance')
    result['traversal_finished'] = True
