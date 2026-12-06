"""Bounded metadata-only scan of installed hou/PDG documentation, without extraction."""
import hashlib
from io import BytesIO
from pathlib import PurePosixPath
import re
from zipfile import ZipFile


class DocumentationLimit(ValueError):
    """The fixed documentation input cannot be safely or completely scanned."""


def page_records(text, member, *, package="hou"):
    """Recognize explicit headers/sections; never infer signatures or ownership."""
    if package not in ("hou", "pdg"):
        raise DocumentationLimit("unsupported documentation root")
    normalization_flags = ['leading_utf8_bom'] if text.startswith('\ufeff') else []
    lines = text.removeprefix('\ufeff').splitlines()
    identities = [re.fullmatch(rf'= ({package}(?:\.[A-Za-z_]\w*)*)(\(\))? ?=', line)
                  for line in lines[:20] if line.startswith('= ')]
    types = [line.partition(':')[2].strip() for line in lines[:20] if line.startswith('#type:')]
    identity = identities[0].group(1) if len(identities) == 1 and identities[0] else None
    kind = types[0] if len(types) == 1 else None
    expected = member.removesuffix('.txt').replace('/', '.')
    if expected.endswith('.index'):
        expected = expected.removesuffix('.index')
    title = next((line for line in lines[:20] if line.startswith('= ')), '')
    if identity and not title.endswith(' ='):
        normalization_flags.append('no_space_before_closing_equals')
    empty_call_suffix = bool(identity and identities[0].group(2))
    if empty_call_suffix:
        normalization_flags.append('empty_call_suffix')
    if identity and identity != expected:
        normalization_flags.append('header_path_identity_mismatch')
    class_kind, module_kind = ('homclass', 'hommodule') if package == 'hou' else ('pyclass', 'pymodule')
    allowed = ('homclass', 'homfunction', 'hommodule', 'pypackage', 'hompackage') if package == 'hou' else ('pyclass', 'pymodule', 'pypackage')
    supported = identity == expected and (not empty_call_suffix or kind == 'homfunction') and kind in allowed
    page = {'member': member, 'identity': identity, 'page_type': kind,
            'status': 'recognized_page' if supported else 'unsupported_metadata',
            'normalization_flags': normalization_flags,
            'member_records': [], 'unsupported_headings': [], 'example_headings_excluded': 0}
    if package == 'pdg':
        page['tag_records'] = [{'line': number, 'tags': line.partition(':')[2].split()}
                               for number, line in enumerate(lines[:20], 1) if line.startswith('#tags:')]
        page['explicit_internal_tag'] = any('internal' in x['tags'] for x in page['tag_records'])
    if not supported:
        return page
    section, fence_depth = None, 0
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith('{{{'):
            if not stripped.endswith('}}}'):
                fence_depth += 1
            continue
        if fence_depth:
            if line.startswith('::'):
                page['example_headings_excluded'] += 1
            if stripped.endswith('}}}'):
                fence_depth -= 1
            continue
        if line.startswith('@'):
            section = line.split()[0]
        if not line.startswith('::'):
            continue
        heading = line[2:].lstrip()
        name = None
        role = None
        if section in ('@methods', '@functions'):
            match = re.match(r'`([A-Za-z_]\w*)\([^`]*\)`', heading)
            if match and (section == '@methods' and kind == class_kind or
                          section == '@functions' and kind in (module_kind, 'pypackage')):
                name = match.group(1)
                role = 'method' if section == '@methods' else 'function'
        elif section in ('@properties', '@values'):
            match = re.fullmatch(r'(?:`([A-Za-z_]\w*)`|([A-Za-z_]\w*))\s*:?', heading)
            if match and (section == '@properties' and kind == class_kind or
                          section == '@values' and kind == module_kind):
                name = match.group(1) or match.group(2)
                role = 'property' if section == '@properties' else 'enum_value'
        if name is None:
            page['unsupported_headings'].append({'line': number, 'section': section,
                'heading_sha256': hashlib.sha256(line.encode()).hexdigest()})
        else:
            page['member_records'].append({'identity': identity + '.' + name, 'name': name,
                                          'kind': role, 'line': number})
    if fence_depth:
        page['status'] = 'unterminated_example'
        # A malformed block must not produce accepted members before it.
        page['member_records'] = []
    return page


def documentation_records(path, *, package="hou", max_archive_bytes=16*1024**2, max_members=1500,
                          max_member_bytes=1024**2, max_total_bytes=6*1024**2):
    if package not in ('hou', 'pdg'):
        raise DocumentationLimit('unsupported documentation root')
    with path.open('rb') as stream:
        archive_bytes = stream.read(max_archive_bytes + 1)
    if len(archive_bytes) > max_archive_bytes:
        raise DocumentationLimit('archive byte cap')
    pages = []
    with ZipFile(BytesIO(archive_bytes)) as archive:
        infos = archive.infolist()
        if len(infos) > max_members:
            raise DocumentationLimit('archive member cap')
        names = [item.filename for item in infos]
        if len(set(names)) != len(names):
            raise DocumentationLimit('duplicate member path')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):
            raise DocumentationLimit('unsafe member path')
        if sum(item.file_size for item in infos) > max_total_bytes:
            raise DocumentationLimit('total uncompressed cap')
        for item in infos:
            if not (item.filename.startswith(package + '/') and item.filename.endswith('.txt')):
                continue
            if item.file_size > max_member_bytes:
                raise DocumentationLimit('selected member byte cap')
            with archive.open(item) as stream:
                data = stream.read(max_member_bytes + 1)
            if len(data) > max_member_bytes or len(data) != item.file_size:
                raise DocumentationLimit('member size mismatch or cap')
            try:
                text = data.decode('utf-8')
            except UnicodeError as error:
                raise DocumentationLimit('unsupported member encoding') from error
            page = page_records(text, item.filename, package=package)
            page.update(member_sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
            pages.append(page)
    return {'archive_sha256': hashlib.sha256(archive_bytes).hexdigest(),
            'archive_member_count': len(infos), 'archive_total_uncompressed_bytes': sum(x.file_size for x in infos),
            'selected_pages': pages, 'extracted': False, 'runtime_owner_claim': False}
