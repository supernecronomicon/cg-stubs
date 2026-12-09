# Annotating Houdini's python library

Most of the python modules Houdini ships are unannotated, so stubs generated from them alone are
mostly untyped. Their types are kept as **annotation overlays** in `../annotations/`: one partial
stub per source file, at the same relative path (`annotations/pdg/node.pyi` annotates
`$HFS/houdini/python3.13libs/pdg/node.py`; `annotations/pdg/types/schedulers/local.pyi` annotates
`$HFS/houdini/pdg/types/schedulers/local.py`, which PDG loads as `pdg.types.schedulers.local`, see
`EXTRA_SOURCES` in `../annotation_overlays.py`, which also has the `$HFS/packages` libs). `hou` and the compiled modules (`_pdg`, `hapi`, ...)
have overlays too (`annotations/hou.pyi`, `annotations/_pdg.pyi`), merged into their generated
stubs. For `hou`, whose stub is generated from SideFX's docs, the overlay is where every fix to
one member goes (see [The `hou` overlay](#the-hou-overlay)).

The stub generator merges every overlay into its source before running stubgen, so regenerating
the stubs needs no annotation work: it is a script, as before. Annotation work is only needed for
code that is new or changed in a Houdini release.

| File | Purpose |
|---|---|
| `../annotation_overlays.py` | Merges an overlay into a source file (or a generated stub). |
| `../check_annotations.py` | Type-checks Houdini's sources with their overlays merged in (basedpyright), reporting errors the overlays introduce, stale overlay entries, and what is still untyped. |
| `../check_compiled_overlay.py` | The same for `hou` and the compiled modules, against their generated stubs. |
| `../check_runtime_types.py` | Checks the `hou` stub's return types against what hython really returns, by walking a scene built for the purpose (needs Houdini). |
| `../check_hou_signatures.py` | Checks the `hou` stub's parameter names, order, required and positional-only parameters against hython's, `_hou.so`'s and the HDK headers' (needs Houdini). |
| `../check_stub_generics.py` | Reports the bare generics (`dict`, `list`, `Callable`, ...) left in the generated stubs, by installing the wheel and running mypy's `--disallow-any-generics`, and pyright's errors in them, by package and rule (needs `uv`). |
| `build_batches.py` | Lists the source files that still need work: untyped items and overlay entries that match nothing. |

All of these run with this project's venv (`.venv`). Commands that need Houdini are shown run
inside its environment with rez (`rez env houdini-23 -- ...`); use whatever sets up `$HFS` and puts
`hython` on the `PATH` at your site.

## Regenerating the stubs

```bash
cd cg-stubs/houdini
rez env houdini-22 -- ./stubgen_houdini.sh
```

The generator prints any overlay entries that no longer match their source.

## Upgrading to a new Houdini version

Between 21.0 and 22.0, 93% of the public functions in Houdini's python library kept their
names and parameters (85% between 20.5 and 21.0), so most overlay entries carry over. The work
for a new version is the code that is new or changed.

1. **Set up** a branch, and a venv on the rez python with the same version as the new
   Houdini's (`rez env houdini-23 -- hython --version`). The generator runs hython with the
   venv's packages on its path, so the two must match:

   ```bash
   git checkout -b houdini/23.0.123
   uv venv --python 3.13 .venv && uv sync --no-install-project
   ```

   Update `version` in `pyproject.toml`, and check the python version in `stubgen_houdini.sh`
   (it follows `$HFS`).

2. **Regenerate the stubs** with the existing overlays:

   ```bash
   rez env houdini-23 -- ./stubgen_houdini.sh
   ```

   Fix anything the generator reports, as for the `hou` stub's new C++ types (see the
   `TYPE_MAP` in `stubgen_houdini.py`, and the generic rules in `hou_cleanup_config.py`), and
   the `hou` overlay entries that match nothing (see
   [Upgrading the `hou` overlay](#upgrading-the-hou-overlay)).

   Every `hou` enum value is typed by its enum: `hou.EnumValue` is generic, its members are
   `Float: EnumValue[parmTemplateType]`, and a parameter or return that takes or gives a
   `hou.parmTemplateType` is an `EnumValue[parmTemplateType]` (`EnumValue[a] | EnumValue[b]`
   for either). A bare `EnumValue` is a value of any enum. The generator finds the enum of each
   bare `EnumValue` parameter and return in the docs: the method's docstring, its runtime
   docstring and every overload in `hom.zip`'s help, then a getter's setter (and the other way
   round) and the getter of a constructor's parameter. It lists those it can't find, which
   need an entry in `annotations/hou.pyi` (as do those the docs get wrong), e.g.
   `def pickStyle(self) -> EnumValue[pickStyle]: ...` in `class SceneViewer`. An overlay entry
   that types a getter doesn't type its setter: give each its own. A bare `EnumValue` written
   in the overlay is a value of any enum, on purpose, and isn't listed. In a class that has a
   member named like an enum (`Ramp.colorType()`), write `EnumValue[hou.colorType]`.

3. **Check the `hou` stub against the runtime.** Most of its types come from SideFX's docs and
   C++ signatures, which miss `None` returns, tuples that are lists, subclasses and the like.
   `check_runtime_types.py` builds a scene with nodes in every context, parameters of every
   template type, geometry with attributes of every type, an HDA, ..., calls every method the
   stub allows without arguments (and one-argument lookups with real and missing names, indices
   and frames), and checks each value with typeguard against the stub's return type:

   ```bash
   rez env houdini-23 -- hython check_runtime_types.py </dev/null > .annotate/runtime_types.txt
   ```

   It skips methods with side effects (`set*`, `destroy*`, `save*`, ...; see `DENIED_PREFIXES`)
   and restarts hython without any call that crashes it (listed at the end of the report).
   Fix each mismatch in `annotations/hou.pyi` (or, if it is wrong for every member, in the
   rules of `hou_cleanup_config.py`). If a mismatch comes from the harness instead (e.g. a
   scene it can't build), fix the harness. `--class REGEX` limits the report to some classes, `--exceptions`
   lists what the calls raised.

   The UI classes (`SceneViewer`, `NetworkEditor`, `GeometryViewport`, panes, ...) only exist
   in an interactive Houdini. To check them too, start one with a new, empty scene and run, in
   its Python Shell:

   ```python
   import runpy, sys; sys.argv = ["check_runtime_types.py", "--ui"]; runpy.run_path("/path/to/cg-stubs/houdini/check_runtime_types.py", run_name="__main__")
   ```

   It writes `.annotate/runtime_types_ui.txt`. If a call crashes Houdini, restart it and run
   the same lines again: that call is skipped from then on.

   A returned enum value is checked against the stub's enum by its repr (`parmData.Float` is
   not a `parmTemplateType`). The report counts the enum returns it never reached (listed
   with `--coverage`): most are the UI classes', which only the `--ui` run checks.

   Then check the parameters: names a keyword call would fail on, parameters the stub is
   missing or has extra, C++ overloads, which SWIG wraps to take no keywords, and the order of
   positional parameters. Most SWIG wrappers have python signatures to compare with; for those
   that take `(*args, **kwargs)`, the keywords come from probing the wrapper (its argument
   parsing fails on an unknown keyword before anything reaches C++) and from the names its
   machine code in `_hou.so` loads, and the order from the declarations in the HDK's
   `$HFS/toolkit/include/HOM/*.h`, which are also the best reference for a parameter's type:

   ```bash
   rez env houdini-23 -- hython check_hou_signatures.py </dev/null
   ```

   Fix these in `annotations/hou.pyi`, with a `@replace` entry, or `@replace` `@overload`
   entries for the overloads (see [The `hou` overlay](#the-hou-overlay)). The help sources in
   `$HFS/houdini/help/hom.zip` (`hou/<Class>.txt`) list every overload of a method, where the
   runtime docstrings only keep one. An enum parameter whose
   C++ default belongs to another enum (`HOM_nodeTypeFilter::NoFilter`) is reported with the
   types.

4. **Re-verify every overlay** against the new sources. An overlay entry can still match by
   name after SideFX has changed what the function does:

   ```bash
   rez env houdini-23 -- .venv/bin/python check_annotations.py --all > .annotate/check_all.txt
   for m in hou _pdg _pdgd _pdgutils hapi _houqt _apex _apexscene _kinefx _shotbuilder husd.UsdHoudini; do
       rez env houdini-23 -- .venv/bin/python check_compiled_overlay.py $m
   done
   ```

   Compare the new errors with a run on the previous version to find what changed.
   (`check_compiled_overlay.py` needs no Houdini, but with `$HFS` set it gives mypy Houdini's
   PySide6 stubs; without them, Qt types are `Any` and overloads that differ by them clash.)

   Most methods of `_houqt`'s classes have no signature at runtime: Shiboken embedded none.
   The generator types their parameters from the C++ methods they wrap (the module's dynamic
   symbols, read with `nm`), and their results, and the parameters of the C++ methods with no
   symbol (inlined, or only called virtually), from the machine code of their Shiboken
   wrappers (read with `objdump`): the converters each wrapper converts its arguments and
   results with, whose types it reads from the loaded module's type tables
   (`shiboken_wrappers`). It declares their signals too. An overlay entry types a method
   before that, with the `(self, *args, **kwargs)` parameters the stub has then, e.g.
   `def nodePath(self, *args: Never, **kwargs: Never) -> str: ...`; one that needs a
   `# type: ignore[...]` (a C++ method that hides its base class's) is a `@type_check_only`
   declaration, which keeps the comment.

   Then check that no bare generics crept in. The generator gives the containers pybind11 and
   Boost.Python leave bare their element types (enum `__entries` and `allValues`, bound
   vectors, `_pdg`'s dict arguments), and compiled IntEnums their `__format__` signature;
   SideFX's own bare annotations need overlay entries. (It also marks the TypedDicts that use
   PEP 728's `closed=`/`extra_items=` with `# type: ignore[call-arg]`, as mypy doesn't support
   them yet; overlays can use them freely.)

   ```bash
   .venv/bin/python check_stub_generics.py
   ```

   The same script runs pyright (standard mode) over every stub package, with the USD and
   PySide6 stubs installed, and counts its errors by package and rule. `hou` and `houtypes` must
   have none (it lists theirs, and fails if there are any). The other packages' errors are
   mostly SideFX's own overrides that are incompatible with their base class, which the stubs
   reflect, and imports of third-party modules Houdini doesn't ship (`torch`, `numpy`, ...):
   compare their counts with a run on the previous version, and look into a package whose count
   grew (`--all` lists every error).

5. **Build the worklist** of files with untyped items or stale overlay entries:

   ```bash
   rez env houdini-23 -- .venv/bin/python annotate/build_batches.py
   # 1512 files: 9876 loose items, 42 unmatched overlay entries. Wrote 23 batches to .annotate/batches.json
   ```

   `--report` lists the per-file counts.

6. **Annotate** what the worklist lists, in the overlays (see
   [Writing overlays by hand](#writing-overlays-by-hand)), checking each file with
   `check_annotations.py <file>`.

7. **Regenerate the stubs** again (step 2), check them, and commit the overlays with the stubs.

## Writing overlays by hand

An overlay mirrors its module: functions, classes and methods with exactly the source's parameter
names (including `self`, `*args` and `**kwargs`), defaults written as `= ...`, attributes as
`name: type` in the class or module body. It only needs the definitions it annotates. TypeVars,
type aliases and private helper classes (TypedDicts, Protocols) defined in an overlay are copied
into the stub. A name the source binds by tuple unpacking (`A, B = 0, 1`) or in a chain
(`a = b = f()`) is typed by declaring it, as any other. A public class in an overlay replaces a
functional definition of that name in the source, so a namedtuple is typed as:

```python
# source: SuccessEvent = namedtuple('SuccessEvent', 'workitem_id index cook_duration jobid')
class SuccessEvent(NamedTuple):
    workitem_id: str
    index: int
    cook_duration: float
    jobid: str
```

Its fields must keep the source's names and order; defaults come from the source.

A class in an overlay gives the type arguments of the source's bare generic bases: the overlay's
`class Config(dict[str, Any])` makes the source's `class Config(dict)` a `dict[str, Any]`, and
`class FuncChange(Change[SS])` makes a `FuncChange(Change)` generic. It can also add type
arguments to a base the source subscripts (`DraggableModel[MenuItem, _MenuItemJson]` for
`DraggableModel[MenuItem]`), and make a class generic that the source does not: a
`Generic[...]` base in the overlay's class (`class MenuMapping(Generic[_V])`,
`class AttributeArray(AttributeBase, Generic[_E])`) is added to a source class that has none
(dropping an explicit `object` base), and extends one that has fewer type parameters
(`Generic[T, _J]` for `Generic[T]`). Declare its TypeVars in the overlay. Only these changes
are made; any other difference between the two classes' bases is ignored. An instance attribute that the source
annotates itself (`self.prefixes: dict[K, PrefixParselet] = {}`) takes the overlay's type
(`prefixes: dict[K, PrefixParselet[T]]` in the class) there too.

A method that a class inherits, but whose type depends on the subclass, can be declared in the
subclass's overlay even though its source does not define it, by marking it
`@type_check_only` (from `typing`). `PythonCallback.__getitem__` returns what the wrapped C++
object's `__getitem__` returns, so `PyScheduler`'s overlay declares
`@type_check_only def __getitem__(self, key: str) -> _pdg.Port: ...`, and the stub has that
override. The marker is dropped from the stub. Without it, a method the source class lacks is
reported as unmatched; with it, a method the source class defines is.

The stub has every public name the module defines, including those its `__all__` leaves out
(`__all__` only limits `import *`), and of its private names only those the overlay declares:
declare one (`_quick_mat_funcs: dict[str, _QuickMaterialFunc]`, `def _updateHUD(self) -> None`)
when code outside the module uses it. To export a name the module imports, for code that uses
it through the module, import it as itself in the overlay
(`from toolutils import OrientInfo as OrientInfo`).

Check an overlay with:

```bash
.venv/bin/python check_annotations.py toolutils.py
```

### The `hou` overlay

`hou.py` is SWIG's wrappers, which all take `(*args)`, so `stubgen_houdini.py` generates the
`hou` stub from SideFX's docs: the wrappers' docstrings and the C++ signatures in them, turned
into python types by the generic rules in `hou_cleanup_config.py` (type aliases, enum values,
which pointer returns are never `None`, the comparison operators of every class). Then it
merges `annotations/hou.pyi` in. Whatever is wrong for one member, or missing from the docs,
goes in the overlay, in one of three kinds of entry:

```python
class Face:
    # Takes the stub's parameters as they are, and gives them and the return these types.
    def vertex(self, index: int) -> Vertex: ...

class AgentLayer:
    # Replaces the signature, whatever the docs' parameters: names, order, defaults and `/`
    # are the overlay's.  The stub's docstring and decorators are kept.
    @replace
    def bindings(self, transform: int|None = ..., /) -> Tuple[AgentShapeBinding,...]: ...
    # Replaces it with these overloads, each with the stub's docstring.
    @replace
    @overload
    def __init__(self, filename: str, rig: AgentRig, shapelib: AgentShapeLibrary, keep_external_ref: bool = ..., /) -> None: ...
    @replace
    @overload
    def __init__(self, name: str, rig: AgentRig, shapelib: AgentShapeLibrary, shape_bindings: Sequence[AgentShapeBinding], source_layer: AgentLayer|None = ..., /) -> None: ...

class Node:
    # A member the docs lack (houpythonportion adds it to hou at runtime): declared at the end
    # of the class, decorators and all.
    @type_check_only
    def createOutputNode(self, node_type_name: str, node_name: str | None = None, run_init_scripts: bool = True, load_contents: bool = True, exact_type_name: bool = False) -> Self: ...
```

A plain entry is the default: it keeps up with the docs' defaults, and needs the docs'
parameter names, so use `@replace` when the names, their order, their kinds or their defaults
are wrong. A method is always a `def`: one a subclass narrows (`ObjNode.parent()`, which
returns an `OpNode`) is a `@type_check_only` declaration in the subclass, and one that
houpythonportion adds to a hou submodule (`hou.qt.createIcon`) a `@type_check_only`
`@staticmethod`. Typed as a `Callable` or a Protocol, it would be an instance variable, which
pyright reports as clashing with the base class's method. A function hou.py makes at runtime
(`expandString = __createTopLevelFunc("expandString")`) is a `@replace` `def` too: it replaces
the variable the stub has for it. Write `= ...` for a plain entry's defaults (the stub's are
kept), and the real defaults in a `@replace` one. A module-level function is written the same
way; a hou submodule
(`hou.ui`, `hou.hipFile`) is a class whose functions have no `self` (the stub makes them static
methods). `@type_check_only` also declares a class the docs lack (`hou.data`, the widget
classes of `hou.qt`), body and all; a private class at module level (`_TraversalDemands`) is a
helper class instead, copied ahead of the stub's own code. A variable the docs lack is just
written, and is declared. Comments above a plain or `@replace` entry stay in the overlay; those
above a `@type_check_only` one go into the stub with it.

#### Upgrading the `hou` overlay

The generator prints the overlay entries that match nothing in the new docs-derived stub:

```
Overlay entries for hou that match nothing: def Parm.set, @replace def Desktop.createFloatingPane, ...
```

`def X` is a plain entry whose member is gone or whose parameters were renamed, and
`@replace def X` (or `@overload def X`) a replacement whose member is gone. Compare each with
the new docs: if the member was renamed or moved, move the entry; if the docs now have it
right, delete the entry. `check_compiled_overlay.py hou` reports the same, against the stub in
`stubs/`. `@type_check_only` declarations are added whatever the docs say, so they are never
reported: when upgrading, check them against `houpythonportion` (which adds them) and the
docs (which may have caught up, in which case the declaration replaces the docs' signature).

The `kwargs` dictionaries that Houdini passes to callbacks (viewer state and handle callbacks,
shelf tool scripts, parameter callbacks and menu scripts, action buttons, asset event handlers,
...) have `TypedDict`s in the hand-written stub-only module `houtypes`
(`stubs/houtypes-stubs/__init__.pyi`). Type such a parameter with one rather than
`dict[str, Any]`, and so the library functions that are handed the callback's dictionary,
including those that add keys to it. Import it at the top of the overlay like any other module
(`from houtypes import ViewerStateEventKwargs`), not under `if TYPE_CHECKING:`: the merger only
copies an overlay's top-level imports. A key a callback only sometimes gets is not required, so
the source's `kwargs["node"]` in a state's `onMouseEvent` is an error to basedpyright; that is
right, as nodeless states have no node.

## Check the delivered integration fixes

The portable check in `tests/integration/check_installed.py` protects the nullable
inputs, polling-client types and public module exports delivered by the integration
prototype. It checks user code against an **already installed wheel**, rather than
assuming the checkout is the package the type checker reads.

From the repository root, use existing prepared environments and a reviewed wheel:

```bash
/path/to/prepared-project/bin/python houdini/tests/integration/check_installed.py \
  --python /path/to/prepared-consumer/bin/python \
  --wheel /path/to/reviewed/types_houdini-22.0.508.2-py3-none-any.whl \
  --generator-python /path/to/prepared-generator/bin/python \
  --output /path/to/new-check-results
```

The consumer needs the wheel and mypy already installed. The generator environment
needs this project's existing locked development dependencies, including source
mypy. The checker installs nothing. Our reviewed generated local stub wheels have
standing approval for isolated uv-managed test environments. Verify the exact hash
and destination, then use uv with an explicit consumer interpreter, offline and
without dependencies. Do not ask again or send approval reminders for these wheels.
New third-party dependencies still require explicit approval. Use prepared project
environments for these commands; do not install into system or user-wide Python.
Do not publish the prototype wheel under the upstream version.

The check compares every installed stub file with the supplied wheel, then records
the actual declaration paths used for `hou`, `pdg`, `_pdg`, `_pdgutils`, `hwebserver`
and `haio`. A different provider or changed byte fails the check. Valid callers must
produce zero diagnostics; deliberately invalid callers must produce the nine exact
line, column and error-code entries in `expected-diagnostics.json`. The fixture files
are type-checker inputs and must never execute in Houdini.

The final check uses the existing generator on a tiny import fixture: an explicit
same-name import stays public even when followed by a plain import. Private aliases
and differently named aliases stay excluded. Optionally supply
`--baseline-generator-root /path/to/root-pr-base/houdini` to verify that the unchanged
base generator drops that export. The saved `baseline` diagnostic expectations
record the seven valid-call failures at revision
`613cee6ad2c4b6632cf4270816fdf7e180da1cc0`; `--expect baseline` can check an already
prepared baseline consumer against its own matching wheel. It does not reinterpret
the candidate wheel as baseline evidence.

Use a new output directory for each run. `report.json` records timings, commands,
fixture and wheel hashes, tool versions, provider paths and generator source hashes.
Command stdout/stderr are retained beside it. At the current pin, a passing candidate
run compares 2,165 installed files, accepts every valid call and rejects nine invalid
calls. These are bounded static checks. They add no runtime observations and do not
prove every usage of the affected functions or validate other Houdini versions.

## Compare the historical public register with build 508

`compare_public_versions.py` shows which previously tracked functions have a
matching declaration in this package and which need more investigation. It reads
saved inputs; it does not import Houdini, regenerate an inventory or launch native
checks. The committed `public-integration-map.json` is its output.

Run with the existing development interpreter, the historical progress register
and the runtime inventory to which that register is bound:

```bash
houdini/.venv/bin/python houdini/annotate/compare_public_versions.py \
  --progress /path/to/prototype/progress.json \
  --progress-sha256 4f1d0fb23728f28a80980f5e8df0d2bf2b42ee89ac229ae5b8a90fc47093c8a2 \
  --inventory /path/to/runtime-inventory-v10.json \
  --inventory-sha256 c481ce28ae7079720ba0519c4c689193645e7aef2114a06f048422239eda9c0e \
  --source-revision 2da7a46c221f7cb618eb3e9464564ab1ad1b9f9f \
  --output houdini/annotate/public-integration-map.json
```

Those historical inputs are retained outside this repository. Their hashes are
required, and the adapter verifies their mutual binding before using them. It
refuses changed counts rather than replacing the 9,744-function denominator.
The output also records every inspected stub hash, source revision, Python version
and both adapter and existing annotation-check hashes. Historical evidence references
point back to records in the hash-identified progress input; they are not new test
results, and the runtime receipt files are not copied here.

Each historical function or method has one row, including its public exposure
paths (aliases that name the same function), matching declaration and correction
owner. The adapter follows explicit import/assignment exports. It does not infer
inheritance or guess equivalence from similar names. A missing match is
`unresolved`: absence from a stub cannot establish absence from Houdini. The
comparison function also supports explicit `absent` results when an authoritative
runtime input establishes absence; this run supplies none.

Annotation status uses the existing `check_annotations.loose_items` rule, also used
by `build_batches.py`. This reports missing annotations and direct Any/Incomplete
uses; it does not expand type aliases or validate calls. A declaration that passes
that check still needs matching runtime and installed-package caller evidence.
Declarations unmatched to the historical register are listed separately as possible
new target entries, with runtime presence unverified. They do not enlarge the old
denominator or define the complete build-508 public runtime surface.

Historical totals stay 9,588/9,744 annotated and 5,447/9,744 with the recorded finite
runtime-evidence status. Historical installed-static completion and full usage
completion remain unknown. No build-508 evidence is automatically attached to map
rows, including the separate evidence already delivered with the integration
prototype. A later task must link the actual matching record and its limits. Each
row retains the next required evidence and the fact that other usage branches are
unvalidated. This comparison adds zero newly typed functions.

The small saved-input checks run without Hython or the production inventory:

```bash
houdini/.venv/bin/python houdini/tests/integration/test_public_versions.py
```

## Check scalar geometry attribute usage

`tests/integration/scalar_geometry_native.py` exercises only global integer, float
and string attributes on a fresh owned Geometry. Use the existing licensed launcher
and its isolated output directory, two-core limit and memory gate (at least 8 GiB
available before launch). Do not launch another native child alongside it. The
exercise has a 90-second alarm, disables core dumps and checks scene cleanup. It
adds no launcher and needs no package installation.

Build 508 created integer and float defaults as supplied. It created the string
attribute with `""` despite receiving `"before"`. The first run's failed expectation
is retained in `scalar-evidence.json`; it must not be reported as a passing default
check. The revised exercise records that raw creation value, explicitly initializes
`"before"` with the setter, changes it to `"after"`, and checks exact values and
scalar types by name and handle. Unknown-name lookup raised OperationFailed;
arbitrary object defaults and setter values raised TypeError. These observations
do not justify changing the existing signatures.

The matching installed callers preserve the declared return union and narrow it
with `isinstance`; they do not invent a return type tied to an attribute name. To
check these callers and all original integration regressions in one invocation,
append these options to the installed-package command above:

```bash
  --additional-callers houdini/tests/integration/scalar_positive.py \
    houdini/tests/integration/scalar_negative.py \
  --additional-diagnostics houdini/tests/integration/scalar-diagnostics.json
```

The extra callers must have unique basenames and explicit expected diagnostics.
A passing run accepts the scalar callers and rejects the two arbitrary-object
values, while preserving the original nine rejections and module exports. Evidence
links are added only to the three selected map rows. The committed map is a
checkpoint: regenerating the initial comparison alone does not replay later
`evidence_updates`; retain their hash-identified records when refreshing it.
Arrays, dictionaries, topology, UI and other usage branches remain open. All three
functions were already annotated, so this validation adds zero newly typed functions.

## Check local scheduler start-cook arguments

`tests/integration/local_scheduler_native.py` intercepts `onStartCook` while an
owned wedge-to-merge graph actually cooks. It calls the original implementation
and records the arguments and return, then destroys the graph and checks scene
and context cleanup. Run only through the same existing licensed launcher and
resource limits as the scalar exercise; no farm job is created.

Build 508 passed `False` and a list containing both a native `_pdg.Processor` and a
Python `pdg.node.PyNode` subclass. The original `AbstractSet[_pdg.Node]` declaration
rejected that actual usage. The existing overlay and regenerated local scheduler
stub now use `list[_pdg.Node | PyNode]`; no new protocol or generator is introduced.
The failed assertion against the original set/native-node expectation is retained.
The successful real cook returned `True` and produced one work item.

`scheduler_positive.py` checks the mixed list and a matching subclass override;
`scheduler_negative.py` checks wrong flag/element types and incompatible overrides.
Pass both as `--additional-callers` with `scheduler-diagnostics.json` to the installed
check. Multiple pairs can share one run by listing all caller files and combining
their diagnostic mappings. The runner records explanatory mypy notes separately
from errors and still requires exact error positions/codes.

The reviewed changed wheel has not been released. After explicit operator
approval, uv installed only that wheel offline without dependencies into the
prepared candidate consumer virtual environment, with system site packages disabled.
All 2,165 installed stub files match its bytes and all six declaration providers
resolve inside that environment. Original, scalar and scheduler valid callers have
zero diagnostics; invalid callers have exactly nine, two and four expected
diagnostics respectively. The module-export check also passes. The evidence file
records tool versions, wheel and receipt hashes, and provider paths relative to
the environment. Only the reached dynamic cook/build/graph is established;
static cooks and other scheduler modes remain unknown. This corrects one already
annotated signature and adds zero newly typed functions.

## Resolve four inherited CHOP connection methods

`tests/integration/chop_connections_native.py` inspected only the four connection
method descriptors on build-508 `hou.ChopNode` and `hou.OpNode`. All four are the
same descriptor defined by `hou.OpNode`; the record is
`tests/integration/chop-connection-evidence.json`. This establishes their owner,
not whether any call succeeds. No signature or usage-credit count changed.

The comparison adapter accepts that pinned record through `--method-evidence`
and `--method-evidence-sha256`. It accepts only the four named CHOP-to-OpNode
matches with successful descriptor evidence on build 508 and an existing target
declaration. Other inheritance remains unresolved. The small saved-input test
proves that refused, incomplete and wrong-version evidence grants no match.
The checkpoint map retains these four changes under `mapping_updates`, separately
from the native-call and installed-static evidence updates.
The report-level tool fingerprints retain the initial comparison snapshot; the
`mapping_updates` entry records the adapter hash used for this later mapping change.

## Require checks before using cached node data

The two existing `hou.OpNode` cached-data read methods now return `object` and
`dict[str, object]`, including their public CHOP aliases. Callers must check a
value's type before using specific methods. Arbitrary Python values, including
`None`, remain supported; the key does not promise a particular return type.
The existing overlay merge produces exactly the two selected return changes.

`cached_data_native.py` stores an integer, dictionary, `None` and custom Python
object on one owned CHOP node. Key and dictionary reads preserve object identity;
a missing key returns `None`, while the dictionary distinguishes it from a key
whose stored value is `None`. Cleanup passes. The baseline accepts unsafe member
calls through `Any`; source checks reject both after the correction and accept
the narrowed valid caller. The exact diagnostics are in `cached-diagnostics.json`.

`cached-evidence.json` records two newly typed declaration owners, without double
counting public aliases. This is annotation progress, not full usage completion.
After explicit approval of its exact SHA256, uv installed the reviewed changed
wheel offline without dependencies into the prepared managed consumer environment,
with system site packages disabled. The wheel remains unreleased. Both cached-data
map rows now have paired native and installed-static evidence. The narrowed valid
caller passes; both unsafe member calls produce the expected errors that the old
installed wheel missed. All 2,165 installed stub files match the reviewed bytes,
and all six module providers plus the local scheduler resolve to those installed
files. Original and all approved batch callers retain their exact expected results.
No native exercise was repeated.

## Check scalar PDG attribute reads

`pdg_scalar_native.py` uses a real Python processor generation callback to create
one work item. Integer, float and string arrays and indexed values read back with
exact types and values. Missing names and out-of-range indices return `None` in
this exercise; malformed name/index shapes raise `TypeError`. The owned graph,
scene and context cleanup pass.

`pdg_scalar_positive.py` and `pdg_scalar_negative.py` check the installed package.
The valid calls pass and the two demonstrated invalid shapes produce exactly two
argument diagnostics. Verbose provider paths and provider bytes match the already
installed reviewed wheel. Original, geometry and scheduler checks reuse their
unchanged passing receipt rather than rerunning. Details and hashes are in
`tests/integration/pdg-scalar-evidence.json`.

Both shared returns still use `Any`, explicitly asserted by the positive fixture.
Arbitrary Python-object attributes and other families remain unvalidated, so this
slice changes no declaration and adds zero newly typed functions or signature
improvements. At the scalar-read checkpoint, the map linked eight build-508 native
rows and six installed-static rows; these are finite evidence counts, not complete usage coverage.

## Check default work-item creation options

`work_item_native.py` obtains a real holder during processor generation, creates
one default work item with explicit name/index/priority options, and records the
public fields. Index `7` is preserved. Requested name `named_probe` and priority
`13` are **not** preserved: the observed values are `owned_1` and `0`. The record
does not establish why those values differ or promise value preservation. The
initial failed preservation assertion is retained in `work-item-evidence.json`.
A malformed string index raises `TypeError`; graph, scene and context cleanup pass.

Installed callers accept that option group, assert the concrete `pdg.WorkItem`
return and field types, and reject exactly the demonstrated string index. Provider
paths and bytes match the unchanged installed wheel; original regressions retain
their passing receipt. Existing named option types already match these shapes,
so this changes no declarations and adds zero newly typed methods or signature
improvements. Extra custom-constructor arguments remain supported and unvalidated,
as do batching, cloning, services and parent arrays. At the work-item checkpoint,
the map linked nine native rows and seven installed-static rows, without claiming
full usage completion.

## Check a real static scheduler cook

The existing `local_scheduler_native.py` now accepts `--static`. The thin
`local_scheduler_static_native.py` wrapper selects it through the unchanged local
launcher. Initialize TOPs with `tops_only=True` without a PDG cook, then use the
SDK's `GraphContext.cook` with `pdg.cookType.StaticDepsFull` on the owned merge.
The installed local scheduler documents this mode and its static cook mixin.

The actual callback receives exact `True` and a list containing a native
`_pdg.Processor` and Python `Wedge`. The original implementation returns `True`;
one work item is produced, with scene and context cleanup preserved. This adds
static-mode evidence to the previous dynamic `False` record, which remains
unchanged in `scheduler-evidence.json`. Both exercise hashes remain recorded;
the old dynamic script bytes are identified by their original receipt.

`scheduler_static_positive.py` accepts the matching strict override and caller;
`scheduler_static_negative.py` produces exactly four expected override/argument
errors. The installed PDG and local scheduler provider paths and bytes match the
reviewed wheel. Original regressions retain their unchanged passing receipt.
`scheduler-static-evidence.json` records all hashes and the selected SDK control.
No declaration changes or new typed functions are needed. Other graph families,
schedulers and modes remain open. This extends one existing map row. At that
checkpoint, totals stayed nine native rows and seven installed-static rows.

## Approved batch completion checkpoint

At the five-task batch completion checkpoint, all five tasks had passed their finite gates. The map then linked
nine build-508 native rows and nine installed-static rows. The two cached-data
return owners are the batch's only newly typed methods; this installed-evidence
follow-up adds zero new types and zero signature improvements. Public aliases
are not extra functions. Historical annotation remains 9,588/9,744 (98.40%) and
finite native evidence remains 5,447/9,744 (55.90%), under the original version.
The target runtime denominator and full strict usage completion remain unknown.
At that checkpoint the scalar PDG returns still used `Any`; work-item name/priority preservation was
not established, and other recorded usage branches remain open. No merge,
release, additional package installation or new batch follows from this result.


### Approved follow-up batch: PDG arbitrary-value returns

Issue 23 replaces four unchecked PDG getter returns with `object`, preserving arbitrary values and requiring checked use. The actual processor-generation exercise returned the stored nested dictionary, list, None and custom object through all four getters. In particular, `attribArray` returned the Python object itself; it is not restricted to lists. Missing-name results were None in the three selected owner getters. The old scalar receipt remains unchanged under its original fixture and wheel identities.

This delivery adds four newly typed unique owners and zero improvements to already typed signatures. At the PDG source checkpoint, annotation counts were 8,704 annotated, 37 needing annotations and 1,003 unknown identities. Native call evidence linked 11 rows. Seven rows retained installed evidence for their current declarations; the two older scalar PDG static links are preserved separately as previous evidence because their Any assertions describe the old wheel. At that source checkpoint, the four corrected returns awaited separate exact-wheel installation approval and installed checks. Source validation is recorded separately and cannot discharge that gate.

Historical build-429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) are unchanged. Full target runtime coverage and strict usage completion remain unknown. At that checkpoint the approved three-task batch was in progress; geometry tuple and CHOP connection exercises were next. No merge or wheel installation is authorized by scope approval.


### Three-component geometry values

Issue 24 validates the existing three geometry methods without changing their declarations. Native creation read back the actual `(1.0, 2.0, 3.0)` default; name and handle writes/readbacks returned `(4.0, 5.0, 6.0)`. Tuples containing an object element raised TypeError. The currently installed approved cached-data wheel accepts the valid caller and rejects both object-element calls at the exact expected positions; its hou provider bytes match both the wheel and current source. The scalar record remains unchanged.

This task adds zero newly typed methods and zero existing-signature improvements. The same three map rows receive additional value-shape evidence, so the geometry checkpoint retained 11 native rows and seven current-declaration installed-static rows. At that checkpoint the new approved batch had one of three tasks through all finite gates; PDG installed validation was pending and CHOP was next. Four new unique owners have source typing corrections in the batch so far. Historical ratios remain 98.40% annotated and 55.90% finite native under their original build and denominator; full usage completion remains unknown.


### CHOP connection checkpoint before candidate installation

Issue 25 calls the four previously mapped CHOP methods on one owned constant-to-null connection. Saved input and output data each restored the connection after disconnection; node equality, session identity and path matched. Both setters returned None. Non-iterable data raised TypeError and left the connection intact. Scene cleanup passed. The existing OpNode signatures and hrecipes TypedDicts match these cases, so no declaration correction was needed. Descriptor-only evidence remains unchanged and separate.

The existing installed checker now also verifies the actual hrecipes.rtypes submodule provider, while retaining its six original provider checks. All 2,165 installed stub bytes match the approved cached-data wheel. Nine valid callers pass with exactly 28 expected diagnostics, including both geometry and both CHOP rejections. The historical PDG scalar Any caller is preserved under its original hash for this unchanged wheel; the new object-return callers remain source-checked separately. Module-export checks pass. No fresh native run was repeated for unchanged inputs.

This task adds zero newly typed methods and zero existing-signature improvements. At the CHOP checkpoint, the approved batch had two of three tasks through their finite gates and four newly typed unique owners in source, with zero already typed signature improvements. At that checkpoint, map totals were 15 native-linked rows and 11 installed-static-linked rows for current declarations. Four PDG returns still awaited the reviewed candidate wheel's separate installation approval at that checkpoint. That wheel changes only the _pdg stub member and matches all 2,165 source stubs. No candidate installation had occurred at that checkpoint. Historical build-429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain unchanged; the full target runtime denominator and usage completion remain unknown.


### Map summary accounting at the PR30 checkpoint

The saved map's `target` summary describes the current map, not the latest batch alone. Its linked-evidence fields count rows with current native or installed-static references: 15 native and 15 installed-static rows. Preserved previous references do not count as current evidence. These finite row counts do not establish whole-API usage coverage.

`target.newly_typed` is cumulative since this integration map began: six distinct declaration owners, comprising two cached-data owners from the five-task batch and four PDG getter owners from the current three-task batch. Aliases count once. The current batch delta is four; this accounting repair adds zero typed owners and zero signature improvements. Source typing credit is separate from installed validation; the four PDG getters now also have passing installed checks under the exact approved candidate wheel. Historical annotation and native ratios keep their original build and denominator.

The saved-input check in `tests/integration/test_public_versions.py` compares these summary fields with the current rows and the unique owners credited by the linked typing records. It also verifies every evidence-file digest, including preserved and mapping-only records, without granting them extra coverage credit.


### Approved three-task batch completion

All three tasks have passed their finite gates. The operator separately approved the exact PDG wheel `00ce23b82b3b54d4cc1ffdbd6bc01b8c78ea6cb533b123f0f7104eb00941a2d8`. It was installed offline without dependencies through uv with an explicit interpreter in the existing candidate virtual environment, with system site packages disabled. Interpreter identities and other installed distribution names and versions stayed unchanged.

Ten valid installed callers pass and all 32 expected rejection diagnostics match, including the four unchecked PDG result uses. All 2,165 installed stub files match the wheel. Actual providers for hou, pdg, _pdg, _pdgutils, hwebserver, haio and hrecipes.rtypes were verified; the local scheduler provider was also verified in the same verbose run and against wheel bytes. The module-export regression passes. Native receipts were reused without another Hython run. The current scalar fixture checks object returns; its earlier Any receipt remains preserved under its original hash and wheel.

The batch adds four newly typed unique public method owners and zero improvements to already typed signatures. This installed-evidence follow-up adds zero of either. The map now links 15 native rows and 15 installed-static rows; its cumulative newly typed count remains six (two cached-data owners plus four PDG owners). These row counts are finite evidence, not a completion ratio for the full public hou and pdg API.

Historical build-429 ratios remain 9,588/9,744 annotated (98.40%) and 5,447/9,744 with finite native evidence (55.90%). The target runtime denominator and full usage completion remain unknown. Key-dependent PDG return precision, property object/queryP, other attribute families, geometry arities, CHOP modes and work-item value preservation remain open. The approved batch is 3/3 complete; the full public API goal remains open. No merge or further package installation follows from this result.


### Autonomous continuation: expression globals

The operator superseded per-batch scope approval on 6 December 2026. Continue selecting, reviewing, publishing and delivering bounded tasks throughout the full public hou+pdg goal; batch completion is a checkpoint. New third-party dependency installations retain their separate human gate. Generated local wheels follow the standing uv-test procedure below. ADR 0001 records this authority.

For evidence-only delivery, the sole medium reviewer may review actual outcomes and the deterministic recorder once, inspect its exact prospective tracked outputs and receipt writes, then issue the existing conditional publication admission. That admission pins every output and the recorder, verifier, publisher, reconciler and immutable inputs. The sole writer must run the actual verifier and match those exact bytes before publication; a prediction is not a passed check. Any changed byte, failed check or newly exposed finding returns the affected boundary for review. Native and installed execution packets still need their own technical admission. Source or annotation changes do not use this shortcut.

Issue 31 corrects hou.expressionGlobals from dict[str, Any] to dict[str, object] through the existing overlay merger. The actual live dictionary retained integer, nested dictionary, None and custom-instance values with identity preserved; owned entries were removed and the original keys/entry identities restored. Writes remain unrestricted Python values. This adds one newly typed owner and zero already typed signature improvements. The baseline wheel accepts the unsafe member call; source shadow checks pass 11 positive callers with exactly 33 expected diagnostics. Those checks are not installed validation. The changed return awaits a combined reviewed wheel with successive source corrections, not another scope decision.

At the expression-global checkpoint: 16 native-linked rows, 15 installed-static-linked rows, 7 cumulative newly typed owners (two cached-data, four PDG getter, one expression-global). Annotation counts are 8,705 annotated / 36 needing annotations / 1,003 unresolved identities. Historical build-429 ratios remain 98.40% annotated and 55.90% finite native under 9,744 historical identities. Full target runtime denominator and full usage completion remain unknown. Namespace UI/parameter evaluation and other usage branches remain open.


### Autonomous continuation: PDG data search

Issue 33 corrects pdg.findData and pdg.findDirectData from Any to object through the existing Python-library overlay merger. Both actual public helpers returned a singleton integer, singleton string and multi-value integer list on an owned work item; missing names were recorded separately. The owned processor graph, scene and contexts were cleaned up. This establishes local-item results only: ancestor traversal and partition-stop behavior remain unvalidated. Inputs and SDK search implementation are unchanged.

The baseline accepts both unsafe member calls. Source shadow checks pass 12 valid callers and exactly 35 expected diagnostics, preserving the expression-global and previous caller cases. These are source checks, not installed candidate proof. This task adds two newly typed unique owners and zero already typed signature improvements. It proceeded while the evaluation task's actual unset-state cleanup was being reviewed; the tasks have no dependency edge between them.

At the data-search checkpoint: 18 native-linked rows, 15 installed-static-linked rows and nine cumulative newly typed owners. Annotation counts are 8,707 annotated / 34 needing annotations / 1,003 unresolved identities. The combined changed wheel remains to be reviewed and separately approved for installation. The latest completed batch remains 3/3; the current three tasks have two source/native deliveries and no changed-wheel installed completion yet. Historical build-429 ratios remain 98.40% annotation and 55.90% finite native under 9,744 historical identities; full target runtime denominator and usage completion remain unknown. Continue in-scope work autonomously.


### Autonomous continuation: PDG evaluation results

Issue 32 changes evaluateCode from Any to object and localDict from dict[str, Any] to dict[str, object] | None. Actual initial reads returned None; dictionary setup accepts arbitrary values. The setDict input remains unchanged, including typed dictionary variables. This adds two newly typed unique owners and zero improvements to already typed signatures. Source shadow checks pass 13 valid callers with exactly 37 expected errors. The baseline accepts both unsafe member calls. Source checks are not installed proof.

Native evidence is explicitly composite. One run recorded six literal/flag results and four local values with identity preserved, but failed cleanup. That original complete:false result is retained. Four unsuccessful attempts exposed the initial None state, rejection of setDict(None), and that setDict({}) does not remove existing entries. A separate focused witness removed only its owned key from the live dictionary, verified absence through a fresh read, preserved scene/context state and exited normally. The initial None state is not restored in place; the isolated child is disposed. The corrected full exercise was not rerun; no flag semantics or general evaluation safety is inferred. Every component retains its actual result and launcher hashes.

At the evaluation source checkpoint: 20 native-linked rows, 15 installed-static-linked rows and 11 cumulative newly typed owners. Annotation counts are 8,709 annotated / 32 needing annotations / 1,003 unresolved identities. The current three tasks have 3/3 source/native slices and 0/3 installed gates; the earlier completed batch remains 3/3. A combined five-owner candidate across three stub modules is next. Full target runtime denominator and full usage completion remain unknown. Historical build-429 ratios remain 9,588/9,744 annotated (98.40%) and 5,447/9,744 finite native (55.90%). The full public hou+pdg goal continues under standing authority.


### Generated local test wheels and installed checkpoint

The operator grants standing approval to install our generated local stub packages in uv-managed test environments. We verify exact wheel hashes and isolated destinations and use uv offline without dependencies. Do not request renewed approval or send approval reminders for these wheels. New third-party dependencies still require explicit approval. Earlier exact-wheel gates above describe historical checkpoints and are superseded by this procedure.

The frozen five-owner wheel a1783f752e90f00673c398cd42a9757127da46b07533a7a41454a10677ed8549 was installed in the existing candidate uv virtual environment with system packages disabled. Interpreter identities and all distribution names/versions were preserved. Actual installed checks pass 13 valid callers and all 37 exact errors, all 2,165 wheel stub files, seven providers including hrecipes.rtypes, the local scheduler provider/bytes and module exports. Native evidence was reused. This closes all three expression-global/evaluation/data-search tasks' finite gates (3/3); full public usage remains open. This follow-up adds zero newly typed owners and zero existing-signature improvements.

### Autonomous continuation: iterable element checks

Issue 37 changes pdg.isIterable's TypeGuard from Iterable[Any] to Iterable[object]. Its object input and SDK predicate are unchanged. The baseline accepts an unsafe loop-element member call; source checks pass 14 valid callers with exactly 38 expected errors, including the new rejection. A valid caller checks an element before integer use. This guard does not preserve a previously known element subtype.

One finite native exercise confirms list, tuple, dictionary and bytes are accepted and records their elements; string, integer and a plain object are rejected. Scene/context state is unchanged and the child exited normally. This task adds one newly typed unique owner and zero improvements to already typed signatures. Its source correction is excluded from the frozen installed wheel above and still needs installed validation in a later meaningful local candidate; no renewed installation approval is required.

At the iterable source checkpoint: 21 native-linked rows, 20 installed-static-linked rows and 12 cumulative newly typed owners. Annotation counts are 8,710 annotated / 31 needing annotations / 1,003 unresolved historical identities. Historical build-429 ratios remain 9,588/9,744 annotated (98.40%) and 5,447/9,744 finite native (55.90%). The target runtime denominator and full public hou+pdg usage completion remain unknown. The existing map retains all other gaps; autonomous bounded work continues.


### Autonomous continuation: decoded PDG objects

Issue 39 changes only pdg.types.loadPyObjectAttr from Any to object. Its module-name and str/bytes inputs are unchanged. Native calls through the actual helper returned integer, nested dictionary and None values from locally generated standard-library JSON payloads, for both str and bytes encoded inputs. Scene/context state and normal child exit passed. No untrusted data, pickle or arbitrary-module safety is claimed. The baseline accepts an unsafe result-member call; source checks pass 15 valid callers with exactly 39 expected errors. This adds one newly typed unique owner and zero already typed signature improvements.

The reviewed combined local candidate includes this owner and the preceding iterable-element owner, with only the two corresponding PDG stub members changed. Installation and provider/byte/export checks use the existing isolated uv consumer under standing own-package authority; exact results are recorded in the following installed checkpoint. The full public hou+pdg goal remains active.


### Iterable and decoded-object installed checkpoint

The exact reviewed local wheel 03215080350a24259c81e8ac08b6abba89a554dea5ebd3629b27356622a87437 was installed offline/no-deps through uv into the same isolated candidate environment. Interpreter identities and distribution names/versions stayed unchanged, with system packages disabled. Actual installed checks pass 15 valid callers and all 39 exact rejection diagnostics; all 2,165 wheel stub files match. Seven actual providers, local scheduler provider/bytes and exports pass. Relevant native evidence was reused. No renewed own-wheel approval or reminder was requested.

Both iterable and decoded-object tasks now pass their finite source/native/installed gates (2/2). They add two new unique typed owners together and zero already typed signature improvements; this installed follow-up adds zero of either. At the iterable/decoded-object checkpoint, the map has 22 native-linked rows, 22 installed-static-linked rows and 13 cumulative newly typed owners. Annotation counts are 8,711 annotated / 30 needing annotations / 1,003 unresolved historical identities. Historical build-429 ratios stay 98.40% annotated and 55.90% finite native under 9,744 identities. Target denominator and full public usage completion remain unknown. Continue the full hou+pdg goal with the next expression-keyword helper gap; no batch decision or merge.


### Autonomous continuation: expression keyword values

Issue 40 corrects the single canonical pdg.toplevel.kwargs owner exported as pdg.kwargs. Omitted/None input returns dict[str, object] | None; the string route returns object, preserving the SDK's empty-string whole-dictionary route. Baseline accepts two unsafe member uses; source checks pass 16 valid callers and exactly 41 expected errors. Actual native calls record the initial None state and missing named-lookup exception, then integer, nested dictionary, None and custom values with identities preserved. Owned keys are removed through the live dictionary; fresh helper reads confirm removal and preservation of original dictionary entries, scene and graph contexts. Initial None is not restored in place; normal isolated child exit disposes the context. No expressions were reevaluated and no thread/private reset API was added.

This adds one newly typed unique owner and zero improvements to already typed signatures. The public alias is counted once. The saved-input accounting check now resolves local declaration names from their defining files before checking the actual existing annotation rule, so submodule aliases cannot hide an unchecked declaration. All earlier credited owners pass that stronger check.

Current source checkpoint: 23 native-linked rows, 22 installed-static-linked rows and 14 cumulative newly typed owners. Annotation counts are 8,712 annotated / 29 needing annotations / 1,003 unresolved historical identities. This keyword slice passes source/native gates but awaits installed proof in a meaningful local wheel with the next in-scope correction; own-package uv installation has standing approval. Historical build-429 ratios retain 98.40% annotation and 55.90% finite native under 9,744 identities; full target denominator and public usage completion remain unknown. Active expression callbacks, key-specific precision and thread reuse remain unvalidated.


### Autonomous continuation: expression attribute defaults

Issue 43 corrects only the canonical pdg.toplevel.attrib return exported as pdg.attrib, from Any to object. Name, optional index and arbitrary default inputs are unchanged. Source checks pass 17 valid callers with exactly 42 errors; baseline accepts the new unsafe member call. One native exercise verifies there is no active work item, then records omitted/default-None empty-list fallbacks, indexed zero fallback and integer/dictionary/custom defaults with identity preserved. Scene/context state and normal child exit pass. This is inactive fallback evidence only: active attribute reads, index/type branches and dependency registration remain explicitly required in the map.

This task adds one newly typed unique owner and zero improvements to already typed signatures. Source checkpoint: 24 native-linked rows, 22 installed-static-linked rows, 15 cumulative newly typed owners; annotation counts 8,713 annotated / 28 needing annotations / 1,003 unresolved historical identities. The combined expression-helper local wheel contains only the two helper corrections in the existing top-level PDG stub. Installed evidence remains separate until its actual checks pass. Historical build-429 ratios remain 98.40% annotated and 55.90% finite native under 9,744 identities; full target denominator and public usage completion remain unknown.


### Expression helpers installed checkpoint

The reviewed generated local wheel 8e203d502c60d048f077c9b557d1d7118d75294012367ab2e2b67f33196263a9 combines the two expression-helper owners and changes only the existing top-level PDG stub member. It was installed offline/no-deps through uv into the existing isolated candidate environment under standing authority. System packages are disabled; interpreter identities and distribution names/versions are preserved. Actual installed checks pass 17 valid callers and exactly 42 errors, all 2,165 stub files, seven providers including hrecipes.rtypes, local scheduler provider/bytes and exports. Native evidence was reused; no renewed own-wheel request or reminder.

Both helper tasks pass their finite source/native/installed gates (2/2), adding two unique typed owners and zero already typed signature improvements together. The installed follow-up adds zero credit. At the expression-helper installed checkpoint, the map has 24 native-linked rows, 24 installed-static-linked rows and 15 cumulative newly typed owners. Annotation counts: 8,713 annotated / 28 needing annotations / 1,003 unresolved historical identities. The attrib native proof remains fallback-only: active-work-item reads and expression-channel dependencies remain required. Keyword callbacks and thread reuse also remain unvalidated. Historical build-429 annotation 98.40% and finite native 55.90% retain their 9,744 denominator; target denominator and full public usage completion remain unknown. Continue autonomously with scoped active-item attribute reads; no merge or batch decision.


### Active expression attribute reads

Issue 45 uses the existing owned processor generation callback and WorkItem.makeActive context manager. Public pdg.attrib returned the selected integer, float and string arrays/scalars and Python-object dictionary through both whole-value and indexed calls. An active missing-name call preserved its owned default object. The prior active item was restored after normal scope exit and after an ordinary exception control. Graph/module cleanup preserved scene/context state; the child exited normally. The exception control records restoration, not a separate propagation flag. Earlier inactive fallback evidence remains preserved and distinct.

Actual installed checks pass 18 valid callers and exactly 43 expected errors, including invalid index input, all 2,165 wheel stub bytes, seven providers, scheduler provider/bytes and exports. The current reviewed installed wheel was reused without rebuild or reinstall. No declaration changed: zero new typed owners and zero already typed signature improvements. This additional usage branch does not raise covered-row counts.

Current map stays 24 native-linked rows, 24 installed-static-linked rows and 15 cumulative newly typed owners; annotation counts stay 8,713 annotated / 28 needing annotations / 1,003 unresolved identities. This finite usage task passes its native/installed gates (1/1). Real expression-channel dependency registration, other attribute families, index/error boundaries and cooking remain unvalidated. Historical build-429 annotation 98.40% and finite native 55.90% retain their 9,744 denominator. Target denominator and full public hou+pdg usage completion remain unknown; continue autonomous work without a new batch gate or merge.


### Autonomous continuation: Python-object queries

Issue 47 changes only AttributePyObject.queryP from Any to builtins.object through the existing compiled-module overlay merger. The explicit builtins name avoids the class's separate object field shadowing the type name. String input and SDK query behavior are unchanged. Baseline accepts unsafe queried-result member use; source checks pass 19 valid callers and exactly 44 errors.

One native owned-work-item exercise records integer, nested dictionary and array-element dictionary results, plus None and missing-path None, through the documented dot-path query syntax. Scalar/dictionary expected-value controls and graph/module cleanup pass; scene/contexts remain unchanged and the child exits normally. This does not validate every path or queryF/queryS. The separate object property remains unchecked and is a distinct next boundary.

This adds one newly typed unique method owner and zero improvements to already typed signatures. Source checkpoint: 25 native-linked rows, 24 installed-static-linked rows and 16 cumulative newly typed owners; annotation counts 8,714 annotated / 27 needing annotations / 1,003 unresolved historical identities. The return awaits actual installed proof in a meaningful combined local candidate under standing uv authority; source shadows are separate. Historical build-429 ratios retain 98.40% annotation and 55.90% finite native under 9,744 identities; full target denominator and public usage completion remain unknown.


### PDG query and object-property installed checkpoint

The combined local wheel b08d3ec85fc83fa942611dd45231381d5e0adafa0b6d1b26ce11fd6da6394b39 passes actual installed checks: 20 valid callers, exactly 45 misuse diagnostics, all 2,165 stub/marker files, seven actual providers including hrecipes.rtypes, scheduler provider/bytes and exports. Only the existing _pdg stub member changed. Installation used uv with an explicit isolated consumer interpreter, offline and without dependencies, under standing own-package authorization. System packages are disabled; interpreter identities and distribution names/versions were preserved. Source shadows were checked separately and are not counted as installed proof.

The query method and writable object property pass their finite gates (2/2). Together they add one newly typed unique function/method owner, zero already typed signature improvements and one separately tracked property annotation improvement. This child delivers the property and installed follow-up: zero additional function/method credit. Native property observations verify the original dictionary getter and integer, nested dictionary, None and custom-instance writes through both getters, preserving identities and cleanup. Query-method native evidence remains separate. Historical row coverage gains no extra row for the property.

Current map: 25 native-linked rows, 25 installed-static-linked rows, 16 cumulative newly typed unique owners. Annotation counts remain 8,714 annotated / 27 needing annotations / 1,003 unresolved historical identities. The property is outside that function/method register. Historical build-429 annotation 98.40% and finite native 55.90% retain the 9,744 denominator. Target runtime denominator, full public usage and full public-property coverage remain unknown. Other query paths and queryF/queryS usage remain open. Continue autonomous bounded tasks above the draft stack; no merge or new batch decision.


### Generic evaluation dictionary source checkpoint

EvaluationContext.setDict now uses the existing generic value type instead of Any. Five concrete typed-variable dictionaries remain accepted, including integer, string, heterogeneous, object and custom-instance values; non-string keys and non-dictionary inputs retain their existing two errors. Source checks pass 21 valid callers / 47 exact errors. These are source shadows; installed proof remains pending the combined candidate.

This adds one newly typed unique method owner and zero existing-signature improvements. Current map is 26 native-linked / 25 installed-linked rows and 17 cumulative newly typed owners; annotation counts are 8,715 annotated / 26 needing annotations / 1,003 unresolved. The extra native-linked row reuses earlier actual setDict accepted-value evidence: its original value exercise is incomplete because cleanup failed, paired with a separate passing focused cleanup witness. No new native run or single successful full exercise is claimed. Runtime invalid-key behavior and context reuse remain unvalidated. Historical ratios and unknown full target usage remain unchanged. Continue the bounded timer constructor task and meaningful combined installed validation without another scope decision.


### Evaluation dictionary and timer installed checkpoint

The combined local wheel e52e9f06854a14e801ecb697087a6d21e28a74f7e0036233b3bd2dd089bed9a9 passes actual installed checks: 22 valid callers, exactly 49 misuse errors, 2,165 stub/marker comparisons, seven actual providers including hrecipes.rtypes, scheduler provider/bytes and exports. Only the existing _pdg and pdg.utils stub members changed. uv installed it offline/no-deps through the explicit existing isolated consumer; system packages remain disabled and interpreter identities/distribution names/versions are preserved. This uses standing own-package authority, with no renewed request or reminder.

The two tasks pass their finite gates (2/2), adding two newly typed unique owners, zero already typed signature improvements and zero property changes. The timer uses two disjoint constructor overloads for positional or keyword interval, preserving the actual forwarding body through the existing overlay mechanism. Its native exercise runs exactly one callback synchronously, cancels, rejects missing-function/unknown-keyword calls and preserves threads/scene/contexts; no worker thread was started. It proves no recurring scheduling, shutdown-race or callback-argument matching behavior. Evaluation input evidence remains the earlier limited composite; no full successful native rerun is claimed.

Current map: 27 native-linked / 27 installed-static-linked rows and 18 cumulative newly typed unique owners. Annotation counts: 8,716 annotated / 25 needing annotations / 1,003 unresolved historical identities. Historical build429 annotation 98.40% and finite native 55.90% retain 9,744 identities; target denominator and full public usage remain unknown. Other evaluation and timer branches stay open. Continue the next bounded SQL lookup task autonomously above the draft stack; no merge or new batch decision.


The additional whole-utility source check is not wholly green. A same-environment comparison finds the same four diagnostics with the previous and candidate overlays, with zero introduced by the timer correction. Three are beyond the raw-source baseline: optional TimerScope.start subtraction and two broad attribute-union clear() accesses in setParmOnItem. The fourth is an existing str.decode access. Their evidence is retained and the relevant annotation gaps remain on map rows; this finite timer delivery does not resolve them or claim full module correctness.


### SQL data-tag source checkpoint

The public pdg.types.utils.sql.get_by_data_tag return now requires object-value checks. Source callers pass 23 valid fixtures / 50 exact errors; installed proof awaits a combined helper/callback candidate. The finite owned native exercise reads None/missing, integer scalar/list, string scalar and output-tag metadata results from the actual helper. It records the actual source provider hash and preserves owned cleanup/scene/contexts. No database connection, driver loading, SQL execution or referenced output-file creation occurred. Other attribute kinds and empty-string branches remain unvalidated.

This adds one newly typed unique function owner, zero already typed signature improvements and zero property changes. Current map: 28 native-linked / 27 installed-linked rows and 19 cumulative typed owners; annotation 8,717 / 24 needs / 1,003 unresolved. Historical ratios retain their original build and 9,744 denominator; target denominator and full public usage remain unknown. Continue the reviewed callback lookup task and combined installed validation autonomously.


### SQL and callback installed checkpoint

The combined local wheel 2074de6ef774025dc659d53a4f1233e372eb243d78907c70e4e1234e8de00d7d passes actual installed checks: 24 valid callers, exactly 52 misuse errors, 2,165 stub/marker comparisons and nine actual providers including hrecipes.rtypes, pdg.callback and pdg.types.utils.sql. Scheduler provider/bytes and exports also pass. Only the two helper stub members changed. uv installed the reviewed wheel offline/no-deps through the explicit existing isolated consumer; system packages remain disabled and interpreter identities/distribution names/versions are preserved. Standing own-package authority requires no renewed request or reminder. Exact human wording is held separately from relayed scope in the external authority receipt.

Both tasks pass finite source/native/installed gates (2/2), adding two newly typed unique owners across the parent and this child, zero existing-signature improvements and zero property changes. This child adds the callback owner only; installed evidence adds no duplicate typing credit. Public callback lookup results require object narrowing, while the private native handle stays opaque. The native exercise uses the actual returned PythonProcessor, reads name/context, compares empty generation-time WorkItemList views by IDs, checks a returned port getter and missing/repr exceptions, then confirms one generated item and cleanup. Three failed fixtures are preserved separately. Other subclasses, nonempty list forwarding, arbitrary payloads, dispatch, setters and thread behavior remain unvalidated. The full callback source comparison retains one old NoReturn diagnostic and introduces zero errors. SQL native evidence is reused; no new database or driver evidence is claimed.

Current map: 29 native-linked / 29 installed-static-linked rows and 20 cumulative newly typed unique owners. Annotation counts: 8,718 annotated / 23 needing annotations / 1,003 unresolved historical identities. Historical build429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate. Target denominator and full public usage remain unknown. Continue autonomous bounded work above the draft stack; no merge or batch decision.


### Digital asset Python module source checkpoint

hou.HDAModule attribute values now return object through the existing hou overlay, requiring checks before type-specific use. Baseline accepts unchecked member use; source checks pass 25 valid callers and exactly 54 errors. Source shadows remain separate from installed validation, which will follow in a meaningful combined candidate.

One owned temporary digital asset provides integer, string, dictionary, custom-instance and callable values through its actual PythonModule section. Normal and explicit lookup, dictionary/custom identity and missing-member AttributeError pass. The owned node was destroyed and its unique asset file uninstalled; scene, graph contexts and loaded asset files were preserved. The owned file remains only inside its evidence run. This is finite value-read evidence, with no viewer-state/handle, reload, concurrency or general asset-lifecycle claim.

This adds one newly typed unique method owner, zero existing-signature improvements and zero property changes. Source checkpoint: 30 native-linked / 29 installed-linked rows, 21 cumulative newly typed owners; annotation 8,719 annotated / 22 needing annotations / 1,003 unresolved. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate. Target denominator/full public usage remain unknown. Continue the next reviewed metadata-dictionary task and grouped installed validation autonomously, with no new approval or merge.


### Generic scheduler metadata input source checkpoint

SchedulerBase.setSharedServerInfo now uses the existing generic value parameter instead of Any. Concrete integer, string and object dictionaries and the explicit conventional metadata shape remain accepted. Source checks pass 26 valid callers / 56 exact errors. The two key/container shape errors existed before this change; no new misuse-detection claim. Installed validation remains pending a meaningful grouped candidate.

One owned local scheduler stores, reads and clears integer-only, string-only and conventional metadata dictionaries with a string setter result. No server, sockets or work-item cooking is started. Owned metadata is cleared and graph destruction preserves scene/context state. These same observed arbitrary key shapes contradict the getter's mandatory-field TypedDict; a reviewed follow-up will correct that separate already typed signature using unchanged native evidence.

This adds one newly typed unique method owner, zero existing-signature improvements and zero properties. Source checkpoint: 31 native-linked / 29 installed-linked rows, 22 cumulative newly typed owners; annotation 8,720 annotated / 21 needing annotations / 1,003 unresolved. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate. Full target denominator and public usage remain unknown. Continue the getter correction and grouped installed validation autonomously; no merge or new dependency.


### Scheduler metadata getter source checkpoint

SchedulerBase.getSharedServerInfo now returns dict[str, object] or None instead of promising four mandatory fields. The reused owned native exercise actually returns number-only and text-only dictionaries and verifies missing None before setup and after clearing. Baseline wrongly rejects the observed number key while accepting an unchecked integer-specific call on the promised port field; corrected source passes 27 valid callers / 57 exact errors with value narrowing. No new native run is needed for these unchanged observations.

This improves one already typed signature and adds zero newly typed owners. It adds the getter's first target native link, bringing the source map to 32 native-linked / 29 installed-linked rows with 22 cumulative newly typed owners; annotation counts stay 8,720 annotated / 21 needing annotations / 1,003 unresolved. Installed proof follows in the combined HDA/setter/getter candidate. The separate GraphContext getter still needs its own evidence and schema reconciliation. SDK local scheduler code assumes a numeric pid without narrowing; full SDK consumer source cleanliness is not tested or claimed. Live server behavior and arbitrary-object serialization remain open. Historical build 429 ratios and the unknown full target usage denominator are unchanged. Continue autonomously; no merge.


### HDA and scheduler metadata installed checkpoint

The reviewed local wheel e6bd98480df636eff9e44b88fcaa1b9855eeb5efbfa56517e270c2c1ee836c5f passes actual installed checks: 27 valid callers, exactly 57 errors, all 2,165 stub/marker comparisons, nine providers including hrecipes.rtypes and both helper submodules, scheduler provider/bytes and exports. Only hou and _pdg members changed. uv installed it offline/no-deps through the explicit existing isolated consumer under standing own-package authority; system packages remain disabled and interpreter identities/distribution names/versions are preserved. No renewed approval or reminder.

The HDA module, metadata setter and metadata getter tasks pass finite source/native/installed gates (3/3). Across the three deliveries they add two newly typed unique owners, one existing-signature improvement and zero properties. This child changes only the already typed getter and adds installed evidence, with zero new-owner credit. The getter gains its first native row from reused actual readbacks, not from a new run. Metadata dictionaries with number-only or text-only keys refute mandatory name/pid/host/port fields; callers now narrow returned object values. HDA evidence covers five module value kinds and owned asset uninstall. Native evidence is reused unchanged.

Current map: 32 native-linked / 32 installed-static-linked rows, 22 cumulative newly typed unique owners. Annotation: 8,720 annotated / 21 needing annotations / 1,003 unresolved historical identities. SDK local scheduler numeric-pid assumptions and separate GraphContext getter precision remain open, along with live-server behavior, arbitrary-object serialization, HDA reload/concurrency and broader public usage. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate; target denominator/full usage unknown. Continue the reviewed viewer-module value task autonomously above the draft stack; no merge or new approval checkpoint.


### Viewer module values source checkpoint

HDAViewerStateModule and HDAViewerHandleModule attribute values now return object through the existing hou overlay. Source checks pass 28 valid callers / 61 exact errors; the baseline accepts the four new unchecked uses. Installed proof remains separate and pending the reviewed local candidate containing both owner corrections.

One unique owned digital asset supplies ViewerStateModule and ViewerHandleModule sections. Both actual module types pass integer/string/dictionary/custom-instance/callable reads, explicit lookup, node/type accessors and missing-member AttributeError in headless mode. The node is destroyed and its unique asset file uninstalled; scene/context/loaded-file state is preserved. No viewer templates, registration utilities, interactive UI or dispatch were invoked. Reload, concurrency, state/handle callbacks and general asset lifecycle remain unvalidated.

This adds two newly typed unique method owners, zero existing-signature improvements and zero properties. Both owners pass source/native gates (2/2); the one bounded task's installed gate remains open. Map: 34 native-linked / 32 installed-linked rows, 24 cumulative newly typed owners; annotation 8,722 annotated / 19 needing annotations / 1,003 unresolved. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their original scope; target denominator/full public usage remain unknown. Continue installed validation and the reviewed graph-context metadata task autonomously, without a new approval checkpoint or merge.


### Viewer module values installed checkpoint

The reviewed local wheel ae7c232a49968d7e0880dea13cf45225fa787f6e72372d75928e08a068fca94f passes actual installed checks: 28 valid callers, exactly 61 errors, all 2,165 stub/marker comparisons, nine actual providers, scheduler provider/bytes and exports. Only the existing hou member changed. uv installed it offline/no-deps through the explicit existing isolated consumer under standing own-package authority; system packages remain disabled and interpreter identities/distribution names/versions are preserved. No renewed approval or reminder; native evidence is reused unchanged.

The single bounded task passes finite gates (1/1), covering both module owners (2/2). It adds two newly typed unique methods, zero existing-signature improvements and zero properties; the installed evidence adds no duplicate credit. Native reads are headless module values only, through node/type accessors with missing-member behavior and owned asset uninstall. No viewer registration, interactive dispatch, callbacks, reload or concurrency is proved.

Current map: 34 native-linked / 34 installed-static-linked rows, 24 cumulative newly typed owners. Annotation: 8,722 annotated / 19 needing annotations / 1,003 unresolved historical identities. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate; target denominator and full public usage remain unknown. Continue reviewed graph-context metadata readbacks and successive bounded gaps autonomously above the draft stack; no merge or new scope decision.


### Graph-context metadata source checkpoint

GraphContext.getSharedServerInfo now returns dict[str, object] or None instead of mandatory metadata fields. Its own native exercise reads integer-only, string-only and conventional dictionaries through the qualified names returned by the owned scheduler setter. Missing and cleared keys return None; owned metadata, scene and contexts are preserved. This is this owner's actual proof, separate from the earlier scheduler getter. No server, sockets or work-item cooking is started.

Baseline rejects the observed number key but accepts unchecked integer-specific port use. Corrected source passes 29 valid callers / 62 exact errors. Source shadows remain separate; installed proof will accompany the next bounded point workflow in one meaningful validation candidate. This improves one already typed signature, with zero newly typed owners or properties, and adds the getter's first target native link.

Current source map: 35 native-linked / 34 installed-linked rows, 24 cumulative newly typed owners; annotation unchanged at 8,722 annotated / 19 needing annotations / 1,003 unresolved. Other namespaces, live servers, arbitrary-object serialization, concurrency and full SDK consumer source correctness remain open. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their scope; full target denominator and public usage remain unknown. Continue the reviewed point creation/position evidence task autonomously; no merge or new approval checkpoint.


### Point workflow and graph-context metadata installed checkpoint

The combined local candidate d876234deb4fc45861a64954d97120d7f724646b1ca590aebf297e11391bd90a passes actual installed checks: 30 valid callers, exactly 64 errors, all 2,165 stub/marker comparisons, nine actual providers including hrecipes.rtypes, scheduler provider/bytes and exports. Only _pdg changed from the preceding viewer-module wheel. uv installed offline/no-deps using the explicit existing isolated consumer; system packages stay disabled and interpreter identities/distribution names/versions are preserved. Standing generated-local-package authority applies without renewed approval or reminders; third-party dependencies remain separately gated. Native evidence is reused unchanged.

Both finite task gates pass (2/2): graph-context metadata getter and the eight-owner point workflow. The point task creates and edits three in-memory points, checks returned points/Vector3 coordinates/numbers, matching points/iterPoints order and geometry readback, and observes TypeError for nonnumeric position input. All eight point owner gates pass (8/8); their two static errors already existed (arg-type and list-item), so no new misuse detection or signature improvement is claimed. The context getter contributes one existing-signature improvement. Across this combined candidate: zero newly typed unique owners, one existing-signature improvement, zero properties. The installed evidence grants no duplicate credit.

Current map: 43 native-linked / 43 installed-static-linked rows, 24 cumulative newly typed owners. Annotation remains 8,722 annotated / 19 needing annotations / 1,003 unresolved historical identities. Historical build429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate. Full target public denominator and usage completion are unknown. Point lifetime, deletion/reordering, other attributes/topology and conversion variants remain open; context arbitrary-object serialization, live servers, concurrency and full SDK source-consumer checks remain open. Continue successive bounded gaps autonomously above the single draft stack; no merge.


### Bounding-box coordinate usage checkpoint

Nine already typed hou.BoundingBox owners now have finite native and actual installed evidence: construction, setTo, minvec, maxvec, sizevec, center, contains, enlargeToContain and isValid. One numeric-object workflow checks Vector3 coordinates, bool results, both point/box enlargement inputs and documented InvalidSize for wrong-length setTo. Scene/context state stays unchanged and the child exits normally. The sequence annotation does not enforce input arity. Copy/other constructor forms, equality, hashing, formatting, transforms, tolerance, degenerate/invalid bounds and general numeric conversions remain unvalidated.

The unchanged installed local wheel d876234deb4fc45861a64954d97120d7f724646b1ca590aebf297e11391bd90a passes 31 valid callers / exactly 67 errors, all 2,165 stub/marker byte comparisons, nine actual providers including hrecipes.rtypes, scheduler and exports. No reinstall, dependencies or source-shadow credit. Three nonnumeric-input diagnostics already existed, so this adds usage evidence with zero newly typed owners, zero existing-signature improvements and zero properties. One finite task gate passes (1/1), covering nine selected owner gates (9/9).

Current map: 52 native-linked / 52 installed-static-linked rows, 24 cumulative newly typed owners; annotation remains 8,722 annotated / 19 needing annotations / 1,003 unresolved historical identities. Historical build429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) keep their separate scope. Target denominator and full public usage completion remain unknown. Continue bounded tasks autonomously on the single draft stack; no merge.


### Explicit bounding-box formatting checkpoint

The existing hou overlay now declares BoundingBox.__str__ and BoundingBox.__repr__, matching the explicit installed SDK methods omitted by the doc-generated stub. The existing merger adds these two declarations; the exact resolver maps their formerly unresolved historical identities. This adds two explicit declarations and resolves two rows, with zero newly typed credit, zero existing-signature improvements and zero properties: inherited object annotations already supplied the same string contract. Baseline caller behavior and its two string-method errors are preserved.

Native calls record nonempty string results for direct methods and builtins on one unchanged numeric box, with equal corresponding outputs, normal exit and unchanged scene/context. No eval or exact-format grammar is promised. Reviewed local wheel 73a51c568e51f3989973dbb5cf99514fd9fd826965316652a0032942f1d2c2f2 changes only the hou member and passes actual installed checks: 32 valid callers / exactly 69 errors, all 2,165 stub/marker byte comparisons, nine actual providers including hrecipes.rtypes, scheduler and exports. uv installed offline/no-deps through the explicit existing isolated consumer under standing own-package authority; system packages disabled and interpreter/distribution identities preserved. Source shadows stay separate and unchanged native evidence is reused.

One finite task gate passes (1/1), covering two explicit owner gates (2/2). Current map: 54 native-linked  / 54 installed-static-linked rows, 24 cumulative newly typed owners; annotation: 8,724 annotated  / 19 needing annotations  / 1,001 unresolved across 9,744 historical identities. Mapping: 6,582 exact  / 2,161 alias  / 1,001 unresolved. Two existing deterministic-test assertions now compare mapping and annotation summaries directly with rows, alongside recursive evidence hashes and typing-credit checks. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their original scope. Target denominator and full public usage remain unknown; exact formatting, roundtrips, other special methods/classes and arbitrary boxes remain open. Continue vector coordinates and successive bounded gaps autonomously, no merge.


### Vector coordinates and annotation-priority checkpoint

Fourteen already typed hou.Vector3 owners now have finite native and actual installed evidence for constructors, length, indexed/component reads, index mutation, setTo and add/subtract/negate/scalar multiply in both orders/nonzero true division. Recorded exact representable coordinates match and returned arithmetic values are Vector3; nonnumeric mutation raises TypeError and wrong-length setTo raises InvalidSize. Scene/context state is unchanged and the child exits normally. Matrix products, zero division, indexing variants, geometric products/distances, formatting, tolerance and arbitrary conversions remain open.

The unchanged installed formatting wheel 73a51c568e51f3989973dbb5cf99514fd9fd826965316652a0032942f1d2c2f2 passes 33 valid callers / exactly 71 expected errors, all 2,165 stub/marker byte comparisons, nine actual providers including hrecipes.rtypes, scheduler and exports. No reinstall or dependencies. Baseline operator/assignment errors are preserved, not new misuse detection. One finite task gate passes (1/1), covering fourteen selected owner gates (14/14), with zero newly typed credit, zero existing-signature improvements and zero properties.

Current map: 68 native-linked / 68 installed-static-linked rows, 24 cumulative newly typed owners; annotation remains 8,724 annotated / 19 needing annotations / 1,001 unresolved across 9,744 historical identities, plus four annotation gaps among new target declarations. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their scope. Target denominator and full usage remain unknown.

The source-inspection audit in tests/integration/annotation-priority-audit.json covers all 19 matched and four new-target annotation-gap owners. It distinguishes headless corrections from UI, owned subprocess/transport, external adapter and generic-contract prerequisites; feasibility is not runtime validation. Some coarse Any flags are already meaningful stdlib generics, rather than missing result types. Do not hide those flags with aliases or claim inherited signatures as newly typed. No further usage-only batch is selected: PythonScheduler.evaluateWrapped's arbitrary unchecked result is the next headless annotation priority. Continue bounded annotation work through normal review, without a scope wait or merge.


### Python scheduler wrapped-result source checkpoint

PythonScheduler.evaluateWrapped now returns object instead of Any, requiring callers to check arbitrary script results. Its input dictionary preserves concrete value types using the existing generic-input pattern. The existing overlay merger and actual source stub generator produce the same corrected method. This adds one newly typed unique owner, zero existing-signature improvements and zero properties. The baseline accepts unchecked result use; source checks pass 34 valid callers / exactly 72 expected errors. These are source shadows, not installed proof. The existing installed checker now includes this actual submodule provider while retaining the previous nine; the tenth provider is pending actual installed validation.

An owned PythonScheduler/parameter port returned int, string, dictionary, None and a custom instance with identity preserved, without servers or jobs. Explicit cleanup removes owned locals and generated wrappers, with fresh readbacks and preexisting entry/identity preservation. Initial None was not restored in place; isolated normal child disposal closes that finite limit. Scene/context cleanup and normal exit passed; unchanged native inputs will not be rerun for the combined candidate.

The merged-source check records one existing stopService override diagnostic before the correction and 13 afterward: twelve newly exposed return diagnostics in existing callbacks that assume narrower script results. Those twelve SDK consumers remain unresolved contracts, not a whole-module consistency claim; evidence names each and preserves the actual messages. No function-name type oracle, unchecked cast, Any workaround or blanket callback widening is added.

Current source map: 69 native-linked / 68 installed-static-linked rows, 25 cumulative newly typed owners; annotation: 8,725 annotated / 18 needing annotations / 1,001 unresolved across 9,744 historical identities, plus four new-target gaps. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate; target denominator/full usage unknown. The priority audit selected this actionable annotation owner instead of another usage-only batch. Continue the headless HDA callback-registration annotation boundary from that audit, then combine changed project stubs for actual installed proof under standing uv authority. UI dispatch, callback consumer contracts, script errors/reentrancy/concurrency and services/jobs remain open.


### HDA registration and scheduler script-result installed checkpoint

HDA state callback registration now accepts MutableMapping[str, object], matching its nested dictionary/callback writes into mixed PythonModule globals. The old Any-valued parameter accepted a narrow dict[str, int]; the corrected signature rejects it while accepting object mappings, concrete mixed dictionaries and globals(). An actual owned asset PythonModule registers two events and two states, overwrites one callback and reads back registry/callback identities without changing an ordinary global. Node/file uninstall preserves scene, loaded files and graph contexts. This is registration storage evidence; direct invocation of the owned callback is not UI event dispatch.

The combined reviewed local wheel f02418db02b63d9d9f5e6383d8ebaa1a73d3b4c48aa62821760b25fa72699b0d changes only hou and pythonscheduler. uv installed offline/no-deps through the explicit existing isolated consumer under standing own-package authority, with system packages disabled and interpreter/distribution identities preserved. Actual installed checks pass 35 valid callers / exactly 73 diagnostics, all 2,165 stub/marker byte comparisons, ten actual providers including hrecipes.rtypes and the scheduler submodule, scheduler checks and exports. Both unchanged native exercises are reused; source shadows remain separate.

Both finite task gates pass (2/2), covering two selected annotation owners (2/2). Combined delta: two newly typed unique function/method owners, zero existing-signature improvements and zero properties; HDA contributes one and the earlier scheduler helper contributes one. The installed evidence grants no duplicate credit and inherited signatures receive none. Current map: 70 native-linked / 70 installed-static-linked rows, 26 cumulative newly typed owners; annotation: 8,726 annotated / 17 needing annotations / 1,001 unresolved across 9,744 historical identities, plus four new-target annotation gaps. Historical build429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their separate scope. Full target denominator and public usage remain unknown.

The scheduler helper's twelve narrower SDK consumer return contracts remain unresolved alongside one existing override diagnostic; no full source-module consistency is claimed. Its initial None cleanup limit remains closed only by normal isolated-child disposal after explicit owned-key removal. HDA UI dispatch, event-specific callback arguments/results, malformed registries, arbitrary assets and exceptions remain open. The annotation-priority audit remains the selection guide; continue actionable annotation gaps autonomously rather than another usage-only batch without a concrete priority reason. No merge.


### Scheduler job-identity source checkpoint

PyScheduler.submitAsJob and PythonScheduler.submitAsJob retain their existing declared URI-or-pair union while the opaque tuple identity changes from Any to object. Strict callers must narrow the identity before type-specific operations; both previously unchecked cases now fail. This adds two newly typed unique function/method owners, zero existing-signature improvements and zero properties, without repeated helper credit. The actual source generator matches both corrected methods. Source shadows pass 36 valid callers / 75 exact diagnostics; installed proof remains pending a combined candidate with the next reviewed transport annotation repair. The actual pdg.scheduler provider is added to the existing checker; the prior ten remain and the eleventh awaits installed proof.

Native direct base calls return the existing empty-string default. The actual owned scripted callback returns a URI string, URI/custom-instance pair and None-URI/dictionary pair, preserving identities and supplied arguments without jobs or servers. Two initial fixture assertions failed with cleanup intact: a hou parameter change after callback creation did not synchronize the PDG port, and the wrappers reset made supplied locals unavailable after the call. The corrected observation records argument identities inside the invocation, rather than assuming post-reset locals persist. The corrected fixture sets one fixed script before callback creation and varies only an owned attribute, verifies actual expression/locals, removes owned locals/wrapper/attribute with fresh readback, preserves preexisting entries and scene/context state, and exits normally. Initial None is not restored in place; normal isolated-child disposal remains the finite cleanup limit.

The merged-source check retains 77 diagnostics before and after (64 in pdg.scheduler, 13 in pythonscheduler), with no new diagnostic positions. This does not close the twelve narrower SDK callback consumers or the existing override mismatch. The outer union is the existing declared compatibility contract, not a guarantee for arbitrary user scripts; the base docstring describes a URI while a graph consumer unpacks a pair. Source map: 72 native-linked / 70 installed-linked rows, 28 cumulative newly typed owners. Annotation: 8,728 annotated / 15 needing annotations / 1,001 unresolved across 9,744 historical identities, plus four new-target gaps. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) remain separate; full target denominator/usage unknown. Continue the audited actionable transport annotation, no new usage-only batch, approval gate or merge.


### Scheduler job identities and transport metadata installed checkpoint

The transport metadata/default getter now returns object and accepts arbitrary object defaults. A typed default does not promise the result type because stored metadata can override it. Strict callers check values before using socket, tuple, dictionary or custom-instance methods; baseline unchecked members were accepted. The actual owned IPv4 transport returns real socket/endpoint metadata, missing None, and integer/string/dictionary/custom defaults with preserved identity. Its temporary loopback listener closes before transport construction. Transport descriptors, Python sockets and owned tasks close with scene/context preserved and normal child exit.

The SDK defines its event-loop close method twice. The effective method returns after low-level closure without setting the flag read by is_closed, which remains false. Evidence preserves that actual result; no SDK repair or private flag mutation is made. The accepted finite cleanup boundary is actual close return, stopped loop, closed owned descriptors/tasks and normal isolated-child disposal, not a general loop-lifetime guarantee. One initial flag assertion failed with all other checks passed and is retained without credit. Existing merged-source checks retain 37 haio diagnostics before/after with unchanged positions; the scheduler modules retain their separate 77 diagnostics and unresolved helper consumers.

Combined reviewed wheel 28af3e39e0856969a9dfd79126afc6ea47d6c5dd5c9fda7bf0f353f186ea4d1f changes only haio, scheduler and pythonscheduler. uv installed offline/no-deps using the explicit existing isolated consumer under standing generated-package authority; system packages disabled and interpreter/distribution identities preserved. Actual checks pass 37 valid callers / exactly 77 diagnostics, all 2,165 stub/marker byte comparisons, eleven actual providers including hrecipes.rtypes and both defining scheduler modules, scheduler checks and exports. The haio provider is reused, not duplicated. Unchanged native evidence is reused; source shadows remain separate.

Both finite task gates pass (2/2), covering three selected annotation owners (3/3). Combined delta: three newly typed unique function/method owners, two job-identity owners previously delivered and one transport owner here; zero existing-signature improvements and zero properties. Installed evidence grants no duplicate credit; inherited signatures receive none. Current map: 73 native-linked / 73 installed-linked rows, 29 cumulative newly typed owners. Annotation: 8,729 annotated / 14 needing annotations / 1,001 unresolved across 9,744 historical identities, plus four new-target annotation gaps. Historical build 429 annotation 9,588/9,744 (98.40%) and finite native 5,447/9,744 (55.90%) retain their separate scope. Full target denominator/public usage remains unknown.

Scheduler arbitrary scripts, actual jobs/farms, callback consumers and initial None restoration remain open. Transport AF_UNIX/TLS, external peers, arbitrary concurrency and key-specific metadata schemas remain unvalidated. Continue actionable annotation gaps from the priority audit through normal review; no additional usage-only batch, scope approval or merge.


### Graph submission helper annotation checkpoint

The graph submission helper now declares its existing string-or-pair return as str | tuple[str | None, object], extending the checked job-identity boundary through the actual consumer. Its owned non-submitting callback returns one dictionary identity through the real quiet TOP-only graph-setup path, preserves identity and records actual graph-file/network arguments. No work items, jobs, callback server, UI or hip-file save occur. Owned keys/attributes are removed, scene/context and prior entries preserved, and the child exits normally. Initial None restoration and UI cancellation remain unvalidated; arbitrary scripts and real farm behavior remain open.

The actual installed prior candidate accepts unchecked identity-member use. Corrected source checks pass 38 valid callers and exactly 78 diagnostics; source generation agrees, while 64 existing scheduler-module diagnostics retain their positions. Source shadows are not installed proof: the current installed wheel remains the reviewed 37/77 candidate. Combine this change with compatible subsequent annotation work before installed validation.

Finite native/source/generator gates pass; installed task gate remains open. Delta: one newly typed unique function/method owner, zero existing-signature improvements/properties, no inherited or repeated callback credit. Map 74 native-linked / 73 installed-linked / 30 cumulative newly typed. Historical target identities: 8,730 annotated / 13 needing annotations / 1,001 unresolved across 9,744, plus four new-target gaps. Historical build429 annotation 9,588/9,744 and finite native 5,447/9,744 remain distinct; full target denominator and usage unknown. Continue audited constructor/dispatch annotation gaps; no usage-only batch selected or scope wait.


### Main-thread callback forwarding and graph helper installed checkpoint

The scheduler's explicit work_item overloads now accept object-valued forwarded arguments. Their generic callback result and all three other ParamSpec overloads remain intact. This input annotation correction makes no new misuse-rejection claim: the same three negative checks pass before/after. Actual compiled-overlay merge against the preserved compiled stub matches all five shipped overloads; no fresh extension introspection is claimed.

Four actual in-process cases cover wait=True/direct result and wait=False/deferred wait with explicit None/owned generated work items. Dictionary/custom identities, main-thread callback execution, active work-item context and restoration pass. An owned PythonScheduler uses fixed non-submitting lifecycle scripts and generate-only work, with no callback server. Two failed fixtures remain retained without task credit: LocalScheduler generation automatically starts its server, while no-cook static injection did not deliver the callback result. Owned nodes/modules/evaluation keys are removed, prior entries and scene/context preserved, child exits normally. Initial None restoration still depends on isolated child disposal. Worker-thread pumping, cancellation, callback exceptions and arbitrary concurrency remain unvalidated.

Combined reviewed wheel 5ace8053b9e683c08e8843cd65a846cb8ca2eec5b5884c43f154347eb7989ebc changes only _pdg and pdg.scheduler. Standing-authorized uv installation targets the existing isolated consumer offline/no-deps, system packages disabled and interpreter/distribution identities preserved. Actual checks pass 39 valid callers, exactly 81 diagnostics, all 2,165 stub/marker byte comparisons, eleven actual providers including hrecipes.rtypes, scheduler and exports. Unchanged native evidence is reused; source shadows stay separate. The graph-helper installed gate is now passed as well; its earlier source-only checkpoint remains historical.

Both finite task gates pass (2/2), covering two selected owners (2/2). Combined delta: two newly typed unique function/method owners, one graph helper in the preceding delivery and one main-thread forwarding owner here; zero existing-signature improvements/properties. Installed evidence adds no duplicate credit; inherited signatures receive none. Map: 75 native-linked /75 installed-linked /31 cumulative newly typed. Historical target identities: 8,731 annotated /12 needing annotations /1,001 unresolved across9,744, plus four new-target annotation gaps. Historical build429 annotation9,588/9,744 (98.40%) and finite native5,447/9,744 (55.90%) retain separate scope; full target denominator/public usage remains unknown. Continue the audited annotation owners through normal review; no usage-only batch or approval gate.


### Graph node and scheduler constructor annotation checkpoint

Actual GraphContext node/scheduler constructors return owned Python callback wrappers, distinct from their Processor/Scheduler backing objects. Both constructors preserve dictionary/custom positional/keyword identities. Their forwarded values are now object-typed; return unions retain the earlier native class and add PyNode/PyScheduler. No concrete custom subclass or universal registered-type behavior is promised. Actual installed baseline accepts unsafe native-only assignments; corrected source callers must narrow alternatives. Forwarding itself gains no new misuse rejection.

One normal bounded child registered two UUID-named custom types, exercised real constructors without graph cooking/jobs/server, destroyed the owned network/context and preserved preexisting built-in registry definitions and scene. Owned registration entries remain until normal isolated-child disposal; no private unregister or in-process registry restoration claim. Existing compiled-overlay merge against the preserved stub reproduces both methods; no fresh extension introspection or whole-source consistency claim.

Source checks pass 40 valid callers and exactly 83 diagnostics. Native/source/generation gates pass; installed gate remains explicitly open for a grouped candidate with subsequent annotation work. Current actual installed proof remains the 39/81 candidate, source shadows are separate. Delta: two newly typed unique function/method owners, zero existing-signature improvements/properties, no inherited credit. Map77native-linked/75installed-linked/33cumulative typed. Annotation8,733annotated/10needs/1,001unresolved across9,744 historical identities, plus four new-target gaps. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage unknown. Continue dependency/custom work-item annotation readiness; no usage-only batch or scope gate.


### Graph constructors and dependency attachment: installed checkpoint

GraphContext.addDependency now accepts object-valued forwarded constructor arguments, preserving its Dependency return. Actual built-in File dependency construction, independent lookup, callback attachment/backing identity, removal and cleanup passed in one normal bounded child (15.79 seconds, source unchanged). Dependency.nodes now preserves native compatibility and adds the observed Python callback alternative: list[Node | PyNode]. The first fixture incorrectly requested a nonexistent Node.id after construction/lookup succeeded; its failure and successful cleanup remain recorded without task credit. No dependency resolution/file read, cook/job/server, custom dependency registration or arbitrary constructor identity claim.

Actual installed baseline accepted a native-only property assignment; corrected source and installed callers reject it. Two name/result diagnostics remain preserved, not new. Existing compiled-overlay merging reproduces both changed declarations, without fresh extension introspection. Together with the preceding two node/scheduler constructors, reviewed wheel abeb88388f35e88615fc183ee22df044000ed52f9b38f6079ed0937cdb589031 changes only _pdg. Standing-authorized uv installation used the explicit isolated consumer offline/no-deps, system packages disabled, interpreter/distribution identities preserved. Actual installed checks pass 41 valid callers, exactly86 diagnostics, all2,165 stub/marker byte comparisons, eleven providers including hrecipes.rtypes, scheduler and exports. No unchanged native reruns.

Both selected tasks pass all finite gates (2/2), covering three selected method owners (3/3) and one separately counted property (1/1). Combined delta: three newly typed unique methods (two in the preceding delivery, one here), zero existing-signature improvements, one property annotation improvement outside the function/method denominator. No inherited or duplicate credit. Current map78 native-linked/78 installed-linked/34 cumulative newly typed; historical target annotations8,734 annotated/9 needing annotations/1,001 unresolved across9,744 identities, plus four new-target gaps. This is ten newly typed methods since the audit snapshot of24. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage remains unknown. Continue audited custom work-item forwarding next, then safe prerequisite work for remaining UI/subprocess/generic/external owners; no usage-only batch or approval gate.


### Custom work-item constructor forwarding: source checkpoint

WorkItemHolder.addWorkItem now accepts object-valued opaque constructor arguments, preserving all typed options and native WorkItem return. Actual registered Python constructor callback receives identical dictionary/custom keyword values and wraps PyWorkItemData; the method itself returns native WorkItem. No callback return union is justified. Default return and custom index7 pass; requested priority13 becomes0 under node policy, so no name/priority preservation promise. Positional custom values remain source-only. The initial fixture expected the callback itself as return, failed after recording native WorkItem, and retains cleanup/no-server/normal exit evidence without credit.

One owned non-submitting PythonScheduler/generate-only processor creates two work items, closes owned module/network/evaluation keys, preserves preexisting scene/context/identities, starts no server and exits normally in13.43seconds. UUID registration and initial evaluation None restoration depend on normal isolated-child disposal. No serialization, jobs, batching/cloning/service/parent-array or arbitrary subtype proof. Existing compiled-overlay merge reproduces the changed method. Source checks pass42valid callers/87exact diagnostics; the added invalid-index check was already enforced by baseline, so this input-only repair gains no new misuse rejection.

Delta one newly typed unique method, zero existing-signature/property improvements and zero inherited/duplicate row credit. Native rows remain78 because this owner already had default usage evidence. Preserve that older native/installed proof explicitly; current changed-signature installed link is cleared until meaningful grouped candidate validation:78native/77installed/35cumulative typed. Annotation8,735annotated/8needs/1,001unresolved across9,744historical identities plus four new-target gaps. Earlier actual41/86installed candidate remains separate; source shadows are not installed proof. Current task native/source/generation gates pass, installed gate open. Continue related subprocess descriptor/Popen contract annotation prerequisites through existing mechanisms; no usage-only batch, scope gate or merge. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage unknown.


### Subprocess descriptor/options annotation and grouped installed checkpoint

Four related haio declarations now reuse the existing fileno protocol instead of IO[Any], preserving integer/None inputs and accepting text/binary/custom descriptor objects structurally. Public exec/shell kwargs now reuse the existing Popen keyword dictionary; generic protocol results and known mode flags remain. Actual source-overlay/stub generation matches all four methods. Wrong cwd and unknown keyword were accepted by actual prior installed stubs and now produce two exact diagnostics. The module's two generic Future/Coroutine owners remain flagged; no checker exception or hidden Any alias was introduced.

Native evidence is deliberately partial: exec completed in both full fixtures, but shell exit/disconnection callbacks timed out, including after an owned input handshake. Cause remains unproved; stop retries. Latest fixture independently reaped both actual Popen children, closed handles/loop, restored profiler/scene/context and had zero pending tasks. Cleanup ownership was reviewed at constructor creation rather than async readiness; five focused synthetic checks cover success/unwind capture, shield timeouts, failure continuation and cancellation-resistant tasks. These checks are not SDK/OS evidence. Both failed full native records remain, with command outcomes1/2 and full native task0/1; no four-row native credit. No underlying SDK fix or general lifecycle guarantee.

Reviewed grouped wheel 375c240cae0fe63c74829f2014f0e834c7adc090130ce67b2a6534b6b7564f62 changes only _pdg and haio. Standing-authorized explicit uv installation used existing isolated consumer offline/no-deps, disabled system packages and preserved identities. Actual installed checks pass43valid callers/89exact diagnostics/2,165stub-markerbyte comparisons/eleven providers including hrecipes.rtypes, scheduler and exports. Work-item forwarding installed gate now passes; its prior source-only checkpoint is historical. Both selected tasks pass source/installed gates2/2 and five selected annotation methods5/5; full native task gates1/2, with subprocess native gate open. No source shadow counted as installed proof.

Combined delta five newly typed unique methods(one preceding work-item owner,four here), zero existing-signature/property improvements or inherited/duplicate credit. Map78native-linked/82installed-linked/39cumulative typed;8,739annotated/4needs/1,001unresolved across9,744historical identities plus four new-target gaps. Remaining matched owners are two NetworkEditor UI methods and the Future/Coroutine generic contracts. Review those prerequisites next before usage-only work; no approval/scope wait. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage unknown. No merge.


### Future result typing and existing Task inference: installed checkpoint

An empty Future now takes its result type from the receiving annotation, preserving Future[int]/Future[str] assignments and their result/set_result checking. An unconstrained local requires an annotation; that diagnostic is not runtime narrowing or a promise to eliminate unchecked use. Task still preserves its existing generic result. Its Coroutine yield/send slots use independent type variables that impose no new relationship or demonstrated caller constraint. This notation change earns zero newly typed or signature-improvement credit.

Four actual Futures and four ordinary Tasks preserve int/string/dictionary/custom value identity. Pending Future.result raises InvalidStateError. Owned objects finish, task drain is bounded, loop closes/stops, scene/context are preserved, and the isolated child exits normally in12.73seconds with source unchanged. Explicit Coroutine[bytes,str,int] acceptance is static evidence only; no custom Coroutine runtime, cancellation or exception guarantee. The known SDK closed flag remains false after close; normal isolated-child disposal closes that finite lifetime limit. No subprocess rerun; the earlier shell callback gate remains unmet.

Actual source-overlay generation matches both declarations and reports zero remaining lexical Any/untyped haio methods; this is not a whole-module consistency guarantee. Reviewed wheel 73759a1992578b2cd59ba14e9dc65b6f090f034897975235e1446a1d52d9324a changes only haio. Standing-authorized explicit uv offline/no-deps installation preserves the isolated consumer, disabled system packages and interpreter/distribution identities. Actual checks pass44valid callers/90exact diagnostics/all2,165byte comparisons/eleven providers including hrecipes.rtypes, scheduler and exports. Source shadows stay separate.

The selected task passes all finite gates1/1 and both reviewed declarations2/2. Delta one newly typed unique Future owner, zero signature/property improvements and zero inherited Task/duplicate installed credit. Map80native-linked/84installed-linked/40cumulative newly typed;8,741annotated/2needs/1,001unresolved across9,744historical identities plus four new-target gaps. Two lexical flags disappeared but only one new typing credit was earned. Remaining matched owners are NetworkEditor event-context reads/writes; actual live UI is unavailable (no DISPLAY or existing Xvfb tools), while safe SDK-source/static annotation work remains possible. No new package installed or requested. Continue UI-context and new-target Qt source review before any usage-only batch. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage unknown. No merge.


### NetworkEditor mutable context annotations: installed checkpoint

Context read/write dictionaries now use object values. Callers narrow unknown values before using them and supply a heterogeneous dict[str, object] to pushEventContext. A narrow dict[str, int] is rejected because actual SDK handlers write strings and floats into context data. Generic input would preserve an unsafe mutable alias, so review rejected that design. Existing module/dict argument shape and bool return remain. SDK forwarding methods and handler source are evidence for annotations, not actual pane behavior, identity or a copying guarantee.

The previous installed package accepted both unchecked member use and narrow dictionary input; source and actual installed candidates reject them with exact diagnostics. Existing overlay merge matches both shipped declarations. Reviewed local wheel c1e7ec8d5f93f659f18fe60ad2eb215efc0a8f80c1b7ddc683450c1ee089ce9e changes only hou; explicit isolated uv offline/no-deps installation preserves interpreter/distribution identities and disabled system packages. Actual installed checks pass45valid callers/92exact diagnostics/all2,165byte comparisons/eleven providers including hrecipes.rtypes, scheduler and exports. Source shadows remain separate.

Source and installed annotation method gates pass2/2 each. Native UI gates remain0/2: no actual live NetworkEditor pane is available (no DISPLAY or existing Xvfb tools). No headless Hython retry, new dependency or native credit. Delta two newly typed unique owners, zero existing-signature/property improvements, inherited or duplicate installed credit. Map80native-linked/86installed-linked/42cumulative newly typed;8,743annotated/zero matched needing annotation/1,001unresolved across9,744historical identities, plus four new-target annotation gaps. The annotation-priority audit has now produced eighteen unique typing corrections since its snapshot24, including the Future correction with zero inherited Task credit.

Continue new-target XMLMenuParser.generateMenu/handleKeyPress, createCheckBox and TaskSpooler.spool_task source/static review before selecting a usage-only batch. Qt runtime needs real UI/Qt prerequisites, Tractor runtime needs its actual adapter; these unavailable gates remain visible while safe annotation work proceeds. The unrelated subprocess shell callback gate remains unmet. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 remain separate; full target denominator/public usage unknown. No merge.


### Four new-target opaque value boundaries: installed checkpoint

XML menu context inputs now use MutableMapping[str, object]. The kwargs callback mutates those inputs, so narrow mutable maps are rejected. Menu action callbacks receive dict[str, object]: caller context overrides label/id, invalidating the former fixed string schema. Callers narrow callback values. Existing menu subtype returns, optional callbacks and bool results are preserved. The source XMLMenuParser overlay and shipped private callback alias now agree; propagating that alias earns no extra public-owner credit.

Checkbox property values and configurable Tractor spool results use object. Checkbox property forwarding adds no demonstrated rejection by itself; constructor overloads are inherited. Tractor result callers narrow before use; the external author dependency is unavailable, so task input is opaque/unvalidated in this fixture. No dependency installed, actual adapter/runtime import or farm submission claimed. Native Qt gates0/3 and Tractor0/1 remain unmet, separately recorded; source/installed gates pass4/4 each.

Actual previous installed package accepted the new negative cases. Source and installed candidates pass47valid callers with96exact diagnostics. Actual Qt overlay/source correspondence and Tractor source/stub generation match. A three-module SDK consumer comparison introduces zero diagnostics;23XMLMenuParser/129Qtinit/120prtractor errors remain, so this is not whole-module consistency. Source checking caught and fixed the dangling private callback alias before installation.

Reviewed local wheel 458db39be0a06b4e8923949e706a43f1f83ebd5ddf17dd13250de62f583bec33 changes only hou, the XMLMenuParser source stub and prtractor. Standing-authorized explicit uv offline/no-deps installation preserves the existing isolated consumer, disabled system packages and identities. All2,165source-byte comparisons and twelve actual providers pass, including hrecipes.rtypes and pdg.types.schedulers.prtractor; scheduler/export checks remain green. Source shadows stay separate from actual installed validation.

Delta four newly typed canonical new-target owners, zero existing-signature/property improvements, inherited or duplicate credit. Cumulative46unique typing corrections comprise42historical-matched owners plus4new-target owners; these cohorts are checked deterministically. Historical map remains80native-linked/86installed-linked across9,744rows; new-target installed proof covers4owners and native0 separately. All8,743matched historical rows are annotated,1,001historical identities remain unresolved, and zero known new-target annotation flags remain. The audit's23lexical flags produced22newtypingcredits since snapshot24; inherited Task notation gets zero. No full target/public completion claim. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 retain separate scope.

Next classify unresolved historical identities from the actual stack tip before choosing another usage-only task. Actual UI/Tractor prerequisites and earlier NetworkEditor native0/2 plus shell callback gate remain open. No merge.


### ApexNode inherited connection identities: mapping-only checkpoint

Two unresolved historical names, ApexNode.inputsWithIndices and outputsWithIndices, now resolve to the existing typed Node methods. One isolated build508 native child verified exact descriptor identity and defining class hou.Node, with actual MRO ApexNode/UniNode/Node, unchanged scene and normal12.65second exit. No instance was created and neither method was invoked. The unchanged installed458dbwheel already accepts their caller signatures, so no wheel rebuild/install or new installed usage proof was required.

Descriptor gates pass2/2 and the focused already-working installed caller1/1. Zero new typing, signature/property improvement, inherited, native usage or installed usage credit. The verifier accepts only the existing four reviewed CHOP aliases plus these two Apex aliases, requiring exact version, descriptor identity and defining class; malformed or mismatching records are rejected. Mapping evidence is separate from usage evidence.

Historical identity counts are now6,582exact/2,163alias/999unresolved;8,745matched rows annotated and999unknown across9,744identities. Historical usage rows remain80native/86installed; four new-target owners have separate installed evidence and zero native. Cumulative unique typing corrections remain46=42historical+4newtarget. Remaining999unknownidentities comprise866dunder names and133other names; missing declarations do not prove runtime absence. Continue classification and concrete owner corrections before another usage-only batch. Full target/publicusage denominator and earlier UI/Tractor/shellnativegates remain open. Historical build429 annotation9,588/9,744 and finite native5,447/9,744 retain separate scope; no merge.


### Explicit backing-module index coverage

The index followed public exports but omitted five shipped backing and forwarding roots: `_hwebserver`, `_haio`, `_houshfs`, `pdgutils` and `pdgjob`. Adding those roots resolves 138 historical identities through existing named imports, star exports and relative aliases. All 138 canonical owners were already annotated. This adds no typing, signature/property improvement, inherited or usage credit and exposes no new loose owners.

The saved-input test failed before the fix on `Request.body`. It now checks named and star exports, relative aliases, unresolved names and ambiguous exports. The six reviewed descriptor aliases remain separately guarded. This is source correspondence only; actual runtime presence, behavior and absence remain unproved. Shipped source and stubs did not change, so the existing installed wheel's byte/provider evidence is reused without another build, installation or native run.

Historical mapping now has 6,582 exact matches, 2,301 aliases and 861 unresolved identities: 8,883 annotated rows and 861 unknown rows across 9,744 identities. Historical usage evidence remains 80 native-linked and 86 installed-linked rows. Four new-target owners have separate installed evidence and no native credit. Cumulative typing corrections remain 46 unique owners: 42 historical and four new-target owners.

The remaining 861 unknown names include 819 special methods and 42 other names. Classify these before selecting usage-only work. Earlier UI, Tractor and shell callback gates remain open, as do the full target denominator and public usage goal. Historical build 429 totals retain their separate scope. No merge.


### Three restored PDG public exports

The SDK publicly imports mqGetError and mqCreateMessage through pdg.utils.mq, and mqSetLogLevel through pdg.types.houdini.hqueue. The shipped stubs omitted these bindings. Explicit same-name exports now reuse their existing typed pdgutils owners. Delta: three export repairs, zero newly typed unique owners, existing-signature improvements, property improvements or native usage credit.

The previous installed wheel rejected these names as missing. The source, actual SDK generation and installed candidate now pass all three export gates. The complete focused caller suite passes 48 positive callers and 99 exact diagnostics. SDK source comparisons introduce zero errors while retaining 46 MQ and 316 HQueue existing diagnostics; this does not establish whole-module consistency.

Reviewed wheel 2d112964fdbbab834bdabf0319eb039be235ae778bb597d463c181089556363f changes only the two PDG public stubs. Explicit uv offline/no-dependency installation used the existing isolated managed consumer with system packages disabled. All 2,165 stub-byte checks, 14 actual providers including hrecipes.rtypes and both PDG modules, scheduler checks and preserved caller regressions pass. Source shadows remain separate from installed validation; no native run or runtime function invocation is claimed.

Historical mapping now has 6,582 exact matches, 2,304 aliases and 858 unresolved identities across 9,744 rows; 8,886 rows are annotated. Native-linked rows remain 80, installed-linked rows increase to 89. Four new-target owners retain separate installed evidence. Cumulative newly typed credit remains 46 unique owners: 42 historical and 4 new-target. Zero known matched/new-target annotation flags remain; unresolved identities and the unknown full target/public denominator prevent a completion claim. Continue resolving owners before choosing usage-only work. UI, Tractor and shell callback gates remain unmet.


### Six inherited web and asynchronous owners

Actual build 22.0.508 descriptors confirm ASGIWebSocket.accept/close/send are defined by _hwebserver.PyWebSocket, AsyncioHandle.cancelled by _haio.PyAsyncioHandle, and AsyncioTimer.cancel/when by _haio.PyAsyncioTimer. All six descriptor-owner gates pass. The one two-core native child exited normally in 15.05 seconds with unchanged scene and protected source. It created no server, socket, timer or loop and invoked none of these methods.

The existing verifier now accepts exactly twelve reviewed CHOP, Apex and web/asynchronous aliases, requiring complete version-specific evidence, identical descriptors, actual defining class and existing canonical declarations. A saved-input test failed before the six-pair addition and passes afterward, including malformed and mismatched evidence checks. These are ownership mappings to already typed declarations: zero newly typed unique owners, existing-signature/property improvements, inherited credit or native/installed usage credit. Unchanged wheel byte/provider evidence is reused; no rebuild, installation or native regression repetition.

Historical mapping is now 6,582 exact matches, 2,310 aliases and 852 unresolved identities: 8,892 annotated rows across 9,744. Native-linked rows remain 80 and installed-linked rows 89; four new-target owners have separate installed proof. Cumulative typing corrections remain 46 unique owners, comprising 42 historical and four new-target owners. Zero known matched/new-target annotation flags remain. The unresolved cohort comprises 819 special methods and 33 other names; missing declarations do not prove absence. Inspect those owners before selecting usage-only work. UI, Tractor and shell callback gates and the unknown full target/public denominator remain open.


### Remaining-owner priority audit at PR110

A frozen set of 852 unresolved historical names was inspected with static traversal on actual build 22.0.508. All 852 were statically found. One two-core child exited normally in 13.20 seconds with unchanged scene and protected source. It created no instances, bound no descriptors, evaluated no annotations and invoked no target methods. Metadata presence and defining-owner observations are separate from signature or usage proof. No declarations or mapping rows changed and every typing/signature/property/inherited/native-usage/installed-usage delta is zero.

The cohort contains 18 methods of the explicitly omitted SwigPyIterator class, 18 candidates with existing package function declarations, 20 inherited standard-library owners, 22 non-class parents and 774 other names without indexed package function declarations. The last group includes callable-variable representation and special methods; it is not a count of 774 genuine typing gaps. Missing index entries do not prove missing contracts or runtime absence.

Prioritize the iterator's missing declarations: its 18 historical methods include nine ordinary methods, and source/static work needs no live UI or dependency. Next review existing-owner correspondence, including four FileSink methods and FeedbackBegin.topNode, before shared SWIG repr, inherited object contracts and enum serialization. Existing inherited signatures receive zero newly typed credit. An actual usable native iterator and behavioral calls remain separate prerequisites; its abstract constructor must not be called as a shortcut. Static lookup for the 22 non-class parents does not identify their class MRO owner.

No usage-only batch outranks these concrete source/static repairs. Live UI and external Tractor dependency remain unavailable, and the earlier shell callback timeout cause remains unproved, but none blocks independent annotation work. Historical counts remain 6,582 exact / 2,310 alias / 852 unresolved across 9,744 rows, with 8,892 annotated, 80 native-linked and 89 installed-linked. Four new-target owners retain separate installed proof. Cumulative typing remains 46 unique owners (42 historical plus four new-target); full target/public denominator remains unknown. Continue the iterator repair through normal review, without a scope approval gate or merge.


### Restore the public iterator class

The generator explicitly excluded SwigPyIterator despite all 18 historical wrapper methods existing on build 22.0.508. Removing only that exclusion restores the class; map and tuple exclusions remain. The canonical overlay gives conservative contracts: opaque values require narrowing, iterator pointer/reference results use SwigPyIterator without promising Python subclass preservation, and counts/distances follow wrapper signatures. All 16 referenced compiled functions had no documentation; subtraction therefore accepts opaque positional arguments and returns object, with no invented overloads or input/result behavior guarantee. The abstract constructor cannot be called; existing equality contracts and the standard thisown field receive zero credit.

The previous installed package reported that hou.SwigPyIterator was undefined. Source, focused actual generation and installed declaration gates now pass 18/18. The complete three-class SDK sample generated with production visibility settings matches the entire shipped iterator class AST; existing map filters remain. Equality parameter names retain x so merged source bodies keep their references. An earlier include-private experiment was superseded before delivery. This is focused generation, not whole-SDK consistency.

Source and actual installed suites pass 49 positive callers and 105 exact diagnostics. Reviewed local wheel d398bd33bd1239ef16edaa919fe048fb75fd1cd9dd0c3b2df9d9619a747783c4 changes only hou. Explicit uv offline/no-dependency installation preserved the isolated consumer, disabled system packages and distribution identities. All 2,165 byte checks, 14 actual providers including hrecipes.rtypes, scheduler/export checks and preserved regressions pass. No third-party dependency was installed. Native documentation/generation observations created no iterator instances and invoked no target methods; runtime invocation gates remain 0/18.

Delta: 15 newly typed unique canonical owners; three constructor/equality declarations restored with zero typing credit. Existing-signature/property improvements and native usage delta are zero. Historical mapping now has 6,600 exact matches, 2,310 aliases and 834 unresolved identities across 9,744 rows: 8,910 annotated, 80 native-linked and 107 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 61 unique owners, comprising 57 historical and four new-target owners. Earlier audit input hashes retain historical scope; its old generator exclusion is not a claim about this tip.

Continue existing-owner correspondence and special-method annotation work before usage-only selection. A usable iterator and actual operation behavior remain unproved. UI, Tractor and shell callback gates and the unknown full target/public denominator remain open; no merge.


### Public PDG enum exports and existing method owners

The SDK exports PDGNetLogLevel through pdg.types.houdini.hqueue and PDGNetMessageType through pdg.utils.mq, but their module stubs omitted both class bindings. Explicit same-name exports restore those caller paths and let the ordinary import resolver identify twelve already typed constructor/equality/hash/index/int/inequality methods. No enum-specific verifier exceptions were added.

Six other historical names now resolve to existing owners: four FileSink methods, AsyncioTimer.__init__ and FeedbackBegin.__setitem__. The existing verifier accepts only eighteen reviewed pairs in total. These six records derive the frozen audit's actual MRO defining class and value-is-vars(owner)[name] observations, with original input/result/receipt provenance. This reuses defining-owner proof, not a new canonical-descriptor comparison. They receive no installed or native usage credit.

Source and actual SDK generation export gates pass 2/2 with zero introduced diagnostics; 46 MQ and 316 HQueue existing errors remain, so no whole-module consistency is claimed. Actual previous installed callers failed on the missing classes. The new source and installed suite passes 50 positive callers and 108 exact diagnostics, exercising all twelve credited enum method signatures and rejecting invalid constructors and mixed enum assignments. Reviewed local wheel b4ee9243bca23f502ecd3ec2f6c61de19355b7f21ead6eff51ff09533c6f4d41 changes only the two PDG stubs. Explicit offline/no-dependency uv installation preserves the existing isolated consumer, disabled system packages and identities. All 2,165 stub-byte checks, 14 actual providers, scheduler/export checks and preserved regressions pass. No native run or third-party installation was repeated.

Delta: two class exports and eighteen ownership resolutions, zero newly typed unique owners, existing-signature/property improvements, inherited or native usage credit. Twelve enum rows gain installed-static evidence; the six mapping-only rows gain none. Historical mapping is now 6,600 exact / 2,328 alias / 816 unresolved across 9,744 rows, with 8,928 annotated, 80 native-linked and 119 installed-linked. Four new-target owners have separate installed proof. Cumulative typing remains 61 unique owners: 57 historical and four new-target.

Eight enum repr/string/state methods remain unresolved. Continue inspecting callable-variable representation and special-method gaps before selecting usage-only work. Iterator runtime calls remain 0/18; UI, Tractor and shell callback gates and the unknown full target/public denominator remain open. No merge.


### Conservative PDG enum state contracts

Eight methods on the two exported PDG enums now have explicit declarations. Representation and string methods retain str; state getters retain object. The two missing setters accept a positional object and return None. The existing compiled-overlay declaration mechanism restores these methods; saved compiled-baseline generation checks preserve all prior declarations, with no fresh whole-SDK generation claim.

One bounded Hython run on two newly constructed zero-valued enums passed 8/8 method gates. Both getters returned integer zero, which does not justify narrowing every state result to int. Setters accepted None, text and an empty tuple as well as their exact state. Owned values were restored afterward; public constant bindings/values, scene and protected source were preserved. This does not prove rejection, absence of intermediate mutation, keyword behavior, every enum value or general serialization semantics.

Actual previous installed callers reproduced the missing setters. Source and actual installed suites pass 51 positive caller files and 112 exact diagnostics. Sole medium review cleared wheel 0f83d2b6479f8af528dc4309c9d19225efafe065f119a2b15210249e64b49b6a, changing only the enum backing stub. Explicit offline/no-dependency uv installation preserved the isolated consumer, disabled system packages and identities. All 2,165 byte checks, 14 actual providers including hrecipes.rtypes, export/scheduler checks and preserved regressions pass.

Delta: two newly typed unique setter owners; six inherited representation/getter declarations receive zero new typing credit. Existing-signature/property improvement delta is zero. Source/native/installed method gates are each 8/8, with evidence limits above. Historical mapping is 6,600 exact / 2,336 alias / 808 unresolved across 9,744 rows, with 8,936 annotated, 88 native-linked and 127 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 63 unique owners: 59 historical and four new-target.

Next inspect seven source-visible hou state wrappers before usage-only work. The remaining 808 identities include inherited and external methods and index representation limits, so they are not 808 proven missing annotations. Iterator runtime calls remain 0/18; UI, Tractor and shell callback gates and the unknown full target/public denominator remain open. No merge.


### Geometry value state method contracts

Seven geometry value classes now expose fourteen state methods through existing canonical declaration overlays: AttribDataId, Matrix2/3/4 and Vector2/3/4. State getters return a pair of integers for AttribDataId and tuples of floats for matrices/vectors. Setters retain their Python state keyword, accept integer or float sequences through existing conventions and return None. The existing float-sequence generator pass retains vector-compatible inputs. Saved-baseline generation checks preserve all prior declarations; no fresh whole-SDK generation is claimed.

The first bounded native child passed eight calls for the invalid attribute-ID placeholder and three identity matrices, but its vector checks failed before state calls because the harness used a nonexistent asTuple method. That incomplete result remains intact. A reviewed vector-only follow-up used the SDK-documented sequence interface and passed six further calls without repeating the successful four classes. Distinct native method gates pass 14/14; original tuple and same-numeric-list setter inputs pass 7/7. State and independent validity/component readbacks pass before cleanup; exact original-state restoration, scene and protected source preservation are recorded independently.

These are same-initialized-object observations, not uninitialized reconstruction or universal serialization proof. Attribute IDs have meaning only within one session. The observed ID was an invalid placeholder; valid geometry IDs remain untested. Arbitrary lengths, malformed payloads, every numeric value and full float-sequence protocol runtime coverage are unproved.

Actual previous installed callers reproduced seven missing setters and opaque inherited getter contracts. Source and actual installed suites pass 52 positive caller files and 121 exact diagnostics. Sole medium review cleared wheel bf2a202b129aa7f79134bf825f7d7bb30dad9444f728be2e0e40c6f49796497a, changing only the hou stub. Explicit offline/no-dependency uv installation preserves the isolated consumer, disabled system packages and identities. All 2,165 byte checks, 14 actual providers including hrecipes.rtypes, export/scheduler checks and preserved regressions pass.

Delta: seven newly typed unique setter owners and seven existing getter signature improvements; inherited getters receive zero newly typed credit and property delta is zero. Source/native/installed method gates each pass 14/14, with the finite limits above. Historical mapping is 6,614 exact / 2,336 alias / 794 unresolved across 9,744 rows, with 8,950 annotated, 102 native-linked and 141 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 70 unique owners: 66 historical and four new-target.

Next inspect the 63 remaining canonical PDG enum setter owners before usage-only work. Unresolved identities include inherited/external methods and index limits, not 794 proven annotation defects. Iterator runtime 0/18, UI, Tractor, shell callback and unknown full target/public denominator remain open. No merge.


### Remaining PDG enum state contracts

Sixty-three existing public PDG enum classes now have explicit representation, string, getter and setter declarations through the canonical compiled overlay. Getters retain object; setters take a positional object and return None. The 189 representation/getter contracts were already inherited and receive zero new typing or signature-improvement credit. The 63 missing canonical setters receive unique typing credit. No property credit.

The first native preflight stopped before all target calls because it wrongly equated 334 stub-representable names with a complete runtime inventory. Its exact input and zero-call failed result remain intact. Saved runtime metadata showed 336 bindings: the known names plus two keyword names None on regenerateReason and result. The corrected child requires every known name, protects every actual constant and checks snapshot/flatten consistency instead of substituting another fixed count. Read-only saved-input checks reject a missing known name and allow extra bindings to remain protected. This is a local preflight repair, not proof that future harness errors are prevented.

The corrected bounded child passed 252/252 distinct method gates on one newly constructed value per class, with exact-type and no-constant-alias guards. All 189 None/text/empty-tuple alternatives were accepted and followed by restoration checks. All 336 constant bindings/values, scene and protected source were preserved. Getter integer observations do not justify narrowing every state to int. Keyword rejection, absence of intermediate mutation, uninitialized reconstruction, every value and universal serialization remain unproved. Saved-baseline generation checks exercise the actual compiled-overlay entry point, compare its new method contracts with the targeted shipped merge and preserve all previous declarations; unrelated native postpasses and whole-SDK generation were not repeated.

Actual previous installed callers reproduced all 63 missing setters. Source and actual installed suites pass 53 positive caller files and 247 exact diagnostics. Sole medium review cleared wheel 2a39ed82ebf9ade94d95ebd7fa20e4499f10ad0c0ecbf06705768eab04d2f465, changing only the canonical PDG stub. Explicit offline/no-dependency uv installation preserves the isolated consumer, disabled system packages and identities. All 2,165 byte checks, 14 actual providers including hrecipes.rtypes, export/scheduler checks and preserved regressions pass.

Delta: 63 newly typed unique setter owners; zero inherited, existing-signature or property credit. Source/native/installed method gates each pass 252/252, with the finite limits above. Historical mapping is 6,614 exact / 2,588 alias / 542 unresolved across 9,744 rows, with 9,202 annotated, 354 native-linked and 393 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 133 unique owners: 129 historical and four new-target.

Next inspect three remaining web enum setter owners before usage-only work. Most unresolved entries are inherited/external contracts and index limits; 542 is not a proven annotation-defect count. Iterator runtime 0/18, UI, Tractor, shell callback and unknown full target/public denominator remain open. No merge.


### Web enum state setter contracts

Three public web enum classes, HTTPStatus, webServerSeverity and webServerVerbosity, now have twelve explicit representation/string/state declarations through their existing canonical compiled overlay. Getters retain object and setters accept positional object and return None. Only three previously missing setter owners earn typing credit; nine inherited contracts earn zero new typing, existing-signature or property credit.

The reviewed bounded child passed 12/12 method gates on one fresh exact-type nonconstant value per class. Nine alternative None/text/empty-tuple inputs were accepted and followed by restoration. Every actual constant binding and integer value, the scene and protected source were preserved. Known-name subset coverage avoids equating static names with full runtime inventory. This does not establish all enum values, general serialization, keyword rejection, absence of intermediate mutation or reconstruction from uninitialized values. Saved compiled-baseline checks exercised the existing overlay entry point and preserved prior declarations; no unrelated postpasses or whole-SDK generation repeat.

Previous actual installed callers reproduced all three missing setters. Source and actual installed suites pass 54 positive caller files and 253 exact diagnostics. Sole medium review cleared wheel 8092ea5267a1f9c962dfaceeb7174564fb3b5a69b2634a3d166c0b32b64c5584, changing only the canonical web binding stub. Explicit offline/no-dependency uv installation preserved consumer identities, disabled system packages, 2,165 stub/marker file byte comparisons, all 14 actual providers including hrecipes.rtypes, exports and preserved regressions.

Delta: three newly typed unique setters, zero inherited/signature/property credit. Source/native/installed method contracts pass 12/12; alternative restoration 9/9. Historical mapping is 6,614 exact / 2,600 alias / 530 unresolved across 9,744 rows, with 9,214 annotated, 366 native-linked and 405 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 136 unique owners: 132 historical and four new-target.

The original 19 matched and four new-target annotation gaps have been corrected through the intervening deliveries; their runtime evidence limits remain distinct. Before usage-only work, repair the socket getter's existing NoReturn annotation lost by source generation. Inspection of 1,756 staged source files found that a broad representation restoration would affect 219 methods and is unnecessary; the narrowed state-getter rule would recover only that existing getter. It earns zero newly typed credit and one existing-signature precision improvement if delivered. The 530 unresolved identities include inherited/external/index limits rather than 530 proven annotation defects. Iterator runtime 0/18, UI, Tractor, shell callback and unknown full public denominator remain open. No merge.


### Preserve socket serialization rejection

The SDK-owned haio.TransportSocket getter already had a NoReturn source annotation, but stubgen's special-method filter omitted it. Generated stubs now retain that annotation instead of inheriting object. This earns zero newly typed owners and one existing-signature precision improvement; representation remains inherited.

A narrow state-getter restoration pass uses the existing declaration merger and import collector. It preserves existing methods/variables, respects the source's final binding and rejects untyped, direct nested Any/Incomplete, quoted C++ or executable-call annotations and nonstandard/decorated getters. An existing merger edge case with inline empty classes now expands their suite only when adding declarations, preserving contents/comments. Seven deterministic test groups pass after a recorded failing baseline. The pass does not prove every future alias annotation free of loose types.

Fresh haio source stubgen with --no-import and actual package_stubs baseline/changed runs recover exactly the getter and preserve all other declarations. A replay across 1,755 existing stub files from 1,756 staged source files recovers only this getter. Restoring all typed representation methods would affect 219 unrelated declarations and is outside this repair. The first package pass lacked the scoped HFS input; it stopped before delivery and resumed from saved stubgen output with that input set. No native repeat.

One bounded native getter observation produced exact TypeError. Its owned unconnected socket descriptor stayed owned until independent close, and scene/protected source were preserved. No bind/connect/listen, web server, UI or pickle. The SDK source proves unconditional rejection; the child is finite usage evidence. Source/native/installed getter gates each pass 1/1; generator tests 7/7.

The previous actual installed candidate reproduced object-versus-Never errors. Source and actual installed suites pass 55 positive caller files and 255 exact diagnostics. Sole medium review cleared wheel f6441afb43a8ec9739ae60ca8fba136185c212125ae9bdef4f9f4a5037dabab5, changing only the socket getter's canonical stub. Explicit offline/no-dependency uv installation preserved isolation, disabled system packages, distribution identities, 2,165 stub/marker file byte comparisons, 14 actual providers including hrecipes.rtypes, exports and preserved regressions.

Delta: zero newly typed owners, one existing-signature improvement, no property or duplicate inherited credit. Historical mapping is 6,614 exact / 2,601 alias / 529 unresolved across 9,744 rows, with 9,215 annotated, 367 native-linked and 406 installed-linked. Four new-target owners have separate installed proof. Cumulative typing stays 136 unique owners: 132 historical and four new-target.

Next inspect the thirty generated NamedTuple record contracts and remaining inherited/external cases before selecting usage-only work. Their unresolved identities are not by themselves annotation defects. The original 19 matched/four new-target gaps are corrected with their runtime limits retained. Iterator runtime 0/18, UI, Tractor, shell callback and unknown full public denominator remain open. No merge.


### PDG event record reconstruction arguments

Thirty event records exposed through pdg.job.callbackserver now declare __getnewargs__ as the exact tuple of their existing field types in field order. These are real methods on the canonical pdgjob.pdgmq classes, previously missing for installed callers. They earn thirty newly typed unique getter owners. Sixty checker-generated constructor/replacement contracts were already typed and receive zero new typing credit. No existing-signature or property credit.

The existing source packaging boundary adds these methods only for pdgjob.pdgmq; forty-one other NamedTuple classes remain unchanged. Runtime-staged NamedTuple source is unchanged. Mypy prohibits the declaration but does not generate it: thirty line-specific misc ignores apply only to generated getters. Direct baseline/candidate stub checks retain the same two preexisting callback server override errors. Removing those thirty ignores produces exactly thirty NamedTuple prohibitions. Four deterministic test groups cover field order, aliases, preserved members, exclusions and idempotence after a recorded failing baseline. Fresh source stubgen plus actual package_stubs baseline/changed passes preserve all prior declarations.

One reviewed bounded child passed 30/30 getter gates. Distinct per-position values make swapped fields detectable; every tuple preserves field order, field identities and mutable contents. Constructors are setup rather than native call credit. No callback server, job execution, network, UI or pickle. This finite exercise does not prove every producer or serialization round-trip. Existing field names/types are preserved, including storage positions whose names differ from callback argument names.

The previous installed candidate reproduced all thirty missing getters while all sixty constructor/replacement contracts passed. Source and actual installed suites pass 56 positive caller files and 285 exact diagnostics, including all thirty getters and retained contracts. Sole medium review cleared wheel e2b2040f4b2dc58469c527f8be1f1ff06a94d3057989f404542e65cc03f5e395, changing only pdgjob-stubs/pdgmq.pyi. Explicit offline/no-dependency uv installation preserved isolation, disabled system packages and identities. All 2,165 stub/marker file byte comparisons, 16 actual providers including both public callbackserver and canonical pdgmq routes plus hrecipes.rtypes, exports and preserved regressions pass. Existing provider checks remain intact.

Source/native/installed getters each pass 30/30; retained constructor/replacement static contracts 60/60; generator tests 4/4. Delta: thirty newly typed getter owners, zero inherited or duplicate credit. Historical mapping is 6,614 exact / 2,631 alias / 499 unresolved across 9,744 rows, with 9,245 annotated, 397 native-linked and 436 installed-linked. Four new-target owners have separate installed proof. Cumulative typing is 166 unique owners: 162 historical and four new-target. Earlier socket generation proof stays pinned to its delivered revision as the generator advances; it is not relabeled proof of this revision.

The remaining 499 identities include 369 representation, 46 string, 33 constructor, 30 replacement and 21 other entries. The sixty NamedTuple constructor/replacement entries already type-check despite this declaration-only index not synthesizing their methods. Remaining external/inherited entries need classification rather than automatic annotation credit. The original 19 matched/four new-target gaps are corrected; iterator runtime 0/18, UI, Tractor, shell callback and unknown full public denominator remain open. Inspect those remaining owners and refresh the safe headless runtime inventory before choosing usage-only work. No merge.

### Remaining annotation priority after PR128

The 499 unresolved historical identities are index misses rather than 499 demonstrated annotation defects. Frozen actual-owner metadata and the unchanged installed candidate resolve all 499 attributes after explicit imports of the nested PDG modules. The initial fixture omitted those imports and produced 93 module-attribute errors; both results are preserved. This is attribute typing inspection, not installed API-call validation.

The cohort contains 415 representation methods with str returns, 60 already typed checker-generated record constructors/replacement methods, three filesystem allocation methods with inherited exact class returns, 19 inherited asyncio methods, one inherited object attribute lookup, and FeedbackBegin.topNode represented as a typed Callable variable. Allocation was never invoked; constructor argument behavior is unproved. Inherited object lookup returns Any and asyncio contracts may contain broad or unspecified returns. Those external contracts are not silently rewritten. All inherited/generated signatures earn zero new typing credit. The per-identity audit is in ../tests/integration/remaining-typing-priority-evidence.json.

No usage-only batch was selected. Next review bounded static loaded-surface ownership discovery for omitted annotations, because the full public target denominator remains unknown. Direct reuse of the old capture was rejected: its exception handlers can swallow timeouts, discovery can evaluate attributes, and foreign/alias classes can enlarge recursion. A later capture needs static access, provider limits, shared class deduplication, timeout propagation and partial output. Inventory alone earns no typing or call evidence.

Actual UI still limits NetworkEditor native 0/2 and Qt native 0/3; Tractor limits TaskSpooler native 0/1. Iterator runtime remains 0/18 until a usable owned iterator exists. The previous shell callback timeout needs a distinct diagnosis before another native attempt. These do not block safe annotation discovery. The original 19 matched and four new-target annotation flags are corrected. This audit changes zero annotations, existing signatures, properties or usage counts: 166 cumulative unique typed owners (162 historical plus four new-target), 397 native-linked and 436 installed-linked historical rows, four separately installed new-target owners; 6,614 exact / 2,631 alias / 499 unresolved across 9,744 historical identities. No full-public completion claim or merge.

### Loaded public owner discovery before usage-only work

One reviewed dictionary-only metadata child finished in 12.93 seconds with unchanged scene and protected source. It inspected 59 loaded owned namespaces and 817 classes, recording 44,211 stored bindings. It evaluated no API getters, discovery hooks, signatures, defaults or representations and called no target methods. CPython fixed metadata access bypasses custom metaclasses. Three adversarial fixture groups cover dynamic discovery/descriptors, malicious __class__, aliases/foreign recursion and partial resource stops. The __class__ test failed before the type-MRO identity repair and passed afterward, before the native run.

The existing declaration adapter compared 33,266 public callable exposures: 8,819 resolve to existing typed declarations and 24,447 remain index misses; none resolve to a declaration flagged untyped by the existing rule. These are exposures with inherited/alias/index limits, not unique public APIs or a full denominator. Properties stay separate. Lazy/singleton/UI namespaces, foreign providers, custom unbound descriptors and class aliases not re-expanded remain evidence limits. Full target runtime_enumerated stays false. The portable summary and candidate identities are in ../tests/integration/static-loaded-surface-evidence.json; raw metadata stays external with its hash.

Installed attribute inspection of all 642 declared SDK-owned index-miss candidates confirms str returns for all 571 repr/str methods. The cohort also contains 60 already typed record constructors/replacements, three inherited filesystem allocation returns, three already typed exception methods hidden by local-class-alias qualification, and one typed Callable variable. Four public scheduler helper bindings are concrete omitted exports: hqueue.mqGetError, local.mqGetError, tbdeadline.mqGetError and tbdeadline.mqCreateMessage. They share two existing typed canonical functions, so restoring their public routes earns zero newly typed unique owners. The 642-expression inspection reveals Any for those four routes without diagnostics when scheduler modules are not explicitly imported. A separate exact-call fixture with explicit module imports reproduces four missing attributes and four consequent type assertion failures against the unchanged installed candidate. A zero checker exit alone would conceal this gap. Restore these exports through the existing overlay reexport mechanism and repair local alias qualification before usage-only work.

Metadata execution passes 1/1 with resource caps unhit; this supplies zero annotation/signature/property/native-call/installed-call credit. Historical counts remain 6,614 exact / 2,631 alias / 499 unresolved across 9,744 identities; 166 cumulative typed owners, 397 native-linked and 436 installed-linked historical rows, plus four separately installed new-target owners. UI, Tractor, iterator runtime 0/18 and the earlier shell callback limits remain open. No installation, new dependency or merge.

### Scheduler helper exports and local alias correspondence

Four real public scheduler helper routes are restored through existing same-name overlay reexports: hqueue.mqGetError, local.mqGetError, tbdeadline.mqGetError and tbdeadline.mqCreateMessage. They share two existing typed canonical functions, so new unique typing, signature/property improvements and native call-usage delta are all zero. Actual metadata identity evidence is reused; no scheduler, job, helper or network behavior was invoked.

The previous installed candidate reproduced four missing attributes and four type assertion failures with explicit scheduler imports. Fresh SDK overlay/stub generation preserves all four routes; comparison introduces no source-consumer diagnostics and retains 597 existing diagnostics across those three sources. Source and actual installed checks pass 57 positive caller files and 289 exact diagnostics. Reviewed wheel 83ec373ff582a0c86fa5db1c253e88228e7738ce112a2ee031eadd6954d13666 changes only the three scheduler stubs; 2,165 file byte comparisons and 18 actual providers, including both scheduler modules and all preserved providers, pass. Explicit offline/no-dependency uv installation preserved interpreter/distribution identities, isolation and disabled system packages. Source shadows are separate from installed proof.

The declaration adapter now qualifies a bare local class/function assignment against its module, retaining existing explicit import aliases and leaving unknown/external names unchanged. A saved-input test failed before the fix and passes afterward with forward declaration, import, external-name, unknown-name and cycle cases. Actual InvalidNodeName=OperationFailed methods already had types. Thirteen previously empty exposure correspondences now point to already mapped owners: three exception alias entries, four restored exports and six preexisting supported web/asyncio routes. The six web/asyncio entries already resolved before this adapter fix; this is map reconciliation rather than extra new behavior.

Source/installed export routes pass 4/4; historical mapping remains 6,614 exact / 2,631 alias / 499 unresolved across 9,744 identities, with 397 native-linked and 436 installed-linked historical rows plus four separately installed new-target owners. Cumulative new typing remains 166 unique owners (162 historical plus four new-target); inherited/duplicate credit stays zero. The 499 unresolved historical attributes and all 571 representation candidates have installed typing inspection, not call-usage proof. Full target denominator, singleton/lazy/UI discovery and UI/Tractor/iterator runtime 0/18/shell callback limits remain open. Continue safe public annotation discovery before another usage-only selection; no merge.

### Geometry attribute handles and lookup results

Seventeen existing typed methods now have focused native and installed evidence: four geometry attribute finders, four attribute-list methods and nine attribute metadata getters. This usage task follows the annotation priority audit: all 499 historical unknown attributes and all 571 representation candidates have installed typing inspection, and the four concrete missing exports were repaired first. No remaining demonstrated, unblocked annotation defect was found in those inspected cohorts. That supports testing safe existing contracts; it does not establish complete public annotations or discovery. Inherited and generated signatures receive zero typing credit.

One reviewed two-core child completed 17/17 unique owner gates in 14.94 seconds, preserving the scene, graph contexts and protected source. It used one owned in-memory geometry with point integer, primitive float, vertex three-float normal, global empty-string and point integer-array attributes. Finders checked present handles by equality, name and owner, and missing names as None. Attribute lists checked owned subsets without assuming a fixed SDK attribute count. Getter checks cover result kinds, finite scalar/vector/string defaults, sizes and scalar/array/normal flags. Qualifiers and string tables are recorded without invented fixed contents; array defaults remain untested. Setup creation calls earn no extra credit.

The unchanged reviewed wheel required no rebuild or installation. Actual installed checks pass 58 positive caller files and 306 exact diagnostics, including all 17 new contracts and preserved regressions, 18 actual providers and 2,165 file byte comparisons. Source shadows supply no installed credit. Native and installed owner gates both pass 17/17; new unique typing, existing-signature/property improvements and inherited/setup credit are zero.

Historical mapping remains 6,614 exact / 2,631 alias / 499 unresolved across 9,744 identities. Linked native evidence increases from 397 to 414 rows and installed evidence from 436 to 453 rows; four new-target owners retain separate installed proof. Cumulative new typing stays 166 unique owners (162 historical plus four new-target). The full public target denominator remains unknown; loaded dictionary inventory excludes lazy/singleton/UI surfaces. UI, Tractor, usable iterator runtime 0/18 and earlier shell callback limitations remain distinct. Continue bounded public gaps through review; no merge.

### Point and primitive group membership

Thirty-two existing typed methods now have focused usage evidence: six geometry group creation, lookup and listing methods, plus thirteen methods on each point and primitive group. New unique typing, existing-signature and property improvements, inherited signatures and setup credit are all zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired the four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts. Safe group checks therefore proceed while discovery and separate runtime prerequisites remain open.

One reviewed two-core native child completed 32/32 unique owner gates in 14.37 seconds on one owned in-memory geometry, preserving scene, graph contexts and protected source. Ordered main groups and unordered donors cover single-element, sequence and group add/remove inputs with independent membership readbacks and unchanged donors. Checks cover present/missing lookup, owned listing subsets, optional geometry ownership, names, tuple/iterator items, counts, valid selected/unselected membership, nonempty clear and destruction. Destroyed handles are never reused. Group options, DataId and out-of-range behavior remain outside this evidence.

The unchanged reviewed wheel required no build or installation. Actual installed validation passes 59 positive caller files, 338 exact invalid-call diagnostics, 18 actual providers and 2,165 wheel/file byte comparisons, including preserved regressions. Both native and installed owner gates pass 32/32; source shadows provide no installed credit.

Historical correspondence remains 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence increases from 414 to 446 rows, and installed evidence from 453 to 485 rows. Four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). The full public target denominator is still unknown; loaded dictionary inspection excludes lazy, singleton and UI surfaces. UI, Tractor, usable iterator runtime 0/18 and shell callback limitations remain visible. Continue reviewed public gaps autonomously; no merge.

### Point, vertex and edge adjacency

Fourteen existing typed owners now have focused usage evidence: three point methods, six vertex methods and five edge methods. Newly typed public functions or methods, existing-signature/property improvements, inherited signatures and setup credit are all zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts. This bounded priority judgment supports safe adjacency checks while full discovery and separate runtime prerequisites remain open.

One reviewed two-core native child completed 14/14 unique owner gates in 13.66 seconds, preserving scene, graph contexts and protected source. One owned geometry contains two triangles sharing an edge and an isolated point. Point adjacency is checked against explicit input topology, including empty isolated adjacency. Vertex owners, point references and local numbering match the setup; linear numbers are unique and contiguous without assuming primitive order. Shared and boundary edges check endpoint sets, geometry readbacks, either identifier orientation, coordinate-derived lengths with 1e-6 relative/absolute tolerance and attached primitive sets. Geometry object identity and equality are not assumed. Owned elements remain unchanged. An earlier native attempt passed nine owners before an unsupported 1e-12 length comparison failed without retaining the exact value. That partial result remains recorded; the repaired fixture records each value and checks lengths with 1e-6 relative and absolute tolerance. No unchanged installed check or installation was repeated.

The unchanged reviewed wheel requires no rebuild or installation. Actual installed checks pass 60 positive caller files and 352 exact invalid-call diagnostics, with 18 actual providers, 2,165 file-byte comparisons and preserved regressions. Native and installed owner gates both pass 14/14. Source shadows earn no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence rises from 446 to 460 rows and installed evidence from 485 to 499 rows. Four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). These counts do not establish the full public target denominator. Loaded inventory excludes lazy, singleton and UI surfaces; UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain distinct. Continue reviewed public gaps autonomously; no merge.

### Bounding rectangle calculations and mutations

Seventeen existing typed BoundingRect owners now have focused usage evidence: the constructor and sixteen methods. Four constructor forms count once, and overloaded methods each count once. Newly typed public functions/methods, existing-signature/property improvements, inherited signatures and extra setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports before usage-only work. No demonstrated unblocked annotation defect remains in those inspected cohorts; this bounded judgment supports safe value-object tests without assuming full annotation completeness.

One reviewed two-core native child passed 17/17 unique owner gates in 12.56 seconds, preserving scene, graph contexts and protected source. Owned rectangles check four constructor forms and copy independence; corners, size and center; valid/invalid states; set, translation, scaling, expansion, enlargement and intersection readbacks. Invalid examples remain isolated, and malformed setTo raises InvalidSize without relying on its post-exception state. Containment tests points and rectangles; intersections test rectangles, lines and triangles with positive and negative cases. Closest points clamp to explicit bounds; disjoint and directed offsets use finite SDK examples. Vector results use 1e-6 relative and absolute tolerance. Touching-boundary overlap semantics remain unasserted.

Actual installed checks pass 61 positive caller files, 369 exact invalid-call diagnostics, 18 actual providers and 2,165 file-byte comparisons, including preserved regressions. Both native and installed owner gates pass 17/17. The unchanged reviewed wheel requires no build or installation; source shadows provide no installed credit.

Historical correspondence remains 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence increases from 460 to 477 rows and installed evidence from 499 to 516 rows; four new-target owners retain separate installed proof. Cumulative newly typed owners stay 166 (162 historical plus four new-target). The full public target denominator is still unknown. Loaded inventory excludes lazy, singleton and UI surfaces, and UI, Tractor, usable iterator runtime 0/18 and shell callback limitations remain separate. Continue reviewed public gaps autonomously; no merge.

### Math value comparisons and hash results

Thirty existing typed owners now have focused usage evidence: equality, inequality and hashing on Vector2, Vector3, Vector4, Matrix2, Matrix3, Matrix4, Quaternion, BoundingBox, BoundingRect and Color. Newly typed public functions/methods, existing-signature/property improvements, inherited signatures and setup credit are all zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; that bounded judgment supports safe value tests while discovery and runtime prerequisites remain open.

One reviewed two-core native child passed 30/30 unique owner gates in 12.74 seconds, preserving scene, graph contexts and protected source. Independent finite equal and different inputs have component readbacks before and after calls. Direct comparison methods and ordinary operators return exact booleans matching the same-kind values. Direct and builtin hashes return integers and repeat on unchanged values. This does not establish equal-object hash consistency, fixed hash values, mutable dictionary-key safety, cross-type comparisons, non-finite behavior or quaternion rotation equivalence. Per-owner failures would be recorded without hiding later owners, while a separate global deadline remains effective.

Actual installed checks pass 62 positive caller files, 399 exact invalid-call diagnostics, 18 providers and 2,165 file-byte comparisons, retaining preserved regressions. Both native and installed owner gates pass 30/30. The unchanged reviewed wheel requires no build or installation, and source shadows provide no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence increases from 477 to 507 rows and installed evidence from 516 to 546 rows; four new-target owners retain separate installed proof. Cumulative newly typed owners stay 166 (162 historical plus four new-target). These counts do not establish a full target denominator. Loaded inventory excludes lazy, singleton and UI surfaces; UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Point and vertex attribute reads and writes

Twenty existing typed owners now have focused usage evidence: ten attribute read/write methods each on Point and Vertex. Newly typed public functions/methods, existing-signature/property improvements, inherited signatures and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; this bounded judgment supports safe geometry tests while full discovery and runtime prerequisites remain open.

One reviewed two-core native child passed 20/20 unique owner gates in 13.65 seconds, preserving topology, scene, graph contexts and protected source. One owned triangle provides selected point/vertex elements and unselected controls. Seven attributes per owner cover scalar float, integer, string and dictionary values plus variable float, integer and string arrays. Two distinct assignment passes use names then Attrib handles, with independent generic and specialized readbacks; controls are snapshotted after setup and stay unchanged. Eight specialized getters and the generic getter check exact finite types, shapes and contents through both identifiers, plus missing-name OperationFailed. Dictionary-list evidence is a scalar dictionary's singleton tuple; dictionary arrays and the full nested option repertoire remain untested. Recursive checks prove only the supplied payloads.

Actual installed checks pass 63 positive caller files, 419 exact invalid-call diagnostics, 18 actual providers and 2,165 file-byte comparisons, retaining preserved regressions. Native and installed owner gates both pass 20/20. The unchanged reviewed wheel requires no build or installation; source shadows provide no installed credit.

Historical correspondence remains 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence rises from 507 to 527 rows and installed evidence from 546 to 566 rows; four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). The full public target denominator remains unknown. Loaded inventory excludes lazy, singleton and UI surfaces; UI, Tractor, usable iterator runtime 0/18 and shell callback limitations remain separate. Continue reviewed public gaps autonomously; no merge.

### Geometry counts, lookups and nearest results

Twenty-two existing typed Geometry query owners now have focused usage evidence. Newly typed public functions/methods, existing-signature/property improvements, inherited signatures and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; safe geometry checks proceed while full discovery and separate runtime prerequisites remain open.

One reviewed two-core native child passed 22/22 unique owner gates in 12.68 seconds, preserving topology, scene, graph contexts and protected source. One owned triangle, an isolated point inside its bounds and a separate empty geometry cover counts, owner enum, writable/valid state, optional element lookups, primitive tuples/iterators and polygon/volume selectors. Bounds use explicit blank and selected patterns with independent expectations and 1e-6 relative/absolute tolerance. The single-primitive pattern proves acceptance of pattern 0, not exclusion of another primitive. Empty numeric bounds and transformed bounds remain untested.

Nearest queries check a unique nearest point, an unordered nearest-two set, selected point patterns, radius-filtered emptiness and empty geometry. All four nearestPoints result types and contents are recorded before assertions. Empty geometry returns an empty tuple in this build, supporting the existing tuple annotation despite SDK prose claiming None. No signature change is justified by that prose alone. Present and isolated-pair missing edges are checked. These are finite samples, not all spatial-query branches or pattern syntax.

Actual installed checks pass 64 positive caller files, 441 exact invalid-call diagnostics, 18 actual providers and 2,165 file-byte comparisons, retaining preserved regressions. Native and installed owner gates both pass 22/22. The unchanged reviewed wheel requires no build or installation, and source shadows earn no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence increases from 527 to 549 rows and installed evidence from 566 to 588 rows; four new-target owners retain separate installed proof. Cumulative newly typed owners stay 166 (162 historical plus four new-target). The full public target denominator remains unknown. Loaded inventory excludes lazy, singleton and UI surfaces; UI, Tractor, usable iterator runtime 0/18 and shell callback limitations remain separate. Continue reviewed public gaps autonomously; no merge.

### PDG value and attribute pattern results

Eighteen existing typed PDG pattern methods now have native and installed usage evidence, with three already typed ValuePattern properties checked separately. Newly typed public functions/methods, existing-signature/property improvements, inherited and setup credit are zero. Property usage does not inflate method or new-target row counts. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, and repaired four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; safe parsing checks proceed while full discovery and separate runtime prerequisites remain open.

One reviewed two-core native child passed 18/18 method gates and 3/3 property gates in 12.48 seconds, preserving owned patterns, scene, graph contexts and protected source. Finite literal patterns cover numeric ranges, exclusive/inclusive endpoints, explicit steps, comma delimiters, word literals, matched/missing ranges and typed per-component arrays/maps. Numeric-string membership records its boolean result without claiming numeric coercion. No general parser language or malformed-syntax guarantee is established.

Attribute patterns cover wildcard/plain terms, explicit Both matching, relaxed strict mode, delimiters, optional components, multi results and plain-term retention, valid/invalid names and sanitization. Sanitization checks a valid string rather than a fixed replacement spelling. Dictionary ordering is not assumed. The preserved first run passed 5/18 methods and 0/3 properties before multiComponents retained an unmatched name with an empty three-string tuple, contrary to SDK prose. The corrected finite expectation uses that measured result. The existing return annotation fits; this is zero annotation improvement.

Actual installed checks pass 65 positive caller files, 462 exact invalid-call diagnostics, 18 providers and 2,165 file-byte comparisons, retaining preserved regressions. Method contracts pass 18/18 and property contracts 3/3 separately. The unchanged reviewed wheel needs no rebuild or installation; source shadows earn no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Linked native evidence increases from 549 to 567 rows and installed evidence from 588 to 606; four new-target owners retain separate installed proof. Cumulative newly typed owners stay 166 (162 historical plus four new-target). The full public target denominator remains unknown. Loaded inventory excludes lazy, singleton and UI surfaces; UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Edge group membership and cleanup

Fourteen existing typed methods now have native and installed usage evidence: three Geometry edge-group creation/lookup/listing methods and eleven EdgeGroup membership/readback/mutation methods. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; this safe group workflow proceeds while full discovery and separate prerequisites remain open.

One reviewed two-core native child passed 14/14 unique method gates in 12.60 seconds. An owned in-memory triangle provides three edges and two public groups. Single-edge, sequence and group add/remove routes preserve the independent donor. Members are compared by unordered endpoint-number pairs without wrapper-identity or iteration-order assumptions. Default/explicit public group lists, optional present/missing lookup, geometry topology/name readbacks, tuple and consumed iterator shapes, selected/unselected membership and exact integer counts are checked. Clear starts nonempty; fresh name lookups verify destruction without touching destroyed handles. Coordinates/topology, scene, graph contexts and protected source are preserved.

Actual installed checks pass 66 positive caller files, 476 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Native and installed method gates pass 14/14. The unchanged wheel needs no build or installation, and source shadows earn no installed credit. Data IDs, private scopes, constructor rejection and comparison/hash/representation methods remain outside this finite slice.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Native links increase from 567 to 581 rows and installed links from 606 to 620; four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). Full public discovery and denominator remain unknown, and loaded inventory excludes lazy/singleton/UI surfaces. UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Scalar and color ramp values

Ten existing typed Ramp methods now have focused native and installed usage evidence: construction, equality/inequality, basis, colorType, isColor, keys, lookup, setColorType and values. Overloads count once per canonical owner. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; safe owned-value checks proceed while full discovery and separate prerequisites remain open.

One reviewed two-core native child passed 10/10 method gates in 12.71 seconds. Owned scalar and color ramps have two Linear keys, with exact stored container/item shapes and independently specified values. Finite endpoints/midpoint lookup samples use 1e-6 relative/absolute tolerance, including color component 0.2. The default constructor proves type acceptance only. Color mode defaults to RGB and round-trips HSV then RGB, preserving stored values and scalar controls; this does not prove HSV/LAB interpolation algorithms or an external color configuration. Four independently constructed equal/changed scalar/color pairs exercise direct equality/inequality and operators with exact bool results. Values/types and mutation observations are retained before assertions. Owned values, scene, graph contexts and protected source are preserved.

Actual installed checks pass 67 positive caller files, 486 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Native and installed method gates pass 10/10. The unchanged wheel needs no build or installation; source shadows earn no installed credit. General bases, malformed input, out-of-domain/empty lookups, hashes and node parameters remain outside this finite slice.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Native links increase from 581 to 591 rows and installed links from 620 to 630; four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). The full public denominator and discovery remain incomplete. Loaded inventory excludes lazy/singleton/UI surfaces, while UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Vertex group membership and cleanup

Sixteen existing typed methods now have native and installed usage evidence: three Geometry creation/lookup/listing methods and thirteen VertexGroup membership/readback/mutation methods. Overloads count once per canonical owner. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; safe group checks proceed while full discovery and separate prerequisites remain open.

One reviewed two-core native child passed 16/16 method gates in 13.06 seconds. Two owned triangles share points and provide six vertices. Actual linear numbers identify vertices, while independent primitive/local/point mappings remain unchanged. Main-group insertion order is deliberately non-monotonic, distinguishing insertion order from numeric sorting. Selected and valid unselected containsNumber cases share primitive-local number zero but have different linear numbers. An ordered main group and singleton unordered donor exercise single, sequence and group add/remove forms with donor membership preserved; no unordered merge order is assumed.

Default/explicit public listing, optional lookup, live geometry topology/name readbacks, tuple and consumed iterator item shapes, exact integer counts and bool flags are checked. Clear starts nonempty; fresh name lookups verify destruction without touching destroyed handles. Coordinates/topology, scene, contexts and protected source are preserved. Options, data IDs, private scopes, constructor rejection and comparison/hash/representation methods remain outside this finite slice.

Actual installed checks pass 68 positive caller files, 502 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Native and installed method gates pass 16/16. The unchanged wheel needs no build or installation; source shadows earn no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Native links increase from 591 to 607 rows and installed links from 630 to 646; four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). Full public discovery and denominator remain incomplete. Loaded inventory excludes lazy/singleton/UI surfaces, while UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Detail attribute read results

Eight existing typed Geometry detail readers now have installed usage evidence; native execution did not start: float/int/string/dictionary scalar readers and their list readers. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. Already linked setters and generic readers earn no additional row credit. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete missing exports first. No demonstrated unblocked annotation defect remains in those inspected cohorts; safe detail reads proceed while full discovery and separate prerequisites remain open.

A reviewed two-core native attempt exited with code 3 after 25.83 seconds, reporting no license available. The fixture did not start and produced no native result payload: native gates are 0/8, not a source failure or call observation. Its log, launcher receipt and reviewed source fingerprint are preserved. The launcher confirms protected source unchanged. No unchanged native retry is justified without evidence that the license prerequisite changed.

The reviewed fixture is prepared, not executed. It uses two owned point-only geometries and seven Global attribute kinds, with two selected-value passes through names and own handles and distinct literal controls. Its preservation, missing-name exception and dictionary-list singleton assertions remain unverified. Dictionary arrays and the full nested dictionary repertoire remain outside the intended slice.

Actual installed checks pass 69 positive caller files, 510 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Installed method gates pass 8/8;native gates remain 0/8. The unchanged wheel needs no build or installation; source shadows earn no installed credit.

Historical correspondence stays 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities. Native links remain 607 rows and installed links increase from 646 to 654; four new-target owners retain separate installed proof. Cumulative newly typed owners remain 166 (162 historical plus four new-target). Full public discovery and denominator remain incomplete. Loaded inventory excludes lazy/singleton/UI surfaces, while UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain separate. Continue reviewed public gaps autonomously; no merge.

### Detail readers: native follow-up after licensing checks

The original PR158 checkpoint remains historical: its launcher reported no available license before fixture execution, so it earned 0/8 native gates. The generic message did not prove credentials were unavailable. A discriminating check through the unchanged licensed helper and op-agent route verified vault/OAuth access, authenticated server selection and hserver readback, HTTP200 cloud ping and license-summary capacity, then restored the cloud endpoint. Secrets stayed in memory. The original failure's exact cause remains unproved.

After that check, one unchanged reviewed two-core fixture passed all eight detail-reader gates in 12.66 seconds. Two owned point-only geometries cover seven Global attribute kinds, two selected-value passes through names/own handles, distinct literal controls, exact result/container/item types and missing-name OperationFailed. The dictionary-list case remains only a scalar singleton. Controls, coordinates/topology, scene, graph contexts and protected source are preserved. The original failed log/receipt/source hashes remain separate from this successful native result.

The actual installed 8/8 proof from PR158 remains unchanged: 69 positive files, 510 exact diagnostics, 18 providers and 2,165 byte comparisons. No repeat installation or installed check was needed for unchanged inputs. Native links increase from 607 to 615,installed links remain 654,typed owners 166 and unresolved identities 499. All new typing,signature/property improvements,inherited/setup credit remain zero. Full public discovery/denominator and separate prerequisites remain open;continue safe gaps autonomously, no merge.

### Color value contracts

Thirteen existing typed Color methods now have finite native and installed usage evidence: construction, six getters and six setters. Constructor overloads count once. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete exports first. No demonstrated unblocked annotation defect remains in inspected cohorts; safe value checks proceed while full discovery and separate prerequisites remain open.

One reviewed two-core native child passed 13/13 method gates in 12.73 seconds. Default, sequence and three-scalar constructors have finite RGB readbacks. Getters return exact finite three-float tuples. Literal red/green RGB setter cases use 1e-6 tolerance; each target starts different from its expected result so a no-op setter cannot pass. HSV/HSL/XYZ/LAB/TMI getter outputs feed setters on fresh targets, then RGB results are compared with an independent literal baseline within 1e-4. This establishes finite round-trip consistency, not independent conversion-algorithm accuracy. Inputs, results and return types are retained before assertions. Source values, independent control, scene, contexts and protected source remain unchanged.

Actual installed checks pass 70 positive caller files, 523 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Native and installed Color gates pass 13/13. The unchanged wheel needs no build or installation; source shadows earn no installed credit. OCIO settings/transforms, color configurations, node parameters, invalid runtime inputs, comparison/hash and UI behavior remain outside this finite slice.

This child also delivers the separate eight-reader native follow-up described above: detail readers pass 8/8 after authenticated licensing checks, reusing their unchanged installed proof. Across the two cohorts this delivery adds 21 native links and thirteen installed links. Relative to PR158, native links rise from 607 to 628 and installed links from 654 to 667. Historical correspondence remains 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities; cumulative newly typed owners stay 166 (162 historical plus four new-target). Four new-target owners retain separate installed proof. Full public discovery/denominator and UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open. Continue autonomously; no merge.

### Attribute and group option values

Twenty existing typed option methods now have finite native and installed usage evidence across Attrib, PointGroup, PrimGroup and VertexGroup: option, options, optionType, setOption and removeOption on each class. Newly typed owners, existing-signature/property improvements, inherited and setup credit are zero. The annotation audit inspected all 499 unresolved historical attributes and 571 representation candidates, repairing four concrete exports first. No demonstrated unblocked annotation defect remains in inspected cohorts; safe metadata checks proceed while full discovery and separate prerequisites remain open.

One reviewed two-core native child passed 20/20 method gates in 12.99 seconds. Owned names are absent before mutation. Twelve documented value kinds cover bool/int/float/string, Vector2/3/4, Quaternion, Matrix3/4 and integer/float arrays, with explicit Boolean/array type hints. Results and field-type names are recorded before exact scalar/container/item and finite-component assertions. Independent plain component snapshots use the supported accessor for each math type. Individual option reads and full dictionary entries match literal expectations without dictionary-order assumptions. Dictionary fields and broad coercions remain untested.

An existing integer option is reassigned to distinguish mutation from a no-op; other owners' snapshots stay unchanged. Missing reads return None, missing types are NoSuchField and missing removal raises OperationFailed. Cleanup checks individual reads/types and complete restored metadata. Group membership is preserved before the owned groups are destroyed and fresh name lookups verify absence without using destroyed handles. Coordinates/topology, scene, contexts and protected source remain unchanged.

Actual installed checks pass 71 positive caller files, 543 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. Native and installed method gates pass 20/20. The unchanged wheel needs no build or installation; source shadows earn no installed credit. The authenticated licensing route has now been exercised successfully after its discriminating check; the earlier generic denial remains preserved with its cause unproved.

Native links rise from 628 to 648 rows and installed links from 667 to 687. Historical correspondence remains 6,614 exact, 2,631 aliases and 499 unresolved across 9,744 identities; cumulative newly typed owners stay 166 (162 historical plus four new-target). Four new-target owners retain separate installed proof. Full public discovery/denominator and UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open. Continue autonomously; no merge.

### Geometry copying and cleanup

Nine existing typed Geometry methods now have native and installed usage proof: __init__, createPolygon, createPolygons, copy, merge, freeze, deletePoints, deletePrims and clear. There are zero newly typed owners and one existing-signature improvement. The first native run passed 5/9 gates, then rejected a Python list iterator for deletePoints while the old installed wheel accepted it. The canonical overlay and generated declaration now require Sequence[Point] or PointGroup. The failed source/log/result/receipt remain preserved; they are partial evidence, not nine passing gates.

The corrected reviewed two-core child passed 9/9 gates in 12.78 seconds. Independent literal coordinates and topology check empty/source constructors, default/explicit clone flags, copy replacement, merge into empty/nonempty targets and target-only mutation with unchanged source. Polygon creation covers Point/integer sequences, exact tuple/item types, vertex-to-point mapping and closed/open forms. clone_data_ids identity and Selection filtering remain untested.

Deletion removes only an isolated point through sequence/group forms, and a triangle through primitive sequence/group forms with both keep_points branches. Surviving elements and groups are freshly looked up; owned groups are destroyed without reading invalid handles. clear proves nonempty points/primitives become empty, without a metadata-policy claim. Freeze runs last on disposable already-frozen inputs: accepted arguments and preserved contents only, not read-only enforcement, wrapper identity, copy isolation or live SOP behavior. Scene, contexts and protected source are unchanged; target mutations are intentional.

The reviewed local wheel was installed offline without dependencies in the existing isolated uv consumer under standing own-package authority. Actual installed checks pass 72 positive caller files, 553 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons with preserved regressions. The iterator is now rejected statically. Native and installed selected-owner gates pass 9/9; source shadows receive no installed credit. Properties, inherited owners and setup receive zero extra credit.

Native links rise from 648 to 657 and installed links from 687 to 696 across 9,744 historical identities. Cumulative newly typed owners remain 166 (162 historical plus four new-target); 499 historical identities remain unresolved. Full public target discovery and its unique-owner denominator are unknown. The next checkpoint assesses the smallest discovery pass beyond the loaded-only inventory before another usage-only slice. UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain visible. Continue autonomously; no merge.

### Public namespace discovery before further usage slices

At the reviewed geometry checkpoint, the sole medium reviewer selected discovery before another usage-only slice. ADR0001 principles 4 and 6 require separate completion milestones: a versioned public inventory with aliases reconciled and exclusions classified; canonical function/method annotation status with properties separate; finite native and actual installed calls with prerequisites explicit; and reproducible generator/package delivery with preserved regressions. Full public discovery and its unique-owner denominator remain unknown.

The existing collector now accepts an explicit reviewed cohort of 22 documented hou namespace objects excluded by the earlier loaded-only inventory. It inspects their types through fixed CPython metadata descriptors and stored class dictionaries/MRO, without instance attribute access, descriptor binding or API invocation. Shared alias tracking stays inside one child. Hostile selected-instance, alias and missing-selection checks pass. The historical loaded-only collector fingerprint retains its original revision and hash; this pass does not rewrite its evidence.

One reviewed two-core child inspected all 22 selected namespaces in 12.88 seconds with unchanged scene and protected source. The combined closure contains 59 loaded modules, 848 classes and 45,705 stored rows. The selected namespace cohort exposes 1,181 public callable names with 583 distinct in-child bindings, including nested/inherited entries; 124 property exposures are separate. These are finite discovery counts, not a public denominator or new typing. Existing declarations resolve 404 exposures directly and another 136 through actual defining owners. The remaining 641 index misses include inherited standard methods; no ordinary declared method is unresolved through both paths.

Actual installed name inspection produced all 1,181 type reveals, with 142 diagnostics: 120 concern unsupported class-ordering attribute expressions, and 22 come from one missing public route, hou.ik.targetType. No ordinary method name has an error or Any reveal. The enum backing class and constants already have declarations; restore this public route through the existing TypeAlias overlay mechanism next, with zero new typing credit. Installed name inspection is not API-call usage proof. The unchanged wheel's previous actual provider and 2,165 byte checks are preserved; no rebuild, installation or native regression repetition.

This discovery adds zero newly typed owners, signature/property improvements or native/installed usage links. The historical map stays 657 native rows, 696 installed rows, 166 cumulatively newly typed owners and 499 unresolved identities across 9,744 historical rows. Lazy/UI surfaces, other instances, unexpanded aliases and source-only modules remain outside the inventory. Correct the discovered route before another usage slice, then census PDG sources using existing generator enumeration including extra roots. UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open. No merge.

### Restored public inverse-kinematics target enum

The namespace discovery exposed one omitted public class route, hou.ik.targetType. Its backing _ik_targetType enum and Position/Orientation/All constants were already typed. The canonical ik overlay now declares targetType as a TypeAlias to that existing class; the existing compiled merger generated the single added alias line. This is one export correction, zero newly typed owners, signature/property improvements or native/installed API-call usage links.

One reviewed two-core child passed its export identity gate 1/1 in 12.49 seconds. Fixed module/type dictionaries prove the public route is the exact backing class and its three stored constants have exact EnumValue type and distinct identity. It invoked no enum or IK method, constructed no target and preserved scene/protected source. This is export metadata proof, not solver or constructor behavior.

The actual installed baseline failed public constant/type references. The reviewed local wheel was installed offline/no-dependencies through the explicit existing isolated uv consumer under standing authority, preserving interpreter/distribution identities. All 73 positive caller files, 556 exact invalid-call diagnostics, 18 providers and 2,165 byte comparisons pass with regressions preserved. Positive calls verify constant types, public enum type spelling and existing Target argument contracts; negatives reject a missing constant, string enum input and forbidden enum construction. These static Target uses earn no additional runtime or owner credit.

The affected 1,181-expression installed discovery inspection was repeated against the changed wheel: all 22 missing-route diagnostics disappeared; 124 unsupported class-ordering inspection diagnostics remain (120 previous cases plus four now-resolved enum class comparisons). The earlier discovery report is preserved as a baseline, not 142 annotation defects. Focused alias regeneration is verified; a full overlay merge alone changes intermediate declarations before downstream float-sequence/positional-only passes, so it is neither a full-module consistency check nor proof of additional generator defects.

The historical map remains 657 native-linked rows, 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public discovery/unique denominator remains unknown. Continue the assessed PDG source census with existing source_files/extra_roots before more usage-only work; UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open. No merge.

### PDG source discovery beyond the loaded inventory

The bounded nonexecuting census reuses the generator's source_files/extra_roots selection and existing declaration resolver. All 59 selected logical PDG Python files parsed: 26 from the primary Python library and 33 from extra roots. Seven source modules were outside the loaded inventory: pdg.hda, pdg.hda.ropconfig, pdg.hda.ropwrapper, pdg.hda.savehda, pdg.parms, pdg.types.schedulers.prtractor and pdg.utils.simple_mq. These are potential module bindings, not proof they import safely or expose supported public APIs.

Of 829 public function/method source candidates, 823 match already typed shipped declarations and six miss the declaration index: MQError.__repr__/__str__ and MQInfo.__str__ in pdg.utils.mq and pdg.utils.simple_mq. The inherited representation contracts need inspection before these can be classified; they are not six established typing defects. Properties remain separate, with zero public property candidates in this source cohort. Conditional locations and overload definitions are retained without counting local closures as public owners.

The same existing resolver finds 19 public imported-function origin matches. Sixteen bound routes match the shipped index; three do not: pdg.utils.simple_mq.mqCreateMessage, mqGetError and mqSetLogLevel, whose pdgutils origins are already typed. These are concrete confirmation candidates, not yet proven runtime exports or installed failures. Confirm them selectively, inspect the related enum route and inherited representation misses before selecting another usage-only slice. Class imports, star exports, dynamic names, strict checker export behavior and unimported-module prerequisites remain limits; no blanket module import is justified.

The report fingerprints source files, adapter, fixtures, enumerator, resolver and loaded-inventory basis without copying SDK source bodies. It caps selected files, bytes and AST nodes, and fails completion on parse failures or caps. No SDK source was executed, no Hython or install was needed, and unchanged native/installed evidence was preserved. Source __all__ expansion is not implemented; no selected source __all__ binding was found. A successful index lookup is neither type soundness nor strict installed export proof.

Discovery earns zero newly typed owners, existing-signature/property improvements or native/installed usage links. Counts remain 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved historical identities across 9,744 historical rows. Full public hou+pdg discovery and its unique denominator remain unknown. Completion still requires a versioned inventory with aliases/exclusions reconciled, annotation classification per canonical owner, finite native and actual installed proof, and reproducible generator/package delivery. UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open.

### Restored simple message-queue public exports

The source census exposed omitted simple_mq routes. The actual installed baseline confirmed five missing public exports: mqCreateMessage, mqGetError, mqSetLogLevel, PDGNetMessageType and PDGNetLogLevel. Their backing functions and enum classes were already typed. Two explicit-import lines in the existing canonical overlay, generated through the existing compiled merger, restore all five without duplicating signatures or creating owners. This is five export improvements and zero newly typed owners, signature/property improvements or API-call usage links.

One reviewed two-core native child passed stored export identity 5/5 in 12.74 seconds, comparing each route to pdgutils and _pdgutils. Required SDK dependencies were already loaded; only simple_mq was newly imported. Its imported module path and source hash match the reviewed file. Definition-time inspection included class bodies, bases, decorators, defaults and annotations. Import initializes one compiled TLS config default; that initialization was explicitly reviewed and earns no constructor behavior credit. No helper/service call or exercise-created instance was made, and scene/protected source were preserved. Enum constants were checked statically, not exercised natively.

The isolated installed baseline also checked the six representation-method index misses: all resolve to str through inherited contracts. No redundant overrides or new annotation credits were added. Source index misses remain visible as a limitation of declaration-only lookup, not six typing defects.

The reviewed combined local wheel was installed offline/no-dependencies through the explicit existing isolated uv consumer under standing own-package authority; interpreter and distribution identities were preserved. All 74 positive caller files, 561 exact invalid-call diagnostics, 20 actual providers and 2,165 byte comparisons pass with regressions preserved. New positives verify three helper signatures/results and two public enum constant types; negatives reject three invalid helper inputs and two missing constants. The existing provider checker adds simple_mq and pdgutils; no second checker. Static helper calls earn no runtime call credit.

The map remains 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public discovery/unique denominator remains unknown. The next bounded discovery task inspects imported class routes separately from function annotation status, reusing the census and existing alias resolver before more usage-only work. UI, Tractor, usable iterator runtime 0/18 and shell callback limits remain open. No merge.

### PDG imported class-route discovery

The function-focused source census could not reconcile imported classes. Its adapter now optionally indexes class declarations in four selected PDG stub roots, reusing the existing alias resolver and source AST walker. It records class presence and exact origin equality separately from function annotation status, retaining locations, conditional definitions and source/stub fingerprints. Synthetic checks cover wrong-owner matches, nested and conditional classes, missing routes, star ambiguity/cycles, out-of-scope origins and caps. The original function-only adapter/fixture fingerprints are frozen at their source revision; historical raw reports remain unchanged.

All 59 selected source files parse. The class lookup contains 331 class identities. All 107 directly declared public source classes have a shipped class-index match. Of 123 imported-class origin candidates, 81 bound routes resolve to that same canonical class and 42 remain unresolved across 11 modules; no different-class route appeared. The other 314 public import bindings are retained as unclassified origins: 19 indexed function origins and 295 other module, value, unresolved or out-of-scope origins. These are not 314 classes. No actual pdgjob origin occurred; a synthetic fixture proves that out-of-scope roots are retained.

The 42 unresolved class routes are source/index candidates, not 42 established export defects or newly typed owners. First capture an actual installed baseline for ten routes in pdg.utils.mq/simple_mq and pdg.job.callbackserver/eventdispatch, then confirm stored native identities before any overlay repair. Scheduler, Tractor and USD-related candidates remain visible separately; no blanket imports. Conditional stub aliases, dynamic exports, inheritance and strict-checker visibility remain limits of the existing resolver.

This static pass imported no SDK module and required no Hython, wheel installation or dependency. Unchanged installed/native evidence is preserved. It earns zero newly typed, signature/property or API-usage credit: historical counts remain 657 native-linked rows, 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public hou+pdg discovery and its unique denominator remain unknown; UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open. No merge.

### Restored message-queue and callback class exports

The class census exposed ten omitted public class routes in pdg.utils.mq, pdg.utils.simple_mq, pdg.job.callbackserver and pdg.job.eventdispatch. The actual installed baseline confirmed all ten missing type spellings, with ten name-defined errors and ten resulting exact-type assertion errors. They refer to five already typed canonical classes: CookError, Dictionary, ServiceManager, serviceState and TypeRegistry. Four explicit-import lines in their existing canonical overlays, generated with the existing compiled merger, restore the routes without duplicating class definitions or signatures. This is ten export improvements, zero newly typed owners, signature/property improvements or API-call usage links.

One reviewed two-core native child passed stored class identity 10/10 in 12.86 seconds against pdg and _pdg. Required SDK modules were already loaded; only simple_mq was newly imported within the enforced allowed set. All four imported module paths and source hashes match the reviewed SDK files. No target instance, helper, class method, callback or service was invoked. The already reviewed import initializes one TLS config default, earning no constructor behavior credit. Scene and protected source remain unchanged.

The reviewed combined own wheel was installed offline/no-dependencies through the explicit existing isolated uv consumer under standing authority, preserving interpreter and distribution identities. All 75 positive caller files, 571 exact invalid-call diagnostics, 21 verified providers and 2,165 byte comparisons pass with preserved regressions. Positives check all ten public type spellings and canonical instance types; negatives reject ten incompatible assignments. The existing checker adds eventdispatch and retains its previous providers. These static checks earn no native API-call credit.

The changed-stub source-index followup moves class-route matches from 81/123 to 91/123, leaving 32 unresolved candidates in seven modules. It does not establish those remaining candidates as runtime export defects. Next inspect the 17 scheduler routes in HQueue/local/Deadline modules with explicit installed baselines and reviewed stored native identities; retain the other 15 candidates separately. Full public discovery and its unique denominator remain unknown.

Historical counts remain 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open. No third-party dependency or merge.

### Restored scheduler public class exports

The actual installed baseline confirmed seventeen omitted public class spellings in HQueue, local and Deadline scheduler modules, with seventeen name-defined errors and seventeen resulting exact-type assertion errors. They refer to eight already typed canonical classes: seven PDG classes and PDGNetMessageType. Four explicit-import lines across the three existing canonical overlays, generated with the existing compiled merger, restore those routes without duplicating class definitions or signatures. This is seventeen export improvements and zero newly typed owners, signature/property improvements or API-call usage links.

One reviewed two-core native child passed stored class identity 17/17 in 12.43 seconds against the public and compiled owners. All three modules were already loaded; inspection imported no new module. Stored module paths and source hashes match the generator's extra-root selection. No scheduler, target instance, class method, callback or farm activity was invoked. Scene and protected source remain unchanged. This is export identity evidence, not constructor, scheduling or service behavior.

The reviewed combined own wheel was installed offline/no-dependencies through the explicit existing isolated uv consumer under standing authority, preserving interpreter/distribution identities. All 76 positive caller files, 588 exact invalid-call diagnostics, 21 verified providers and 2,165 byte comparisons pass with preserved regressions. Positives check all seventeen public type spellings and canonical instance types; negatives reject seventeen incompatible assignments. Existing provider checks already covered these modules, so no checker change was needed. Static assignability checks earn no runtime API-call credit.

The changed-stub class index moves from 91/123 to 108/123 same-origin routes, leaving fifteen source/index candidates: six in Tractor, seven in USD file and two utility routes. Next confirm the nine utility routes through explicit installed failures and reviewed already-loaded stored identities, retaining the six Tractor candidates with their import/runtime prerequisite. The remaining candidates are not automatically runtime defects.

The historical map remains 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public discovery/unique denominator remains unknown. UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open. No third-party dependency or merge.

### Restored utility public class exports

The actual installed baseline confirmed nine omitted public class spellings in attribute, generic-file and USD-file utility modules, with nine name-defined errors and nine resulting exact-type assertion errors. They refer to eight already typed canonical PDG classes. Three explicit-import lines across the three existing canonical overlays, generated with the existing compiled merger, restore those routes without duplicating class definitions or signatures. This is nine export improvements and zero newly typed owners, signature/property improvements or API-call usage links.

One reviewed two-core native child passed stored class identity 9/9 in 12.73 seconds against the public and compiled owners. All three modules were already loaded; inspection imported no new module. Stored module paths and source hashes match the generator's extra-root selection. No utility/USD import, stage/file/node construction, target instance or class method was invoked. Scene and protected source remain unchanged. This establishes export identity only.

The reviewed combined own wheel was installed offline/no-dependencies through the explicit existing isolated uv consumer under standing authority, preserving interpreter/distribution identities. All 77 positive caller files, 597 exact invalid-call diagnostics, 24 verified providers and 2,165 byte comparisons pass with preserved regressions. Positives check all nine public type spellings and canonical instance types; negatives reject nine incompatible assignments. The existing checker adds the three affected utility providers and preserves its previous 21 checks. Static assignability checks earn no runtime API-call credit.

The changed-stub class index moves from 108/123 to 117/123 same-origin routes, leaving six source/index candidates, all in Tractor. Retain the six Tractor candidates with their existing external import/runtime prerequisite. Next reconcile defining owners in the frozen loaded cohort before another usage-only slice, preserving aliases as separate exposures. The remaining candidates are not automatically runtime defects.

The historical map remains 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public discovery/unique denominator remains unknown. UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open. No third-party dependency or merge.

### Defining owners in the frozen loaded cohort

The existing declaration comparison now accounts for all 34,447 public callable exposures in the saved 22.0.508 loaded inventory, with 3,961 property exposures kept separate. It reuses the existing declaration index and alias resolver. A shared stored object is not treated as a shared declaration owner: each exposed name retains its recorded defining class, member name, binding group and both resolver targets.

The comparison resolves 16,681 callable exposures to 8,845 distinct existing SDK declaration targets. All 8,845 satisfy the existing annotation check. This is a resolved subset of one frozen cohort, not the full public denominator or proof that signatures are correct. The exact accounting is 16,681 resolved SDK-owner exposures, 16,965 unresolved, 60 conflicting targets, 451 route-only and 290 foreign contracts. All records remain in the portable evidence.

Defining providers are reconstructed from recorded class spellings. For 16,260 callable exposures the collector did not retain a provider, including owners spelled .object, so provenance remains unresolved. The 454 module-function exposures lack original function names and cannot establish canonical owners from provider/binding equality alone. For 7,964 exposures, a defining owner resolves while the exposed route does not: the resolver does not synthesize inheritance, so these are not automatically missing exports. The 60 conflicting targets may include deliberate specialized signatures; they require source review before any repair.

The next bounded priority is inspecting those 60 conflicts through existing source/stub owners and assessing the missing-provenance metadata gap, before another usage-only slice. This static exercise used the digest-pinned frozen native report and current stub fingerprints. It imported no SDK, ran no Hython, installed no wheel and reused unchanged native/installed evidence. Zero newly typed owners, signature/property improvements or API-call usage links are added.

The historical map remains 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public discovery/unique denominator remains unknown. UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Existing inherited-method specializations

All 60 conflicting declaration routes from the frozen owner comparison were inspected against their complete indexed declaration sets and existing canonical overlays. Each has one explicit pre-existing `type_check_only` subclass declaration whose parameter and return shapes match the shipped stub. All 60 are classified as deliberate source specializations, including 31 `parent`/`creator` routes and three forwarded PDG indexing results. None is established as a defect by differing owner names alone.

The evidence retains both declaration targets, complete signature/decorator metadata, overlay locations and file fingerprints. Normalization preserves parameter kinds, optional/default expressions, annotation spellings and decorators; it does not infer type equivalence. This establishes source intent, not runtime signature correctness or installed call behavior. The earlier owner comparison retains its 60 conflicts; no declaration, resolver mapping or owner count is silently changed.

The next concrete discovery gap is missing defining-provider metadata for 16,260 exposures and missing original names for 454 module functions. Review a small change to the existing safe collector and adversarial fixtures before a single bounded metadata child. Continue discovery before another usage-only slice.

This static review ran no SDK, Hython, installed caller or wheel installation. It adds zero newly typed owners, signature/property improvements or native/installed API-call usage links. Historical counts remain 657 native-linked rows, 696 installed-linked rows, 166 cumulative unique newly typed owners and 499 unresolved identities across 9,744 historical rows. Full public inventory/unique denominator remains unknown; UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Defining-provider and function metadata discovery

A reviewed two-core licensed child completed in 14.96 seconds using the existing collector with additional fixed CPython metadata reads. Dictionary-based traversal admission, roots, provider policy, the selected 22 namespaces and resource caps remain unchanged. It imported no new module during traversal and preserved the scene and protected source. The fresh and frozen public exposure sets match exactly: 34,447 callable names and 3,961 properties. No binding identity is carried across children.

Explicit defining-provider metadata fills all 16,260 previously missing callable providers. It also corrects provider reconstruction for three existing nested WorkItem.Serialization methods, bringing the resolved method subset from 8,845 to 8,848 existing annotated declarations, covering 16,684 exposures. Those three are newly resolved existing targets, with zero newly typed credit. Stored function names/qualified names are recorded for all 454 module-function exposures; 14 factory-local names remain unusable. The 384 metadata/index correspondences stay outside established owner totals because mutable metadata does not independently prove source ownership. Seventy functions lack a resolved metadata target.

All 60 prior conflicts remain explicit and retain their reviewed source-specialization dispositions. The 712 remaining SDK index misses are representation, generated allocation/replacement or forwarded topNode entries; none is automatically an annotation defect. Prior collector and comparison records retain their original hashes/revisions. Full public discovery and unique denominator remain unknown.

Next review a static census of the primary hou.py source through the existing source parser and declaration resolver. A preliminary unreviewed pass found 234 public source function spellings outside the frozen loaded names, including omitted namespace objects and unexpanded class aliases. These are source candidates, not 234 missing owners or defects. Confirm the exact source selection and classify candidates before selective runtime discovery or repairs.

No annotation overlay, shipped stub, wheel or installed checker changed. Existing installed proof is reused unchanged: 77 positive files, 597 diagnostics, 24 providers and 2,165 byte comparisons. This metadata change adds zero newly typed owners, signature/property improvements or native/installed API-call usage links. Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Primary hou source census

An explicit one-file selection now reuses the existing source census, generator source precedence, bounded AST parser and declaration resolver. It parses only primary hou.py: 3,996,233 bytes and 184,074 AST nodes, within an explicit 8 MiB file cap and the existing 200,000-node cap. Default PDG selection and its 2 MiB file limit remain unchanged. Missing/duplicate explicit selections, parse errors and cap hits are incomplete. Companion sources, compiled/lazy exports and UI runtime are separate boundaries.

All 6,725 public lexical function/method candidates are accounted: 6,396 resolve under the existing annotation check; 329 representation spellings remain index misses, not proven annotation defects. Properties stay separate. Class definitions, imports, aliases, dynamic assignments and conditional locations remain recorded, so source shadowing is not guessed away. Source declarations do not establish runtime availability or signature correctness.

Exactly 234 source function spellings fall outside the latest loaded-name inventory. For 229 under ui, hotkeys, audio, viewportVisualizers and qt, stored parent bindings are absent in headless metadata, and source initialization explicitly creates or deletes the namespaces according to UI availability. This establishes a source prerequisite, not fresh UI runtime proof. The remaining five belong to OperationFailed: stored metadata records its class alias to InvalidNodeName, deliberately not re-expanded by the collector. These are neither 234 missing functions nor newly typed owners.

Next assess the existing observed public class aliases for bounded static reconciliation through the existing metadata and declaration resolver. Keep derived exposures separate from observed rows and unique owners; retain UI/companion-source/lazy boundaries. No new native run or installation is needed for that assessment.

The census ran no SDK, Hython or installed caller and changed no overlay, shipped stub, wheel or installed checker. Unchanged native/installed proof is reused. It adds zero newly typed owners, signature/property improvements or native/installed API-call usage links. Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. Full public discovery/unique denominator remains unknown; UI, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Stored class-alias member reconciliation

All 161 public class aliases in the pinned native metadata refer to 70 representative class observations in that same child. A bounded extension of the existing comparison adapter derives only direct stored members: 5,256 callable spellings and 517 property spellings. It performs no SDK import, attribute lookup, recursive alias expansion or runtime call. Original observations remain unchanged. A shared binding is not a declaration owner.

Representative-route, alias-route and defining-owner targets remain independently visible. Conflicting targets or collisions with observed names are excluded from derived owner accounting. Synthetic checks cover these cases, dangling/private/foreign representatives, alias-only cycles, duplicate inputs and partial member caps. The collector's intentional namespace-plus-class observation pairs are accepted; repeated kinds and other collisions fail.

Of the derived callables, 1,336 resolve to 509 distinct existing declaration owners, all already in the observed owner set. Another 3,719 are foreign contracts, 190 unresolved, nine target conflicts and two route-only names. The unresolved names are representation, constructor, replacement and topNode spellings; index misses do not prove annotation defects. Properties remain separate. All 161 aliases and all 5,773 derived members are accounted; this is bounded processing completeness, not a full public denominator.

This adds zero newly typed owners, existing-signature/property improvements or native/installed API-call usage links. No overlay, shipped stub, wheel or installed checker changed. Existing native and actual installed evidence is reused unchanged. Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. Full public discovery and the unique denominator remain unknown.

Next inspect companion houpythonportion source selection and existing generator precedence for a bounded source-discovery pass before another usage-only slice. UI availability, module aliases, compiled/lazy exports, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain visible.

### Companion hou source registration discovery

The existing bounded source census now retains decorator expressions and projects literal registration candidates from 82 selected companion files (536,732 bytes). It uses generator source precedence and existing file, byte and AST caps. These are selected files, not a claim that every file was imported or executed; initializer and conditional import records remain visible. The pinned helper definitions add the function under its name, while arbitrary helpers and decorators remain unevaluated.

All 273 direct registration locations are accounted: 268 supported source mappings and five unsupported Qt-local target expressions. There are 266 public supported names: 264 existing annotation-index matches and two misses. Two private projections remain separate. Supported mappings require unique unconditional imports for both the exact helper and hou root; shadowing, star ambiguity, loop/with/except/match/destructuring/named-expression mutations and arbitrary decorator stacks are rejected conservatively. Pure verified method-decorator stacks preserve the function. Helper aliases and class-scope lookup fallback are not inferred.

Fifty public candidates fall outside observed and separately derived names; all are in UI/Qt namespaces with absent stored parents. Primary source initialization establishes their UI prerequisite, not fresh UI runtime proof. The two public index misses, hou.ik.Joint.hasRotationLimits and hasTranslationLimits, are already observed. Shipped class ik explicitly aliases Joint to _ik_Joint, whose two methods already return bool. Next review the existing declaration index's handling of class-scoped TypeAlias declarations. This is an accounting gap, not two missing annotations.

The 446 public lexical companion function spellings remain source-provider names outside the selected declaration roots. They are not 446 public hou defects. Source identity, projected route, conditional location, properties, runtime presence and unique owners remain separate. No SDK import, Hython, installed caller, declaration change, wheel or installation was needed. All typing/signature/property/API-call usage deltas are zero; unchanged native and actual installed proof is reused.

Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. Full public discovery and the unique denominator remain unknown. UI runtime, compiled/lazy exports, module aliases, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Explicit class type aliases in the comparison index

The existing declaration index now accounts for ten explicit class-scoped TypeAlias statements in the selected stub roots, all in hou: nine accepted and one unsupported. The Qt TreeView alias stays unsupported because its backing class is defined before a wildcard import that could shadow it. It reuses existing alias resolution, including cycle/ambiguous-star rejection. Only simple name or dotted-reference targets to known local classes or explicit class type-alias chains are eligible; imported/external targets remain unsupported. A module backing class must itself be defined after wildcard imports. The annotation must have an unambiguous typing.TypeAlias import; duplicate definitions, shadowing, conditional aliases and computed values remain unsupported. Repeated identical unconditional imports have one origin. A final exact import may dominate earlier module wildcards; later or conditional wildcards cannot.

The frozen before/after exercise resolves all 128 backing-method projections through the nine accepted aliases, versus zero before. In the unchanged native inventory, 128 callable exposed routes gain index correspondence. The same 8,848 already annotated declaration owners remain; no owner, annotation status or runtime behavior changed. Established owners with missing exposed routes decrease from 7,967 to 7,839. Both known IK companion route misses now resolve to the existing _ik_Joint bool-returning methods. This fixes accounting, not missing typing.

Old comparison artifacts keep their actual resolver revision/hash; their stored rows are not rewritten as if they used the new adapter. The source and current package bytes are unchanged. No SDK import, Hython, installed caller, overlay/stub change, wheel or installation was needed. Typing/signature/property/native-call/installed-call deltas are all zero. Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. Full public discovery and the unique denominator remain unknown.

Next assess the 36 stored module aliases through bounded one-level metadata reconciliation before another usage-only slice. Keep derived exposure names separate from observed rows and unique owners; UI, compiled/lazy exports, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Selected initializer and module-alias discovery

The existing source walker can now select one explicit top-level initializer while retaining its original AST locations and caps. Default traversal still skips function bodies. The pinned hou.__finishImport selection accounts for 96 global declarations and 45 public global assignment candidates: 40 have stored bindings (23 classes, 15 functions and two modules); five are the already identified absent UI namespace parents. Source assignments are candidates, not proof they executed.

The selection retains 11 alias assignments, 36 computed/value assignments, 33 deletions, 67 attribute mutations, two opaque standalone calls, one nested function declaration and four imports, plus the global declarations. Global/local names, attribute-root references and opaque effects are separate. DSO extension and exit-hook registration remain unresolved. This is not an exhaustive effect trace: conditions, defaults, decorators and larger expressions can contain other calls; nested function/class bodies remain excluded even though class bodies can execute. Compiled/lazy contents and the full public unique denominator remain unknown.

All 36 stored module aliases are classified without a recursive expansion mechanism: 32 ancestor back-references and four ordinary aliases. The four have 34 direct stored function spellings: eight existing matching routes and 26 unresolved routes under tbut in the Deadline scheduler and pdg_utils in the SQL utility. Both module aliases are absent from their shipped stub headers. Next capture an explicit-module actual installed baseline, then review two export repairs through existing overlays. Reuse the pinned same-child module identity evidence; no new native probe is needed. Two exports, 26 affected function spellings and newly typed owners are separate counts.

No SDK import, Hython, installed caller, stub/overlay change, wheel or installation was needed for discovery. All typing, signature/property and native/installed API-call deltas are zero; existing proof is reused unchanged. Historical counts remain 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. UI, compiled/lazy exports, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain open.

### Restored scheduler and SQL helper module exports

The actual installed baseline rejected 26 function spellings under two missing module exports: tbut in the Deadline scheduler and pdg_utils in the SQL utility. The existing overlays now import each canonical module privately and assign its public alias. The compiled merger adds these four lines to only the two affected shipped stubs; existing function/class declarations and signatures are unchanged. Both public module identities were already observed in the pinned same-child native run, so no new Hython or helper execution was needed.

A first candidate using renamed imports failed installed validation because mypy did not treat them as explicit stub exports. Its wheel and failed report remain preserved. The corrected candidate passes all 78 positive caller files, 627 exact rejection diagnostics, 26 actual providers and 2,165 wheel/installed byte comparisons, retaining earlier regressions. All 26 function attributes are visible with concrete types; two return types and four invalid calls are checked. Source-shadow proof remains separate from this actual installed run. The reviewed corrected local wheel was installed offline without dependencies in the explicit existing isolated uv consumer, with system packages disabled and interpreter/distribution identities preserved.

All 34 direct observed function routes under the four ordinary module aliases now resolve to their existing owners. The 32 ancestor back-references remain classified without recursive expansion. This adds two export improvements and zero newly typed owners, signature/property improvements or native/installed API-call usage links. Stored module identity and static typing do not establish Deadline/SQL helper behavior.

The full public unique denominator remains unknown. The four completion milestones remain a versioned public inventory with canonical identities and exclusions; per-owner annotation; finite native and actual installed usage with prerequisites; and reproducible generation/package/regressions. Next assess a specific remaining source/compiled discovery gap with the sole medium reviewer before another usage-only slice. UI, compiled/lazy/DSO contents, six Tractor class candidates, usable iterator runtime 0/18 and shell callback prerequisites remain visible. Historical counts stay 657 native-linked / 696 installed-linked rows, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. No third-party installation or merge.

### Explicit hou forwarding export discovery

A fixed three-source pass accounts for hou.py, the six-line houcppportion.py shim and houpythonportion/__init__.py. The source walker verifies one narrow forwarding-helper shape and accounts for 14 literal public function assignments: nine have direct companion definitions, while five source correspondences remain unresolved in this selection. Three of the five have name candidates in prior data.py census metadata; that alone does not establish star export. The other two, hipExtension and parmTemplateFromData, already have NoReturn annotations in the existing hou overlay. All 14 public function routes already satisfy the annotation check; no new annotation defect is established.

The two shim imports correspond to existing hou.fs/_houfs and hou.shfs/houshfs module aliases, with stored module observations reused unchanged. Source correspondence is separate from runtime identity: the factory's shared qualname does not establish unique owners, and no helper or filesystem API was executed. Conditional helper redefinitions, rebindings, nonliteral or duplicate routes, companion wildcards after a definition and shim __all__ remain unsupported. Nested bodies are excluded; arbitrary mutation effects, decorator execution and final runtime namespaces are not traced.

All three files have pinned hashes and 8 MiB/file, 16 MiB total and 200,000 AST-node/file bounds. No SDK import, new Hython, wheel, installation, dependency or merge was needed. The prior actual installed module-export report remains green at 78 positive files, 627 exact diagnostics, 26 providers and 2,165 byte comparisons; discovery adds no installed proof. Newly typed owners, signature/property improvements and native/installed API-call deltas are all zero. Historical counts remain 657 native / 696 installed row links, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows.

Next assess the five unresolved forwarding correspondences with existing source evidence and NoReturn annotations before another usage-only slice. The four completion milestones remain versioned public discovery/canonical exclusions, per-owner annotation, independent native/installed finite usage and reproducible packaging/regressions. Full public unique denominator remains unknown; UI, compiled/lazy/DSO exports, six Tractor candidates, usable iterator runtime 0/18 and shell callback prerequisites remain visible.

### Remaining companion forwarding source dispositions

All five remaining forwarding source dispositions are now accounted. Three functions—selectedItemsAsData, itemsAsData and createItemsFromData—appear in the exact data.py literal export list, have unconditional declarations matching the prior census and are imported by the companion initializer's explicit star-import statement. This establishes a source import/export chain; it does not prove final runtime binding or helper behavior. The selected initializer and data source match prior hashes within 2 MiB/file, 4 MiB total and 200,000 AST-node/file bounds. No general star-import resolver or export evaluator is added.

The two other functions, hipExtension and parmTemplateFromData, retain their existing NoReturn annotations. The prior finite 82-file companion census contains no direct name candidate for either. Source absence and annotations are not independent proof that every runtime call fails or that compiled/dynamic implementations cannot exist. All five public routes already satisfy the annotation check; newly typed owners, existing-signature/property improvements and native/installed API-call usage deltas are zero.

No SDK import, Hython, wheel, installation, third-party dependency or merge was needed. Existing native and actual installed evidence is reused unchanged; this accounting adds no runtime or installed proof. Historical counts stay 657 native / 696 installed row links, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. The full public unique denominator remains unknown. Next have the sole medium reviewer inspect the deliberately excluded hou.cvar, hou.lopTraversalDemands and pdg.logger namespace objects using stored/source metadata before deciding whether bounded native discovery is justified. UI, compiled/lazy/DSO, six Tractor candidates, usable iterator runtime 0/18 and shell callback prerequisites remain visible alongside the four completion milestones.

### Three excluded public namespace objects

The three deliberately excluded objects now have distinct source/stub dispositions. The traversal-demands object is created from a companion class with an empty body and assigned seven integer constants; all seven match the existing stub fields. The public PDG logger is assigned through logging.getLogger(__name__) and already uses logging.Logger in the stub, so it is a binding to a foreign contract. Neither establishes a missing SDK method cohort.

The cvar source forwards _hou.cvar; unchanged frozen metadata identifies a swigvarlink proxy, and the existing stub supplies an enum-value lookup contract. No proxy attribute was evaluated. Its accessible names, exhaustive contents and runtime value types remain unestablished; the annotation is not proof of those properties. Any further inspection needs a concrete descriptor-safe question.

The three fixed source hashes match prior censuses within 8 MiB/file, 16 MiB total and 200,000 AST-node/file bounds. These are source/stub classifications with stored type metadata, not arbitrary initialization effects or final runtime identity. No SDK import, native child, wheel, installation, third-party dependency or merge was needed. Newly typed owners, existing-signature/property improvements and native/installed API-call usage deltas are zero. Historical counts stay 657 native / 696 installed row links, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows.

Full public unique denominator remains unknown. The four completion milestones and UI, compiled/lazy/DSO, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain visible. Next have the sole medium reviewer assess remaining stored excluded-instance type groups and concrete discovery prerequisites before selecting the smallest next discovery or usage task.

### Function code-location provenance

One reviewed two-core metadata child completed in 12.88 seconds through the existing licensed helper after the zero-concurrent-Hython and >=8 GiB memory gates. It preserves all 45,705 prior exposure records and fields as a multiset, excluding process-local canonical binding labels from cross-child identity comparison. Traversal imports no new module; scene and protected source remain unchanged. The collector adds only fixed CPython function/code descriptors for filename, first line and qualified name; target functions, closures, function globals, constants and bytecode are not inspected or executed.

All 454 function exposures have dispositions: 368 direct source-location correspondences, 15 local helper-code correspondences, 28 unsupported builtins and 43 unmatched filenames. The 383 corresponding exposures map to 357 distinct source definitions (355 direct and two local), while 434 observed function-instance groups remain separate. Exact full filenames, qualified names and decorator-aware AST first lines are compared across 143 pinned source files, 10,626 function definitions and 5,775,939 bytes. Portable evidence paths are explicitly relative to HFS; raw native/index hashes bind the full-path comparison.

A location match is neither bytecode/body equivalence nor established ownership or runtime behavior. Code can be replaced; different closures can share it. Eight Python-function name metadata comparisons disagree with code qualified names. Every function owner remains unset; the existing 8,848 established method-owner total is unchanged. Seven fixture groups cover misleading/replaced/shared code, decorators, locals, filenames, ambiguity, builtins and caps; all 92 deterministic tests pass. The prior collector reference is frozen at its prechange revision and old native/installed evidence remains preserved.

The 43 unmatched locations split into 31 rows in three SDK public-contract dependency files and 12 in bundled standard-library files. Next assess those three exact dependency sources—hwebserver.py, houshfs.py and haio.py—and reuse this native run for static correspondence. Location alone does not determine ownership, so wrapped/generated/foreign roles remain explicit. No new child, wheel or installation is needed for that selection.

Newly typed owners, existing-signature/property improvements and native/installed API-call usage deltas are zero. Historical counts remain 657 native / 696 installed row links, 166 cumulative newly typed owners and 499 unresolved identities across 9,744 rows. The full public unique denominator remains unknown. All four completion milestones and UI, compiled/lazy/DSO, Tractor, usable iterator runtime 0/18 and shell callback prerequisites remain visible. No third-party dependency or merge.

### Public dependency function locations

The three-source follow-up pins hwebserver.py, houshfs.py and haio.py through existing source precedence and reuses the reviewed native metadata run. All 31 selected function exposures move from unmatched filenames to direct source-location correspondence; all 31 public routes already have annotations. The combined fixed index contains 146 source files and 11,033 function definitions. All 454 exposures retain dispositions: 399 direct correspondences, 15 local helper-code correspondences, 28 unsupported builtins and 12 unmatched bundled-library locations.

A bundled-library filename does not establish a foreign owner, and a location match does not establish bytecode equivalence, immutable identity, unique ownership or behavior. Function owners remain unset; 8,848 established method owners are unchanged. This closes one finite provenance boundary without importing SDK modules, running another native child or changing stubs or the installed wheel.

Newly typed owners, existing-signature/property improvements and native/installed API-call usage deltas are zero. Cumulative newly typed owners remain 166; historical row links remain 657 native / 696 installed, with 499 unresolved identities. The full public unique denominator remains unknown. The four completion milestones remain inventory/aliases/exclusions, unique-owner annotations, separate finite native and actual installed usage, and reproducible generation/package/regressions. A fresh declaration check finds zero remaining gaps among the original finite annotation-audit routes; that historical snapshot is not a current defect list. The sole medium reviewer prioritizes a static installed UI prerequisite assessment before another usage-only slice: inspect launcher/startup hooks, Qt/plugin and licensing requirements, then review an isolated bounded fixture before any launch. Application startup, UI availability and a usable target pane/widget are separate gates; existing Qt plugin files alone prove none of them. Compiled/lazy/DSO, Tractor, iterator runtime 0/18 and shell callback prerequisites remain visible.

### Installed UI prerequisite assessment

The installed launcher and packaged command/startup documentation support foreground manual-cook startup, two threads and an explicit script after waitforui. The bundled offscreen platform plugin resolves its current shared-library dependencies. Neither fact proves platform initialization, an application license, hou.ui availability or a usable NetworkEditor. No UI application was launched in this assessment. The prepared probe records each prerequisite separately, creates only a standalone checkbox, reads existing pane availability, compares the hip path and dirty flag and requests a prompt-free exit. Those hip values are not a complete scene digest. Probe completion, application readiness and NetworkEditor availability are separate results. A reviewed isolated launcher must enforce fresh preferences, the existing licensing helper, one child, two cores, >=8 GiB available memory, a parent deadline and process cleanup before any execution.

Current declaration resolution finds zero remaining gaps among the original finite audit routes; the original audit snapshot is historical. UI discovery can expose routes absent from loaded-only inventory and missing native proof, so its prerequisite assessment outranks another usage-only slice or further library-location provenance. Newly typed owners, signature/property improvements and native/installed API-call usage deltas are zero. Cumulative newly typed remains 166; historical links remain 657 native / 696 installed and 499 identities unresolved. Full public unique denominator remains unknown. Inventory, unique-owner annotations, independent finite native/installed usage and reproducible package/regressions remain separate completion milestones.

### Isolated UI prerequisite result

One reviewed isolated two-core offscreen application attempt ended after 35.06 seconds with exit code 139, before the waitforui probe ran. The log reports no usable Vulkan device and a listed software device missing VK_KHR_external_semaphore_fd, followed by a segmentation fault. Application readiness, NetworkEditor availability and checkbox creation remain unproved; no UI inventory or API-call usage is counted. This renderer failure is not evidence that credentials are unavailable.

The launcher passed six synthetic process-lifecycle cases and five shared-endpoint cases before the sole medium execution review. The actual owned process group and native application children are gone, protected source is unchanged, and independent restoration under the existing licensing lock successfully selected and read back the cloud endpoint. Available memory exceeded 8 GiB at launch. The raw failed log, receipt, exact launcher, probe and result hashes are retained. No unchanged retry is justified.

Next, use the reviewed fixed-archive public documentation census without native execution, and inspect installed renderer prerequisites before proposing a changed UI attempt. Documentation candidates are not runtime owners or missing APIs. All typing/signature/property and native/installed API-call deltas are zero: cumulative newly typed remains 166, historical row links remain 657 native / 696 installed, unresolved identities remain 499 and the full public unique denominator remains unknown. No wheel, installation, dependency, Hython or merge.

### Packaged public documentation census

The version-pinned hom.zip contains 967 members totaling 3,722,934 uncompressed bytes. The bounded scanner reads 920 hou text pages in memory without extraction: 872 page identities/types are recognized and 48 metadata forms remain unsupported. It records only names, roles, source lines and hashes from explicit page headers and supported sections outside code examples; no prose bodies or signatures are copied. Duplicate/unsafe paths, unsupported encoding and archive/member/byte caps fail closed. Eleven focused fixtures pass, including reproduced nested-example and inline-close failures before their fixes.

Recognized records total 7,571: 5,699 methods, 922 functions and 950 enum values; no property heading is recognized. These contain 7,449 distinct documented spellings, which are not unique runtime owners. Of 6,621 function/method records, 5,987 resolve through the existing index to already annotated declarations and 634 do not resolve. The 435 unsupported headings remain visible. Inheritance, aliases, stale documentation and UI/compiled surfaces can explain correspondence gaps; unresolved records are not proven missing APIs or annotation defects.

Exact names for 1,101 documented records fall outside the frozen observed-name cohort. This is a finite candidate boundary beyond loaded-only discovery, without another native child or SDK import. It does not establish availability, runtime ownership or behavior; every owner remains unset. The failed UI attempt remains preserved and will not be retried with unchanged renderer inputs.

All newly typed, existing-signature/property and native/installed API-call usage deltas are zero. Cumulative newly typed remains 166; historical row links remain 657 native / 696 installed and unresolved identities remain 499. The full public unique denominator is unknown. Next classify all 48 unsupported page metadata records and support only narrowly verified forms with fixtures. The 124 newly rejected malformed or unsupported headings remain unsupported. Keep the 634 unresolved callable records as correspondence candidates, retaining independent inventory, owner annotation, native/installed usage and package/regression completion milestones. No wheel, installation, dependency or merge.

### Verified documentation metadata formats

All 48 previously unsupported pages now have before/after dispositions. Syntax-only normalization recognizes 37: one leading UTF-8 byte-order mark, zero or one space before the closing title equals sign, and an empty call suffix only on homfunction titles. The overlapping flags are 31 byte-order marks, 10 closing-space differences, one empty call suffix and 11 header/path identity mismatches. Those 11 identity mismatches remain unsupported; no runtime or stub alias is inferred. Repeated/interior byte-order marks, nonempty/class call suffixes, duplicate titles and mismatched paths are negative fixtures. All 13 focused fixtures pass, and all 124 previously rejected headings remain rejected.

The 37 pages add 173 documented records, comprising 144 methods and 29 functions. Current metadata recognition is 909/920 pages; 7,744 records contain 7,622 distinct documented spellings: 5,843 methods, 951 functions and 950 enum values. Properties remain a separate zero-recognized measure. Of 6,794 callable records, 6,146 resolve to existing annotated declarations and 648 remain outside the resolver index; 1,126 records are outside frozen observed names. These are correspondence candidates, not missing APIs, unique owners or typing defects. The original baseline is retained with its scanner/test source revisions frozen; the new delta and pinned raw report bind current totals.

All new typing/signature/property and native/installed API-call usage credit is zero. Cumulative newly typed remains 166, historical links 657 native / 696 installed and unresolved identities 499. Full public unique denominator is unknown. Next assess the 11 explicit header/path mismatches, then select a finite callable correspondence cohort. Preserve the unresolved UI Vulkan prerequisite; no unchanged UI retry, SDK import, native child, wheel, installation, dependency or merge.

### Documentation title and path disagreements

All 11 retained page-identity mismatches now have separate title/path dispositions: nine filenames have a trailing underscore absent from their title, one differs in Colour/Color spelling and one differs in namespace. Nine explicit title spellings match existing annotated declarations and frozen observed names. All 11 filename-derived spellings are outside those cohorts. This documents disagreement; it creates no runtime alias and establishes neither canonical ownership nor API-call usage.

The two unresolved title spellings are hou.pixelColorInFileByUV and hou.variable. Next inspect those exact candidates against pinned primary source and frozen stored bindings before claiming a missing API or typing defect. The scanner still rejects all 11 mismatches; its 909 recognized pages, 7,744 records and 648 unresolved callable records are unchanged. All 124 previously rejected headings remain rejected. This explicit-title accounting is separate from those scanner totals.

All newly typed, signature/property and native/installed API-call usage deltas are zero. Cumulative newly typed remains 166, historical links 657 native / 696 installed and unresolved identities 499; full public unique denominator remains unknown. No SDK import, native child, unchanged UI retry, stub change, wheel, installation, dependency or merge.

### Two documented function candidates

The two title candidates and three spellings—hou.pixelColorInFileByUV, hou.pixelColourInFileByUV and hou.variable—have no matches in the selected source bindings, initializer/factory forwarding records, exact string literals, frozen stored names or declaration index. The fixed sources are hou.py, houcppportion.py and houpythonportion/__init__.py through existing source precedence. All three source hashes verify; file/total-byte and AST caps pass without importing or executing SDK code.

This establishes only that the names were not found in those selected cohorts. It does not establish runtime absence, removal or a typing defect; dynamic bindings, wildcard imports, compiled/lazy/DSO exports and UI availability remain boundaries. No alias or canonical owner is inferred. Keep the two candidates distinct from the 11 documentation title/path disagreements and 648 unresolved callable records. Next assess the fixed 153-page PDG documentation cohort using the same narrow scanner before another usage-only slice.

All newly typed, existing-signature/property and native/installed API-call deltas are zero. Cumulative newly typed remains 166, historical row links 657 native / 696 installed and unresolved identities 499; full public unique denominator unknown. Existing actual installed and finite native API-call proof is unchanged. No stub/scanner change, native child, unchanged UI retry, wheel, installation, dependency or merge.

### Packaged PDG documentation discovery

The fixed installed tops.zip archive now has dispositions for all 153 pdg text pages: 151 recognized and two retained title/path mismatches. Sibling pdgd/pdgutils and tutorial pages are excluded. The existing bounded scanner supports explicit PDG page types while preserving its default hou grammar, byte/path limits and no-extraction behavior. All 15 focused fixtures pass.

The 990 documented records contain 970 spellings: 639 methods, 18 functions and 333 enum values. Of 657 callable records, 558 resolve to already annotated declarations and 99 remain outside the resolver index. Explicit internal tags are retained: 35 pages contain 70 records, including 59 callables (58 annotated, one unresolved). The remaining 598 callable records comprise 500 already annotated and 98 unresolved. These are correspondence counts, not unique public-owner counts or proof of typing defects. All 451 unsupported headings remain unsupported; property-like entries under methods are not guessed as methods or properties. No property records were recognized.

Only two supported documented records are absent from frozen stored names: SchedulerBase.workItemResultServerAddr and setWorkItemResultServerAddr. Stored-name matches do not establish canonical owners or API-call behavior. Next assess these two spellings and the two title/path mismatches before selecting a larger unresolved cohort.

Newly typed owners, existing-signature/property improvements and native/installed API-call usage deltas are all zero. Cumulative newly typed remains 166; historical native links remain 657, installed links 696 and unresolved historical identities 499. Full public unique denominator remains unknown. Inventory/alias disposition, per-owner annotations, independent native/installed usage and reproducible packaging remain separate completion milestones. No new native child, UI retry, stub change, wheel, installation, dependency or merge; existing installed and native proof is reused unchanged.

### Four PDG documentation discrepancies

All four candidates from the PDG census now have pinned dispositions. WorkItem.Serialization has an explicit nested declaration and a stored class alias pointing to BatchWorkItem.Serialization. The stored traversal representative does not change declaration ownership. The internal-tagged BatchWorkItem.BatchSerialization title is absent from the selected direct nested declarations and exact stored names; inheritance from WorkItem does not establish that differently named alias or global runtime absence. Both page title/path mismatches remain unsupported by the scanner.

The two documented SchedulerBase result-server methods instead have same-name source functions and already annotated declarations on pdg.scheduler.PyScheduler. Five stored exposures per method identify PyScheduler as their defining owner, including the public PyScheduler route and four inherited scheduler routes. This is a documentation correspondence discrepancy; it does not justify moving methods, creating aliases or claiming a typing defect. Three fixed source/declaration files are pinned; no SDK code is imported.

The complete 153-page census and its 451 unsupported headings are unchanged. All new typing/signature/property and native/installed API-call usage credit is zero. Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499; the full unique public denominator remains unknown. Next reconcile the 91 attribute and five event-handler routes through existing owner evidence. No new native child, UI retry, stub change, wheel, installation, dependency or merge.

### Inherited PDG documentation routes

All 96 selected documentation routes now reconcile through frozen defining-owner metadata: 91 attribute routes across seven classes and five event-handler routes on Node and WorkItem. All are inherited; descriptor kinds comprise seven staticmethods and 89 instancemethods. They resolve to 94 distinct, already annotated declaration owners, all present in the earlier loaded-owner evidence. This adds zero unique owners or newly typed signatures.

The original spelling-based census totals remain unchanged. This separate owner disposition adds no inheritance rule to the resolver and infers no owner from documentation. Internal-tagged records, two unsupported metadata pages, two SchedulerBase discrepancies and all 451 unsupported headings remain separate. Existing annotation and stored ownership do not prove API-call behavior or actual installed validation.

New typing/signature/property and native/installed API-call deltas are zero. Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499; the full unique public denominator remains unknown. Next assess a finite shape cohort among unsupported headings against existing descriptor metadata, without changing accepted grammar or guessing roles from section labels. No SDK import, native/UI retry, stub change, wheel, installation, dependency or merge.

### Unsupported PDG value headings

All 402 selected unsupported value-like headings have exact-name dispositions against stored descriptors and current declarations, including all 39 internal-tagged records. Every candidate is already in the frozen name cohort. Stored records comprise 378 properties, 22 opaque constant/unbound descriptors and two callables. Existing declarations comprise 293 property accessor names, 107 annotated fields and two already annotated methods. Of the fields, 85 correspond to stored properties and 22 to constant/unbound descriptors. These categories do not automatically establish defects or full type adequacy.

The two callables are FeedbackBegin.isFeedbackAttribs and isFeedbackFiles. Their headings lack call syntax, so assuming every such heading was a property would misclassify them. Roles come from stored descriptors and declarations, not documentation sections or displayed type text. All accepted scanner records and all 451 unsupported statuses remain unchanged; 40 call-like and nine other PDG headings remain separately visible.

No new owners, typing/signature/property improvements or native/installed API-call credit are claimed. Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499; the full unique public denominator remains unknown. Next assess remaining unsupported heading shapes with priority for candidates outside frozen names. No SDK import, native/UI retry, stub/scanner change, wheel, installation, dependency or merge.

### Remaining documentation heading discovery

All 492 remaining unsupported headings now have separate dispositions: 443 hou and 49 PDG, including 15 explicitly internal-tagged records. Candidate extraction leaves accepted scanner grammar unchanged. Of these records, 408 match stored names, 29 lie outside that loaded cohort, and 55 have no supported name prefix. Declaration categories are 165 callable correspondences, 256 annotated fields, nine property accessor names and seven candidates outside selected indexes; the 55 unparsed headings remain unresolved. These are metadata categories, not canonical owner or behavior counts.

The 29 outside-name candidates have individual dispositions. Twenty-one have annotated field declarations and one an already annotated callable. TreeView.contextMenuAboutToOpen has an annotated helper field and an explicit lexical TypeAlias binding outside current resolver support; runtime alias/owner identity is not promoted. These 23 UI candidates still lack new native proof, and the Vulkan prerequisite remains open. Six spellings on FileTypeInfo, HandleType and NodeBundle need selected-source correspondence checks. None is automatically a missing API or typing defect.

New typing/signature/property and native/installed API-call deltas remain zero. Cumulative newly typed is 166, historical native links 657, installed links 696 and unresolved historical identities 499; full unique public denominator remains unknown. Next disposition the six source candidates, preserving UI and unparsed-heading limits. No SDK import, native/UI retry, scanner/stub change, wheel, installation, dependency or merge.

### Six documented hou source candidates

All six FileTypeInfo, HandleType and NodeBundle spellings have selected-source dispositions. None matched exact owner-scoped bindings, owner-name bindings, initializer targets, supported companion registrations, existing declaration routes or exact frozen names. The comparison reuses complete bounded primary/companion records after verifying 84 source hashes and 4,533,084 bytes, including the fixed houcppportion shim. These negative results do not establish global runtime absence, removal or a typing defect. Similar names such as Bundle do not establish aliases.

No declarations are added from documentation alone. The 23 UI annotation/prerequisite candidates remain separate, with no unchanged renderer retry. Next disposition the remaining 55 unparsed headings: 21 explicit enum/value candidates and 34 navigation references, preserving their separate roles rather than treating each as an API owner gap.

New typing/signature/property and native/installed API-call deltas are zero. Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499; full unique public denominator remains unknown. No SDK import, native/UI retry, stub/scanner change, wheel, installation, dependency or merge.

### Final documentation heading shapes

All 55 previously unparsed headings now have dispositions: 34 navigation references under related/subtopics sections and 21 explicit value-name candidates. Navigation references do not create owning API declarations. All 21 value names match existing annotated fields; 12 have stored opaque constant/unbound-descriptor records and nine Qt names remain outside frozen names with UI native prerequisites open. Documentation syntax does not establish runtime types or roles.

The current 894 unsupported headings (443 hou plus 451 PDG) now have disposition accounting through the separate finite reports, while accepted scanner grammar and all unsupported statuses remain unchanged. This is not public API completeness or a canonical unique-owner denominator. No new owners, typing/signature/property improvements or native/installed API-call credit are claimed.

Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499; full public unique denominator remains unknown. Next reassess current PDG imported-class/source route gaps using existing mechanisms before another usage-only slice. No SDK import, native/UI retry, stub/scanner change, wheel, installation, dependency or merge.

### Current PDG class routes and import origins

The refreshed class-route comparison now matches 117/123 imported routes; the remaining six are the known Tractor-dependent routes. All 107 direct source classes are present in the index. Class presence and resolver equality do not prove annotation adequacy, strict-checker exports or runtime availability.

All 314 other import-origin records have separate provenance dispositions: 19 already indexed functions, 74 selected SDK module-source candidates, 210 standard-library-named roots, four external-package-named roots, two legacy Queue imports, four SDK source-prefix candidates outside selected roots and one earlier SDK sibling-module correspondence. The four outside-root SDK prefixes are two hou imports and hutil.Qt.QtCore / QtWidgets; the sibling correspondence is tbdeadline_utils. These are source/provenance candidates, not new public owners. Standard-library name-table matches do not prove actual native origins, and external/legacy import availability remains unproved.

All 59 original source hashes match using existing extra-root precedence; hou and hutil.Qt prefix inputs bring the pinned set to 61 files and 5,307,664 bytes. Next assess actual installed typing providers for the two hutil.Qt imports using existing mechanisms, while retaining source-prefix and runtime-origin limits. No third-party installation is authorized by this checkpoint.

New owner/typing/signature/property and native/installed API-call deltas are zero. Cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved historical identities 499. Full unique public denominator remains unknown. Inventory/aliases/exclusions, per-owner annotation, independent finite native/installed usage and reproducible packaging/regressions remain separate completion milestones. No SDK import, native/UI retry, stub/scanner change, wheel, installation, dependency or merge.

### Installed Qt callers with SDK dependency types

The isolated consumer resolves the PDG save-dialog Qt fields as Any when PySide6 dependency types are absent. The existing installed checker now offers an explicit opt-in SDK type directory. It verifies the installed project providers and all wheel bytes, plus the actual SDK QtCore/QtWidgets provider paths and hashes and py.typed hash. Only PySide6 dependency diagnostics are suppressed; caller and project-stub errors remain visible.

The default profile retains 78 positive fixtures, 627 exact errors, 26 project providers and 2,165 wheel files. The SDK profile passes 79 positive fixtures, 631 exact errors, 30 project providers and two SDK dependency providers. Seven new concrete type assertions cover save-dialog fields, text reads/writes, QSize.width and constructor inputs; four deliberate caller errors are detected. Three invalid SDK path configurations fail before consumer execution.

This is installed project stubs plus SDK dependency types, not proof of PySide6 installation in the candidate, dependency-stub cleanliness, native Qt behavior or UI availability. No stub, wheel or dependency changed and no package was installed. Six older checker-input fingerprints retain their pre-change source revision.

Newly typed, existing-signature and property improvements are zero; cumulative newly typed remains 166. Historical native links remain 657, installed links 696 and unresolved identities 499. The seven static assertions do not change those row counts or establish full usage. Full public unique denominator remains unknown. Continue the inventory-boundary assessment with the existing sole medium reviewer before another usage-only slice.

### Import prerequisites beyond the original PDG inventory

Seven public source modules were absent from the source census's original loaded inventory: pdg.hda, hda.ropconfig, hda.ropwrapper, hda.savehda, pdg.parms, types.schedulers.prtractor and utils.simple_mq. This is historical inventory membership, not a claim of current runtime absence. Later simple_mq import/identity proof is already available and is reused.

A bounded source assessment separates direct module/class/definition call candidates and imports from function bodies. RopWrapper creates a scene node in its class body, while its command-line calls remain main-guarded. Save-dialog code retains Qt/UI prerequisites and prtractor retains external Tractor imports. RopConfig has no direct scope calls or imports; parms has only os/errno imports and no direct scope calls. Those facts select a focused later observation, not a transitive import-safety claim.

The selected 59 source modules exactly match 59 stub modules. Current source function records reconcile as 823 already indexed/annotated and six special-method index omissions across 829 records. Existing representation/class-route proof is retained; those omissions are not six demonstrated typing gaps. Full public unique denominator remains unknown.

Next prepare bounded normal imports and native/installed callers for minimal RopConfig configuration and three pure parms path helpers. Exclude RopWrapper scene effects, sectionoverrides file reads and resolveOutputFilenameParm directory creation. Use existing launcher/checker mechanisms and the sole medium reviewer. New typing/signature/property/native/installed deltas are zero; cumulative newly typed remains 166, historical native links 657, installed links 696 and unresolved identities 499. No SDK import, native/UI run, wheel, installation, dependency or merge occurred in this assessment.

### Minimal ROP configuration and pure path helpers

Normal imports of pdg.hda.ropconfig and pdg.parms match the exact reviewed SDK sources. One native child passes four selected callable owners: minimal RopConfig construction and getBaseOutputDir, pathHasExtension and appendPathExtension. Independent constructor/default/folder readbacks and six path-string cases pass. Shared class lists and the stated scene snapshot are preserved; sectionoverrides file reads, directory creation and asset generation are excluded.

Actual installed checks pass 11 new concrete type assertions and seven exact deliberate errors. The default profile passes 79 positive fixtures, 634 errors and 28 own providers; the SDK profile passes 80, 638 and 32 own providers plus two SDK providers. Both match all 2,165 wheel stub files. The existing wheel is unchanged and was not reinstalled. The two new module providers resolve from the actual candidate installation.

These are four additional already annotated source owners outside the original frozen 8,848-owner cohort, with no historical-row correspondence. Native and installed evidence each gain four selected source owners; this does not change the historical 657 native / 696 installed links or 499 unresolved identities. Newly typed/signature/property deltas are zero and cumulative newly typed remains 166. Full unique public denominator remains unknown; minimal cases do not establish complete RopConfig behavior.

The next reviewed task covers absolute-path resolveOutputFilenameParm behavior using a real owned PythonScheduler and owned temporary paths. Check directory creation, repeated acceptance, unchanged filename and actual OSError readbacks. Relative paths, token expansion and job/cook/server activity remain excluded. No merge.

### Python scheduler inputs and owned output paths

The output-path helper resolveOutputFilenameParm accepted real Python scheduler wrappers, but its annotation only accepted the compiled SchedulerBase. Its existing signature now also accepts the existing PyScheduler type through a private import. The durable overlay and focused existing merger preserve the other three helper declarations and avoid adding a public export.

One changed, reviewed native child passes three absolute-path cases: create missing parent directories with a real Python wrapper, repeat using its compiled backing scheduler, and preserve an owned blocker file while recording NotADirectoryError errno 20. The helper returns the unchanged filename and creates no output file. The initial fixture's false inheritance assumption stopped before any helper call; its failed receipt and the original installed type rejection remain preserved. The passing child records the real type hierarchy before assertions.

Final actual installed checks pass two new type assertions and four exact deliberate errors. The default profile passes 80 positive fixtures, 638 errors and 28 own providers; the SDK profile passes 81, 642 and 32 own providers plus two SDK providers. Both verify all 2,165 stub files against the final wheel fdaf27dd91e5301645016b67548abdf0e9620737dce863af17a2adbfc2d5905c. It was installed offline without dependencies in the existing isolated uv-managed consumer; unchanged native evidence was reused after mechanical generated-import cleanup.

This improves one existing signature and adds one supplemental native/installed source owner, completing the selected five-owner source cohort at 5/5 for both measures. Newly typed remains zero for this task and 166 cumulatively. Historical 657 native / 696 installed links, 499 unresolved identities and the frozen 8,848 loaded-owner cohort remain unchanged. The full unique public denominator is unknown. Absolute owned paths and partial scene/context cleanup do not establish relative/token behavior, universal job inactivity, full scene preservation or complete scheduler behavior. The next priority assessment compares controlled ROP-wrapper discovery with further usage-only slices; UI and external dependency prerequisites remain separate. No merge.

### Controlled ROP-wrapper discovery

The source census identified pdg.hda.ropwrapper outside the original loaded inventory. Its class body creates a TOP network during import. The sole medium reviewer selected this explicit availability gap before another usage-only slice. One reviewed native child pinned the exact SDK source, required an existing /tasks and absent module/target node, then observed the normal import creating exactly one new TOP node. Cleanup removed that exact node and preserved immediate child handles and context names. Partial-import cleanup recovers only a unique expected new node; ambiguous changes fail. Observed dirty flags were both true, with no full-scene or dirty-restoration claim.

The existing capped collector inspected one module and one class. Stored Python code metadata identifies three already typed owners: RopWrapper.__init__, wrapRopsFile and wrapRopsJson. Imported RopConfig and foreign modules are excluded. None of the three methods was invoked: this earns runtime availability/identity evidence and zero native method-usage credit. Asset generation and cooking remain unproved.

Actual installed checks pass three new type assertions and four exact deliberate errors through the installed ropwrapper provider. Default totals are 81 positive fixtures, 642 errors and 29 own providers; the SDK profile has 82, 646 and 33 own providers plus two SDK providers. Both match all 2,165 unchanged wheel stub files; no reinstall. The initial expected-column typo and failed output-directory reuse are preserved without passing credit. SDK dependency and non-native UI limits remain.

Newly typed, existing-signature and property deltas are zero; cumulative newly typed stays 166. Three additional source owners gain installed call-shape evidence only. The prior selected helper cohort remains native 5/5 and installed 5/5, with ROP-wrapper native API usage 0/3 and runtime identities 3/3 kept separate. Historical 657 native / 696 installed links, 499 unresolved and the original 8,848 loaded-owner cohort remain unchanged. The full unique public denominator is unknown. Next assess public star-import and assignment bindings in the existing 59-source-module cohort using the existing bounded AST census/resolver before another usage-only slice. No merge.

### Remaining PDG lexical source bindings

The reviewed source-only assessment classifies all 184 selected public records beyond direct functions and imported origins: 177 dynamic/value assignments, six wildcard-import records spanning seven locations, and one assignment alias. All 59 original source hashes match. Existing tools retain four conditional and four repeated records without inferring their final values. The 177 value records contain 180 locations: 152 constants, 12 calls, ten lists, four dictionaries, one binary expression and one comparison. An expression call is not proof its result is callable.

Of 184 records, 183 have lexical stub bindings. The sole missing name is pdg.hda.ropwrapper.args, assigned twice under the verified script-entry guard; it is not an established normal-import API omission. The timer_base_cls alias points lexically at threading.Timer, a foreign class in the frozen inventory, with zero project-owner credit. No concrete assignment typing defect was demonstrated.

All seven wildcard edges also appear in the stubs. The existing resolver mechanically projects 27 already annotated function routes, including six pdg.toplevel exposures with same-child canonical owner evidence. Direct source read resolves the other 21: pdgjob.pdgmq has an explicit 32-name export list, identical to its shipped stub, which excludes all seven projected functions. These 21 routes are resolver overreach, not established exports or missing annotations. Their proposed native follow-up is withdrawn. This dependency export-list read stays separate from the original 59-module cohort and does not enlarge its denominator.

The sole medium reviewer selected this finite discovery boundary before another usage-only slice. Next reconcile the 32 explicit exported names across the three wrappers, reusing existing class/record proof and checking actual installed visibility first. Separate 31 class exports from the blocking_events value; do not infer 96 new owners or schedule a native probe without a concrete remaining gap. No SDK import, new native run, installation or source declaration change was needed for this assessment. Prior unchanged native and actual installed proof remains intact. Newly typed/signature/property/native/installed usage deltas are zero; cumulative newly typed remains 166, historical links 657 native / 696 installed, 499 unresolved and the frozen 8,848-owner cohort unchanged. Full public unique denominator remains unknown. Inventory, per-owner annotations, native/installed usage and reproducible generation/package/regressions remain separate completion milestones. No merge.

### Explicit PDG event exports and installed equivalence

The original native snapshot already contains all 32 explicit pdgmq exports through callbackserver, eventdispatch and mqrelay. Its exact raw hash matches: 31 canonical classes, 62 same-child class alias relationships and three stored set-value spellings. Current class resolution maps all 93 class routes to the same 31 existing pdgjob owners. No fresh Hython run, target method or constructor call was needed; 96 spellings are not 96 new owners.

Actual installed callers pass 93 nominal class annotation equivalences and three blocking_events annotation reads. Expected set-union names come from the 20 literal source class names without executing the expression. Three excluded dumpEvent exposures and three incompatible return types produce six exact deliberate errors. The initial return-value column mismatch is preserved; corrected fresh-directory reports pass. The runtime value's identity and contents remain unproved, and static annotation checks are separate from native usage.

Default installed totals are 82 positive fixtures, 648 exact errors and 30 own providers; the SDK profile has 83, 652 and 34 own providers plus two SDK providers. Both verify all 2,165 unchanged wheel stub files. The existing checker adds only mqrelay provider and its base import; historical checker inputs retain their exact prior revision. No installation or new dependency. SDK dependency-only limits remain.

Newly typed/signature/property and native/installed method-usage deltas are zero; cumulative newly typed remains 166. Historical 657 native / 696 installed links, 499 unresolved identities and the original 8,848 loaded-owner cohort are unchanged. Full unique public denominator remains unknown. Next compare current inputs with the existing 499-row classification: 415 representation methods, 60 generated-record methods and 24 inherited/index cases. Retain unchanged dispositions and investigate only changed or unresolved correspondence; preserve independent inventory, annotations, usage and generation/package milestones. No merge.

### Headless PDG save-dialog owner discovery

The savehda module can be imported in headless Hython without a Qt application. Its four selected public owners have stored function code from the pinned SDK source, and QCreateSaveNodeDialog has the expected SDK QDialog base. No dialog/application constructor, target function/method, widget display, event loop, asset creation or UI renderer was invoked. This establishes selected owner availability, not UI readiness or API-call usage.

The Qt shim attempts 16 submodules: 14 loaded from SDK files and two were not loaded. Actual binding is PySide6, with no foreign binding or custom site configuration observed. File-backed providers remain under reviewed SDK roots and match hashes; eleven non-file support origins retain no provider provenance credit. The initial probe stopped on an overly strict real-file assumption before capturing owners; its exact child, log and result remain preserved. The changed child passed after separate review. Root immediate children and context names match before/after, which is partial scene evidence only.

Actual installed SDK-profile callers pass four accepted annotation shapes and four exact rejected inputs, totaling 84 positive fixtures, 656 exact diagnostics, 34 own providers, two SDK providers and all 2,165 wheel stub files. The initial direct instance.__init__ caller was rejected as unsound; the corrected fixture uses a normal constructor without suppressing errors. The unchanged default report remains 82 positives, 648 diagnostics and 30 providers. SDK dependency typing is not candidate PySide6 installation, dependency stub cleanliness or native UI proof. No wheel, installation or dependency change.

The existing 499 historical classifications were compared with current source inputs: 479 selected package class snapshots match and 20 external inherited dispositions remain. Twenty-five public parent correspondences are resolved using existing stored bindings, separately from defining-method ownership. This is a selected declaration screen, not full alias/MRO/import-resolution proof, and historical installed types remain historical.

New typing, existing-signature/property improvement and native/installed method-usage deltas are zero. Four stored-owner observations and four installed annotation assertions are separate measures. Cumulative newly typed remains 166, historical links 657 native / 696 installed, unresolved historical identities 499 and frozen loaded owners 8,848. Full public unique denominator remains unknown. Inventory/aliases/exclusions, per-owner annotations, finite native/actual installed usage and generation/package/regressions remain separate completion milestones. Next assess a concrete remaining public-discovery gap with the sole medium reviewer before another usage-only slice; UI, Tractor, iterator and shell prerequisites remain visible. No merge.

### Remaining simple_mq own methods and reverse source crosswalk

The existing 829 PDG source function records split into 135 module functions and 694 methods. Reusing earlier runtime and code-provenance records left 61 without recorded correspondence: 41 Tractor records with external prerequisites, and 20 simple_mq own methods. Earlier simple_mq export checks contained no method rows, so a reviewed fixed-dictionary observation addressed that concrete residual.

The new child records all 20 selected own members in four explicit classes, with exact code filename, qualified name and first-line matches to pinned source definitions. It unwraps staticmethod descriptors and groups function instances only within the child. No selected constructor/method, scheduler operation, subprocess, polling client or MQ service was invoked. Import initializes the disclosed SDK TLS default, with zero constructor/usage credit. Only simple_mq was newly loaded; immediate root children and context names match, which is partial scene evidence.

The finite crosswalk now accounts for all 829 records: 654 exact runtime routes, 102 recorded defining-owner spellings, 32 supplemental selected routes and 41 Tractor prerequisites. These are lexical correspondence dispositions, not 829 unique public owners or proof that code locations establish runtime identity. Shared/local function code, aliases and inherited owners remain separate; the three representation-method annotation/index dispositions are retained.

Actual installed default callers pass 20 accepted annotation shapes and 20 exact rejections, totaling 83 positive fixtures, 668 diagnostics, 30 own providers and all 2,165 wheel stub files. The unchanged SDK Qt profile is separately reused at 84 positives, 656 diagnostics, 34 own plus two SDK providers; its fixture set differs and does not prove candidate PySide6 installation, dependency cleanliness or UI behavior. No source declaration, wheel or package change.

Newly typed owners, existing-signature/property improvements and native/installed target-method usage deltas are zero. Twenty stored member observations and twenty installed annotation assertions remain separate. Cumulative newly typed 166, historical links 657 native / 696 installed, unresolved 499 and frozen loaded owners 8,848 remain unchanged. Full unique public denominator remains unknown. The 829-record source cohort is now dispositioned, so do not repeat it as an accounting-only task. Next assess a concrete remaining full-public discovery or annotation milestone with the sole medium reviewer; inventory, annotations, finite native/installed usage and generation/package evidence stay separate. UI, Tractor, iterator and shell prerequisites remain open. No merge.

### Remaining Houdini documentation names

The fixed expanded documentation cohort contains 648 unresolved callable-name records. Saved runtime defining-owner metadata points 19 to existing typed declarations, and two have opaque stored roles. Another 353 have unobserved parents and 274 lack a member under an observed parent. These are name-correspondence results, not 648 missing annotations.

Of the cohort, 579 records carry an explicit SDK `ni` status marker. Its meaning and API absence are not inferred: one marked route already has an observed typed inherited owner. Among 49 unmatched records without that marker, 43 have static correspondence to existing typed declarations: 16 NodeBundle documentation members to the SDK Bundle definitions, 23 TreeView methods to its private stub TypeAlias, two ViewerOverlay source overrides to typed base contracts, and two viewport getter documentation spellings to actual source definitions. These are not runtime alias or defining-owner identity proofs.

A reviewed headless metadata check covers the six remaining names: two PerformanceMonitor sampling methods, commitPendingKeyframes, currentSimulation, webServer.registerOpdefPath and TreeView.depth on its selected compiled implementation. The compiled TreeView has its own stored `depth` descriptor as well as a QtGui base descriptor; the other five names are absent from the checked headless dictionaries/MROs. Some class names are unavailable in stored class dictionaries, so these records do not establish canonical owner identity. The results are recorded in `tests/integration/hou-documentation-residual-evidence.json`. No selected API or constructor was invoked. Missing stored names do not prove API removal or absence in a UI session. The compiled class check does not establish the UI export or a return signature.

Two incomplete attempts remain separately hashed: the first could not load the Shiboken library before the compiled import; the changed setup loaded all six pinned SDK binding providers, but its readiness observer failed on a lazy Qt class dictionary lookup. Readiness for that second failure is unavailable. The final changed child uses the existing provider-verified readiness lookup, without wrapper imports, library-path edits, widget construction or a renderer retry. Initial application state was unavailable before QtCore loaded; the final readiness result and partial root/context preservation remain explicitly scoped.

No stubs, wheel or package changed. Unchanged actual installed default evidence remains 83 positive fixtures, 668 exact diagnostics, 30 own providers and 2,165 matched wheel files; the separate SDK fixture profile remains 84 positives, 656 diagnostics, 34 own plus two SDK providers. Their fixture sets differ. This task adds zero newly typed owners, signature/property improvements or native/installed method-usage links. Cumulative newly typed remains 166, historical links remain 657 native / 696 installed, unresolved historical identities remain 499, and the frozen loaded-owner cohort remains 8,848. The full public unique denominator remains unknown.

This named discovery boundary took priority over another usage-only slice. The remaining milestones are a versioned public inventory with canonical aliases and explicit exclusions; annotation status per unique owner with properties separate; finite native and actual installed usage with prerequisites; and reproducible generation/package/regression evidence. UI, Tractor, usable iterator and shell prerequisites remain open. The next concrete candidate is the compiled TreeView depth contract: a reviewed standalone offscreen Qt prerequisite could test it without launching the Houdini UI renderer. Existing inherited integer typing earns zero new-owner credit. The sole medium reviewer assesses feasibility and exact bounds before execution. No merge.

### Standalone TreeView expansion depth

The documentation residual pass found an own depth descriptor on the compiled QT_HighlightTreeView implementation. Before changing anything, actual installed callers confirmed the current inherited integer return and None setter result, with two exact misuse rejections. Thus this work establishes no missing annotation or signature improvement and earns zero newly typed credit.

One reviewed standalone offscreen QApplication and TreeView completed five method calls: read the initial integer depth, set/read 3, and set/read 0. Both setters returned None and both reads returned the requested integer. The compiled class provider/name were observed as hou.qt / QT_HighlightTreeView. The widget and application were disposed independently; no owned process remained and the licensing endpoint was restored/read back. The run took 13.656 seconds on two cores with the memory gate. Root children/context names were preserved as partial scene evidence.

No show call, event loop, model reset, Houdini UI initialization or renderer was involved. This proves two supplemental compiled-method contracts in an owned standalone widget, not a complete public UI export, interactive session or resolution of the existing Vulkan prerequisite. Existing constructor and setter typing are preserved. No stub, wheel or package change was needed.

Actual installed SDK-profile evidence totals 85 positive fixtures, 658 exact diagnostics, 34 own providers and 2,165 matched wheel files. The checker verifies two SDK dependency providers; the same mypy log separately verifies the SDK QtGui provider used by the inherited type. No SDK dependency was installed in the consumer. The unchanged default report is separately reused at 83 positives, 668 diagnostics and 30 providers; fixture sets differ.

Supplemental selected compiled-method usage is 2/2, depth round trips 2/2, installed assertions 2/2 and exact rejections 2/2. Historical map links remain 657 native / 696 installed, unresolved historical identities 499 and frozen loaded owners 8,848. Newly typed, signature and property deltas remain zero; cumulative newly typed remains 166. Full public unique denominator is still unknown. The next discovery candidate is the five explicit SDK assignments from compiled Qt classes into hou.qt, inspected without importing the UI wrapper or claiming that a headless implementation proves the public UI export. The sole medium reviewer assesses that finite boundary before another usage-only slice. UI, Tractor, iterator and shell prerequisites remain open. No merge.

### Compiled Qt model contracts

Public-source discovery found five explicit assignments from compiled Qt classes into hou.qt. Actual installed callers then exposed two representation defects: AbstractAttributeModel was absent, and the empty MixerFilterProxyModel declaration hid its typed model methods. The final overlay and generated stub now reuse the existing typed compiled classes through two aliases. Constructors, subclasses and concrete inherited returns are preserved. These are restored public typing routes, with zero newly typed unique owners and zero signature/property improvements; cumulative newly typed remains 166.

One reviewed headless metadata run completed five compiled classes and 140 selected member rows: 86 declared on the selected class, 54 inherited; 117 callable records, 19 constants/unbound descriptors and four nested classes. These are metadata records, not a unique-owner denominator or method usage. No application or widget was constructed and no target method was called. SDK source assignments do not establish observed public UI exports, and the separate Houdini UI/Vulkan prerequisite remains unresolved.

The existing merger passed an exact empty-class transition guard, repeated byte-stability, duplicate-name checks and an unrelated-declaration AST comparison. This is a focused saved-baseline transition plus synthetic fresh-input check, not whole-module native regeneration. The reviewed wheel changes only hou-stubs/__init__.pyi; all 2,165 packaged stub files and markers match source. It was installed offline without dependencies into the existing isolated uv consumer under standing own-package authority; no third-party package was added.

Actual installed SDK-profile checks pass 86 positive fixtures and 666 exact diagnostics, including 11 model type assertions, six constructor forms, two subclasses and eight deliberate misuses. The checker verifies 34 own providers and two SDK dependency providers; the same mypy log also verifies the installed _houqt stub and SDK QtGui/Shiboken providers. The separate preserved default profile passes 83 positives, 668 diagnostics and 30 own providers. Both compare all 2,165 installed package files to the candidate wheel. Static callers are annotation evidence, not runtime model behavior or SDK dependency cleanliness.

Completed ratios: compiled metadata 5/5, restored model routes 2/2, installed type assertions 11/11, exact rejections 8/8, constructor forms 6/6 and subclasses 2/2. Historical map links remain 657 native / 696 installed, unresolved historical identities 499 and the frozen loaded-owner cohort 8,848. Full public unique denominator remains unknown. The original map source_revision, input hashes and declaration locations remain historical snapshots; the new evidence separately pins 105 current scoped stubs and the exact two alias locations. No historical proof is relabeled current.

The next assessed candidate is SearchLineEdit.init: compiled metadata and an existing typed implementation expose it, while the public stub does not declare it. Actual installed failure and preservation checks must determine whether a further route repair is justified before another usage-only slice. UI, Tractor, iterator and shell prerequisites stay visible. No merge.

### SearchLineEdit initialization contract

The compiled Qt discovery found an init method on SearchLineEdit that was omitted from its public stub. The existing compiled stub already declares init(QIcon | None) -> None. Actual installed callers reproduced four diagnostics for the two valid annotation shapes. One method has now been added through the existing overlay and merger, retaining the public class, constructor and all unrelated declarations. Repeated focused merging and a synthetic fresh-input check pass; this is not whole-module native regeneration.

The reviewed own wheel was installed offline without dependencies in the existing isolated uv consumer. Actual installed SDK-profile checks pass 87 positive fixtures and 671 exact diagnostics, with 34 own providers, two SDK dependency providers and separately verified installed _houqt plus SDK QtGui/Shiboken providers. Four type assertions cover the two init forms and existing search methods; eight constructor forms including keywords and one subclass remain accepted. Five exact misuses include an invalid positional-only keyword. The preserved default profile independently passes 83 positives, 668 diagnostics and 30 providers. All 2,165 wheel/source/installed files match; fixture sets differ between profiles.

The unchanged native five-class metadata is reused: it observed the own compiled init descriptor but never called it. Thus selected native method usage remains 0/1; runtime acceptance, return behavior, public UI exports and renderer readiness remain unproved. No new Hython run, SDK dependency installation or UI prerequisite retry was needed.

Completed static ratios are restored method route 1/1, type assertions 4/4, init forms 2/2, exact rejections 5/5, constructor forms 8/8, subclass 1/1 and package files 2,165/2,165. This reuses an existing typed owner: newly typed, existing-signature/property and historical evidence-row deltas are zero. Cumulative newly typed remains 166, historical links 657 native / 696 installed, unresolved historical identities 499 and frozen loaded owners 8,848. Full public unique denominator remains unknown. Current evidence pins 105 scoped stubs; original map inputs and previous proof retain their historical snapshots.

The next bounded discovery candidate is the explicit public Python class imports in the same SDK Qt source module. The preliminary static cohort has 30 imports, 26 direct source classes and 180 public source method records: 152 direct declarations and 28 requiring inheritance/override checks. These records are not missing owners, runtime exports or newly typed credit. The sole reviewer assesses this source boundary before another usage-only task. UI, Tractor, iterator and shell prerequisites remain open. No merge.

### Public Qt source-class discovery

To expose public declaration defects beyond the loaded-only inventory, this pass followed 30 explicit public imports in the SDK Qt entry point. Twenty-six are direct source classes with literal public hou.qt assignment candidates; two imports are dependency helpers and two are compiled reexports assigned to private hou.qt names. All 30 source files are pinned. The selected entry-point names have no module-scope rebinding or conditional import ambiguity. Source correspondence is not observed runtime UI identity.

The classes contain 180 public method records. Of those, 152 have own stub declarations; this establishes name coverage only, not signature precision. The remaining 28 comprise 20 source overrides with existing typed SDK base correspondences, two previously dispositioned ViewerOverlay overrides, five allocator/constructor projections and one omitted destructor hook. Source overrides are not inherited defining owners. Allocator return identity/subclass equivalence remains unproved. No wrapper was imported, widget constructed or native child started.

Actual installed callers against the unchanged reviewed wheel reproduce five diagnostics: three Icon options omitted by its stub, the source ParmDialog keyword the_node versus stub node, and access to ToolTip.__del__. The cleanup hook was never invoked. The diagnostic check verifies all 2,165 installed/wheel files before exiting at the expected mismatch; it does not reach provider assertions and is not a new green caller report. Earlier passing SDK87-positive/671-diagnostic/34-own-provider and default83/668/30 reports are reused under their unchanged inputs, not extended to all 180 method records.

The fixed source import cohort is dispositioned 30/30, method-name records 180/180, own-declaration absences 28/28 and allocator projections 5/5. Newly typed, signature/property improvements and native/green-installed usage deltas remain zero. Cumulative newly typed stays 166, historical links 657 native / 696 installed, unresolved historical identities 499 and frozen loaded owners 8,848. Full public unique denominator remains unknown; current 105-file evidence scope is explicit.

The sole reviewer prioritizes the two constructor corrections because actual callers demonstrate concrete user-facing argument gaps. Added Icon parameter types must be grounded in the source/native binding declarations, not defaults alone. ParmDialog positional calls must remain accepted while the unsupported old node keyword is rejected. ToolTip.__del__ remains a separately dispositioned missing source hook with no public runtime identity or newly typed credit. Native constructor behavior and the existing UI/Vulkan, Tractor, iterator and shell prerequisites remain unproved/open. This discovery is a checkpoint in the full public goal; no merge.

### Qt factory constructor arguments

Actual installed discovery callers found four constructor diagnostics: Icon omitted three optional source parameters, and ParmDialog advertised node instead of the source keyword the_node. The overlay and shipped stubs now correct only these two existing signatures. Icon gains float device_pixel_ratio and optional string accent/tint names, grounded in explicit Python forwarding/defaults, generated native double/char-pointer declarations and the project's C++ type conversion rules. ParmDialog retains positional calls and existing types/defaults while using the_node; the unsupported old node keyword is rejected.

The existing merger passed repeated focused signature replacement, matching fresh canonical class insertion and an AST comparison showing all unrelated declarations unchanged. This is focused generation evidence, not whole-module native regeneration. The reviewed own wheel was installed offline without dependencies into the existing isolated uv consumer. Only the main hou stub changed; all 2,165 packaged source/wheel/installed files match.

Final actual installed SDK-profile checks pass 88 positive fixtures and 680 exact diagnostics, including 13 constructor forms and eight deliberate misuses. The earlier four constructor diagnostics disappear while the separate ToolTip.__del__ attribute diagnostic remains expected; the cleanup hook was never invoked. The checker verifies 34 own and two SDK dependency providers, with installed _houqt and SDK QtGui/Shiboken also verified from the actual mypy log. The first candidate check caught four wrong hand-written expected columns; exact caller tokens corrected them without source/wheel changes. The default regression profile independently passes 83 positives, 668 diagnostics and 30 own providers; fixture sets differ.

Completed ratios are signatures 2/2, original constructor diagnostics removed 4/4, installed constructor forms 13/13, exact rejections 8/8 and package files 2,165/2,165. Native constructor usage remains 0/2: source/binding declarations establish static argument contracts, not native acceptance, returned object identity or public UI export behavior. No new Hython, widget/application construction, dependency package or unchanged UI/Vulkan retry was needed.

The delta is two existing-signature improvements, zero newly typed unique owners and zero property or historical evidence-row improvements. Cumulative newly typed remains 166; historical links remain 657 native / 696 installed, unresolved identities 499 and frozen loaded owners 8,848. Current 105-file fingerprints are explicit and historical snapshots retain their original scope. Full public unique denominator remains unknown.

The next finite candidate is parameter-name parity within the already classified 152 direct source/stub method-name pairs: 149 have a matching name variant, and three ColorPalette methods use source ix versus stub index. Matching names alone do not establish defaults, types or semantic precision. Actual installed failure and a sole reviewer assessment are required before correction; native/UI behavior remains unproved. ToolTip cleanup stays separately dispositioned, with public runtime identity unproved and no native invocation evidence. UI, Tractor, iterator and shell prerequisites remain open. No merge.

### ColorPalette method keyword names and discovery checkpoint

Three actual installed calls failed because source methods name their first argument ix while the stubs advertised index. The overlay and generated stubs now use ix for ColorPalette.color, setColor and setSelectedIndex. Types, defaults, returns, positional calls and all unrelated declarations are preserved. Focused existing-merger replacement, repeated byte stability and fresh canonical class signatures pass; this is not whole-module native regeneration.

The reviewed local wheel was installed offline without dependencies in the isolated uv consumer. Actual installed SDK checks pass 89 positive fixtures and 687 exact diagnostics, including six keyword/positional type assertions and seven deliberate misuses. All three original keyword failures disappear. The default regression profile passes 83 positive fixtures and 668 exact diagnostics. Providers remain 34 own plus two asserted SDK dependencies in the SDK profile, and 30 own in default; actual installed _houqt and SDK QtGui/Shiboken providers are also verified. All 2,165 packaged stub files and markers match source, wheel and installed bytes. SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios: signatures 3/3, original installed keyword failures removed 3/3, accepted forms 6/6, exact rejections 7/7 and package files 2,165/2,165. Native method usage remains 0/3; no widget construction, new Hython or unchanged UI/Vulkan retry. The delta is three existing-signature improvements, zero newly typed unique owners and zero property or historical evidence-row improvements. Cumulative newly typed stays 166, historical native/installed links 657/696 and unresolved identities 499. The frozen loaded owner cohort is 8,848; the full public unique-owner denominator remains unknown.

At the requested discovery checkpoint, the fixed 152 direct Qt source/stub method pairs now have matching name/kind/required-or-optional variants. This does not establish types, default values, returns or runtime equivalence. A separate comparison of 50 existing source registration candidates outside the captured loaded inventory found 42 matching shapes and eight differences. The sole reviewer traced all eight differences to variadic forwarding wrappers: seven forward to no-argument constructors; createCheckBox forwards to the existing concrete Qt overload/property contract. These are eight forwarding adaptations, not eight defects. Existing CheckBox evidence is reused under its original scope. No new owner or native credit follows from this closure.

Four completion milestones remain open: a versioned full public inventory with explicit aliases/exclusions; precise annotations per established owner with properties separate; independent finite native and installed evidence with unmet prerequisites explicit; reproducible generation and package regressions. The next concrete candidate is matrix tuple return precision: current SDK documentation specifies fixed dimensions while existing stubs expose variable-length tuples. Installed failure, focused review and finite native observations must precede any precision correction. This outranks another usage-only slice because it can improve six existing public signatures using an explicit contract; it does not resolve the inventory denominator. ToolTip cleanup remains separately dispositioned, with public runtime identity unproved and no invocation; UI, Tractor, iterator and shell prerequisites remain. No merge.

### Fixed matrix tuple return dimensions

Matrix2, Matrix3 and Matrix4 documented fixed-size tuple results, but their asTuple and asTupleOfTuples annotations accepted any length. Six exact installed type assertions reproduced this loss of precision. Their canonical overlay and shipped return annotations now describe 4/9/16 flattened floats and 2/3/4 rows of 2/3/4 floats. Arguments, constructors, other methods and state serialization are unchanged. The existing merger passes focused replacement, repeat-byte stability and a fresh raw SDK source comparison showing only six return annotations changed. This is not full generator regeneration.

One licensed two-core Hython child, launched with at least 8 GiB available memory, passed twelve observations across six unique public methods. Two non-symmetric matrices per dimension used distinct exactly representable entries and independent literal expected rows. Native checks verified tuple containers, float items, dimensions, values and row order. Six constructors were setup and receive no target-method credit. Review caught missing failure-observation retention before launch; the revised child records each observed result before assertions. Only one native attempt ran, in 13.118 seconds; no child remained and licensing server selection was restored.

The reviewed own wheel was installed offline without dependencies in the existing isolated uv consumer. Actual installed SDK checks pass 90 positive fixtures and 696 exact diagnostics, including six exact return assertions and nine dimension/element-type rejections. All six original precision failures disappear. Default regressions pass 84 positives and 677 exact diagnostics. The SDK profile verifies 34 own and two SDK dependency providers; default verifies 30 own providers. Installed _houqt and SDK QtGui/Shiboken providers are also verified from the actual checker log. All 2,165 packaged stub files and markers match source, wheel and installed bytes. Existing SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios: return signatures 6/6, original installed failures removed 6/6, exact type assertions 6/6, exact rejections 9/9, native methods 6/6, native observations 12/12 and package files 2,165/2,165. Six exact historical target rows gain current native and installed links, bringing those separate totals to 663 and 702. The delta is six existing-signature improvements, zero newly typed unique owners and zero property improvements. Cumulative newly typed remains 166, unresolved historical identities 499 and frozen loaded owners 8,848. Historical snapshots retain their original scope; 105 scoped current fingerprints are separate. The full public unique-owner denominator remains unknown.

Finite matrix cases do not establish arbitrary constructor inputs, other matrix operations, state serialization or full usage completion. Four milestones remain open: full versioned public inventory and alias/exclusion dispositions; precise annotations per established owner; independent finite native/installed proof with prerequisites explicit; reproducible generation/package regressions. The next source-backed precision candidates are twelve Camera/CameraPrim getters whose docs explicitly promise two floats but current stubs allow arbitrary tuple length. They require a bounded review and installed baseline before repair, with fresh finite native checks of their distinct methods. ToolTip public identity, UI/Vulkan, Tractor, usable iterator and shell prerequisites remain. No merge.

### Two-component camera getter results

Camera and CameraPrim each document six getters returning two floats: cropMin, cropMax, windowMin, windowMax, clippingPlanes and shutter. Their variable-length annotations caused twelve exact installed pair assertions to fail. The canonical overlay and shipped stubs now express these twelve returns as tuple[float, float]. Arguments, constructors, setters and unrelated declarations are unchanged. Focused existing-merger replacement, repeat-byte stability and a fresh raw SDK comparison pass with only twelve return annotations changed; this is not full generator regeneration.

One licensed two-core Hython child, launched with at least 8 GiB available memory, confirmed twelve class-declared methods with distinct descriptor bindings in that process. Two explicit parameter configurations per class passed 24 exact tuple/float/value/order observations. Expectations came from documented crop/window x,y, clipping near/far and shutter open/close meanings, using independent literal pairs and exactly representable fractions. The selected inputs survived setters unchanged; arbitrary normalization behavior is unproved. Constructors, parameter setters and geometry operations were uncredited setup. Observations were retained before assertions. Owned in-memory geometry was cleared, no scene nodes were created, no native child remained and licensing server selection was restored. The single run took 13.256 seconds.

The reviewed local wheel was installed offline without dependencies into the existing isolated uv consumer. Actual installed SDK checks pass 91 positive fixtures and 720 exact diagnostics, including twelve exact pair assertions and 24 length/element-type rejections. All twelve original precision failures disappear. Default regressions pass 85 positives and 701 exact diagnostics. SDK verifies 34 own and two SDK dependency providers; default verifies 30 own providers. Installed _houqt and SDK QtGui/Shiboken providers are also checked from the actual mypy log. All 2,165 packaged stub files and markers match source, wheel and installed bytes. SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios: signatures 12/12, original installed failures removed 12/12, exact pair assertions 12/12, exact rejections 24/24, native methods 12/12, native observations 24/24 and package files 2,165/2,165. Twelve exact historical target rows gain current native and installed links, bringing those separate totals to 675 and 714. The delta is twelve existing-signature improvements, zero newly typed unique owners and zero property improvements. Cumulative newly typed remains 166, unresolved historical identities 499 and frozen loaded owners 8,848. Historical snapshots retain their original scope; 105 scoped current fingerprints are separate. Full public unique-owner denominator and full usage completion remain unknown.

At this priority checkpoint all 9,245 matched map rows satisfy the existing annotation check; 499 remain unknown, not proved typed. That check does not establish precise signatures. The finite source audit classified eight Qt forwarding adaptations and then exposed the six matrix and twelve camera return corrections. With these concrete ready corrections delivered, a bounded matrix determinant/transpose/inverse usage proposal is the next candidate, pending sole reviewer assessment. It would reuse the unchanged installed wheel, earn zero new typing or signature credit, and preserve all prior evidence. This does not claim other precision or discovery gaps are exhausted.

Four milestones remain open: versioned full public inventory with aliases/exclusions; precise per-owner annotations with properties separate; independent finite native/installed proof with prerequisites explicit; reproducible generation/package regressions. ToolTip public runtime identity, UI/Vulkan, Tractor, usable iterator and shell prerequisites remain. No merge.

### Matrix determinant, transpose and inverse results

Nine existing methods on Matrix2, Matrix3 and Matrix4 now have finite usage evidence: determinant, transposed and inverted. Their signatures were already typed correctly. No annotations or shipped stub bytes changed; newly typed unique owners, existing-signature improvements and property improvements are all zero.

One licensed two-core Hython child with at least 8 GiB available memory passed nine distinct class-declared methods and eighteen selected observations in 13.245 seconds. Six nonsymmetric invertible triangular matrices supply two cases per dimension. Independent Python calculations checked the literal determinants, transposes and both inverse products before native execution. Native results preserve exact return classes, float types and tuple dimensions, compare numeric values with absolute and relative tolerance 1e-12, and confirm each input remains exactly unchanged. Six constructors and thirty asTuple helper calls receive no method credit. Attempted observations are recorded before assertions. The child exited, no owned process remained and licensing endpoint selection was restored. Singular matrices and other exceptional cases remain unvalidated.

The existing reviewed local wheel was reused without rebuilding or installing. Actual installed SDK checks pass 92 positive fixtures and 738 exact diagnostics, including nine exact result assertions and eighteen extra-argument/wrong-assignment rejections. Default regressions pass 86 positives and 719 exact diagnostics. SDK checks 34 own and two SDK dependency providers; default checks 30 own providers. Actual checker logs also establish _houqt, QtGui and Shiboken providers. All 2,165 packaged stub files and markers match source, wheel and installed bytes. SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios are native methods 9/9, selected observations 18/18, installed assertions 9/9, exact rejections 18/18 and package files 2,165/2,165. Nine exact historical rows gain each kind of evidence, bringing separate native and installed linked-row totals to 684 and 723. Cumulative newly typed remains 166, unresolved historical identities 499 and frozen loaded owners 8,848. The original historical snapshot and 105 scoped current fingerprints remain distinct. Full public unique-owner denominator and full usage completion are still unknown.

The sole medium reviewer selected a reverse public declaration inventory before another usage-only slice. The next pass will compare current public hou/pdg declaration routes with saved discovery evidence using the existing declaration index and resolver, separate methods/functions/properties/fields, retain aliases and deduplicate declaration targets. It first reports residual counts and chooses one concrete parent cohort. Declaration targets are not established unique runtime owners; cross-run identity is not inferred. This examines the declaration boundary beyond the completed 829 PDG source-function crosswalk and may expose absent owners or typing defects. It requires no new parser, imports, native run or dependency.

Four completion milestones remain: versioned public inventory with aliases/exclusions; precise annotations per established owner with properties separate; independent finite native/installed proof with unmet prerequisites; reproducible full generation and package checks beyond focused replacements. Full public unique denominator remains unknown. Read-only graphics checks found the SDK OpenGL fallback obsolete and the observed DRM device using Bochs. Installed ICD manifests and an nvidia-smi executable do not establish a usable graphics device. The recorded Vulkan prerequisite remains unresolved, and no UI retry was performed or justified.

### Public callable declarations outside saved discovery records

A reverse declaration census now compares the current callable index with nine pinned saved runtime/source correspondence records. It covers 7,759 direct public hou/pdg declarations and 4,029 additional previously recorded exposure spellings: 11,788 routes total. Of those, 891 routes remain unresolved. The 10,897 resolved exposures deduplicate to 9,864 declaration targets, comprising 9,843 with some selected correspondence and 21 without it. These are declaration targets, never unique runtime-owner totals. Each match retains its correspondence category, original status and original kind where supplied; lexical, conflicting and route-only correspondence is not promoted to runtime proof.

No new alias or wildcard expansion is performed. Only previously recorded public map exposures are added to direct declarations, so explicit export boundaries are not widened. Properties and fields remain unmeasured, callable kind unspecified, and the full public unique denominator unknown. The preliminary452 residual count applied only to three evidence sets; joining existing Qt, compiled and companion registration records reduced that bounded residual to21. No missing-owner claim follows. All21 residuals retain explicit parents. Nine vector protocol declarations are intentional type_check_only sequence adapters; ParmTemplate.interfaceType is an abstract-base typing adaptation. Other hash adapters and Qt wrapper declarations retain their source/prerequisite boundaries.

The selected next parent is ListEditorDialog, registered by an additional public assignment inside the ListEditor source module rather than the class name imported by the earlier Qt pass. Its two methods were already typed. Static source inspection shows its constructor accepts parent positionally and forwards keywords to ListEditor; the current stub additionally accepts window_type and positional forwarded options. The next correction will capture installed baseline acceptance of those invalid forms, remove window_type and make existing forwarded options keyword-only. editor() remains an existing typed source correspondence. No widget was constructed and no runtime identity was established by this assessment.

Completed accounting ratios: selected routes11,788/11,788, resolved target dispositions9,864/9,864 and residuals with explicit parents21/21. New typing, existing-signature/property improvements and native/installed usage deltas are all zero. Cumulative newly typed166, separate historical native684/installed723 linked rows and unresolved499 remain unchanged. Previous matrix native and actual installed proof is retained under its original scope without repetition. Four milestones remain: full versioned public inventory including exclusions; precise annotations with properties separate; finite native/installed proof with prerequisites; reproducible full generation and package checks beyond focused replacements. This pass prioritizes a concrete precision defect before another usage-only slice.

### ListEditorDialog constructor arguments

ListEditorDialog now accepts parent positionally and requires its thirteen forwarded editor options by keyword, matching the SDK source. The unsupported window_type option is removed. Existing option types/defaults, parent behavior and editor() are unchanged. The old installed wheel accepted three invalid enum-typed call forms; the new installed wheel rejects all three. Four constructor result assertions pass, and six misuse callsites produce nine exact diagnostics. The first baseline used integers instead of the declared enum type and did not isolate the defect; the corrected enum baseline does. A later diagnostic-expectation correction retained the unchanged source/wheel and all failed reports.

The canonical overlay and shipped stub change only this existing constructor signature. The existing merger repeats byte-stably and inserts the same focused canonical class signature into a fresh minimal module; this is not full native regeneration. The reviewed local wheel was installed offline without dependencies into the existing isolated uv consumer, with exact interpreter/destination and unchanged distribution identities verified. Actual installed SDK checks pass 93 positive fixtures and 747 exact diagnostics, default regressions 86 positives and 719 diagnostics. New Qt fixtures are included only in the SDK profile. Providers include 34 own and two SDK dependency modules, plus actual log checks for _houqt, QtGui and Shiboken; default checks 30 own providers. All 2,165 package files and markers match source, wheel and installed bytes. SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios: signature correction 1/1, previously accepted invalid forms rejected 3/3, constructor type assertions 4/4, misuse callsites rejected 6/6, exact selected diagnostics 9/9 and package files 2,165/2,165. Native constructor usage remains 0/1: no widget was constructed, no native/UI run repeated, and public runtime identity remains unproved. The delta is one existing-signature improvement, zero newly typed unique owners and zero property improvements. One new-target declaration gains an installed static link, bringing that separate count to five; new-target native links remain zero and loose-check annotated declarations remain 593. Historical linked rows remain 684 native and 723 installed, cumulative newly typed 166 and unresolved historical identities 499. Full public unique denominator remains unknown.

A follow-up source check of the earlier fixed 29 Qt files found 27 literal public class assignments. ListEditorDialog is the sole additional class candidate beyond the earlier imported-name cohort. This does not prove execution/rebinding behavior or cover dynamic assignments and additional imports. The sole medium reviewer selected a frozen public property-exposure census before another usage slice: start with the saved 3,961 property rows, filter public hou/pdg routes, reuse prior PDG 402-heading dispositions, and compare explicit fields/accessors using existing AST walkers. Keep aliases, inheritance, field-backed properties and unresolved cases separate; do not infer writable behavior. First count residuals and select one unexplained parent. No new native/UI run or typing credit follows from that census. The four full-goal milestones remain open.

### Public property exposures and annotation precision

The frozen property census accounts for all 3,961 saved public hou/pdg exposures using the corrected provenance snapshot. It compares explicit stub fields and property accessors with the existing AST walker and unchanged alias resolver. There are 2,046 distinct defining-owner/member metadata spellings; these are not unique runtime identities. Declaration correspondence is independent of provider classification: 685 exposures match annotated fields, 967 match accessors and 2,309 have no explicit value declaration. Inherited/alias targets and original provider metadata remain visible separately. The pass reuses 378 matching property exposures from the previous 402-heading PDG dispositions.

Of the unmatched declarations, 1,250 exposures have SDK owner metadata. Every one is an administrative descriptor spelling: 582 __dict__, 600 __weakref__ and 68 __doc__. This is not a count of missing domain properties, and their annotation/behavior is unproved. An earlier preliminary input predated the nested-owner provider fix; the corrected saved snapshot replaces it without a native rerun. Foreign/unresolved provider metadata is not used to hide an explicit declaration match.

A screen for missing getter/field annotations and explicit Any tokens, including nested tokens, finds one precision candidate: AttributePyObject.values. The existing getter returns Any, while packaged SDK documentation describes the stored arbitrary Python object. The next correction will use builtins.object, because the class also has an object attribute, and require narrowing before member access. An actual installed assert_type baseline and unsafe-access check are being prepared. This is a property annotation improvement candidate, not a newly typed function/method owner or method-signature improvement. Getter/setter behavior is not inferred from descriptor presence; native usage would need separate evidence.

Completed accounting ratios are saved public exposures 3,961/3,961, matched prior property headings 378/378 and SDK metadata residual exposures explicitly classified 1,250/1,250. This inventory earns zero typing, signature/property improvement or native/installed usage credit. Cumulative newly typed remains 166, historical linked rows684native/723installed, new-target installed links5/native0 and unresolved historical identities499. The full public unique denominator remains unknown. Unloaded/dynamic properties, precise types beyond this finite screen, actual behavior, external prerequisites and full generation remain open.

### Python-object attribute values require narrowing

The existing AttributePyObject.values property now returns builtins.object instead of Any. The SDK documentation describes the stored arbitrary Python object, so callers must inspect its type before using specific members, arithmetic or indexing. The built-in type is qualified because this class also has an object field. No setter or runtime behavior changes are inferred.

The original installed wheel failed an exact object assertion while allowing unchecked member use. The new installed wheel passes three result/narrowing assertions and rejects all four unsafe uses. Preserved SDK checks pass 94 positive fixtures and 751 exact diagnostics; the default profile passes 87 positives and 723 diagnostics, including the new property callers. Actual provider logs, all 2,165 source/wheel/installed package files and 105 scoped stub fingerprints match. The generated local wheel was reviewed and installed offline without dependencies in the existing isolated uv consumer. Its SHA256 is 26f2363867542ed450123e050c1327d019cd5f25ecc28a5ec2c79986e8a9e6e3. The existing merger repeats byte-stably and annotates a fresh minimal original getter. An earlier empty-class preflight assumption failed before mutation; that correction is recorded. Full native regeneration remains unproved.

Completed ratios: property annotation 1/1, installed selected assertions 3/3, unsafe uses rejected 4/4 and package files 2,165/2,165. Native property usage is 0/1; no native run was needed or credited. This earns one property annotation improvement, zero function/method signature improvements and zero newly typed unique owners. Cumulative newly typed remains 166. Historical linked rows remain 684 native and 723 installed; new-target links remain five installed and zero native, with 593 loose-check annotated declarations. The 499 unresolved historical identities and unknown full public unique denominator remain open.

The completion milestones are a versioned public inventory with aliases/exclusions reconciled, precise per-owner annotations with properties separate, finite native and actual installed usage evidence with prerequisites explicit, and reproducible full generation/package delivery. The reverse callable and property passes exposed two concrete defects now corrected, but neither closes the inventory. The next bounded discovery assessment examines PDG root wildcard imports before another usage-only slice: compare explicit export controls and declaration candidates with saved exposure records, retaining conflicts, external/dynamic bindings and runtime identity limits. This is a discovery priority, not a new scope gate or a claim that static routes are unique runtime owners. Existing native proof keeps its original scope.

### Configured PDG type discovery paths

The fixed source catalog alone could not show which files the PDG loader selects. Source inspection confirmed that the loader asks TypeRegistry for search roots, module names and skip names, then imports modules separately. We reused all 59 selected source hashes, pinned the loader and packaged documentation, and fingerprinted eleven direct package configuration files. No declaration census was repeated. Static configuration did not establish actual path values, so the sole medium reviewer approved one bounded three-query capture using the existing licensed helper.

The isolated native child completed in 13.413 seconds with two cores, at least 8 GiB available memory, owned cleanup and verified license endpoint restoration. All three queries completed. They returned one shipped root and eight module entries, including __pycache__, which the loader explicitly skips; the configured skip list was empty. The 33 Python file path candidates beneath the other entries all match the existing catalog and hashes. There were no duplicate entry basenames and no new pdg.types modules loaded by the queries. Directory descent compared paths and hashes, not callable declarations, imports, registration or runtime ownership. A synthetic cap-failure fixture also verifies that rejected query results and module changes remain recorded on failure; it does not execute the SDK or count as native proof.

Completed ratios: discovery queries 3/3, roots compared 1/1, entries classified 8/8, candidate files already cataloged 33/33 and previous source hashes reused 59/59. This describes one sanitized launch: SideFX packages disabled, empty preference/package directories and a fixed HOUDINI_PATH. Other production configurations and configurable roots remain unmeasured. Source absence of export controls does not establish compiled runtime export policy. The earlier small root wildcard preview likewise found no unexplained owner candidate: 657 ordinary and 835 special exact names were already recorded; six iterator adapters and three nested Serialization defining-owner targets explain the remaining exact-spelling absences. Both finite passes reached their stop rules; no new resolver or standalone accounting task was introduced.

There are zero newly typed owners, zero existing method-signature improvements, zero property improvements and zero native or installed usage-row credit. The three inventory calls are discovery evidence. Cumulative newly typed stays 166; historical links stay 684 native and 723 installed, new-target links five installed and zero native, and unresolved historical identities 499. The unchanged wheel and actual installed SDK94/751 and default87/723 evidence are retained under their original scopes without another installation or unchanged regression run. The full public unique denominator and four completion milestones remain open.

The sole medium reviewer now justifies a focused usage slice: these inspected discovery boundaries exposed no remaining actionable annotation defect, while UI, external-provider and full-denominator limits remain explicit. The next measured cohort is Vector2/3/4.normalized, length and lengthSquared: all nine existing methods lack target native and installed links. Use two nonzero finite inputs per dimension, independent lengths/normalized components, exact result classes/types and unchanged input readbacks. Exclude zero-vector behavior; constructors and component reads are uncredited. Reuse the unchanged wheel and plan zero annotation improvements or new-owner credit.

### Vector lengths and normalized results

Nine existing Vector2, Vector3 and Vector4 methods now have finite native and actual installed usage evidence: normalized, length and lengthSquared. Their signatures were already typed. The preceding callable/property/configured-source discovery assessments had reached their finite stop rules without another actionable annotation defect; this measured slice was therefore selected with the sole medium reviewer. It does not establish full public completeness.

One licensed two-core child with at least 8 GiB available memory passed nine distinct class-declared methods and eighteen observations in 13.213 seconds. Two nonzero inputs per dimension use independently specified integer lengths/squared lengths and exact rational normalized components converted to floats. Results have exact vector classes or float types, normalized arithmetic uses absolute/relative tolerance 1e-12, and every input remains exactly unchanged. Six constructors and ninety component reads receive no credit. Zero-vector and exceptional behavior remain unvalidated. Owned cleanup and license endpoint restoration passed.

The unchanged reviewed wheel was reused without rebuilding or installing. Actual installed SDK checks pass 95 positive fixtures and 769 exact diagnostics; default checks pass 88 positives and 741 diagnostics. Both include nine exact result assertions and eighteen invalid-argument/string-assignment rejections. Actual provider logs, 105 scoped fingerprints and all 2,165 source/wheel/installed package files match. SDK checks 34 own and two SDK dependency providers, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. SDK source providers do not imply new dependencies or dependency cleanliness.

Completed ratios: native methods 9/9, observations 18/18, installed assertions 9/9, exact rejections 18/18 and package files 2,165/2,165. Nine exact historical rows gain each kind of link, bringing separate totals to 693 native and 732 installed. Zero newly typed owners, zero existing-signature improvements and zero property improvements; cumulative newly typed remains 166. New-target links remain five installed and zero native, loose-check annotated declarations 593, unresolved historical identities 499 and frozen loaded owners 8,848. The full public unique denominator, precise annotation completion, full usage completion and reproducible full-generation milestone remain open. Original historical snapshots and current finite evidence remain distinct.

### Vector dot products and distances

Five existing methods now have finite usage evidence: Vector2.dot/distanceTo, Vector3.dot/distanceTo and Vector4.dot. There is no distanceSquaredTo or Vector4.distanceTo claim. The signatures and shipped package were unchanged; this continues the measured usage priority justified after the finite discovery assessments found no additional actionable annotation defect.

One licensed two-core child with at least 8 GiB available memory passed five distinct class-declared methods and ten observations in 13.328 seconds. Two distinct pairs per dimension include mixed signs and a zero dot product. Independent integer products and squared differences establish the literal expected results without native length helpers. Exact float results use absolute/relative tolerance 1e-12, and both operands remain exactly unchanged after every selected call. Twelve constructors and ninety-two component reads receive no credit. Other inputs, degenerate distances and exceptional behavior remain unproved. Owned cleanup and license endpoint restoration passed.

Actual installed SDK checks pass 96 positive fixtures and 784 exact diagnostics; default checks pass 89 positives and 756 diagnostics. Both include five exact float-result assertions and fifteen missing-argument, wrong-argument and string-assignment rejections. All 2,165 package files match source, wheel and installed bytes; 105 scoped fingerprints and actual providers match. The unchanged wheel was reused without rebuilding or installing. SDK providers remain 34 own plus two SDK dependencies, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. SDK source providers do not imply dependency installation or dependency cleanliness.

Completed ratios: native methods 5/5, observations 10/10, installed assertions 5/5, exact rejections 15/15 and package files 2,165/2,165. Five exact historical rows gain each kind of evidence, bringing separate totals to 698 native and 737 installed. Newly typed unique owners, existing-signature improvements and property improvements are all zero; cumulative newly typed remains 166. New-target links stay five installed and zero native, loose-check annotated declarations 593, unresolved historical identities 499 and frozen loaded owners 8,848. Full public unique denominator, precise annotation completion, full usage completion and reproducible full native generation remain open.

### Closest points and distances on vector segments

Three existing Vector3 methods now have finite usage evidence: distanceToSegment, distance2ToSegment and pointOnSegment. The declarations and installed package are unchanged. One licensed two-core child with at least 8 GiB available memory passed three methods and nine observations in 13.432 seconds. Independent rational projection checks establish an oblique interior closest point and both endpoint clamps. Exact float or Vector3 results match within absolute/relative tolerance 1e-12; point, start and end remain unchanged after each call. Nine constructors and 117 component reads receive no credit. Degenerate segments, endpoint reversal and other branches remain unproved. Owned cleanup and licensing endpoint restoration passed.

Actual installed SDK checks pass 97 positive fixtures and 793 exact diagnostics; default checks pass 90 positives and 765 diagnostics. Both include three exact result assertions and nine missing-argument, wrong-argument and wrong-assignment rejections. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No wheel was rebuilt or installed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. These providers do not imply dependency installation or dependency cleanliness.

Completed ratios: native methods 3/3, observations 9/9, installed assertions 3/3, exact rejections 9/9 and package files 2,165/2,165. Three exact historical rows gain each kind of evidence, bringing separate totals to 701 native and 740 installed. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166. New-target links stay five installed and zero native, loose-check annotated declarations 593, unresolved historical identities 499 and the frozen resolved declaration-owner cohort 8,848. The full public unique denominator, precise annotation completion, full usage completion and reproducible full native generation remain open.

At the safe checkpoint, the sole medium reviewer found no additional actionable missing-owner candidate in the inspected finite discovery residuals. Before another usage-only slice, assess whether the existing compiled inspection, overlay and packaging path can regenerate _pdg alone in owned temporary output. Establish exact inputs and comparison rules first; do not invoke the unrestricted all-provider main or overwrite shipped files. This addresses the separate reproducible-generation milestone, does not establish the full public denominator and earns no typing or usage credit.

### Isolated compiled PDG generation feasibility

The next checkpoint addresses reproducible generation before another usage-only slice. The sole medium reviewer found no further actionable missing-owner candidate in the inspected finite discovery residuals. Full public unique denominator remains unknown. Existing generator inspection, overlay and packaging paths were traced through fourteen selected functions and five pinned project inputs; no replacement generator was added.

One reviewed licensed two-core child with at least 8 GiB available memory generated only raw _pdg output in a fresh external directory in 15.612 seconds. Existing in-process mypy inspection used verified project tool providers; indirect dependency imports are recorded. The compiled fixer also reads runtime attributes, so this phase is not purely lexical. The existing overlay changes AttributePyObject.values from raw Any to builtins.object, matching the shipped property. This is generation evidence, not new typing, installed validation or API-call usage evidence.

Packaging remains unperformed. Its existing implementation deletes output stub directories, so any execution must redirect STUBS_DIR to fresh owned output and restore it afterward. Its constructor helper can call cls() despite a comment claiming nothing is constructed. The captured post-overlay file contains 104 tentative untyped constructor shapes; all 104 corresponding shipped constructors reject ordinary calls through a required no_constructor:Never annotation. Those annotations do not prove runtime rejection or safety. Later packaging passes may alter the candidate list. Review exact candidates and existing evidence before any probes; reuse the raw capture rather than replaying inspection. Singleton reexport behavior also differs from full all-provider generation and must be classified explicitly.

Completed ratios: selected inspection modules 1/1, property overlay correspondence 1/1, tentative constructor shapes classified 104/104 and packaged modules 0/1. Post-overlay counts are 187 top-level class declarations and 2,106 function declarations; these are neither raw-output counts nor unique public owners. The hard parent process deadline is 180 seconds. Owned cleanup, source preservation and license endpoint restoration passed. No package was rebuilt or installed. Newly typed public functions/methods, existing-signature improvements, property improvements and native/installed usage deltas are zero. Historical links stay 701 native / 740 installed; cumulative newly typed stays 166, new-target links five installed / zero native and unresolved historical identities 499. The full inventory, precise per-owner annotation, finite native/installed usage and full reproducible generation milestones remain open.

### Constructor prerequisites for isolated PDG generation

A reviewed licensed two-core child reused the saved raw _pdg file and ran existing packaging postprocessors up to, but excluding, type_constructors. It completed in 15.785 seconds with the 8 GiB memory gate, owned cleanup, source preservation and licensing endpoint restoration intact. No raw inspection was repeated, no constructor was called and no package was built or installed.

The actual pre-constructor set contains 104 classes, matching the preliminary set. All have their own _pdg constructor wrapper descriptor and pybind11 binding family. Existing runtime introspection records generic signatures and documentation; raw vendor documentation stays in external evidence. Ninety-eight candidates correspond to previously recorded public owners; six are private Dictionary helper types used by packaging. Neither group gains newly typed credit. The prefix leaves 187 class declarations and 2,092 function declarations; fourteen removed declarations are not established defects.

The sole medium reviewer rejected blanket constructor probes. Generic signatures, boilerplate documentation and shipped Never annotations do not establish safe rejection. Only Graph explicitly documents that Python cannot construct it. The full 104-class exercise needs constructor-specific evidence or the matching binding implementation. This prerequisite remains open; one successful rejection cannot establish safety for the rest. Singleton reexport behavior also remains distinct from full generation. The next justified independent task is finite Vector3.cross/angleTo usage after confirming their rows are unlinked.

Completed ratios: saved raw reuse 1/1, candidate metadata 104/104, expected class/provider/descriptor correspondences 104/104, unchanged candidate names 104/104, packaged modules 0/1 and constructor calls zero. Newly typed functions/methods, existing-signature/property improvements and native/installed API usage deltas are all zero. Historical links remain 701 native / 740 installed; cumulative newly typed 166, new-target links five installed / zero native and unresolved historical identities 499. Full unique public denominator and all four completion milestones remain open. Existing installed and native API evidence is reused unchanged.

### Vector cross products and angles

Two existing Vector3 methods now have finite usage evidence: cross and angleTo. Four nonzero vector pairs cover two oppositely oriented cross products and four degree angles: 90, 90, 60 and 180. Independent integer determinant components and rational dot/squared-norm identities establish the expected results without native geometry helpers. Exact Vector3/float results use a finite fixture tolerance of 1e-12, and both inputs remain unchanged after every selected call. Eight constructors and 66 component reads receive no credit. Zero-vector behavior, other branches and general numerical accuracy are unproved.

One licensed two-core child with at least 8 GiB available memory passed two distinct class-declared methods and six observations; owned cleanup, source preservation and license endpoint restoration passed. Actual installed SDK checks pass 98 positive fixtures and 799 exact diagnostics; default checks pass 91 positives and 771 diagnostics. Both include two exact result assertions and six missing/wrong-argument and wrong-assignment rejections. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No wheel was rebuilt or installed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. These provider checks do not imply dependency installation or dependency cleanliness.

Completed ratios: native methods 2/2, observations 6/6, installed assertions 2/2, exact rejections 6/6 and package files 2,165/2,165. Two exact historical rows gain each kind of evidence, bringing separate totals to 703 native and 742 installed. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166. New-target links stay five installed/zero native, loose-check annotated declarations 593, unresolved historical identities 499 and frozen resolved declaration-owner cohort 8,848. Full public unique denominator and all four completion milestones remain open. The 104-constructor generation prerequisite remains visible; this usage task neither probes those constructors nor completes packaging.

### Vector equality tolerances

Three existing methods now have finite usage evidence: Vector2, Vector3 and Vector4.isAlmostEqual. Five observations per method cover exact equality, distributed component differences inside the default tolerance, one component outside it, and one pair accepted/rejected with two explicit positive tolerances. The distributed differences distinguish component-wise comparison from vector-distance comparison. Independent rational differences establish all fifteen expected bool results. Both inputs remain unchanged after every call. Twenty-four constructors and 162 component reads receive no credit. Threshold equality, other component placements, negative tolerances, nonfinite values and broader behavior remain unproved.

One licensed two-core child with at least 8 GiB available memory passed three distinct class-declared methods and fifteen observations; owned cleanup, source preservation and licensing endpoint restoration passed. Actual installed SDK checks pass 99 positive fixtures and 811 exact diagnostics; default checks pass 92 positives and 783 diagnostics. Both include six exact bool assertions for default/keyword tolerance calls and twelve missing/wrong-vector, wrong-tolerance and wrong-assignment rejections. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. These checks do not imply dependency installation or dependency cleanliness.

Completed ratios: methods 3/3, native observations 15/15, installed type assertions 6/6, exact rejections 12/12 and package files 2,165/2,165. Three exact historical rows gain each kind of evidence, bringing separate totals to 706 native and 745 installed. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166. New-target links stay five installed and zero native, loose-check annotated declarations 593, unresolved historical identities 499 and the frozen resolved declaration-owner cohort 8,848. Full public unique denominator and all four completion milestones remain open. The 104-constructor generation prerequisite remains unresolved; these value-vector constructors do not settle it.

### Matrix equality tolerances

Three existing methods now have finite usage evidence: Matrix2, Matrix3 and Matrix4.isAlmostEqual. Five observations per method cover exact equality, one component inside the default tolerance, one component outside it, and one pair accepted/rejected with two explicit positive tolerances. Independent rational differences establish all fifteen expected bool results. Both inputs remain unchanged after every call. Twenty-four constructors and 522 component reads receive no credit. Threshold equality, other component placements, negative tolerances, nonfinite values and broader behavior remain unproved.

The initial launch exited before the fixture began with a generic no-license message. The existing op-agent/OAuth route, selected authenticated server, cloud ping and available license capacity then passed a discriminating prerequisite check. The original cause remains unproved, and the failed log and receipt remain pinned. One subsequent licensed two-core child with at least 8 GiB available memory passed three distinct class-declared methods and fifteen observations; owned cleanup, source preservation and licensing endpoint restoration passed. Actual installed SDK checks pass 100 positive fixtures and 823 exact diagnostics; default checks pass 93 positives and 795 diagnostics. Both include six exact bool assertions for default/keyword tolerance calls and twelve missing/wrong-matrix, wrong-tolerance and wrong-assignment rejections. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; actual logs also verify _houqt, QtGui and Shiboken. These checks do not imply dependency installation or dependency cleanliness.

Completed ratios: methods 3/3, native observations 15/15, installed type assertions 6/6, exact rejections 12/12 and package files 2,165/2,165. Three exact historical rows gain each kind of evidence, bringing separate totals to 709 native and 748 installed. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166. New-target links stay five installed and zero native, loose-check annotated declarations 593, unresolved historical identities 499 and the frozen resolved declaration-owner cohort 8,848. Full public unique denominator and all four completion milestones remain open. The 104-constructor generation prerequisite remains unresolved; these value-matrix constructors do not settle it.

At the safe checkpoint, the sole medium reviewer retained four open completion milestones: a versioned full public inventory with aliases and exclusions; precise annotations per identified owner, with properties separate; independent native and actual installed proof; and reproducible generation and packaging. The full unique public denominator remains unknown. Recent finite discovery passes found no additional actionable missing-owner candidate in their assessed boundaries; this does not close UI, lazy-loading or configuration boundaries. The selected 1,805 nonconstructor PDG declaration groups match in arguments, returns and decorators only; full packaging still requires evidence for 104 constructor candidates.

The next assessed priority is the existing usable-iterator prerequisite, before another unrelated numeric usage slice. The SDK's private string-container wrapper exposes an iterator factory and owned finite string storage. Inspect those exact source and ownership paths, then review a minimal child that keeps the container alive and reads two literal strings using only in-range forward operations. Private setup earns no credit. This is a public usage prerequisite, not discovery of a new owner; the prior iterator runtime evidence remains 0/18 until actual calls pass. No genuinely new public-discovery pass was justified by the inspected evidence, and exhausted inventory cohorts will not be repeated to imply broader coverage.

### Usable public string iterator

A usable SwigPyIterator now has finite native proof through the SDK's private owned string-container wrapper. The container is populated with two distinct literal strings before its iterator is obtained, and kept alive and unchanged until all iterator references are released normally. The fixture verifies the exact public iterator class and two distinct class-declared methods. It reads the first string with value(), advances once with incr(1), checks the returned public iterator type, and reads the second string through the original iterator. One private constructor, two population calls and one iterator factory receive no public credit. No manual native destruction or end dereference occurs.

Completed ratios are two selected methods 2/2 and three observations 3/3 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. This replaces the absence of any usable instance in the earlier iterator prerequisite evidence, while preserving that earlier record. It does not establish the other sixteen operations in the eighteen-declaration cohort, reverse stepping, distance, arithmetic, comparisons, end behavior or general value types. The observed strings do not narrow value() from its safe opaque object annotation.

Actual installed SDK checks pass 101 positive fixtures and 828 exact diagnostics; default checks pass 94 positives and 800 diagnostics. Three exact assertions check the opaque object return and default/explicit incr returns. Five exact rejections cover extra arguments, a wrong step type and unsafe assignments. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. This is actual installed validation, not a source shadow check or a claim of dependency cleanliness.

Two historical native links are added, bringing separate totals to 711 native and 748 installed. Both prior installed links remain unchanged; these additional callers do not inflate that row count. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. This resolves the selected usable-instance prerequisite only; all four full-goal completion milestones, other iterator methods, UI/Tractor/shell and 104-constructor generation prerequisites remain open.

The sole medium reviewer selected the smallest coherent forward-protocol follow-up: __iter__, __next__ and next, using fresh iterators for advancing cases and one in-range step per iterator within the same two owned strings. End behavior, copies, reverse operations and pointer arithmetic remain excluded. This is existing-owner usage, not new-owner discovery; exact-child review remains required.

### Public iterator forward protocol

Three existing public forward-protocol methods now have finite native evidence. One owned private string container is populated with two literal strings before obtaining three fresh iterators. __iter__ returns the same public iterator without changing its first value; __next__ and next each return the first string and leave their own iterator at the second string. Exactly one selected protocol call is made per fresh iterator. One container constructor, two population calls, three iterator factories and six before/after value reads are uncredited. Iterator references are released normally before the unchanged container, without manual native destruction.

Completed ratios are selected methods 3/3 and protocol observations 3/3 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. Together with the earlier usable-iterator fixture, five of eighteen declared iterator entries now have finite usage observations. The other thirteen entries and end behavior, reverse operations, copies, comparison, distance and arithmetic remain unproved. The observed strings do not narrow the public next-result annotations from object.

Actual installed SDK checks pass 102 positive fixtures and 834 exact diagnostics; default checks pass 95 positives and 806 diagnostics. Three exact assertions check __iter__ returns SwigPyIterator and __next__/next return object; six exact rejections cover extra arguments and unsafe assignments. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. These are finite actual installed checks, not a dependency-cleanliness claim.

Three historical native links are added, bringing separate totals to 714 native and 748 installed. Existing installed links retain their prior evidence and row total. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. This existing-owner usage does not close full public discovery, annotation precision, other native usage or reproducible generation. UI/Tractor/shell and104-constructor packaging prerequisites remain open.

The sole medium reviewer selected copy independence and equal/unequal positions next, through copy, equal, __eq__ and __ne__ on live iterators into the same retained container. Exact-child review is required; end, reverse, distance and arithmetic remain excluded. This is finite existing-owner usage, not public-discovery closure.

### Iterator copies and position comparisons

Four existing public iterator methods now have finite native evidence: copy, equal, __eq__ and __ne__. One retained private container holds two literal strings. Its original iterator is copied at the first string; equal and __eq__ return true and __ne__ returns false. Advancing only the copy once reaches the second string while the original still reads the first, distinguishing independent positions from a shared cursor. The same three comparisons then return false, false and true. Both iterators stay within the same live, unchanged container and are released normally before it. One private constructor, two population calls, one factory, four value reads and one clone-only incr receive no credit.

Completed ratios are selected methods 4/4 and observations 7/7 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. Together with earlier fixtures, nine of eighteen declared iterator entries now have finite selected observations. The other nine entries, end behavior, reverse operations, cross-container comparison, distance, subtraction and arithmetic remain unproved. These cases do not establish general equality behavior.

Actual installed SDK checks pass 103 positive fixtures and 844 exact diagnostics; default checks pass 96 positives and 816 diagnostics. Four exact assertions check copy returns SwigPyIterator and the three comparisons return bool. Ten exact rejections cover extra/missing/wrong-type arguments and wrong assignments. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. These finite checks do not establish dependency cleanliness.

Four historical native links are added, bringing separate totals to 718 native and 748 installed. Prior installed links and their row total remain unchanged. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. Full public discovery, annotation precision, native usage and reproducible generation remain unfinished. UI/Tractor/shell and 104-constructor packaging prerequisites remain open.

The sole medium reviewer selected decr(1) and advance(-1) from a verified second position next, using fresh live iterators in the retained two-value container. Previous is deferred until its returned-value and movement expectation is grounded; distance and endpoint assumptions remain excluded. Exact-child review is required. This is finite existing-owner usage, not discovery or full-denominator closure.

### Backward steps within owned iterator values

Two existing methods now have finite native proof: decr(1) and advance(-1). Each receives a fresh iterator into one retained private two-string container. After the first string is verified, an uncredited incr(1) moves to the verified second string. The selected backward step returns the exact public iterator class and leaves its original wrapper reading the first string. No iterator reaches an end or out-of-range position; references are released normally before the unchanged container. One constructor, two population calls, two factories, two incr setup calls and six value reads are uncredited.

Completed ratios are selected methods 2/2 and observations 2/2 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. Together with prior fixtures, eleven of eighteen declared iterator entries have finite selected observations. The other seven entries, other counts, end behavior, previous, distance and arithmetic remain unproved. The native decr case uses explicit 1 only; an installed default-step assertion does not imply native proof for that branch.

Actual installed SDK checks pass 104 positive fixtures and 850 exact diagnostics; default checks pass 97 positives and 822 diagnostics. Three exact assertions check default/explicit decr and negative advance return SwigPyIterator. Six exact rejections cover missing, extra or wrong-type arguments and wrong assignments. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. No rebuild or installation was needed. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. These finite checks do not establish dependency cleanliness.

Two historical native links are added, bringing separate totals to 720 native and 748 installed. Existing installed links and their row total remain unchanged. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. Full public discovery, annotation precision, native usage and reproducible generation remain unfinished. UI/Tractor/shell and 104-constructor packaging prerequisites remain open.

The sole medium reviewer selected one previous() call from a verified second position next. The versioned upstream SWIG 4.1.1 iterator source defines a decrement-then-read sequence, providing a hypothesis to test against this SDK rather than proof of binary equivalence. Exact-child review is required; in-place operators, distance and endpoints remain deferred. The source URL and content hash are retained externally for the proposed case.

### Value returned by the previous iterator step

The existing previous() method now has one finite native observation. A retained private two-string container supplies an iterator whose first value is checked, then an uncredited incr(1) reaches the verified second value. previous() returns the first literal string and a separate value() read confirms movement back to the first position. This tests the decrement-then-read hypothesis from the [upstream SWIG 4.1.1 implementation](https://raw.githubusercontent.com/swig/swig/v4.1.1/Lib/python/pyiterators.swg), pinned by content hash. The wrapper's matching generator stamp does not prove binary equivalence; actual SDK behavior is measured separately. One constructor, two population calls, one factory, one incr and three value reads are uncredited. All iterator references are released normally before the unchanged container.

Completed ratios are method 1/1 and observation 1/1 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. Actual installed SDK checks pass 105 positive fixtures and 852 exact diagnostics; default checks pass 98 positives and 824 diagnostics. One assertion preserves the opaque object return; two rejections cover an extra argument and unsafe direct string assignment. The observed string does not narrow the general annotation. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. No rebuild or installation was needed, and these checks do not imply dependency cleanliness.

One historical native link is added, bringing separate totals to 721 native and 748 installed. The installed link retains its prior evidence and row total. Together with prior fixtures, twelve of eighteen declared iterator entries have finite selected observations; the other six entries, endpoint behavior, distance, in-place operators and arithmetic remain unproved. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. Full public discovery, annotation precision, native usage and reproducible generation remain unfinished; UI/Tractor/shell and104-constructor packaging prerequisites remain open.

The sole medium reviewer selected __iadd__(1) and __isub__(1) next, on fresh iterators within the same two owned values. Check both the original and returned iterator positions without assuming Python wrapper identity. Pin the upstream expectation basis and review the exact child before execution; endpoint, distance and copying arithmetic behavior remain outside this slice.

### Iterator in-place step methods

Two existing methods now have finite native proof: __iadd__(1) and __isub__(1), each on a fresh iterator within one retained private two-string container. Forward addition starts at the verified first value and leaves both original and returned iterators reading the second. Subtraction starts at the verified second value and leaves both reading the first. The returned type and both position readbacks are retained before comparison, with no assumption of Python wrapper identity. One constructor, two population calls, two factories, one incr setup call and seven value reads are uncredited. All iterator references are released normally before the unchanged container.

Completed ratios are selected methods 2/2 and observations 2/2 in one licensed two-core child with at least 8 GiB available memory; source preservation, owned cleanup and endpoint restoration pass. Actual installed SDK checks pass 106 positive fixtures and 858 exact diagnostics; default checks pass 99 positives and 830 diagnostics. Two assertions check public iterator returns, and six exact rejections cover missing/wrong arguments and wrong assignments. All 2,165 package files match source, unchanged wheel and installed bytes; 105 scoped fingerprints and actual providers match. SDK providers remain 34 own plus two SDK dependencies, default 30 own; logs also verify _houqt, QtGui and Shiboken. No rebuild or installation was needed, and these checks do not imply dependency cleanliness.

Two historical native links are added, bringing separate totals to 723 native and 748 installed. Existing installed links retain their prior evidence and row total. Together with prior fixtures, fourteen of eighteen declared iterator entries have finite selected observations; the other four entries, endpoint behavior, distance, copying arithmetic and general counts remain unproved. These direct method calls do not establish every augmented-assignment branch. Newly typed unique owners, existing-signature improvements and property improvements are zero; cumulative newly typed remains 166, unresolved historical identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. Full public discovery, annotation precision, native usage and reproducible generation remain unfinished; UI/Tractor/shell and104-constructor packaging prerequisites remain open.

The sole medium reviewer selected a concrete annotation-precision candidate before another usage-only task: __sub__ still accepts arbitrary objects and returns object. Preserve actual installed failures for two precise return assertions, then independently test integer subtraction and same-container iterator subtraction. Add positional-only overloads through the existing hou overlay only if native proof supports them, followed by focused regeneration and actual managed-wheel validation. This could improve one already typed signature, with zero newly typed credit; it does not settle the full public denominator.

### Precise iterator subtraction

Iterator subtraction now accepts one positional-only SwigPyIterator operand and returns int, replacing arbitrary arguments and an opaque object result. The exact SDK returned NotImplemented for a direct integer operand, disproving the initial upstream-based iterator-return hypothesis. That failed expectation, child, log and receipt remain preserved. The revised independently reviewed child confirms the integer sentinel without moving the source, then separately subtracts a first-position iterator from a second-position iterator in the same retained two-string container: the result is exact int +1 and both positions stay unchanged. Unsupported integer operands are rejected statically; no sentinel-return overload is advertised.

Two native children ran sequentially: one failed hypothesis and one successful fixture. Completed selected ratios are one method out of one, two revised observations out of two, two installed exact int assertions out of two and six selected rejections out of six. One private constructor, two population calls, three factories, two setup increments and eight reads in the successful child earn no public method credit. The child observes direct calls only; no runtime infix, endpoint, reverse-sign, cross-container, arbitrary-offset or binary-equivalence claim follows. Source preservation, cleanup and license endpoint restoration passed under the existing one-child/two-core/8 GiB gate.

Corrected old installed RED failed both direct/infix iterator exact-int assertions. The reviewed local wheel passes them, SDK 107 positive fixtures/864 exact diagnostics and default 100 positives/836 diagnostics. All 2,165 source/wheel/installed package files and 105 scoped fingerprints match, with actual SDK/default providers 34 own plus 2 SDK dependencies/30 own; logs also verify _houqt, QtGui and Shiboken. The first candidate check found three expected diagnostic-code/location mistakes; its report is retained and the exact expectations corrected. Historical positive and negative files remain byte-identical. A separately named current regression retains every accepted shape, changing only the stale object assertion to int; the current negative expectation rejects integer subtraction as an operator error. The existing merger repeats byte-stably on shipped and fresh SDK source, changing no unrelated AST. This is focused merging, not full generation completion.

The generated wheel changes only hou-stubs/__init__.pyi among 2,165 package files. SHA256: 1ff4ea514fe41af77269ea6608ab3bc81a678f7c913b4505b9d7ebcd6a155bbc. It was reviewed and installed offline without dependencies into the existing uv-managed isolated consumer under standing own-package authority; system packages remain disabled and package identities unchanged.

This improves one existing method signature and adds one historical native link, with zero newly typed owners and zero property improvements. Historical linked rows are 724 native/748 installed; the refreshed subtraction static link retains its prior evidence reference. Cumulative newly typed remains 166, new-target links 5 installed/0 native, loose new-target annotations 593 and unresolved historical identities 499. Fifteen of eighteen iterator entries now have finite selected observations; constructor, distance and addition remain without native links. The full unique public denominator remains unknown. Earlier delivered native evidence keeps its original scope.

The four completion milestones remain a versioned full public inventory with aliases/exclusions, precise per-owner annotations with properties separate, independent finite native and actual installed evidence, and reproducible full generation/package delivery. The existing sole medium discovery assessment found no genuinely new safe discovery pass in the inspected evidence; the usable-iterator prerequisite exposed this concrete precision defect before an unrelated usage-only slice. UI/lazy/configuration discovery and the 104 constructor-specific generation prerequisites remain open; no exhausted census is repeated as new coverage. Next inspect the remaining iterator distance/addition cases against the SDK and obtain the same reviewer's concrete priority assessment.

### Constructor probing can construct objects

The generator helper that infers missing constructor signatures no longer claims that nothing is constructed. Its existing implementation calls cls() for pybind11, nanobind and Boost.Python, or cls.__new__(cls) for Shiboken. Those calls can allocate, initialize or cause side effects. An expected argument error does not prove rejection before effects. The corrected docstring requires constructor-specific safety evidence and explicitly says that the helper does not enforce it. The existing [] nonconstructible/None unknown return meanings and all executable behavior remain unchanged.

Verification removes only the changed docstring from the before/after syntax trees and finds them identical. All 2,165 source/wheel/installed package bytes still match the previously validated subtraction wheel. No Hython, constructor probe, checker rerun or installation was performed. This earns zero newly typed owners, signature improvements or property improvements; cumulative newly typed remains 166 and historical links remain 724 native/748 installed, with 499 unresolved identities. All 104 generic PDG constructor candidates remain gated. The 46 C++ header-name leads establish neither Python binding identity nor safe initialization. The full public unique denominator remains unknown.

The sole medium reviewer selected this concrete source-safety wording correction before another usage-only slice. Next prepare an independently reviewed finite iterator addition contract check: its existing return annotation is still a separate unanswered contract after subtraction disproved the upstream arithmetic hypothesis. Neither step closes public discovery; the existing inventory, annotation precision, native/installed proof and full-generation milestones remain open.

### Iterator addition preserves its source position

The existing public iterator addition signature is supported by one direct __add__(1) observation. From a fresh first-position iterator in the retained two-string container, the result is the exact public iterator at the second value while the source stays at the first. The actual return type and both positions are retained before comparisons; no Python wrapper identity is assumed. One private constructor, two population calls, one factory and three reads are uncredited. This is one finite direct positional case, not proof of infix runtime, keyword use, arbitrary offsets, endpoints or cross-container operations.

The source, cleanup and license endpoint checks pass in one licensed two-core child with at least 8 GiB available memory. Native selected method/observation ratios are 1/1 and 1/1. The actual installed callers pass two direct/infix type assertions and six exact rejections. Current mypy rejects a direct n=1 operator-method keyword call despite the named parameter in the SDK Python wrapper and shipped annotation; the first failed caller/report is preserved. This is a checker limitation, not native proof of keyword failure. Preserved SDK checks pass 108 positive fixtures and 870 diagnostics; default checks pass 101 positives and 842 diagnostics. Actual providers remain 34 own plus two SDK dependencies/30 own, with _houqt, QtGui and Shiboken verified in logs. All 2,165 package files and 105 scoped fingerprints match.

The already noted stale shipped subtraction comment now matches the canonical overlay. No declaration AST changes. Only that comment changes package bytes in the reviewed wheel, SHA256 9200420565d6854f7dd54ff73d9fd4405e93568dae2cb6c8db619ae54fe462f2, installed offline without dependencies in the existing uv-managed isolated consumer under standing own-package authority. No native repeat or reinstall followed the fixture-expectation correction. Future selected caller checks will use the existing managed mypy command to observe accepted shapes and exact diagnostics before the full profiles, rather than guessing them.

This adds one historical native link and zero installed row links, newly typed owners, signature improvements or property improvements. Cumulative newly typed remains 166; historical linked rows are 725 native/748 installed, new-target links five installed/zero native, loose new-target annotations 593 and unresolved historical identities 499. Sixteen of eighteen iterator entries now have finite selected observations; constructor and distance remain without native proof. None of these finite counts closes the unknown full public unique denominator. The 104 PDG constructor prerequisites, UI/lazy/configuration discovery and remaining full generation/package milestone stay open. The next bounded assessment considers the two remaining iterator entries together, retaining explicit abstract-constructor rejection separately from accepted method calls; exact review is required before execution.

### Iterator distance and abstract constructor rejection

Three same-container distance observations return exact int values 0, -1 and +1 while preserving both iterator positions. Separately, the abstract Python wrapper constructor raises the expected AttributeError. Its exact immediate-raise implementation, ordinary metaclass, inherited allocation and absence of destructor hooks were checked before the call. This negative constructor observation is not successful construction and gives no clearance to the 104 unknown compiled PDG constructors. One private container constructor, two population calls, two factories, one setup step and twelve value reads are uncredited; all iterator aliases are released before the retained container.

One licensed two-core child passed with at least 8 GiB available memory, bounded deadlines, unchanged source, owned cleanup and restored license endpoint. Selected entry coverage is 2/2: distance observations 3/3 and expected constructor rejection 1/1. Actual installed callers pass two int assertions and four exact rejections after selected calibration. SDK checks pass 109 positive fixtures and 874 diagnostics; default checks pass 102 positives and 846 diagnostics. Actual providers remain 34 own plus two SDK dependencies/30 own, including preserved hrecipes.rtypes checks and verified Qt provider logs. All 2,165 package files and 105 scoped fingerprints match the existing wheel. No rebuild, installation, annotation change or unrelated native repeat was needed.

This adds two historical native links and zero installed links, newly typed owners, signature improvements or property improvements. Historical linked rows are 727 native/748 installed; cumulative newly typed remains 166, with 499 unresolved historical identities. New-target links remain five installed/zero native, separate from 593 loose new-target annotations. All 18 declared iterator entries now have finite selected observations, including expected rejection and unsupported subtraction cases. That is not all-input usage completion or the unknown full public unique denominator.

The full goal still requires a versioned public inventory with aliases and prerequisite boundaries; precise owner annotations and properties measured separately; independent finite native and actual installed usage evidence; and safe reproducible full generation and packaging. At this checkpoint the existing sole reviewer assesses a new discovery priority before another usage-only slice. Matching compiled PDG implementation symbols provide a new static lead for the 104-constructor generation prerequisite, but symbols alone neither establish constructor safety nor discover new public owners. UI, lazy and configuration-dependent discovery limits remain explicit.

### PDG constructor entry points observed without construction

A fixed metadata child identified dispatch pointers for all 104 saved constructor candidates without constructing objects or invoking returned pointers. Every initializer matches the exact rejection function in the pinned _pdg binary. Allocation, deallocation and metaclass-call paths instead come from the actual shared _houshfs provider; its exact local symbols match all 104 recorded offsets. Generic allocation/free point into the pinned SDK Python library. Finalizer and class vectorcall pointers are null for all candidates. Supported CPython queries, actual API providers and independent built-in controls pass. Nearest exported symbol names are descriptive; exact provider bytes and local-symbol offsets establish the recorded correspondence.

This resolves pointer correspondence, not constructor safety. Allocation and cleanup occur around the rejecting initializer, and those paths need separate interpretation. Constructor safety remains 0/104 and full generation/package validation 0/1. No constructor, allocator, destructor, hook or returned pointer was called. The one licensed metadata child passed two-core/8 GiB, deadlines, source preservation, owned cleanup and endpoint restoration checks.

No declarations or package bytes changed. All 2,165 source/wheel/installed files and 105 scoped fingerprints still match the existing validated wheel. Prior installed SDK 109 positive fixtures/874 diagnostics and default 102/846 are reused under their original scope, without checker reruns, rebuild or installation. All historical map rows and summary measures remain identical: 727 native/748 installed links, 166 cumulative newly typed, 499 unresolved historical identities; new-target links remain five installed/zero native. This task earns zero public-owner discoveries, newly typed functions/methods, signature/property improvements or API-usage credit. The 104 names are a fixed generation candidate list, including internal helpers, not a new public denominator.

The sole medium priority assessment retains four incomplete full-goal milestones: public inventory with aliases/exclusions and configuration boundaries, per-owner annotation precision, independent finite native and installed usage proof, and reproducible full generation/package validation. No genuinely new safe public-discovery pass was established from the inspected evidence. UI/lazy/external/configuration prerequisites remain; repeated loaded-only censuses would not close them. This new actual implementation evidence addresses a specific generation prerequisite before another arbitrary usage-only slice. Next review the observed shared paths and existing generator for a safe design, preferring inference without constructor invocation where independently justified. No blanket constructor probe is authorized by these observations.

### Canonical PDG rejection signatures avoid constructor probing

The existing _pdg annotation overlay now records the 104 already shipped rejection constructors: 43 existing class sections gain a constructor and 61 missing sections are added. Each retains the same required keyword-only Never signature, with qualification where enum members can shadow the name. The existing replacement merger runs before type_constructors; its existing keyword-only guard skips these entries before runtime class lookup or constructor probing. No production binary classifier, new registry or generator behavior was added.

The focused before check deliberately intercepts the original generic constructor path with a failing substitute. After replacement, both the saved original raw SDK stub and the later transformation snapshot reproduce all 104 shipped signature ASTs with zero runtime lookups or probes. Original wrapper bodies/docstrings and unrelated declarations are preserved. Repeated runs from the same fresh input produce identical bytes. Applying the existing merger again to already overlaid output duplicates imports, including before this change; that existing limitation is retained explicitly. Reapplication preserves all selected signatures and non-import declarations. No global merger repair is included.

These checks do not execute the full native transformation/package pipeline. Full generation/package validation remains 0/1 until a separately reviewed isolated child uses fresh owned output, exact source/tool pins and an enforced no-probe guard. Constructor safety remains 0/104: the original-class rejecting initializer supports annotations without exercising allocation or cleanup. No inference extends to mutated bindings, custom subclasses or direct allocation.

All 2,165 source/wheel/installed package files and 105 scoped fingerprints remain unchanged. Prior installed SDK 109 positives/874 diagnostics and default 102/846 are reused without checker reruns, rebuild, installation or native repetition. This preserves existing signatures and earns zero newly typed, signature/property improvement, public-owner discovery or API-usage credit. Historical linked rows remain 727 native/748 installed, cumulative newly typed 166, unresolved historical identities 499, and new-target links five installed/zero native. The full public unique denominator remains unknown; UI, lazy, configuration and external discovery boundaries stay open. Next prepare the isolated generation check through the existing package owner.

### Isolated PDG packaging reproduces without constructor probes

The actual package_stubs owner packaged the saved original raw compiled PDG input twice, with fresh empty staging, compiled scope exactly [_pdg] and separate owned output roots. Both outputs contain the same stub and empty py.typed marker with identical bytes. All 2,092 function/property declarations retain their shipped signatures, including 104 rejection constructors. The actual constructor transformation sees zero generic candidates; enforced failing guards record zero constructor probes and zero runtime class lookups inside that pass. One licensed two-core child completed in 24.44 seconds with the 8 GiB memory gate, source preservation, cleanup and endpoint restoration checks passing.

The exact generated artifact is now shipped intact. Its only differences are typing imports and preserved SDK constructor docstrings; full AST comparison passes after only those declared normalizations. A reviewed new own-wheel candidate was installed offline without dependencies into the existing isolated uv consumer with system packages disabled. Actual SDK checks pass 109 positive fixtures/874 diagnostics and default checks pass 102/846. All 2,165 packaged files match installed bytes; actual providers include hrecipes.rtypes, and the SDK dependency/export regressions remain green. A local copied-script branch guard initially stopped before installation, and a prematurely started checker correctly rejected the old installed bytes. That harness failure and the final successful results are preserved separately.

Selected packaging is 1/1, with 2/2 reproducible outputs and 104/104 preserved rejection signatures. This is not fresh raw inspection or full hou+pdg generation: saved raw input and singleton reexport context remain explicit limits. Whole-goal generation remains 0/1 and constructor safety 0/104. No constructors, allocators or destructors were exercised. This delivery earns zero newly typed public functions/methods, existing-signature improvements, property improvements, public-owner discoveries or API-usage credit. Cumulative newly typed remains 166, historical evidence links 727 native/748 installed, new-target links five installed/zero native, and unresolved historical identities 499.

Four completion milestones remain: a versioned full public inventory with aliases, exclusions and configuration boundaries; per-owner annotation precision; independent finite native and installed usage evidence; and reproducible full generation/package delivery. The full unique public-owner denominator remains unknown. UI, lazy, configuration and external prerequisites remain visible. The sole medium priority review selects the existing source-staging and no-import generation path for the fixed 59 PDG source modules. This is an untested generation prerequisite and supplies context for later combined packaging; it is not a new public-discovery cohort. Exact execution review must prove that vendor source bodies, including scene, Qt and Tractor paths, cannot execute. No new safe owner-producing discovery pass is established from the inspected cohorts; exhausted loaded-only inventories will not be counted again.

### PDG source generation runs without executing source bodies

The existing source-staging and no-import AST frontend generated all 59 previously pinned PDG source modules in 29.35 seconds. All 56 current overlays merged without errors or unmatched entries. The managed project interpreter used a fresh owned staging, overlay cache, mypy cache and raw output. Actual project/tool provider paths and hashes matched the reviewed inputs, and original SDK/project inputs were preserved. No Hython, vendor import, source/class body, Qt/Tractor initialization, runtime inspection or constructor execution occurred. Disposable module/class traps and import/execution controls passed. Three parent failure controls separately proved list/null result receipts and interrupted-child cleanup.

Raw output has 1,706 matching declarations, five changed representations, two raw-only declarations and eight shipped-only declarations; 31/59 module ASTs match outright. Existing container-default elision accounts for all five changed signatures, and existing type-definition restoration reproduces all eight missing helper aliases exactly. Two module-alias candidates remain: raw annotated Incomplete variables correspond to shipped assignments to imported modules. They require actual packaging and reexport-context assessment before any defect claim or correction. Raw frontend output precedes cleanup, imports and reexports; this delivery changes no shipped stubs.

Source staging and frontend generation are 59/59, overlay inputs 56/56, source-body trap 1/1, import/execution controls 2/2 and parent failure controls 3/3. These are generation measures, not new public-owner discovery or native usage. The same exhausted source cohort is not counted again as inventory expansion. All 2,165 source/wheel/installed files and 105 scoped fingerprints remain unchanged. The prior reviewed e422a5a wheel and actual SDK 109 positives/874 diagnostics and default 102/846 installed evidence are reused without repetition.

Newly typed functions/methods, existing-signature improvements, property improvements, discovered owners and native/installed API-usage deltas are all zero. Cumulative newly typed remains 166; historical linked evidence remains 727 native/748 installed, new-target links five installed/zero native, unresolved historical identities 499. The full unique public-owner denominator remains unknown; UI, lazy, configuration and external prerequisites remain. Public inventory, per-owner precision, independent finite usage and full reproducible generation are still separate completion milestones. Next review combined saved-raw compiled PDG plus these 59 fresh source modules in owned packaging output, using existing cleanup/reexport owners and no-probe guards. Full hou+pdg generation remains 0/1 and constructor safety 0/104; no blanket native retry or source replacement is implied.

### Combined PDG source cleanup and exports reproduce

The actual source package owner cleaned all 59 previously generated PDG modules, and the actual export owner processed the assembled 60-module context twice in fresh owned trees. Each source package deferred exactly one export call until the independently validated compiled PDG artifact was present. Both final file sets and bytes match. The managed static process completed in 11.64 seconds with input/provider preservation, deadline and owned cleanup checks passing. Import/execution controls passed; no vendor source bodies, constructors, runtime inspection, Hython or source frontend were repeated.

The implicit-import helper's existing 303-name SDK catalog is pinned alongside 59 raw files, 59 staged files, 56 overlays and four tool inputs. The catalog is a dependency of import synthesis, not new owner discovery. The reused compiled artifact already includes its prior singleton export pass and remains byte-identical after combined exports. This assembled context experiment is not fresh whole-SDK main execution or proof of full-pipeline equivalence.

Across 60 module stubs, 4,569 declarations match shipped output, with zero added/missing declarations and only two changed bindings. The earlier five container-default representations and eight helper aliases are resolved by actual cleanup. The two remaining bindings are concrete generator regressions: tbut and pdg_utils, which are explicit assignments to imported private module aliases in current canonical overlays, become Incomplete annotated variables in packaged output. Forty modules match shipped bytes/ASTs outright. Nineteen remaining AST differences are imports plus the two separately compared aliases; the other difference only moves the unchanged PythonCallback class string before its unchanged _cpp_object field. Full AST equality holds after those explicit normalizations; all exact outputs are preserved. No shipped file is replaced in this delivery. Next review a correction in the existing source cleanup owner, with focused before/after evidence and unchanged callable/property signatures.

Selected source cleanup is 59/59, assembled context 60/60, fresh reproducible outputs 2/2 and import/execution controls 2/2. These are generation measures. Newly typed public functions/methods, existing-signature and property improvements, discovered owners and API-usage deltas are zero. Cumulative newly typed remains 166, historical links 727 native/748 installed, new-target links five installed/zero native and unresolved historical identities 499. Full public-owner inventory and unique denominator remain unknown. UI, lazy, configuration and external boundaries, per-owner precision, independent finite usage and full reproducible hou+pdg generation remain separate unfinished milestones; whole generation stays 0/1 and constructor safety 0/104.

All 2,165 source/wheel/installed package files and 105 scoped fingerprints remain unchanged. The reviewed e422a5a wheel and actual installed SDK 109 positives/874 diagnostics and default 102/846 are reused, with no new package build, install or checker run.

### Preserve imported PDG module aliases during regeneration

Source cleanup now uses the existing canonical overlay context to retain the explicit tbut and pdg_utils module aliases that source generation had reduced to Incomplete. Both observed failures were reproduced before correction. The helper accepts only the reviewed absolute imported-name assignment shape, rejects ambiguous or conflicting bindings, and leaves concrete generated annotations intact. The overlay is read once and reused by the existing cleanup flow; no new name resolver is introduced.

All 107 focused checks pass, including both actual aliases, conditional rebinding controls, matching/conflicting private imports, reapplication and 57 unrelated module contexts. Actual packaging of the retained 59 source inputs plus the validated compiled artifact reproduces in two fresh 60-module outputs. All 4,571 declaration groups match shipped stubs, with zero added, missing or changed declarations. Compared with the previous generated outputs, exactly the two alias files change and all 60 other files retain their bytes. Full AST differences against shipped stubs are accounted for by imports and the previously classified unchanged callback class string/field ordering.

Final review also added a conservative refusal for wildcard imports that could shadow the placeholder or private import. The first packaging experiment exposed unintended removal of unrelated duplicate typing imports. That result is retained; the implementation was narrowed and the final focused packaging run proves those imports unchanged. No Hython, native source bodies, constructors or source frontend were repeated.

The shipped aliases were already correct. This delivery repairs their regeneration without replacing unchanged package content: all 2,165 source/wheel/installed files and 105 scoped fingerprints remain identical. Existing actual installed alias callers and SDK 109 positives/874 diagnostics and default 102/846 are reused. The newly generated trees were not installed and are not counted as installed validation.

Newly typed public functions/methods, existing-signature improvements, property improvements, public-owner discoveries and usage deltas are all zero. Cumulative newly typed remains 166; historical links remain 727 native/748 installed, new-target links five installed/zero native, and unresolved historical identities 499. The full public unique-owner denominator remains unknown. Public inventory, per-owner precision, independent native/installed usage and full reproducible hou+pdg generation remain separate incomplete milestones. Whole generation stays 0/1 and constructor safety 0/104. The next checkpoint selects a concrete remaining discovery or generation prerequisite before another unrelated usage-only slice.

### Check hou generation before constructor probes

The existing hou frontend and first lexical cleanup now have a retained full-module result. One licensed two-core child completed in 23.03 seconds, wrote raw and cleaned stubs in an owned directory, and stopped before constructor classification, overlay application and later cleanup. The original frontend arguments and custom AST generator were retained. The existing in-process module inspector replaces mypy's worker so no second Hython is started; this intentional adaptation is recorded. All six library patches were restored before selecting the custom hou generator, and original tool identities and guarded phase functions were restored on exit. Six pure controls and the constructor guard control pass.

The actual output contains 392 generic constructor candidates, all matching fixed SDK source class names. Of these, 367 have textual source rejection wrappers and 25 do not. The frontend performs 490 recorded runtime enum metadata reads, bounded by 555 source class definitions, and one module metadata query. This is correspondence evidence, not constructor dispatch or safety proof. No constructors or later postprocessing were exercised. Next assess the source/runtime binding correspondence and the 25 remaining contracts through existing owners before attempting safe full cleanup.

Actual 112 tool providers and hou/_hou/_houshfs inputs are pinned. Source preservation, owned process cleanup, resource bounds and licensed endpoint restoration pass. The frontend also imports PySide6 to select its emitted Qt name; loaded Qt support names are recorded, but their actual provider paths were not separately captured, so complete SDK dependency-provider proof is not claimed. Operational helper temporary metadata is excluded from the committed frontend inventory; exact raw observations remain fingerprinted externally.

All 2,165 shipped/wheel/installed files and 105 scoped fingerprints remain unchanged. Prior installed SDK 109 positives/874 diagnostics and default 102/846 evidence is reused. The newly generated prefix output was not installed. Newly typed public functions/methods, existing-signature and property improvements, discovered owners and API-usage deltas are zero. Cumulative newly typed remains 166, historical evidence links 727 native/748 installed, new-target links five installed/zero native, and unresolved historical identities 499. Full public inventory and unique denominator remain unknown. Per-owner precision, independent finite usage and full reproducible hou+pdg generation remain unfinished. Whole generation stays 0/1, PDG constructor safety 0/104, and hou constructor safety for this cohort is unproved.

### Classify hou constructors without calling them

All 392 retained generic constructor candidates now have a source disposition. Exactly 367 have an optional docstring followed by a sole immediate AttributeError rejection; the other 25 have existing precise canonical constructor annotations. The existing overlay merger preserves all 25 ordered canonical constructor contracts, including defaults, parameter kinds, annotations and overloads, against the retained first-cleanup output. Unrelated declarations are unchanged. FloatParmTemplate retains its existing later Sequence[float] to _FloatSequence transformation; no signature repair is counted. Eleven deterministic controls distinguish the exact rejection form from conditional, nested, preceding-effect and other error forms. No SDK runtime is imported and no class is constructed.

Each candidate has one lexical class binding in the pinned source census. That does not prove its runtime binding: a trailing wildcard import from houcppportion and runtime customization remain unresolved. Runtime initializer correspondence is therefore 0/392, and allocation safety is unproved. Complete SDK constructor bodies and docstrings remain outside the repository; committed evidence retains structural facts, locations and hashes. The selected merge is source evidence, not installed validation.

The 2,165 shipped/wheel/installed files and 105 scoped fingerprints remain unchanged. Prior installed SDK 109 positives/874 diagnostics and default 102/846 evidence is reused under its original limits. New public function/method typing, existing-signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links remain 727 native/748 installed, with 499 unresolved historical identities. Full public inventory and its unique denominator remain unknown. Per-owner precision, independent finite usage and full reproducible hou+pdg generation remain unfinished; whole generation is 0/1 and PDG constructor safety 0/104.

### Generate hou constructor contracts without constructing objects

The existing hou generator no longer constructs unresolved SDK classes to decide their stub constructor signatures. It uses the exact immediate source rejection form instead, rejecting duplicate definitions, decorators and explicit conflicting class or initializer bindings. One bounded lexical scan replaces the runtime lookup; wildcard imports and dynamic customization remain unresolved. This is a source generation policy, not runtime binding or allocation safety proof. Generic-constructor reports now describe missing annotations rather than imply a native rejection test occurred.

The actual constructor pass changes exactly 367 retained constructor lines and leaves every other line unchanged. The other 25 generic constructors remain for the existing full canonical overlay, which matches with zero unmatched entries. After the existing lexical float-sequence transformation, all 392 constructor contracts match the shipped declarations and no generic constructor remains. Twenty-two pure controls cover supported rejection forms and explicit conflicting bindings. The production default source lookup, tested with only a pinned source filename and traps for every SDK class attribute, produces the same bytes as the explicit source replay. No SDK runtime, native child or constructor is run.

This change preserves all 2,165 shipped/wheel/installed files and 105 scoped fingerprints. Previous native frontend and actual installed SDK 109 positives/874 diagnostics and default 102/846 evidence are reused under their original limits. Generated external source outputs were not installed. New public-function/method typing, existing-signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166, historical links 727 native/748 installed, and unresolved historical identities 499. The full public inventory and unique denominator remain unknown. Full reproducible hou+pdg generation is still 0/1: later exception, enum and positional-only passes and end-to-end packaging are not established by this constructor replay. Runtime initializer identities remain 0/392 and PDG constructor safety 0/104.

### Identify calls needed by the remaining hou cleanup

The source audit accounts for ten ordered main boundaries and thirteen cleanup/helper dependencies using three retained stages. Constructor classification, overlay merging, float-sequence edits and final reports have lexical paths. Exception classification and enum/positional inference also read runtime attributes or signatures, which can invoke hooks. Enum inference calls hou.text.expandString with the literal $HFS and reads 920 selected help entries. Positional inference can actually call a builtin with an unknown keyword after signature inspection fails. That fallback is not a general guarantee that the builtin body cannot execute; full cleanup is not cleared for launch.

The first-cleanup and post-constructor stages each contain 381 bare enum annotation cells and 17 missing-doc fallback candidates, with 6,025 potential positional lookup declarations. After the canonical overlay and lexical float pass, those counts are 298 cells, 14 fallback candidates and 6,627 lookup declarations. These are source declaration counts, including their recorded spellings, not actual runtime builtin subsets or new unique public owners. Generic constructors reconcile as 392, 25 and zero across the three stages.

The pinned SDK CPython header declares PyCFunction_GetFlags and METH_KEYWORDS; the installed library exports that metadata symbol. No FFI query or target function was executed. The smallest next correction is to review a noncalling builtin-metadata fallback in the existing keyword classifier, preserving unsupported cases. Any later native metadata/cleanup child still requires exact provider, input and guard review and must reuse the retained frontend rather than repeat it.

All shipped package bytes remain unchanged and previous native/installed evidence retains its original limits. This assessment adds zero public-function/method typing, signature/property improvements, discovered owners or native/installed usage. Cumulative newly typed remains 166, historical links 727 native/748 installed, and unresolved identities 499. The full public unique denominator is unknown; full reproducible hou+pdg generation remains 0/1, runtime initializer identities 0/392 and PDG constructor safety 0/104.

### Classify builtin keywords without calling the function

The existing keyword classifier no longer calls its target when signature inspection fails. A real standard-library reproduction showed the old fallback inserting an unexpected keyword into an owned empty dictionary. The replacement leaves that dictionary unchanged. It accepts only exact builtin function objects on CPython, obtains a fresh typed public PyCFunction_GetFlags handle, and reads supported calling-convention flags. Unsupported objects, APIs, errors, unknown flags and METH_METHOD stay conservative. The existing successful-signature path retains its behavior.

The managed CPython check records eight actual standard-library builtin metadata targets, nine verified header constants and 24 focused controls. The metadata getter is tied to its actual mapped provider; ctypes is built into this managed interpreter, so no extension-file path is invented. Traps show no target invocation, and shared getter argument/result types and global identities remain unchanged. Controlled unavailable-signature, missing-API and invalid-flag branches are distinct from actual metadata records. These checks are not SDK builtin observations, and signature/attribute inspection is not claimed generally free of hooks.

All 2,165 shipped/wheel/installed files and 105 scoped fingerprints remain unchanged. Previous SDK native and installed proof remains under its original limits; no SDK cleanup or installed checker ran for this source correction. New public-function/method typing, signature/property improvements, discovered owners and SDK native/installed usage deltas are zero. Cumulative newly typed remains 166, historical links 727 native/748 installed, and unresolved identities 499. The full public unique denominator and SDK builtin subset remain unknown. Full reproducible hou+pdg generation remains 0/1; any later retained-input cleanup child needs exact review, provider pins, call guards and the existing resource/licensing cleanup gates.

### Check hou cleanup using the retained frontend output

All eight existing cleanup passes completed against the retained hou frontend output in 70.94 seconds. The canonical overlay matched with no unmatched entries; zero generic constructors and two bare enum annotation identities remain. Eight actual SDK builtin records were classified through the pinned public CPython metadata getter, without calling those inspected targets. The single permitted SDK path query used the bound function, receiver, caller and literal $HFS, and returned the pinned SDK root. The call guard recorded no violations. All input, source, process, helper, profiler, alarm and license restoration checks passed.

Two earlier attempts stopped before cleanup. Their exact inputs, logs and outcomes remain recorded. A pure control showed serialized code bytes are not a stable identity oracle. Strict comparison then exposed the actual live difference: the reference compiler inherited the test script's future-annotations flag. Explicitly isolated compilation preserves source-declared future imports and matches all 18 live code fields. The final child is bound to 53 focused controls; seven separate controls verify the declaration comparison.

The candidate matches all 10,196 shipped declaration groups, with zero added, changed or missing groups; all 577 class constructor groups also match. That comparison excludes imports. All 55 candidate import bindings occur in the shipped stub, which has one extra type_check_only import. An initial interpretation called its absence a defect, but direct AST checks falsified that claim: neither output uses the name. The merger consumes the overlay's 422 marker uses. No import fix or package candidate is justified by this difference. The next concrete task is a reviewed fresh frontend-to-cleanup exercise using these established boundaries; a retained-input replay does not close that milestone.

All 2,165 shipped, installed and wheel files and 105 scoped fingerprints remain unchanged; prior installed and native usage proof retains its original limits. New public-function/method typing, signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166, historical links 727 native/748 installed, and unresolved identities 499. Full public discovery, per-owner annotation precision, independent native/installed usage and reproducible generation remain separate incomplete milestones. The full public unique denominator remains unknown. This retained-input cleanup is not a fresh frontend-to-package run: full hou+pdg generation stays 0/1, runtime initializer identities 0/392 and PDG constructor safety 0/104.

### Check fresh hou generation through cleanup

One fresh hou frontend and all eight existing cleanup passes completed in 80.69 seconds. The fresh raw, first-cleanup and final files match the three retained stage bytes exactly. The final output again matches all 10,196 shipped declaration groups, with zero added, changed or missing groups; all 577 class constructor groups and all 55 candidate import bindings are preserved. The shipped stub's extra type_check_only import is unused in both outputs, so the earlier import-defect interpretation remains falsified.

The frontend used the original arguments and established in-process inspection adaptation, queried only hou and recorded 490 source-class enum reads within its 555-node bound. These metadata reads ran before the separate cleanup call guard. The six patched tool globals, enum reader, guarded helpers, working directory and cache environment were restored before cleanup. Actual SDK/tool providers were checked before use; 112 tool pins and all 105 Qt input file pins were preserved. Five actual physical Qt providers have file hashes, while 24 embedded/non-file support module spellings are recorded without invented file-provider credit. The import inventory did not import extra modules.

The exact combined child passed 72 focused controls, including wrong-provider preflight stops, failed-frontend provider snapshots and inspected-property retention. The one two-core child stayed within its 240-second cooperative and 270-second parent deadlines. All code-field, source/input, profile, helper, process and license restoration checks passed. Cleanup retained zero generic constructors and two bare enum annotation identities, with no unmatched overlay entries or call-guard violations.

This closes the named fresh hou frontend-to-cleanup link. It does not establish unmodified multi-module main, fresh combined hou+pdg packaging, every configuration or installed usage. All 2,165 shipped, wheel and installed files and 105 scoped stub fingerprints remain unchanged, so their prior proof is reused under its original limits. New public-function/method typing, signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166, historical links 727 native/748 installed, and unresolved identities 499. Full public inventory, per-owner annotation precision, independent finite usage and reproducible combined generation remain separate incomplete milestones; the full public unique denominator is unknown. The initial follow-up proposal was source-only assembly with the verified PDG context. Source review subsequently withdrew it because the export helper excludes hou and the exact selected context has no cross-boundary from-import demand; the following delivery records that correction. Arbitrary usage-only slices do not resolve the generation gap.

### Check fresh PDG generation through packaging

One fresh `_pdg` inspection reached the current packaging owner in two fresh output trees. The 59 source frontend artifacts and staged source files were reused from their verified run. Both actual `package_stubs` passes processed the selected 60-module context and called its export helper once. All 62 output files are byte-identical between passes and to the verified context; all 4,571 declaration groups match shipped contracts, with no added, missing or changed groups. Fresh raw bytes differ from the retained raw artifact in two lines containing object addresses; removing address values makes the raw text equal. Two passes from one fresh raw output prove packaging reproducibility, not two fresh frontend runs.

Both constructor phases preserved all 104 explicit rejection signatures with zero generic candidates, constructor probes or constructor-phase runtime lookups. Actual SDK and tool providers were checked before use; the existing 303-name implicit-import catalog and SDK directory were pinned and rechecked. The one two-core child completed in 39.12 seconds and passed the 8 GiB memory gate and bounded deadlines. All source/input, tool-global, helper, working-directory, cache, process and license restoration checks passed. The exact child passed 29 focused controls, including wrong provider/context stops, missing or bad inspector properties, constructor guard failures and partial-output retention. The two hou version/UI setup queries are recorded without usage credit; import initialization and opaque native effects are not a universal call-safety claim.

Review withdrew the preceding assembly proposal: the library helper intentionally excludes hou/houtypes, and the exact 61-module context contains zero cross-boundary from-import nodes. Replaying that helper twice would not check a new hou export obligation. This delivery instead closes the selected fresh compiled PDG frontend-to-current-packaging link. It does not run all configured library extensions, establish safe constructor invocation, or prove one fresh whole hou+pdg package.

All 2,165 shipped, wheel and installed package files and 105 scoped stub fingerprints remain unchanged. Their prior installed proof is reused under its original limits; no wheel, install or checker run was repeated. New public function/method typing, existing-signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links remain 727 native and 748 installed, with 499 unresolved historical identities. Full public inventory, per-owner annotation precision, independent finite usage and reproducible combined generation remain separate incomplete milestones. The full public unique denominator is unknown. The sole medium reviewer selected fresh generation of all 59 source modules together with the compiled PDG frontend as the next bounded gate, replacing the reused source artifacts. This specific generation link takes priority over arbitrary usage-only repetition. No safe new owner-producing discovery cohort is established; UI needs a measured usable graphics provider, and configuration discovery needs a concrete unmeasured input. This generation result supplies no discovery credit.

### Generate PDG source and compiled stubs together

One fresh compiled PDG frontend and one fresh no-import frontend for all 59 selected source modules fed the current packaging owner in the same bounded run. A separate inert module/class-body trap frontend tested source non-execution. Both packaging passes processed the selected 60-module export context and produced 62 byte-identical files to each other. Of those, 57 match the verified context byte for byte; five add same-name import aliases. All 4,571 shipped declaration groups remain equal, with no changed, added or missing groups. The five differences expose `PDGNPollingClient` in two module paths and `PDGNetMQRelay` in three. Import targets and declaration groups are unchanged. These regenerated export bindings are unpromoted and have no installed validation; their cause and required source-owner treatment remain a separate gap. All 59 staging files match retained bytes; the same five raw files differ.

The first native attempt timed out during staging after 272.96 seconds and produced no child result; it earns no child completion or restoration credit. Its exact inputs, controls and parent cleanup result remain archived. Pure checks reproduced an ordinary timeout being swallowed by the merge owner, so the child now uses a cooperative abort that escapes ordinary exception handlers. Intended read-only staging links require exact selected source targets and hashes; raw and package outputs still forbid links. Repeated import-path resolution was reduced to one uncached physical check per import. The reviewed child/parent bounds are 360/390 seconds. The second attempt completed both frontends in 295.36 seconds, then stopped before packaging because two lazily loaded Mypy plugins were absent from the reviewed provider list. Their installed file hashes and RECORD entries matched the committed Mypy revision. They were added to the retained 113 pins, giving 115; the successful run below reran the source frontend with those pins checked before use. Neither failed run receives packaging credit. The original component estimate was 278.84 seconds; the second observed cost plus the entire previous compiled/package run conservatively projected 334.48 seconds, leaving 25.52 seconds below the 360-second child limit. These estimates do not guarantee completion; the passing run below supplies actual evidence.

The source phase reused the existing call guard and source staging owners. It rejected loaded vendor imports through both standard entry points, rejected vendor/staged execution including relative filenames, and forbade runtime inspection while parsing source. Actual SDK/tool providers were checked before use and immediately after the source frontend, before packaging. Hython's standard library was separated from vendor roots: 693 existing file pins are an allowance, while actual observed providers retain their own file hashes and spec origins. Frozen origins are not proof that a Python file supplied the running code. All 61 focused controls passed, including held Python/native callable references, the SDK standard-library layout and failure restoration with partial output.

Both constructor phases preserved all 104 explicit rejection signatures with zero generic candidates, probes or constructor-phase runtime lookups. The 303-name implicit-import catalog remained pinned and unchanged. The one two-core child passed the 8 GiB memory gate and reviewed deadlines; actual duration is 301.30 seconds. Source/input, profile, importer, helper, cache, tool-global, working-directory, process and license restoration checks passed. The two hou setup queries are uncredited. These finite guards do not prove universal SDK or opaque-native call safety.

This closes the selected fresh PDG source-plus-compiled generation-to-packaging link. Two packages from one fresh frontend set prove packaging repeatability, not two independent frontend executions. A deterministic reconciliation of the actual fresh hou artifact and these fresh PDG artifacts closes the named 61-module declaration-group comparison: 10,196 hou groups and 4,571 PDG groups match shipped declarations, with no cross-boundary from-import demand. Import/export contract completeness remains open. The hou file retains its reviewed byte/import differences; this is not whole-package byte equality. Fresh hou generation remains a separate run; unmodified library main, all configured extensions, every configuration and a fresh whole hou+pdg package remain unproved. No cosmetic shipped rewrite, new wheel, install or repeated checker was needed: all 2,165 shipped, wheel and installed package files and 105 scoped stub fingerprints remain unchanged, so prior installed proof is reused with its original limits.

New public function/method typing, existing-signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links remain 727 native and 748 installed, with 499 unresolved historical identities. Public inventory, per-owner annotation precision, independent finite usage and reproducible full-package generation remain separate incomplete milestones. The full public unique denominator remains unknown. The sole reviewer rejected repeating the five Qt-class callable census: its 117 callable rows already joined the existing inventory. A bounded static feasibility check found two nested enum namespaces whose own members were not captured by that collector; the shipped 21 values and two format methods are already typed. That is an observation prerequisite, not a demonstrated missing owner or typing defect. The concrete five-file export drift now takes priority for bounded source-only diagnosis before another usage slice or the enum observation proposal. No safe new owner-producing discovery cohort has been established; generation continuity supplies no discovery credit and does not justify arbitrary usage-only repetition.

### Explain five regenerated PDG import exports

One accepted source-only frontend processed exactly five retained staged files in 14.13 seconds. All five outputs match the retained managed-source bytes; none matches the five Hython-generated import aliases. The existing export owner recorded all five intended file/import decisions, ten selected-name decisions in total: each name was referenced, had no explicit nonempty export list, was public and unaliased, and returned false. The paired trace observes the original private-name calls without adding dispatch. This explains the managed output decision. A five-target semantic graph differs from the original 59-target graph, so it does not establish the cause of the Hython differences. The five regenerated aliases remain unpromoted.

Three earlier stops remain bound to their actual logs and inputs: an empty-output assertion before tool use, a synthetic filename rejected as a physical staged path, and a completed frontend whose provider gate rejected an unpinned existing native tool. The final plan checks 563 file pins, including that tool's installed RECORD hash and size. All 13 focused controls and actual provider/restoration checks passed. The synthetic-code distinction follows the existing source guard; it is not a general execution sandbox. There was no Hython run, package rewrite, wheel build, installation or repeated installed checker.

All 2,165 shipped, wheel and installed files and 105 scoped stub fingerprints remain unchanged; prior native and installed usage proof retains its original limits. New public-function/method typing, signature/property improvements, discovered owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links remain 727 native/748 installed with 499 unresolved identities. Full public inventory, per-owner precision, independent finite usage and reproducible full-package generation remain separate incomplete milestones; the full public unique denominator remains unknown. The concrete export discrepancy outranks arbitrary usage-only repetition. The sole reviewer accepted nonreproduction as this task’s stop rule and selected the bounded two-enum own-namespace observation next, after exact-child review. A general search-path audit lacks a demonstrated discriminating input. The export difference stays open and unpromoted; enum observation promises neither a new owner nor a typing defect.

### Check the two nested enum namespaces exposed by Qt models

A single bounded metadata observation completed in 14.82 seconds. It captured the own namespaces of CustomRoles and StateFlags through four source-assigned model routes. All 21 existing typed enum values match their stored names and integer values. Both existing format declarations point to the same within-child binding as integer formatting; this is identity evidence, not a formatting call. The two stored constructor entries also share one object, but their standard-library owner identity, per-enum call shapes and construction safety were not observed. All 29 public own-member rows and all four alias routes have explicit dispositions. The selected nested routes were absent from the earlier callable-route census, but their declarations were already present. No annotation defect was found, so no declaration changed.

The child constructed no application, widget, model or enum, imported no UI wrapper and invoked no target method. Final application absence, six binding providers and the compiled provider were checked; node/graph state, source custody, owned-process cleanup and license restoration passed. The one two-core child passed the 8 GiB gate and 90/180-second bounds. All 24 child and two parent controls passed, including final-provider/application rejection and retaining the terminal receipt before rejecting post-run custody drift. These finite metadata controls do not prove live UI availability, every configuration or opaque-native safety.

All 2,165 shipped, wheel and installed files and 105 scoped fingerprints remain unchanged; prior installed and native usage proof retains its original limits. Newly typed public functions/methods, existing-signature/property improvements, newly established unique owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical evidence links remain 727 native/748 installed with 499 unresolved identities. Full public inventory, per-owner precision, independent finite usage and reproducible full-package generation remain separate incomplete milestones; the full public unique denominator remains unknown. The five PDG export differences stay open and unpromoted. This pass closes only the named nested-namespace observation gap. A current source-only recheck resolves all 23 originally selected annotation owners with no missing, Any or Incomplete signature annotations; that does not prove annotation precision or installed use. Their original priority records are explicitly historical. The sole reviewer selected six already typed Matrix2/3/4 at/setAt declarations that lack target native/static links as the next finite usage task: no ready annotation defect or unexamined safe discovery input emerged here. UI/Tractor prerequisites remain concrete, and the five export differences lack a new discriminating input. No further public inventory replay is justified by these results.

### Check matrix element reads and writes

All six existing Matrix2/3/4 element readers and writers passed one native exercise in 15.55 seconds. The 18 target calls cover two distinct reads and integer/fractional writes per size. Nonsymmetric exact values distinguish row from column; complete tuple comparisons confirm each write preserves every other cell. Three constructors and nine tuple helpers are uncredited setup and readbacks. Other positions, invalid inputs and broader behavior remain unproved. Source/provider custody, the one two-core child, 8 GiB gate, cleanup and license restoration passed.

Both focused installed profiles pass nine new exact type assertions, 15 expected rejections, the original callers and their nine rejections, wheel-byte comparisons and the generator export check. The first installed attempt matched diagnostics but failed because the checker demanded unrelated modules from earlier caller sets. That failure is preserved. The existing checker still defaults to requiring its full provider catalog. Its reviewed explicit loaded mode always requires the six core modules and hrecipes.rtypes, checks every other parsed catalogued provider, and reports unobserved modules; SDK dependency checks remain required. Eight provider controls, 11 child controls and two parent controls pass. This focused proof does not rerun or replace the prior full SDK results (109 positive fixtures and 874 expected diagnostics) and default results (102 positive fixtures and 846 expected diagnostics). All 2,165 package files and 105 scoped fingerprints are unchanged; no wheel build or installation occurred.

Exactly six existing historical rows gain both finite evidence links, bringing linked totals to 733 native and 754 installed. Newly typed public functions/methods, existing-signature improvements, property improvements and newly established unique owners are zero; cumulative newly typed remains 166. Historical unresolved identities remain 499; new-target proof remains 5 installed/0 native. The full public unique denominator is unknown. Public inventory, annotation precision, independent finite usage and full reproducible package generation remain four incomplete milestones.

The sole medium reviewer assessed discovery priority before another usage-only slice. The next bounded step is source-only import feasibility for nine documented class values on ColorSwatchButton and InputField, absent from the frozen native names. These are already typed. Inspect the two exact modules and their concrete imports against retained provider evidence; do not infer safe headless imports, construct widgets or retry the unchanged Vulkan prerequisite. The older 451 documentation headings and 499 unresolved identities already have finite dispositions and do not supply an untouched cohort. This assessment grants no discovery, typing or usage credit.

### Check import prerequisites for nine documented Qt values

The source-only discovery assessment accounted for all six ColorSwatchButton Position values and all three InputField type values. Each is an integer literal in the SDK source and already has an int annotation in the shipped stub. None has a stored value record in the retained headless documentation inventory. Source literals and annotations do not establish actual runtime or installed values.

No supported bounded ordinary headless route was established. The public hou.qt initializer is gated on UI availability and its headless branch removes qt. Ordinary imports of either source submodule first execute the shared package initializer, which imports hutil.PySide before the selected classes. That wrapper enumerates and imports binding submodules, deferring only QtWebView. Prior finite Qt provider observations do not cover this broader loader. This does not prove the imports crash, create an application or intrinsically require Vulkan. No SDK imports, source execution, synthetic parent packages, widgets or native runs were used.

All nine source values and existing annotations and all eight selected source fingerprints are accounted for; admitted bounded runtime routes remain 0/1. All 2,165 package files and 105 scoped fingerprints remain unchanged. Typing, signature, property, unique-owner and native/installed usage deltas are zero. Cumulative newly typed remains 166, with 733 native/754 installed historical links and 499 unresolved identities; the full public unique denominator remains unknown. Public inventory, annotation precision, independent finite usage and reproducible full-package generation all remain incomplete.

The next concrete discriminator is a focused strict installed visibility check for the already observed public PDGNetMQRelay export through pdg.types.schedulers.tbdeadline, with exact source export-policy inspection first. It uses the existing installed checker and canonical type, without construction or API calls. An unchanged accepted route would reject this defect hypothesis; no correction is presumed. This export check takes priority over another usage-only slice or another attempt to explain the environment cause of all five unpromoted export differences.

### Check the Deadline relay class export in the installed package

A strict caller reproduced one real public export defect: importing PDGNetMQRelay through pdg.types.schedulers.tbdeadline failed because the stub did not explicitly export it. Saved native namespace and SDK source records identify the same public class as the canonical pdgutils relay. The canonical annotation import and shipped import now explicitly export that same class. Class and function declarations and every other shipped byte remain unchanged.

A fresh one-file frontend passed. Its first packaging attempt lacked an explicit SDK root; a changed packaging-only attempt passed the retained 303-name module catalog but removed six existing exports in its isolated context. Both attempts were rejected and preserved. The final correction uses the existing generator export helper on the pinned shipped stub, with the canonical overlay and retained frontend confirming intent. One candidate transformation and a second stability invocation passed. This does not establish successful singleton or full-context regeneration.

The reviewed own wheel was installed offline without dependencies into the existing isolated uv consumer. Both SDK and default installed profiles pass two canonical class type assertions, three affected preserved caller pairs, all 60 expected rejections including nine original rejections, generator export checks and all 2,165 wheel/installed bytes. Actual provider paths are checked. Existing native evidence is reused; no relay was constructed and no scheduler service or native run was launched.

This corrects one known alias, with zero newly typed functions or methods, signature or property improvements, unique owners, native calls or usage credit. Cumulative newly typed remains 166; historical links remain 733 native and 754 installed, with 499 unresolved identities. The full public unique denominator remains unknown. Public inventory, per-owner precision, independent usage and full-package generation remain separate open milestones. Assess the four remaining retained PDG generation export differences against source and runtime binding policy before another usage-only slice; no further defect is presumed.

### Check relay class exports from the MQ utility modules

The original SDK sources and saved import-origin records expose the canonical relay class through pdg.utils.mq and pdg.utils.simple_mq. A strict installed baseline independently rejected both imports because their stubs did not explicitly export the class. Both canonical overlay imports and shipped imports now export the same relay. The existing generator export helper produces exactly those two import changes, with stable reapplication and unchanged class/function declarations. There were two transformations and four helper invocations, including stability checks; no frontend, packaging or native runs.

Both actual installed profiles pass four new canonical class type assertions, two preserved Deadline relay assertions, three affected preserved caller pairs and all 44 expected rejections including nine original rejections. Generator export checks, actual provider paths and all 2,165 source/wheel/installed bytes pass. The combined own wheel was installed offline without dependencies into the existing isolated uv consumer. These are focused checks, not a full fixture rerun or executed relay/service calls.

The four other saved generation differences are dispositioned separately: two polling-client imports are already explicit in the shipped stubs; two relay imports occur only in annotation overlays and have no matching named original-source import or executable name occurrence. The latter were not promoted. This does not prove general runtime absence or explain the environment cause of the generation differences.

The parent-requested discovery assessment also checked a literal installed package-directory indirection beyond the loaded inventory. Its one direct package JSON supplies no PDG type directory in the inspected root/platform locations; activation and other configurations remain unmeasured. No ready new owner cohort was established. The follow-up source-only admission check examined the fixed ordinary Qt loader, three package initializers and literal immediate imports: 11 source files and 58 physical extension hashes. It admitted no ordinary route. Qualified wrapper imports and unqualified package-walk recursion remain distinct; native initializer effects and actual unqualified resolution are unmeasured. Source code places application construction inside functions and does not prove construction merely on import. Prior finite Qt provider observations do not establish this broader loader. Do not repeat the nine-value comparison, unchanged full-UI attempt or disposed source inventories. With no ready new owner cohort or demonstrated precision defect established by this bounded assessment, a named finite usage gap may proceed honestly as usage.

All four full-goal milestones remain open: a versioned public inventory and unique denominator, per-owner annotation precision, independent native/installed usage, and full-target generation/package reproducibility. These known alias corrections add zero newly typed functions or methods, signature/property improvements, unique owners, native calls or usage credit. Cumulative newly typed remains 166, historical links remain 733 native and 754 installed, and 499 historical identities remain unresolved. The full public unique denominator remains unknown.

### Check oriented bounds from point sets

Both actual installed profiles pass 11/11 type assertions for ten existing oriented-bounds owners, 10/10 new expected rejections and the original 9/9 rejections. Actual providers, all 2,165 unchanged package bytes and generator export checks pass. An initial SDK check failed only because its expected list-item marker was one column early; that report is preserved and the marker corrected. No wheel build or installation occurred. Other fixtures retain their earlier evidence limits.

The planned native gate remains incomplete: zero of ten owners accepted under that gate and 11/22 target calls executed in the second attempt. The first attempt stopped after two returns because the fixture used a matrix readback helper on Vector3. Only vector readback changed to documented tuple conversion, under exact review. The second attempt returned all ten selected types for family 0, including two containment results, then failed the rectangle full-length oracle. Its 3D geometry checks passed. The installed SDK C++ wrapper independently shows that rectangle sizevec returns radii; the retained rectangle values are half the expected full lengths. This demonstrates a fixture assumption, not an annotation defect. Pure arithmetic reanalysis using radii passes the fixed family-0 geometry checks but does not relabel the original failure. Family 1 remains unexecuted. No unchanged native retry or tolerance relaxation occurred.

Both attempts retained exact provider and source custody, partial scene and context preservation, geometry cleanup, the single two-core child and 8 GiB gate, owned process cleanup and license restoration. The first no-go review and all failed observations remain available. All 28 geometry controls and eight failure-retention controls pass; they establish only their pure boundaries, not native success. Setup and readbacks earn no extra credit.

Exactly ten existing historical rows gain installed links and no native links, bringing linked totals to 733 native and 764 installed. Newly typed public functions/methods, existing-signature improvements, properties and newly established unique owners are all zero; cumulative newly typed remains 166. There are 499 unresolved historical identities; new-target evidence remains five installed and zero native. Full public unique denominator remains unknown. Inventory, annotation precision, independent native/installed usage and full reproducible generation remain incomplete milestones.

The canonical priority assessment records the remaining discovery prerequisites. Literal installed package-path inspection found no new PDG cohort. The ordinary Qt loader assessment covered 11 source files and retained 58 physical extension hashes but admitted no runtime route; unqualified resolution and native initializers remain unmeasured. These findings do not establish global completeness or runtime failure. The sole reviewer justified this named usage gap after those bounded checks; usage carries no discovery credit. Continue safe work with the native gap open, rather than replaying it or stopping the full goal.

### Check rectangle radii against point positions

Four already typed rectangle owners passed four selected calls on the previously unexecuted second point family in 13.38 seconds. The SDK wrapper defines sizevec as radii. Their doubled values match the known unequal full side lengths; center, finite positive values, orthonormal row basis, projected enclosure and extrema, and reconstructed corners pass with axis signs and ordering allowed. Four Vector2 setup constructors and three tuple readbacks are uncredited. Exact providers and source custody, the one two-core child and 8 GiB gate, finite deadlines, owned cleanup and license restoration pass. Immediate scene children and named PDG contexts are preserved, with no geometry or scene mutation; this remains partial state proof.

No first-family or 3D calls were repeated. The original two-family oriented-bounds gate remains failed with its original reports; this follow-up does not complete its 22-call plan or close its issue. Saved first-family arithmetic reanalysis remains diagnostic only. The nine new pure geometry controls and inherited typed retention/finalization controls retain their own limits.

The unchanged actual installed SDK/default proof is reused for these four contracts with pinned reports and matching caller bytes. No new installed checker, provider observation, build or install is claimed. All 2,165 installed, wheel and shipped package files and 105 scoped fingerprints are deterministically unchanged. Four existing historical rows gain first finite native links; installed links are unchanged. Totals are 737 native and 764 installed, with 499 unresolved historical identities. Newly typed public functions/methods, existing-signature improvements, properties, new unique owners and installed usage delta are all zero; cumulative newly typed remains 166. New-target evidence remains five installed and zero native, separate from historical rows.

The full public unique denominator remains unknown. Inventory, per-owner precision, independent native/installed usage and full reproducible package generation remain open. The current priority assessment retains the bounded package-path and ordinary Qt loader discovery limits. The next assessed boundary concerns combining the independently generated hou and PDG outputs, with provenance and missing current-context evidence made explicit before choosing another usage slice. Continue the full goal without merging or another batch gate.

### Regenerate the PDG export context after relay repairs

Both current MQ source frontends completed in 14.73 seconds through managed no-import staging. The completed tbdeadline frontend phase is reused from its retained failed singleton-packaging attempt, with phase success distinguished from whole-attempt failure. The other 56 source artifacts and the processed compiled artifact retain their exact provenance. Two actual packaging passes over all 60 PDG participants completed in 11.87 seconds. Independent rehashing confirms both 62-file outputs match their recorded manifests and each other. All 4,571 declaration groups remain unchanged; all 60 non-import ASTs are accounted for while preserving alias assignments and verifying the exact unchanged callback string/field ordering.

The three repaired relay routes retain explicit exports. The promotion gate remains failed: both managed MQ outputs leave PDGNPollingClient implicit, unlike frozen Hython output and current shipped stubs. This reproduces the previously recorded frontend difference; it does not establish an environment cause. The original SDK source has no named import of that class. Neither shipped aliases nor zero source occurrences establish runtime export policy. Exact import multisets and differences are retained, with no generic alias erasure. Twenty preexisting frozen-versus-shipped byte differences are pinned separately; only the two MQ files change against the frozen context. No generated files are promoted or installed.

All 2,165 installed, wheel and shipped package files and 105 scoped fingerprints remain unchanged. Prior actual installed relay callers and provider reports are reused; no new checker, provider observation, wheel installation, Hython or constructor is claimed. Newly typed public functions/methods, existing-signature improvements, property improvements, public-owner discoveries and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links remain 737 native and 764 installed, new-target links five installed and zero native, and unresolved historical identities 499. The original oriented-bounds native gate remains failed.

The full public unique-owner denominator remains unknown. Public discovery, per-owner annotation precision, independent native/installed usage and full reproducible hou+pdg generation remain separate open milestones. The recorded discovery assessment resolved the literal package-path indirection without a new PDG cohort and retained the ordinary Qt loader as not admitted because native initializers and unqualified recursion are unmeasured. This concrete generation/export discrepancy takes priority over another unrelated usage slice. Continue with its smallest discriminating existing-owner assessment, preserving current work and all evidence limits; no new approval gate or merge.

### Check the second oriented box point family

Six already typed 3D owners passed seven selected calls on the previously unexecuted second point family in 13.41 seconds, including contains for the fixed interior and exterior points. Exact public result types, finite positive sizes, fixed expected center, orthonormal row axes, point enclosure and tight projected extrema pass. Center and tightness remain fixture hypotheses beyond the documented enclosing-box guarantee; no expected 3D side-length comparison or global minimum-volume claim is made. No first-family or rectangle calls were repeated. One owned Geometry and eight points were cleared, with immediate scene children and named PDG contexts preserved. Setup and three readbacks earn no target credit. One-child/two-core/8 GiB, provider/input custody, deadlines, owned cleanup and license restoration pass.

Three narrowed pure flow controls pass alongside reused geometry and retention controls. The original two-family oriented-bounds gate remains failed with its unchanged evidence; these finite follow-ups do not turn its 22-call plan into a completed run. The existing actual installed SDK/default callers and provider reports are reused against unchanged bytes. All 2,165 installed, wheel and shipped package files and 105 scoped fingerprints match. No new checker, provider observation, build or installation is claimed.

Exactly six existing historical rows gain first finite native links, bringing totals to 743 native and 764 installed. Newly typed public functions/methods, existing-signature/property improvements, new unique owners and installed usage delta are zero. Cumulative newly typed stays 166; new-target links stay five installed and zero native; 499 historical identities remain unresolved. The full public unique-owner denominator is unknown.

The preceding bounded discovery assessment found no new PDG source cohort under the selected literal package root. Ordinary Qt remains not admitted because native initialization and unqualified recursion remain unmeasured. The polling generation difference is already present in retained raw frontend output, and no policy-backed alias correction is established; no generation replay follows. These stop rules justified this specific unexecuted usage family over another discovery inventory. Public inventory, annotation precision, independent native/installed usage and full reproducible generation remain separate open milestones. Continue the next reviewed concrete gap without a new scope gate or merge.

### Accept nested matrix rows when replacing matrix contents

Matrix2.setTo, Matrix3.setTo and Matrix4.setTo now accept nested float rows as well as flat values. The SDK documents both forms. Before edits, the actual installed wheel rejected all three nested calls while flat calls passed. One reviewed native attempt completed six selected calls in 13.28 seconds: each returned exact None and replaced every component with the fixed expected values. Attempted forms and bounded actual values/types are retained before validation. Three numeric constructors and six readbacks are uncredited setup. Providers, one-child/two-core/8 GiB, custody, deadline, scene/context preservation and license restoration pass.

Only three existing input annotations change through the existing overlay merger and float-sequence normalizer. All unrelated ASTs remain unchanged, focused generation repeats byte-for-byte, and the raw SDK source has matching three-method signature correspondence without executing its bodies. The existing normalization emits _FloatSequence | Sequence[_FloatSequence], matching established vector-compatible sequence semantics. Native proof is finite tuple input; annotations do not enforce row lengths or prove arbitrary sequence implementations.

One reviewed own wheel was installed offline without dependencies into the existing isolated uv consumer under standing authority. The exact wheel hash is d1ada5e4f06e095209408444a2c35fdc304c8cc07d63c3e81090d65b78a00c24. Environment identity and disabled system packages remain unchanged. Both actual installed SDK/default profiles pass six affected positive assertions and six rejected object/nonfloat-row calls, preserve matrix-access and oriented-bounds regression pairs plus original callers, and verify actual providers including hrecipes.rtypes. All 2,165 package files match source/wheel/installed bytes and all 2,168 wheel RECORD entries verify. Only the hou stub and RECORD differ from the preceding wheel. No unchanged native tests were repeated.

Three existing-signature improvements earn zero newly typed public functions/methods, properties or new unique owners. Three existing historical rows gain their first independent finite native and actual installed links, making totals 746 native and 767 installed. Cumulative newly typed remains 166; new-target links stay five installed and zero native; 499 historical identities remain unresolved. The full public unique-owner denominator is unknown. The original oriented-bounds native gate and polling generation promotion gate remain failed with their original evidence. Public inventory, per-owner precision, independent native/installed usage and reproducible full generation remain separate open milestones. This concrete precision correction took priority over another usage-only slice after the recorded bounded discovery stop rules. Continue the next reviewed in-scope gap without merging or another approval gate.

### Catch invalid matrix rotation and transform orders

Matrix3.extractRotates, Matrix4.extractRotates and Matrix4.explode now restrict five order arguments to the SDK's six rotation or transform permutations, following the convention of neighboring extractors. Three existing method signatures improve; this is five parameter refinements and zero newly typed public functions/methods. Before edits, the actual installed annotations accepted all five invalid literals. Both final SDK/default installed profiles accept21affected assertions and reject those five invalid positions, preserving matrix-setTo/matrix-access pairs plus original callers. Dynamic unchecked str callers now need known allowed literal types or validation. Dictionary return, pivots, defaults and parameter kinds remain unchanged.

The original26-call native gate FAILED after7valid Matrix3 returns and one rejected invalid order in 13.56 seconds. Its captured exception name was ValueError, contrary to the documented OperationFailed. Exact builtin identity and final Matrix3 component preservation were not measured. That original failed gate, child, plan, controls and results remain unchanged, and Matrix3 gains no native row link.

A separately reviewed continuation executed only the18previously unexecuted Matrix4 calls in 13.44 seconds:14valid returns and4invalid-order rejections. Exact builtin ValueError identity was independently recorded for all four; actual class judgment occurred in a separate review, without rewriting raw pending fields. Valid returns have the expected zero rotation and exact four decomposition keys/components. Final identity-matrix components, providers, source custody, partial scene/context snapshots, one-child/two-core/8GiB, deadline, cleanup and endpoint restoration pass. Constructors/readbacks are uncredited. No Matrix3 input was replayed. Independent review supports all three input corrections, while admitting only the two complete Matrix4 native rows.

The existing overlay merger preserves every unrelated AST and repeats focused generation byte-for-byte. No full fresh frontend or SDK-source execution occurred. The exact own wheel b39277af7a4480292aadc7ac64dc70a4d23c2ea68eb3e7aba349f2625cc63478 was installed offline without dependencies in the existing isolated uv consumer under standing authority. Interpreter identity and disabled system packages remain unchanged;2165package files match source/wheel/installed bytes and2168RECORDentries verify. Only the hou stub and RECORD changed. Actual loaded providers include hrecipes.rtypes. No third-party package, new environment or merge.

Historical finite links are748native/770installed, a delta of2native/3installed; newlytyped remains166, newtarget links remain5installed/0native, unresolved historical identities499, and the full public unique denominator unknown. Finite identity examples and paired permutations do not cover arbitrary transforms, singular matrices, every order combination or nonzero pivots. Original26-call, older oriented-bounds and polling export promotion gates remain failed. Public inventory, per-owner precision, independent native/installed usage and reproducible full generation remain separate open milestones. The sole review selected this concrete precision defect ahead of another usage-only slice after the bounded discovery stoprules. Continue the next grounded gap autonomously without merging.

### Check joint rotation order inputs and results

The existing public hou.ik.Joint setter now accepts the six documented rotation-order literals, and its getter returns that same Literal union. These are two existing-signature improvements: one input and one result, zero newly typed functions/methods or discovered owners. The existing canonical owners remain hou._ik_Joint.setRotationOrder and rotationOrder; public aliases are unchanged. Before the change, actual installed callers accepted the invalid setter literal and rejected assignment of the getter to the supported union. Both final SDK/default installed profiles now accept 13 affected assertions and reject two discriminating positions, preserving matrix-order/nested-setTo pairs and original callers.

One reviewed licensed native child completed 15 selected attempts in 13.49 seconds: default getter xyz, all six exact None setter/exact string getter roundtrips, one invalid setter raising exact built-in ValueError, and post-attempt getter zyx unchanged. Raw observations retain pending domain judgments; a separate review authorized both contracts using the linked SDK descriptions and finite observations. The getter's documented reference to the setter domain supports its annotation; this is not exhaustive proof of every imported/serialized/corrupt state or every invalid string. Setup constructor/addJoint earn no credit. Lifetime failure controls, exact providers/public aliases, source custody, two cores, at least 8 GiB available memory, one child and deadlines gates, partial scene/context preservation, owned cleanup and license endpoint restoration pass. No unchanged native rerun.

Existing overlay/merger regeneration changes only the two selected annotations, preserves every unrelated AST, aliases and docstrings, and repeats byte-for-byte. The own wheel c8b86bd50d4e6020872f5e3d49bc468950aa597b7acb3c180fed1d5894350d66 was installed offline without dependencies into the existing isolated uv consumer under standing authority; interpreter identity and disabled system packages are unchanged. Both actual installed profiles verify 15 loaded providers including hrecipes.rtypes, exports and 2,165 source/wheel/installed files; all 2,168 wheel RECORD entries verify. Only the hou stub and RECORD changed. This focused generation does not complete a fresh whole-package build.

Historical finite links are 750 with native evidence and 772 with installed static evidence, a delta of two each. The cumulative newly typed count remains 166; newtarget links stay five installed and zero native; historical unresolved identities 499; full public unique denominator unknown. The four open completion milestones remain public inventory, per-owner precision, independent native/installed usage, and reproducible full generation. UI/Qt ordinary-loader, unavailable Tractor dependency and unmeasured production-configuration boundaries stay visible. The original 26-call matrix, oriented-bounds and polling-promotion gates remain failed. Continue the next grounded gap through sole review and the same linear draft stack; no merge.

### Catch invalid rotation orders when building a rotation matrix

hou.hmath.buildRotate now restricts its order input to the six documented xyz permutations. This improves one existing signature and one input, with zero newly typed functions/methods or discovered owners. Scalar, Vector3 and sequence alternatives, defaults, parameter kinds, static behavior and Matrix4 result remain unchanged. Actual installed baseline accepted the unsupported literal. Both final SDK/default installed profiles accept nine positive assertions and reject that literal, preserving joint-order/matrix-order pairs and original callers.

One exact reviewed licensed native child completed ten attempts in 13.54 seconds: nine valid Matrix4 identities and one unsupported-order attempt raising exact built-in ValueError. Valid cases are the scalar default, all six explicit positional scalar orders, and sequence/Vector3 defaults. Each identity has all sixteen expected finite float components. These zero-angle examples do not distinguish rotation composition, nonzero behavior, explicit sequence/vector order dispatch or keyword support. Raw observations retain pending domain judgments; separate review supports the documented input convention. Vector3 setup and readbacks earn no credit. Provider/version/custody, one child/two cores/8 GiB available memory, deadlines, partial scene/context preservation, process cleanup and endpoint restoration pass. No unchanged native rerun.

The existing hmath overlay, merger and float-sequence normalizer preserve every other AST, float-sequence alternative, decorator and docstring, with byte-stable focused reapplication. This is not a fresh full frontend run. Own wheel f3dd09f6f39b689723c686375af2a167d74923f82dd5ebcf2e980f676e2eb925 was installed offline without dependencies in the existing isolated uv consumer under standing authority; interpreter identity and disabled system packages are unchanged. Actual installed SDK/default checks verify fifteen loaded providers including hrecipes.rtypes, exports, 2,165 source/wheel/installed files and all 2,168 RECORD entries. Only the hou stub and RECORD differ.

Historical finite links are 751 native and 773 installed, an increase of one each. Cumulative newly typed remains 166, historical unresolved identities 499, new-target links five installed and zero native, and the full public unique denominator unknown. Public inventory, per-owner precision, independent usage and reproducible full generation remain separate open milestones. The original 26-call matrix, oriented-bounds and polling-promotion gates remain failed. Prior bounded discovery assessments establish no new safely admitted owner-producing cohort; they do not prove no missing owners exist. Continue the next grounded gap through the sole reviewer and linear draft stack, without merging.

### Accept documented rotation-builder argument forms

hou.hmath.buildRotate now accepts a tuple or Vector3 followed by a positional rotation order. Its scalar form requires all three angles, and both forms require positional arguments, matching the actual public wrapper. Two overload declarations improve one existing signature and one input contract: zero newly typed unique functions/methods, discovered owners, return or property improvements. Six-Literal order, Matrix4 result, static binding, docs and existing float-sequence family are preserved through the existing merger/normalizer, with unrelated AST checks and byte-stable focused reapplication. No fresh full frontend run.

The actual installed baseline rejected both documented alternate forms and accepted four unsupported keyword/short-scalar forms. One reviewed native child measured six new cases in 16.78 seconds: two exact Matrix4 identities with sixteen finite float components and four exact built-in TypeError rejections. Public method identity matches the pinned SDK wrapper with *args and no **kwargs. Prior nine valid cases remain under original hashes and are reused, not replayed. Raw pending domain judgments remain unchanged; separate review authorizes correction. Zero angles and finite examples do not establish nonzero composition, all overload/order combinations or arbitrary conversions. Provider, version, custody, one child/two cores/8GiB, deadlines, partial scene/context preservation, cleanup and endpoint restoration gates pass.

Own wheel f6a0592378ee81837ea402d482cdbcc386b969e2d9f9f5181e6c8ba20e46d6c2 installed offline/no-deps in the existing isolated uv consumer under standing authority. Both actual SDK/default profiles pass 2/2 new assertions and4/4 new rejections, preserving prior hmath9/1 and joint13/2 pairs plus original callers; fifteen actual loaded providers including hrecipes.rtypes, all2165 source/wheel/installed files and2168 RECORD entries match. The prior unsupported-order diagnostic changes from arg-type to call-overload because the signature is now overloaded; older evidence is retained unchanged.

Historical finite links remain751native/773installed, with zero first-link credit because this owner was already linked. Cumulative newly typed remains166, historical unresolved499, new-target5installed/0native, full public unique denominator unknown. Public discovery, per-owner precision, independent usage and reproducible full generation remain separate completion milestones. Original matrix, oriented-bounds and polling-promotion failed gates remain failed. Continue the reviewed discovery-prerequisite assessment and next safe gap autonomously through the linear draft stack; no merge.

### Check translation-builder argument forms

hou.hmath.buildTranslate now requires either three positional scalar coordinates or one positional Vector3/float-sequence. Two overload declarations improve one existing signature and one input contract: zero newly typed unique functions/methods, discovered owners, return or property improvements. Matrix4 return, static binding, docs and existing float-sequence normalization are retained through the existing merger, with unrelated AST checks and byte-stable focused regeneration. No fresh full frontend.

Actual installed baseline accepted all three documented forms and three unsupported keyword/short-scalar forms. One reviewed licensed child independently measured six new translation cases in 13.38 seconds: three exact Matrix4 translations with sixteen finite float components and three exact built-in TypeError rejections. The nonzero coordinates (1, 2, 3) and SDK final-row example ground the expected components; actual public method matches SDK *args/no **kwargs. No buildRotate outcome was inherited. Raw pending domain judgments remain unchanged; separate review authorizes correction. Finite examples do not prove arbitrary values/conversions or transform composition. Provider/version/custody, one child/two cores/8 GiB, deadlines, partial scene/context preservation, cleanup and endpoint restoration pass. Setup/readbacks uncredited.

Own wheel 78109f83051543d8efc286120349ecbbf8b81dad137f1013f60bd712c746819b installed offline/no-deps in the existing isolated uv consumer under standing authority. Both actual SDK/default profiles pass 3/3 new positive assertions and 3/3 new rejections, preserving two rotation-builder assertions/four rejections and thirteen joint assertions/two rejections plus original callers. Fifteen actual loaded providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match. Only the hou stub and RECORD differ.

Historical finite links are 752 native and 774 installed, one new first link each; these links supply no annotation credit. Cumulative newly typed remains 166, historical unresolved 499, new target five installed and zero native and full public unique denominator unknown. Public discovery, per-owner precision, independent usage and reproducible full generation remain separate open milestones. Original matrix/oriented-bounds/polling-promotion failed gates remain failed. The sole-reviewer discovery assessment records no newly admitted cohort; a changed active config/root or selected public asset would trigger a bounded source-only exposure-versus-catalog check. No global exhaustion claim. Continue safe full-goal work through the sole reviewer and linear draft stack; no merge.

### Check scale and shear argument forms

hou.hmath.buildScale and buildShear each now require either three positional scalars or one positional Vector3/float-sequence. Each correction was independently supported; no sibling behavior was assumed. Four overload declarations improve two existing signatures and two input contracts, with zero newly typed unique public functions/methods, discovered owners, result or property refinements. Existing static binding, Matrix4 return, documentation, float-sequence family and unrelated AST are preserved through the existing merger/normalizer, with byte-stable focused reapplication. No fresh full frontend.

Actual installed baseline accepted six documented calls and six unsupported keyword/short-scalar calls. One exact reviewed licensed child measured all twelve in 14.70 seconds: each owner's three documented forms returned exact Matrix4 values with sixteen finite float components; each owner's three unsupported forms raised exact built-in TypeError. Scale (2,3,4) matched every component of the fixed diagonal matrix. Shear (1,2,3) matched across scalar/tuple/Vector3 forms, proving finite call-form equivalence only. No full mathematical shear convention, arbitrary conversion, all-value or composition claim. Both public methods match their pinned SDK *args/no **kwargs wrappers. Raw pending judgments remain unchanged; separate per-owner review supports correction. Two Vector3 setup calls and six readbacks earn no credit. Provider/version/custody, one child/two cores/8 GiB, deadlines, partial scene/context preservation, process cleanup and endpoint restoration pass; no unchanged native replay.

One combined own wheel d7008136cdb7a091553c3c08d4a279a3ae80204296e860421dbc7279acf691a5 installed offline/no-deps in the existing isolated uv consumer under standing authority. Both actual SDK/default profiles pass 6/6 positive assertions and 6/6 rejections, preserving three translation assertions/three rejections and two rotation assertions/four rejections plus original callers. Unchanged joint evidence retains its original provenance. Fifteen actual loaded providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match. Only the hou stub and RECORD differ.

Historical finite links are 754 native and 776 installed, two new first links each; these supply no annotation credit. Cumulative newly typed remains 166, historical unresolved 499, new target five installed and zero native, full public unique denominator unknown. Public inventory, annotation precision, independent usage and reproducible full generation remain separate open milestones. Original matrix/oriented-bounds/polling-promotion gates remain failed. The canonical sole-reviewer assessment retains concrete discovery prerequisites and makes no global exhaustion claim. Continue safe full-goal work through the existing reviewer and single linear draft stack; no merge.

### Check uniform scale and half-turn rotation matrices

Two existing public functions, hou.hmath.buildUniformScale and buildRotateAboutAxis, gain finite usage proof with zero newly typed unique functions/methods, signature/input/result/property improvements or discovered owners. Their existing typed declarations are unchanged. One exact reviewed licensed child measured 4/4 normal Matrix4 returns in 13.42 seconds. Scale factors 2.0 and -1.0 match all sixteen finite float components exactly; unit-X/unit-Z Vector3 halfturns match fixed diagonal matrices with predeclared absolute tolerance 1e-12 and zero relative tolerance tolerance (largest residue 1.2246467991473532e-16). No general direction, arbitrary angle or axis, normalization, conversion or composition proof. Both actual bindings match pinned direct SDK methods. Two Vector3 setup calls and four readbacks are uncredited; providers/version/custody, one child, two cores and at least 8 GiB available memory, deadlines, partial scene and context preservation, cleanup and endpoint restoration pass. Raw pending judgments remain unchanged; separate actual outcome review admits the two owners independently. No unchanged native replay.

Unchanged reviewed wheel d7008136cdb7a091553c3c08d4a279a3ae80204296e860421dbc7279acf691a5 reused: zero builds or installations. Both actual SDK/default profiles pass 4/4 Matrix4 assertions and 2/2 intentionally wrong scalar-assignment rejections; these test result typing, not invalid runtime inputs. Scale/shear 6/6 and translation 3/3 accepted/rejected pairs plus original callers are preserved. Fifteen actual loaded providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match. Source-shadow checks receive no installed credit. The two preceding scale/shear map descriptions now name their actual translation 3/3 and rotation 2/4 preserved regressions; original bound evidence remains unchanged, with no extra credit.

Historical finite links are 756 native and 778 installed, two first links each. Newly typed stays 166, historical unresolved 499, new target 5 installed and 0 native; full public unique denominator remains unknown. Public inventory, precise annotations, independent usage and fresh whole generation remain four open completion milestones; earlier matrix/oriented-bounds/polling failure gates remain failed. Sole-reviewer bounded precision assessment found no further demonstrated correction and no admitted new discovery cohort. The smallest useful beyond-loaded pass is a source-only exposure comparison for a concrete changed active package/configuration root or selected public asset, with a bounded loader/provider route before imports. Such a candidate outranks further usage; repeating unchanged Qt/UI/Tractor assessments does not establish inventory completeness. Continue autonomous safe work through the sole reviewer and linear draft stack; no merge.

### Correct polling-client exports in MQ modules

Two exact ordinary MQ module namespaces on pinned SDK 22.0.508 lack PDGNPollingClient with no stored dynamic lookup hook and matching reviewed source. Canonical _pdgutils class exists. This is finite export membership evidence, not polling construction or API usage, callable owner discovery or a full inventory.

First native metadata attempt failed in reporting cleanup before serialization; no rows were admitted. Original gate stays failed. Pure actual-helper before/after controls discriminate the schema repair. Changed separately reviewed attempt completes; one child/two cores/8 GiB, pinned providers and source/input custody, deadlines, preservation of the measured scene and contexts, cleanup and endpoint restoration pass.

Two existing overlays use a private module dependency and equivalent qualified getter return. Actual guarded no-import frontend regenerates both; only exact import/return projection promoted, preserving all other bytes/AST and seven existing PDG class exports. Whole-file promotion and whole-generation gates remain failed. Reconstructed pruning trace identifies a separate seven-export loss in existing packaging; no general packaging repair or full pipeline closure claimed.

One combined own wheel installed offline without dependencies in prepared uv-managed consumer under standing authorization. Actual SDK/default profiles reject 2/2 false public imports and accept 2/2 canonical getter returns. Ten prior callback-class assignments, relay exports, uniform-axis 4/2, scale/shear 6/6, translation 3/3 and original callers retained. Actual providers, 2,165 package files and 2,168 RECORD entries checks pass; source shadow earns no installed credit.

Zero newly typed public functions/methods, existing-signature refinements, property improvements, new owners, native usage rows or installed usage rows. Cumulative newly typed 166; historical 756 native/778 installed and 499 unresolved; new target 5 installed/0 native; full public unique denominator unknown. Inventory, precision, usage and reproducible whole generation remain four open completion milestones.

Completed: two runtime membership routes, two export corrections, both actual installed profiles, two canonical-return assertions and two public-import rejections per profile; 2,165/2,165 package bytes and 2,168/2,168 RECORD entries. Wheel 4498f6aed0b2ba83b3e7c205807a2ed2fbaa607ec729bf810b51d28c19bfe11e.

Next priority: sole-review the concrete packaging loss of seven existing public class exports before selecting more usage-only work. Full goal remains open; no merge.

### Keep explicit class exports during stub packaging

The existing unresolved-import cleanup now preserves exact same-name export aliases. It continues removing unused unresolved implicit imports and renamed aliases; used imports and unrelated origins retain existing behavior. Private self-aliases also remain intentional declarations. This does not prove that an export exists at runtime.

The original exact helper fails six of eleven controls, including seven real MQ exports. The changed helper passes eleven of eleven. Portable retained controls reproduce both states with failing/passing exit status. No new resolver, module-specific exception or export framework is added.

Two actual guarded packaging passes complete over 59 retained source frontends and a reused processed compiled artifact. Corrected qualified MQ dependency artifacts are reused; no new frontend, SDK import, Hython, constructor or compiled cleanup occurs. Each 62-file output is deterministic and retains seven measured class exports, three relay exports and both qualified getter results without false polling exports. This is a finite packaging correction, not a fresh complete pipeline.

All 4,571 declaration groups and 60 non-import ASTs match current shipped stubs, with only the previously exact checked callback docstring/field ordering accounted for. Twenty byte differences and 24 import-binding differences across eleven modules remain recorded. Eight public export differences (two relay routes and six Tractor scheduler class routes) remain unresolved; typing support import differences are also unpromoted. Full generation promotion stays false. Earlier failed gates are unchanged.

No shipped stub bytes changed. Exact current wheel/source/installed 2,165-file equality and both prior actual provider reports are rehashed; twenty provider paths per profile include hrecipes.rtypes. Prior native class identity proof is retained. This is reuse of actual installed evidence, not a new checker run, provider observation, generated-candidate installation or source-shadow validation. Zero new wheels or installations.

Zero newly typed public functions/methods, existing-signature or property improvements, discovered owners or native/installed API usage rows. Newly typed remains 166, historical links 756 native/778 installed, unresolved historical identities 499, new target 5 installed/0 native. Full public unique denominator remains unknown. Public inventory, annotation precision, independent usage and reproducible whole generation remain four open milestones.

Completed: helper controls 11/11, finite packaging passes 2/2, files 62/62 per pass, seven class exports and three relay exports per pass, 60/60 non-import ASTs and 4,571/4,571 declaration groups. Both exact existing installed profiles are reused; no new native, frontend, checker, build or installation.

Next priority: Sole-review exact stored relay memberships in already admitted HQueue/local modules; retain six Tractor-dependent routes and other import differences separately. No unchanged native or source census replay. Full public goal remains open; no merge.

### Keep scheduler relay dependencies private in generated stubs

Two exact ordinary scheduler namespaces on pinned SDK 22.0.508 lack a stored PDGNetMQRelay member and dynamic lookup hook. Canonical Python class pdgutils.pdgnetmqrelay.PDGNetMQRelay exists in its pinned source module; no new modules loaded during observation. This is finite build-specific membership evidence, not relay construction, scheduler usage or a complete public inventory.

Existing installed stubs already reject both public alias imports. Private canonical module imports and equivalent qualified generic mqrelay fields prevent two false exports in fresh generation while preserving shipped visibility and field types. No property precision, callable signature or newly typed owner is added. Actual guarded frontend and focused generated projection preserve every unrelated byte and AST.

One combined own wheel installed offline without dependencies in the existing uv-managed consumer with disabled system packages. SDK/default profiles pass two canonical generic field assertions and two existing public import rejections each, previous polling, MQ class/relay, uniform-axis, scale/shear, translation and original callers. Twenty-six actual providers per profile include hrecipes.rtypes; 2165 package bytes and 2168 RECORD entries match. No source shadow is counted as installed proof.

Two guarded finite packaging passes reuse retained source frontends and processed compiled output, with no SDK import or new Hython in packaging. Both 62-file outputs agree, preserve seven MQ class exports and three relay exports, exclude both false polling aliases and both false scheduler relay aliases, and preserve canonical generic fields. All 4571 declaration groups and 60 non-import ASTs match shipped output with the existing exact callback docstring/field-order exception. Twenty import-binding deltas in nine modules remain: six Tractor scheduler class exports and typing support differences. These are unpromoted. Whole-generation promotion remains false; earlier failed gates remain unchanged.

The first comparison execution review rejected a stale launcher filename before execution. That NoGo remains archived. The corrected filename was separately reviewed and bound before the single pure comparison. No failed comparison was recast as passing.

Zero newly typed public functions/methods, existing-signature refinements, property improvements, new unique owners, native API usage rows, installed API usage rows or shipped public-visibility improvements. Cumulative newly typed 166; historical 756 native/778 installed; 499 unresolved identities; new target 5 installed/0 native. Full public unique denominator remains unknown. Public inventory, precise annotations, independent usage and reproducible whole generation remain four open completion milestones.

Completed: two runtime memberships, two false fresh exports prevented, both actual installed profiles, two canonical-field assertions and two existing public-import rejections per profile; 2165/2165 package files,2168/2168 RECORD entries, two deterministic 62-file packaging passes,60/60 non-import ASTs,4571/4571 declaration groups. Wheel 15260ce8f156fd571d0ab975ab089017794d5ac1a158517fd8500b15265279c2.

Next priority: Assess the remaining exact typing-support import differences as a finite generation prerequisite before more usage-only slices. Six Tractor class routes stay pending adapter admission; no unavailable adapter import, unchanged UI/native retry or repeated census. A new public-discovery pass needs one concrete changed active root/configuration, not the already counted 829 source candidates. Full public goal remains open; no merge.

### Check identity and z-axis rotation matrices

Known-owner usage only: zero newly typed public functions/methods, signature/input/return/property improvements or discovered unique owners. Inherited annotations earn no new typing credit.

One identityTransform result and a unit-Z buildRotateZToAxis result match all sixteen finite float identity components exactly. Unit-X z-axis rotation matches a fixed row-vector quarter-turn matrix with predeclared absolute tolerance 1e-12 and zero relative tolerance. No arbitrary axis, normalization or composition proof.

One licensed owned child, two cores and at least 8 GiB available memory; SDK providers/version, source/input custody, deadlines, partial immediate /obj/named-context preservation, process cleanup and endpoint restoration pass. Two Vector3 setups and three matrix readbacks receive no target credit. Raw judgments remain pending and separate independent outcome review admits both finite owners.

The unchanged reviewed scheduler-relay wheel is reused without a build or installation. Both actual SDK/default installed profiles pass three Matrix4 assertions and two wrong scalar-assignment rejections, plus scheduler canonical fields/public rejections, polling, MQ class/relay, uniform-axis, scale/shear, translation and original callers. Actual loaded providers include hrecipes.rtypes; all 2165 package files and 2168 RECORD entries match. No source-shadow validation credit.

Two first native and two first installed links yield 758 native/780 installed historical rows. Newly typed remains 166; 499 historical identities remain unresolved. New-target evidence stays 5 installed/0 native. Full public unique denominator remains unknown. Inventory, annotation precision, independent usage and reproducible whole generation remain four open milestones. Prior failed gates stay failed.

The sole reviewer classified fourteen finite typing-support import differences as unused implicit bindings or identical duplicates. No source cleanup or promotion follows; six Tractor public export decisions remain unresolved. No admitted owner-producing discovery root or ready precision defect was established by the assessed boundary; this does not prove global completeness. A concrete newly active root or selected public asset with bounded source/loader admission outranks unrelated usage. Do not replay the 829-candidate census or unchanged Qt/UI/Tractor prerequisites.

Completed: 3/3 fixed native Matrix4 results in 13.25 seconds; 2/2 actual installed profiles, 3/3 result assertions and 2/2 wrong scalar rejections per profile; 2165/2165 package files and 2168/2168 RECORD entries. Wheel 15260ce8f156fd571d0ab975ab089017794d5ac1a158517fd8500b15265279c2 reused; zero builds or installations.

Next: Continue sole review of the next concrete precision or admitted public-discovery boundary; if none ready, select bounded independent usage without claiming discovery. Do not repeat unchanged prerequisites or merge. Full public goal remains open.

### Check angle conversion and scalar range helpers

Finite usage for ten existing typed scalar hmath functions only. Zero newly typed functions/methods, existing-signature/input/return/property improvements or discovered unique owners. Inherited declarations earn zero new typing credit.

Thirty-six fixed finite float calls cover angle conversion, four range mappers, sign, clamp, smooth and wrap. Exact float type and finite value required; radians absolute tolerance 1e-12, degrees 1e-10, relative tolerance 0; rational range results exact. No nonfinite inputs, degenerate ranges, random/noise results or full-domain proof.

One reviewed licensed child, two cores and at least 8 GiB available memory; direct SDK bindings/providers/version, source/input custody, deadlines, partial immediate /obj/named-context preservation, process cleanup and endpoint restoration pass. Scalar setup/readback helpers receive no credit. Raw judgments remain pending; separate outcome review admits each owner independently.

The unchanged reviewed wheel is reused with zero builds/installations. Both actual SDK/default profiles pass 36 float assertions and 10 wrong str-assignment rejections plus all prior identity/matrix/scheduler/polling/MQ/original callers. Actual loaded providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match. Source shadow is not installed proof.

Ten first native and ten first installed historical links yield 768 native/790 installed. Newly typed remains 166; 499 historical identities unresolved; new-target 5 installed/0 native. Full public unique denominator remains unknown. Inventory, annotation precision, independent usage and reproducible whole generation remain four open milestones. Earlier failed gates stay failed.

The existing sole reviewer admitted no ready precision defect or new public-discovery cohort in this assessed boundary. This finite fallback is not discovery or global completeness. A concrete newly active package/configuration root or selected asset with bounded source/loader admission outranks unrelated usage. No repeat 829-source census, unchanged Qt/UI/Tractor retry or new dependency. Six Tractor export decisions remain unresolved and full generation promotion stays false.

Completed: 36/36 fixed native scalar results in 13.47 seconds; 2/2 actual installed profiles, 36/36 result assertions and 10/10 wrong str-assignment rejections per profile; 2165/2165 package files and 2168/2168 RECORD entries. Wheel 15260ce8f156fd571d0ab975ab089017794d5ac1a158517fd8500b15265279c2 reused; zero builds or installations.

Next: Continue sole review of the next concrete precision or admitted public-discovery boundary; if none ready, select bounded independent usage without claiming discovery. Do not repeat unchanged prerequisites or merge. Full public goal remains open.

### Check sidedness and containment predicate results

Finite usage for four existing typed geometric predicate functions only. Zero newly typed functions/methods, existing-signature/input/return/property improvements or discovered unique owners. Inherited declarations earn zero new typing credit.

Twelve fixed calls cover sidedness and circle/sphere containment for listed orientations. Exact finite float type with predeclared sign or exact boundary zero required. Rational determinant magnitude is rationale only. No arbitrary orientation, near-degenerate robustness or full-domain proof. Original pre-execution magnitude NoGo remains archived; corrected before publication or observation.

One reviewed licensed child, two cores and at least 8 GiB available memory; direct SDK bindings/providers/version, source/input custody, deadlines, partial immediate /obj/named-context preservation, process cleanup and endpoint restoration pass. Scalar setup/readback helpers receive no credit. Raw judgments remain pending; separate outcome review admits each owner independently.

The unchanged reviewed wheel is reused with zero builds/installations. Both actual SDK/default profiles pass 12 float assertions and 4 wrong str-assignment rejections plus all prior identity/matrix/scheduler/polling/MQ/original callers. Actual loaded providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match. Source shadow is not installed proof.

Four first native and four first installed historical links yield 772 native/794 installed. Newly typed remains 166; 499 historical identities unresolved; new-target 5 installed/0 native. Full public unique denominator remains unknown. Inventory, annotation precision, independent usage and reproducible whole generation remain four open milestones. Earlier failed gates stay failed.

The existing sole reviewer admitted no ready precision defect or new public-discovery cohort in this assessed boundary. This finite fallback is not discovery or global completeness. A concrete newly active package/configuration root or selected asset with bounded source/loader admission outranks unrelated usage. No repeat 829-source census, unchanged Qt/UI/Tractor retry or new dependency. Six Tractor export decisions remain unresolved and full generation promotion stays false.

Completed: 12/12 fixed native predicate sign results in 13.55 seconds; 2/2 actual installed profiles, 12/12 result assertions and 4/4 wrong str-assignment rejections per profile; 2165/2165 package files and 2168/2168 RECORD entries. Wheel 15260ce8f156fd571d0ab975ab089017794d5ac1a158517fd8500b15265279c2 reused; zero builds or installations.

Next: Continue sole review of the next concrete precision or admitted public-discovery boundary; if none ready, select bounded independent usage without claiming discovery. Do not repeat unchanged prerequisites or merge. Full public goal remains open.

### Match local-transform keyword arguments to the native API

Two existing signatures corrected, zero newly typed unique public functions/methods, property/return improvements or discovered owners. combineLocalTransform uses parent_world and requires non-None Matrix4 parent_local. extractLocalTransform uses world/target_parent_world/target_parent_local. Existing mode/effective_local, static method status, returns, docs and unrelated declarations preserved.

One child measured thirteen forms: four positional/header returns match all sixteen finite float components of independently fixed translation matrices; nine rejected forms retain actual exception module/name/qualname without claiming exact builtin class identity. Each extract alternate name was separately substituted against a passing header control. Pure translations/default inheritance do not prove noncommuting matrix order, all mixed keyword combinations, nondefault modes or mutable effective_local behavior.

Original installed baseline reporting failed on declaration-location notes; that failure and missing durable mypy subprocess exit code remain explicit. Ten actual saved errors/ten notes were recovered offline with provider/hash checks and a metadata-only destination recapture, without native or mypy rerun. This baseline is not corrected installed admission.

Existing annotation merger and float-sequence normalizer produce byte-stable focused reapplication; only two selected argument lists change in the canonical overlay and shipped hou stub. A raw SDK focused merge preserves all unrelated AST; no fresh full frontend or full generation promotion.

One combined own wheel installed offline/no-dependencies in the existing uv-managed consumer with disabled system packages, exact hash and destination identities verified. Both actual SDK/default profiles pass four supported-form assertions and seven isolated invalid-name/default rejections plus the listed geometric/scalar/identity/matrix/scheduler/polling/MQ callers and original checker fixtures. This is the retained command cohort, not every historical matrix fixture or exhaustive regression coverage. Twenty-six actual providers include hrecipes.rtypes; all 2165 source/wheel/installed files and 2168 RECORD entries match. Source shadow is not installed proof.

One licensed two-core child with at least 8 GiB available, exact providers/version/source/input custody, deadlines, partial immediate /obj/named-context preservation, owned process cleanup and endpoint restoration. Thirty-nine direct Matrix4 fixture constructions and four readbacks earn no usage/typing credit; no unchanged native replay.

Two first native and two first installed historical links yield 774 native / 796 installed. Cumulative newly typed 166, unresolved historical 499, new-target 5 installed / 0 native remain separate. Full public unique denominator is unknown. Public inventory, precise annotations, independent usage and reproducible whole generation remain four open milestones; original matrix/oriented-bounds/current-PDG/polling gates remain failed.

This concrete signature discrepancy was prioritized over unrelated usage-only work. External Qt dependency inspection is not discovery of a public hou/pdg owner. Next discovery requires one exact active public exposure absent from the map with canonical owner relevance, then bounded loader/provider admission. No disposed census or unchanged UI/Tractor retry; six Tractor exports remain unresolved.

Completed: 13/13 native forms in 13.55 seconds, 4/4 fixed returns and 9/9 rejected forms; 2/2 existing signatures improved; 2/2 actual installed profiles with 4/4 supported assertions and 7/7 invalid argument forms each; 2165/2165 files and 2168/2168 RECORD. Wheel a27ca8bbf5a0d757eaff521963a631bec88ffd968030b2aff9c78eab92ff8fff. One own build/install; no additional native run.

Next: Review next concrete precision or owner-producing public discovery boundary; continue bounded independent work without replaying unchanged prerequisites or merging. Full public goal remains open.

### Restrict transform-blending modes to their documented values

One existing public signature improved: both transform-blending selector inputs use Literal[0, 1] | bool. Zero newly typed unique public functions/methods, property/return improvements or newly discovered owners. Actual keyword spellings normalize_weigths and slerp_flip_mehtod, defaults, iterable matrices, float-sequence weights and Matrix4 return are preserved.

One child measured all four documented integer selector pairs with two fresh literal identity matrices each and positive weights (0.25, 0.75). All sixteen finite float components matched the independently fixed identity at absolute tolerance 1e-12 / relative 0. Eight constructors and four readbacks earn no extra usage or typing credit. This does not distinguish interpolation algorithms, quaternion hemispheres or arbitrary transform behavior.

Unsupported -1/2 native probes were excluded before execution. Exact pinned compiled dispatch review identified a path to result construction with uninitialized component slots, corroborating the documented supported domain; no native exception or rejection is claimed. Boolean inputs retain prior static int-subtype acceptance; native boolean dispatch remains unmeasured. Original seven-pair and integer-only proposals and their NoGo reviews remain preserved.

Actual pre-change installed baseline accepted five positive assertions and four unsupported-integer checker-only forms, return code 0 and no diagnostics. This is pre-change contract observation, not corrected installed admission. Baseline persistence ordering was repaired before execution; pure injected exits 0, 2 and -15 retain process results before acceptance. The exact original launch NoGo is preserved.

Existing annotation merger and float-sequence normalizer give byte-stable focused reapplication. Only two selected parameter annotations change in the shipped stub. The canonical overlay adds one replacement and the typing import needed to retain the existing qualified Iterable spelling. No full frontend regeneration or whole-package generation promotion.

One combined own wheel was installed offline without dependencies in the existing uv-managed consumer with disabled system packages, exact hash and unchanged destination identities. Both actual SDK/default profiles pass four documented integer assertions, one checker-only boolean compatibility assertion, and four unsupported-integer static rejections. The latter callers are never executed in Houdini. Listed local-transform, predicate, scalar, identity/matrix, scheduler, polling, MQ and original checker cohorts remain passing; this is not every historical fixture or exhaustive regression coverage. All 26 actual own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match. Source shadow is not installed proof.

One licensed two-core child started with at least 8 GiB available. Exact providers/version/source/input custody, deadlines, owned process cleanup and endpoint restoration passed. Immediate /obj children and named PDG contexts were preserved; this is partial preservation, not a whole-scene snapshot. No unchanged native run was repeated.

One first native and one first installed historical link yield 775 native / 797 installed linked rows. Cumulative newly typed remains 166, historical unresolved 499, new-target 5 installed / 0 native. Full unique public denominator remains unknown. Original matrix, oriented-bounds, current-PDG, polling and local-transform baseline reporting failures remain explicit under their original inputs.

Four milestones remain open: versioned unique public inventory/aliases/exclusions, per-owner precise annotations with properties separate, independent native/actual installed usage, reproducible whole hou+pdg generation/package. Arbitrary unsupplied custom configurations are not prerequisites for a pinned SDK-default denominator. The bounded 32-route Qt source crosswalk found all routes already recorded, so no redundant discovery ticket was opened. Actual graphical startup namespace/alias correspondence remains a concrete default-boundary gap. Sole medium review selected a bounded exact Qt factory pointer-wrapper/type-selection/class-construction trace before another unrelated usage-only slice; the shared type-info slot is only conditional static evidence. Dependency loader inspection and source projections are not runtime owner admission.

Completed: 4/4 documented native results in 14.24 seconds; 1/1 existing signature improved through 2/2 input refinements; 2/2 actual installed profiles, each 5/5 assertions and 4/4 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. Wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. One own build/install, zero unsupported selector or repeated native calls.

Next: Assess the exact saved Qt factory/type-registration static correspondence as a new bounded discovery prerequisite before another unrelated usage slice; preserve actual runtime/UI admission limits and continue safe precision work. Full public goal remains open.

### Record the conditional construction of the Qt namespace

This pinned SDK-default static trace establishes one conditional factory-registration-construction edge for the known public Qt root. The factory and registration load the same typeinfo pointer slot, registration retains the source class, and the displayed normal wrapping path reaches that class through tp_new. This is new prerequisite evidence, not a new public owner or observed GUI alias.

The result assumes successful original registration, unchanged class/clientdata, nonnull native return, ordinary class allocation and successful attribute attachment. Null-pointer and missing-clientdata alternatives remain explicit. Only selected normal paths are classified; unsaved cold exception regions, allocator/error branches and indirect Python operations prevent exhaustive failure or safety claims.

Graphical startup imports companion code before the final Qt factory assignment. Selected explicit source assignments do not exclude transitive imports, compiled initialization, dynamic mutation, replacement registration or later changes. Actual public instance/class identity, patched-member availability and nonnull factory return remain unmeasured.

Exactly five symbol records, five selected Python source files and the SDK CPython header support this bounded result. No Qt/Houdini import, native/GUI execution, new disassembly sweep, declarations, wheel or installation is part of this delivery. The previous 32-route crosswalk is preserved as a rejected duplicate accounting pass; routes are not recounted.

Zero newly typed public functions/methods, existing signature/property improvements, discovered unique owners or native/installed usage links. Historical counts remain 775 native / 797 installed linked rows, 166 cumulative newly typed and 499 unresolved historical identities; new-target rows have 5 installed / 0 native links. Full unique public denominator remains unknown. Source shadows and static construction are not installed or native usage proof.

Four completion milestones remain open: versioned unique public inventory/aliases/exclusions; per-owner annotation precision with properties separate; independent native/actual installed usage; reproducible whole hou+pdg generation/package. Arbitrary unsupplied custom configuration is not required for a pinned SDK-default denominator; the real shipped graphical branch cannot be omitted because headless startup deletes it.

This single bounded evidence update outranks another unrelated usage-only sample because it resolves a previously unexamined binding prerequisite. Once recorded, it does not justify repeated static bookkeeping or unchanged GUI retries. Later runtime alias admission requires an independently admitted graphical initialization/provider boundary.

Completed: 5/5 selected symbol records, 5/5 selected source files, 1/1 conditional construction edge; actual graphical binding 0/1. Existing source/native/installed evidence is retained under original scope.

Next: Have the sole medium reviewer choose the next concrete discovery input or demonstrated precision/usage gap after this conditional edge is durable. Do not replay this trace, duplicate route accounting or unchanged graphical startup.

### Check plane intersections and component-built transforms

Two existing typed owners receive finite usage evidence: hou.hmath.intersectPlane returns two fixed axis-plane intersections, including a point behind the line origin; hou.hmath.buildTransform returns the complete fixed matrices for pure translation and diagonal scale from complete six-key component mappings. All 38 finite float components matched independent literal expectations at absolute tolerance 1e-10 and relative tolerance zero.

Four native calls, eight Vector3 input constructions and four bounded returned-value snapshots were made in one licensed two-core child. Setup and readback helpers earn no owner or typing credit. No degenerate plane, zero line direction, invalid component mapping, rotation/shear/pivot interaction or general transform-order semantics is established. Native plane calls are positional; the installed keyword form is static proof only.

The original launch retention gate failed before any Hython execution because rejected readbacks would discard safe failure observations. That NoGo and original packet remain immutable and original_retention_gate_passed stays false. Corrected snapshots preserve bounded component counts, types, primitive values and nonfinite/unknown tags. Twenty-two pure controls cover both owners, wrong values/shapes/types, nonfinite/opaque components, later-form survival and deadlines; fake controls are not SDK evidence.

Both actual installed SDK/default profiles pass four positive assertions and reject four checker-only invalid forms. All 26 actual own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No package build or installation occurred. The prior named caller cohort is retained, not every historical fixture or the default full-provider obligation. Source shadow is not installed proof, and checker-only invalid forms never execute in Houdini.

Exact native providers/version, source/input custody, two-core affinity, at least 8 GiB available-memory admission, process deadlines/cleanup and licensed endpoint restoration passed. Immediate /obj children and named PDG contexts were preserved; this is partial preservation, not a whole-scene snapshot. The native run was not repeated.

Zero newly typed unique public functions/methods, existing-signature improvements, property refinements or discovered unique owners. Two first native and two first installed historical links yield 777 native / 799 installed linked rows. Cumulative newly typed remains 166, unresolved historical identities 499, and new-target links 5 installed / 0 native. Full unique public denominator remains unknown; loaded cohorts are not the full target.

Four completion milestones remain open: a versioned unique SDK-default public inventory with aliases/exclusions and configuration bounds; per-owner annotation precision with properties separate; independent native/actual installed usage; reproducible whole hou+pdg generation/package. The independently reviewed conditional Qt construction edge is durable in the preceding delivery but actual graphical binding remains unmeasured. Do not replay the 32-route accounting, five-symbol static trace, unchanged UI or Tractor prerequisites. Arbitrary unsupplied custom configuration is not required for a pinned SDK-default denominator. Original failed matrix, oriented-bounds, current-PDG, polling and local-transform reporting gates remain explicit under original inputs.

Completed: 4/4 fixed native results in 13.84 seconds; 2/2 actual installed profiles, each 4/4 assertions and 4/4 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 2/2 each.

Next: Continue the full public goal through the next concrete missing discovery input or demonstrated precision/usage gap, selected with the existing sole medium reviewer; no replay of durable Qt static evidence or unchanged UI/Tractor prerequisites. Full public goal remains open.

### Check repeatable random values from numeric seeds

One existing typed public owner, hou.hmath.rand, receives finite usage evidence. Three calls with seeds 0.125,-3.5,0.125 returned exact finite floats in the documented closed interval [0, 1]. The first and third results are exactly equal. This independent relational oracle follows the SDK promise of same-seed repeatability, not guessed numeric outputs.

No different-seed inequality, endpoint exclusion, distribution, algorithm, VEX correspondence or cross-process/platform/version stability is established. Three scalar calls use no SDK constructors or readback helper calls. Native inputs are supported finite floats and positional; the installed keyword form is static proof only. No invalid native call occurs.

Twenty-two pure controls pass good values, reject bool/int/string/opaque/nonfinite/out-of-range scalars and inconsistent repeated-seed results, retain bounded safe scalar observations/tags, preserve later calls after ordinary exceptions and propagate deadlines. Pure controls provide no SDK evidence. Prior plane/transform launch-retention NoGo remains false under its original packet. The original rand control-completeness launch NoGo also remains false: missing endpoint, equal-output and nextafter controls were added before the first native attempt. No earlier failed native run is claimed. The first actual SDK installed attempt failed because its expected diagnostic columns omitted the conversion from zero-based AST positions to one-based mypy positions. Its exit1, report, commands and logs remain preserved; original_installed_expectation_gate_passed stays false. Corrected SDK/default profiles separately supply the later admission. The original failed SDK report had already compared 2165 wheel/installed stub files; actual provider and final acceptance gates remained incomplete. Earlier progress prose saying byte checks were not reached was too broad. The default original profile never ran; there are three actual installed checker attempts, two successful.

Both actual installed SDK/default profiles pass two positive assertions and reject two checker-only invalid forms. All 26 actual own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No package build or installation occurred. Plane/transform and the prior named caller cohort are retained, not every historical fixture or default full-provider obligation. Source shadow is not installed proof; checker-only invalid forms never execute in Houdini.

One licensed two-core child with at least 8 GiB available passed exact provider/version/source/input custody, deadlines, owned process cleanup and licensed endpoint restoration. Immediate /obj children and named PDG contexts were preserved, not a whole-scene snapshot. No unchanged native run was repeated.

Zero newly typed unique public functions/methods, existing-signature/property refinements or discovered owners. One first native and one first installed historical link yield 778 native / 800 installed linked rows. Cumulative newly typed remains 166, unresolved historical identities 499, new-target 5 installed / 0 native. The full unique public denominator remains unknown; loaded cohorts do not establish it.

Four completion milestones remain open: versioned unique SDK-default public inventory/aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent native/actual installed usage; reproducible whole hou+pdg generation/package. The sole medium reviewer selected this documented relation as the smallest ready usage fallback after the conditional Qt construction edge was recorded. No new ready missing exposure or demonstrated precision defect was found among the suggested remaining math owners. A concrete safe discovery/precision discriminator takes priority when established; do not replay the recorded five Qt symbol records, 32 routes and 58 loader files or unchanged UI/Tractor prerequisites. Arbitrary unsupplied custom configuration is not required for a pinned SDK-default denominator. Original failed campaign gates remain explicit under their original inputs.

Completed: 3/3 finite range results and 1/1 same-seed equality in 13.65 seconds; 2/2 actual installed profiles, each 2/2 assertions and 2/2 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 1/1 each.

Next: Continue the full public goal through the next concrete missing discovery input or demonstrated precision/usage gap, selected with the existing sole medium reviewer; no replay of durable Qt static evidence or unchanged UI/Tractor prerequisites. Full public goal remains open.

### Check rotations that point toward a target

One existing typed public owner, hou.hmath.buildRotateLookAt, receives finite usage evidence. Two noncoincident axis targets with orthogonal up return independently fixed identity and quarter-turn matrices. All 32 finite float components match literal expected values at absolute tolerance 1e-10 / relative zero. Six Vector3 inputs and two bounded readbacks earn no extra usage or typing credit.

The primary signed-axis convention is connected by the exact compiled HOM implementation calling the three-vector UT_Matrix3 lookat overload. Its header states that negative Z points toward the target and Y points up. This adjudicates ambiguous Python prose without learning expected values from a target run. Only two fixed nondegenerate axis cases are established, not arbitrary camera transforms, zero/coincident/parallel vectors, numerical robustness, composition or native keyword behavior.

Twenty pure controls cover reversed-target/transposed-quarter-turn/signed-axis failure, wrong values/types, short/oversize shapes, int/bool/nonfinite/opaque components, retained bounded failure observations, ordinary exceptions with later-case survival and five fatal propagation paths. Tiny 5e-11 residue is admitted; 2e-10 zero-component error is rejected. These fake controls provide no SDK evidence.

Both actual installed SDK/default profiles pass two positive assertions and reject two checker-only invalid forms. The _from keyword has installed static proof only; native calls are positional. All 26 own providers include hrecipes.rtypes, and 2165 source/wheel/installed files plus 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No build or installation occurred. The named prior caller cohort includes rand and plane/transform; this is not every historical fixture or the default full-provider obligation. Source shadow is not installed proof; invalid forms never execute in Houdini.

One licensed two-core child with at least 8 GiB available passed exact provider/version/source/input custody, deadlines, owned process cleanup and endpoint restoration. Immediate /obj children and named PDG contexts were preserved, not a whole-scene snapshot. No unchanged native run was repeated.

Zero newly typed unique public functions/methods, existing-signature/property improvements or discovered owners. One first native and one first installed historical link yield 779 native / 801 installed linked rows. Cumulative newly typed remains 166, unresolved historical identities 499, new-target 5 installed / 0 native. Full unique public SDK-default denominator remains unknown; loaded cohorts do not establish it.

Four completion milestones remain open: versioned unique SDK-default inventory/aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent native/actual installed usage; reproducible fresh whole hou+pdg generation/package. The smallest concrete default-discovery step is actual graphical hou.qt factory/class/member/alias correspondence under an admitted provider/GUI initialization route. The conditional static construction edge is already durable; unresolved runtime prerequisites do not justify unchanged retries. Arbitrary unsupplied custom roots/assets are not required for the pinned SDK-default denominator. The sole medium reviewer selected this newly grounded finite usage fallback in the absence of a ready missing exposure or demonstrated precision defect; such a concrete discovery/precision discriminator takes priority if established. Preserve original failed campaign gates, including rand control-completeness and actual installed diagnostic-coordinate failures; do not replay Qt symbol/route/loader inventories or unchanged UI/Tractor prerequisites.

Completed: 2/2 fixed native results in 13.38 seconds; 2/2 actual installed profiles, each 2/2 assertions and 2/2 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 1/1 each.

Next: Continue the full public goal through the next concrete missing discovery input or demonstrated precision/usage gap, selected with the existing sole medium reviewer; no replay of durable Qt static evidence or unchanged UI/Tractor prerequisites. Full public goal remains open.

### Check identity and zero resets for numeric matrices

Six existing typed public methods reset fresh Matrix2/3/4 instances to literal identity or zero contents and return None. Each same-instance initial snapshot exactly matches a declared nonzero tuple before its target call; each after snapshot contains exactly 4, 9 or 16 finite floats matching an independent documented literal output. Six setup constructors and twelve bounded readbacks earn no extra usage or typing credit. No floating tolerance is used.

Primary Matrix2/3/4 HOM headers directly invoke identity() or zero() with void return. Python documentation supplies the full identity/zero contract. These six cases establish the chosen reset state transitions only; no constructor overload, storage aliasing, arbitrary mutation, algebra, projection or serialization claim.

Seventy-eight pure controls apply 26 modes to all three matrix sizes: identity/zero confusion, wrong entry, unchanged contents, wrong or opaque return, invalid initial state, shape/type/nonfinite/opaque observations, bounded retained snapshots, ordinary setup/readback/target exceptions with later independent-case survival, and five fatal propagation paths. Fake controls supply no SDK evidence.

The original installed plan count gate failed before execution: metadata said two assertions/rejections while exact callers had six. Original plan/review/manifest remain archived. Only counts were corrected after independent AST/diagnostic counting and the packet was separately reviewed again; no native or installed runtime failed under that original plan. Both actual installed SDK/default profiles pass six None assertions and reject six checker-only extra arguments. All 26 own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No build or installation occurred. The named prior caller cohort includes look-at, rand and plane/transform; this is not every historical fixture or the default full-provider obligation. Source shadow is not installed proof; invalid calls never execute in Houdini.

One licensed two-core child with at least 8 GiB available passed exact provider/version/source/input custody, deadlines, owned process cleanup and endpoint restoration. Immediate /obj children and named PDG contexts were preserved, not a whole-scene snapshot. No unchanged native run was repeated.

Zero newly typed unique public functions/methods, existing-signature/property improvements or discovered owners. Six first native and six first installed historical links yield 785 native / 807 installed linked rows. Cumulative newly typed remains 166, unresolved historical identities 499, new-target 5 installed / 0 native. Full unique public SDK-default denominator remains unknown; loaded cohorts do not establish it.

Four completion milestones remain open: versioned unique SDK-default inventory/aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent native/actual installed usage; reproducible fresh whole hou+pdg generation/package. The smallest concrete default-discovery step is actual graphical hou.qt factory/class/member/alias correspondence under an admitted provider/GUI initialization route. Its conditional static construction edge is already durable; unresolved runtime prerequisites do not justify unchanged retries. Arbitrary unsupplied custom roots/assets are not required for the pinned SDK-default denominator. The sole medium reviewer selected this coherent six-owner usage fallback in the absence of a ready missing exposure or demonstrated precision defect; a concrete new discovery/precision discriminator takes priority. Preserve original failed campaign gates, including rand control-completeness and actual installed diagnostic-coordinate failures; do not replay Qt symbol/route/loader inventories or unchanged UI/Tractor prerequisites.

Completed: 6/6 fixed native results in 13.31 seconds; 2/2 actual installed profiles, each 6/6 assertions and 6/6 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 6/6 each.

Next: Continue the full public goal through the next concrete missing discovery input or demonstrated precision/usage gap, selected with the existing sole medium reviewer; no replay of durable Qt static evidence or unchanged UI/Tractor prerequisites. Full public goal remains open.

### Check numeric quaternion results

Five existing typed Quaternion methods receive finite usage proof. Each has a fresh (1,2,2,4) input with exact before/after snapshots; dot uses a distinct (-1,-2,2,4) operand also preserved. Conjugate returns (-1,-2,-2,4), inverse (-0.04,-0.08,-0.08,0.16), normalized (0.2,0.4,0.4,0.8), length 5.0 and dot 15.0. Exact Quaternion/scalar types and finite float components pass. Fractional outputs use predeclared absolute tolerance 1e-12 / relative zero; other values compare exactly. Six constructors/twelve input and three returned-value snapshots earn no extra credit.

Primary HOM/UT headers establish x/y/z/w ordering, squared norm25, conjugation and normalization/inverse formulas. Saved exact compiled methods agree on the chosen finite nonzero arithmetic. This is not a zero/nearzero/extreme-input, rotation/interpolation, constructor-overload, storage-sharing, general algebra or robustness claim. No runtime output or round trip supplied the oracle.

The original shared-input proposal failed review before publication or execution because an unexpected mutation could contaminate later cases. Its exact proposal/cases/NoGo/manifest remain archived. Fresh per-owner values remove that coupling without recovery code. All 155 pure controls pass, including wrong return/type/shape/numeric values, input mutation and later independent-case survival, conjugate/inverse confusion, self-dot, each dot operand preservation, safe nonfinite/opaque retention, ordinary failures and five fatal classes. The original native packet also failed a pre-execution retention review: a later indexed read could discard count and earlier values. Exact child/plan/NoGo/control packet is archived. Corrected capture attaches its snapshot before reading and appends each safe component immediately; fifteen new controls require prefix/count/failing-index retention across input/result/final/other-operand paths. The corrected packet was independently rebound before its first native attempt. These fake controls supply no SDK evidence.

Both actual installed SDK/default profiles pass five assertions and reject five checker-only invalid forms. Plan totals were independently AST-counted before review. The named prior cohort includes matrix resets, look-at, rand and plane/transform; not every historical fixture or the unresolved full default-provider obligation. All 26 actual own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No build/install; source shadow is not installed proof and invalid forms never run natively.

One licensed two-core child with at least 8 GiB available passed version/providers/source/input custody, deadlines, owned cleanup and endpoint restoration. Immediate obj children and named PDG contexts preserved; not a whole-scene snapshot. No unchanged native replay.

Five first native and five first installed historical links yield 790 native / 812 installed. Newly typed unique public functions/methods, existing-signature/property improvements and discovered owners all zero; cumulative newly typed 166, historical unresolved 499, new-target installed 5 / native 0 unchanged. Full unique public SDK-default denominator remains unknown.

Four completion milestones remain open: versioned unique SDK-default inventory/aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent actual native/installed usage; reproducible fresh whole hou+pdg generation/package. Actual graphical hou.qt factory/class/member/alias correspondence is the next known discovery boundary under an admitted loader/GUI route, whose prerequisites remain unresolved. Its static conditional construction edge is durable; no repeated Qt trace/inventory or unchanged UI/Tractor probe. Arbitrary unsupplied custom roots/assets are not a prerequisite for the pinned SDK-default denominator. A concrete ready missing exposure or demonstrated annotation defect takes priority over another usage fallback. Preserve original reset prospective count-plan NoGo and all earlier failed campaign gates; delivery is a checkpoint, continue the full goal.

Completed: 5/5 fixed native results in 13.23 seconds; 2/2 actual installed profiles, each 5/5 assertions and 5/5 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 5/5 each.

Next: Continue the full public goal through the next concrete missing discovery input or demonstrated precision/usage gap, selected with the existing sole medium reviewer; no replay of durable Qt static evidence or unchanged UI/Tractor prerequisites. Full public goal remains open.

### Check matrix addition, subtraction and premultiplication

Nine existing typed Matrix2/3/4 methods receive finite usage proof: addition, subtraction and preMult on each class. Each owner has two fresh matrices. A is diagonal with entries 2,3,4,5 as dimension permits; B is identity plus row0/column1 entry 1. Full literal outputs require the documented pairwise sum/difference or reversed product B*A. Its off-diagonal 3 differs from A*B off-diagonal 2; swapped subtraction and transposition also differ. Exact dimension-specific matrix types and complete 4/9/16 finite float components match with zero tolerance. Eighteen constructors, 36 input-preservation and nine result snapshots earn no extra credit.

Primary HOM Matrix2/3/4 headers directly implement A+B, A-B and explicit B*A. Python docs agree. All expected matrices were independently specified before native execution; no target output or round trip supplied the oracle. This proves the chosen integer-valued matrix pair only, not scalar/multiplication overloads, constructors, inverse, projection, serialization, shared storage or general algebra.

All 270 pure controls pass across all nine owners: wrong values/operations, reversed product, swapped subtraction and transposition; left/right operand mutation with fresh later-case survival; incorrect types, dimensions, component types, nonfinite/opaque values; ordinary setup/target/readback failures and five fatal classes. Existing dimension-aware asTuple capture bounds snapshots to sixteen safe components. An exact tuple supplies plain elements without further indexed SDK access. Fake controls provide no SDK evidence.

The original actual SDK installed attempt failed on six diagnostic locations: expected whole-expression column 1, actual rejected-right-operand column 6. All nine invalid calls rejected and the positive caller was clean; 2165 byte comparisons completed, while provider/generator/final acceptance did not. Original exit1/report/command/log/plan/Go remain preserved; original default never ran. Only six expected coordinates changed using right-operand AST locations grounded in retained actual output. The separately reviewed corrected driver has distinct durable outputs and both actual SDK/default profiles pass nine return assertions and reject nine checker-only wrong operands, with AST-counted totals and one-based diagnostics. Named prior regressions include quaternion numeric results, matrix resets, look-at, rand and plane/transform; not every historical fixture or the unresolved full default-provider obligation. All 26 actual own providers include hrecipes.rtypes; 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No build/install; source shadow is not installed proof, and invalid forms never run natively.

One licensed two-core child with at least 8 GiB available passed version/provider/source/input custody, deadlines, owned process cleanup and endpoint restoration. Immediate obj children and named PDG contexts were preserved, not a whole-scene snapshot. No unchanged native replay.

Nine first native and nine first installed historical links yield 799 native / 821 installed. Newly typed unique public functions/methods, existing-signature/property improvements and discovered owners all zero. Cumulative newly typed 166, historical unresolved 499, new-target installed 5/native 0 unchanged. Full unique public SDK-default denominator remains unknown.

Four completion milestones remain open: versioned unique SDK-default inventory/aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent actual native/installed usage; reproducible fresh whole hou+pdg generation/package. Actual graphical hou.qt factory/class/member/alias correspondence is the known discovery boundary under an admitted loader/GUI route, whose prerequisites remain unresolved. Its conditional static construction edge is durable; no repeated Qt trace/inventory or unchanged UI/Tractor probe. Arbitrary unsupplied custom roots/assets are not required for the pinned default denominator. A concrete ready missing exposure or demonstrated annotation defect takes priority over another usage fallback. Preserve all prior failed gates, including quaternion shared-input/indexed-retention and reset count-plan pre-execution NoGos. Delivery is a checkpoint; continue safe full-goal work.

Completed: 9/9 fixed native results in 13.38 seconds; 2/2 actual installed profiles, each 9/9 assertions and 9/9 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New unique typing 0; existing signatures improved 0; new native/installed owner links 9/9 each.

Next: The reviewed saved-startup-context search for three unqualified Qt package imports found no exact resolver context in its bounded records. Conditional resolution remains open; no shell-path substitution, loader execution or discovery credit. Continue the next independently reviewed concrete precision or usage task while preserving that named prerequisite; do not repeat inventories or unchanged UI/Tractor probes. Full public goal remains open.

### Check matrix construction from flat numeric tuples

Three existing typed public constructor owners receive separately reviewed finite usage links: hou.Matrix2.__init__, hou.Matrix3.__init__ and hou.Matrix4.__init__. Exactly six previously uncredited setup calls are reused from the first addition observation for each class in the completed matrix arithmetic run. Each class was called with one diagonal flat float tuple and one identity-plus-off-diagonal flat float tuple. The unchanged child obtains cls from the actual public hou class, invokes cls(tuple(input)), requires type(instance) is cls, and captures every finite component before arithmetic. Exact fixed input values and dimension-specific types match. No new native call or run was performed.

This is retrospective admission of retained actual class construction observations, not a claim that constructor coverage was a prospective arithmetic acceptance criterion. The original matrix evidence remains immutable: 18 setup calls, nine arithmetic calls and its zero extra constructor credit remain as recorded. Only six selected setup calls now support three constructor owner links in this separate task. The observations do not measure runtime __init__ callable identity or a direct __init__ None return; arithmetic binding metadata is not relabeled as initializer metadata. No default, copy, nested, scalar, invalid-length, arbitrary sequence implementation, aliasing or general constructor-domain behavior is claimed.

Both actual installed SDK-Qt and default profiles pass six new exact constructor-expression return assertions using the same flat float tuples and reject three checker-only wrong strings. Invalid inputs never run natively. AST counts and one-based argument diagnostic positions are bound before execution. Existing matrix arithmetic, quaternion results, matrix resets, look-at, random-seed, plane/transform and named prior regressions remain green; this is not every historical fixture or full default-provider validation. All 26 actual own providers include hrecipes.rtypes. All 2165 source/wheel/installed files and 2168 RECORD entries match unchanged wheel a0330f4ea6223586daf496c5f13200cbc3275b297b61d2af63e60ffe4c8e0895. No build or installation; source shadow is not installed evidence.

The reused original native run passed exact SDK providers, source/input custody, the one-child/two-core/8 GiB gate, deadline, owned-process cleanup and licensing endpoint restoration. Its scene/context preservation covers immediate obj children and named PDG contexts, not a whole-scene snapshot. Those resource checks describe the original run, not a new probe. Original installed diagnostic-location and all earlier failed gates remain false under their original evidence.

Three first native and three first installed historical owner links yield 802 native / 824 installed. Newly typed unique functions/methods, existing-signature and property improvements, discovered owners, new native calls/runs, package builds and installations are all zero. Cumulative newly typed stays 166; historical unresolved stays 499; new-target installed 5/native 0 stays separate. Full unique public SDK-default denominator remains unknown.

All four completion milestones remain open: versioned unique public inventory with aliases/exclusions/configuration bounds; per-owner precise annotations with properties separate; independent finite native/installed usage; reproducible fresh whole hou+pdg generation/package. The reviewed bounded saved-context search did not establish exact Qt startup paths/modules/finder state. Conditional import resolution and actual graphical Qt exposure remain unresolved; this is not global absence or exhausted discovery. No repetition-only negative-result ticket, broad Qt loader execution or unchanged GUI/Tractor retry follows. Arbitrary unsupplied custom roots are not required for the pinned default denominator. A ready missing exposure or demonstrated annotation defect takes priority over another known-owner usage fallback.

Completed: 6/6 retained constructor calls under 3/3 owners; 2/2 actual installed profiles, each 6/6 assertions and 3/3 checker-only rejections; 2165/2165 files and 2168/2168 RECORD. New native calls/runs 0; new unique typing 0; signatures improved 0; newly linked native/installed owners 3 each.

Next: Continue the next concrete full-goal exposure, precision or usage gap through the existing sole medium reviewer; preserve the unresolved Qt startup-context and graphical prerequisites without repeating inventories or unchanged probes. Full public goal remains open.

### Mark the transport socket inheritance setter as never returning

The existing transport-socket method exposed through hou.webServer.haio called the standard operating-system setter without its required inheritance flag. Its annotation promised a normal None return. The existing overlay and shipped haio stub now say NoReturn, keeping the existing no-flag signature. This describes the SDK 22.0.508 defect; it does not repair SDK runtime code or invent a flag argument. Exactly one existing signature improves, with zero newly typed functions/methods, property corrections or discovered owners.

One actual licensed two-core native child called the public zero-argument wrapper once on a newly owned local UDP socket without bind, connect or traffic. Actual source/provider identity, method signature (self), ordinary haio.os/stdlib setter binding and builtin signature (fd, inheritable, /) matched. The call raised an exception recorded by name/module as builtins.TypeError with the expected missing-argument message; exact exception class identity was not captured. Normal returns were 0/1; expected exception observations 1/1. Descriptor inheritance stayed false before/after and the original owned socket closed with fileno -1. Wrapper construction and two flag reads are uncredited helpers. Source control flow plus the actual required-two-argument builtin supports no normal return under ordinary pinned bindings; this one finite case does not cover arbitrary monkeypatching.

The actual unchanged installed baseline exposed both NoReturn contract errors. Its original check exited 1 because the handwritten diagnostic forecast used assignment column 36 instead of actual 37. Original baseline report/log/plan/review remain unchanged and its expectation gate remains false. Existing provider parsing applied separately to the same retained verbose/distribution logs verified 26 providers including hrecipes.rtypes; 2165 wheel/installed bytes were rechecked before mutation. That supplement is not a replacement passing baseline report. Original generator/export final gates were never reached. No baseline or native replay was needed.

The first focused generation attempt stopped on its AST guard before writing source because an unnecessary focus import duplicated an existing NoReturn binding. Its original generation gate remains false and executed=true/source_mutated=false. The corrected attempt omits that import, verifies both existing imports and changes only the selected return annotation; repeat merge/normalization is byte-stable and the full SDK-source overlay has no unmatched entries. The original builder received NoGo before execution because its redundant self-copy would fail. Its review gate remains false/executed=false; the corrected builder removes only that copy. No shared generator rule or whole-generation promotion follows.

One meaningful generated local wheel was built and installed offline without dependencies into the existing uv-managed candidate consumer with disabled system packages and explicit --python. Exact wheel hash is 4d9844a3dd8b14316451047ba13931894490426d0d153fe9986c3f9228319a07. Relative to the previous wheel, only haio-stubs/__init__.pyi and RECORD changed. Both actual installed SDK-Qt and default profiles pass the same two NoReturn contracts that failed before correction and reject one supplied flag statically; that invalid form never ran natively. Named constructor, matrix arithmetic, quaternion, matrix reset, look-at, random-seed, plane/transform, local/scalar, scheduler/polling and export regressions remain green. All 26 actual providers include hrecipes.rtypes; 2165 source/wheel/installed bytes and 2168 RECORD entries match. Source shadow is not installed proof.

The native run preserved pinned SDK/source/input custody, one-child/two-core/8 GiB prelaunch resource gate, bounded deadlines, owned-process cleanup and licensing endpoint restoration. Scene/context checks cover immediate obj children and named PDG contexts, not a whole-scene snapshot. Existing native evidence is reused for unchanged regressions; no unrelated Hython retry or dependency installation occurred.

One first native and one first installed historical owner link yield 803 native / 825 installed. Newly typed unique functions/methods remains 166 cumulatively; historical unresolved remains 499; five new-target installed rows and zero new-target native rows remain separate. Full unique public SDK-default denominator is unknown. All four milestones remain open: versioned unique public inventory and aliases/exclusions/configuration bounds; per-owner annotation precision with properties separate; independent finite native and installed usage; fresh reproducible whole hou+pdg generation/package. The bounded saved Qt startup-context search did not establish resolver state; GUI and Tractor prerequisites remain unresolved. This concrete precision defect outranked another usage-only slice; it does not exhaust discovery or other precision gaps.

Completed: native expected exceptions 1/1, normal returns 0/1; 2/2 corrected actual installed profiles, each 2/2 positive contracts and 1/1 checker-only rejection; 2165/2165 bytes and 2168/2168 RECORD. New unique typing 0; existing signatures improved 1; newly linked native/installed owners 1 each.

Next: Assess the next ready public-discovery or annotation-precision gap with the existing sole medium reviewer before selecting another usage-only fallback; preserve unresolved exact Qt loader context, graphical and Tractor prerequisites without unchanged retries. Full public goal remains open.

### Record the Qt package resolver context before executing its loaders

One reviewed licensed startup observation recorded the headless Qt dependency search context in 13.638935 seconds. Actual Qt6 selection was 1; all 26 ordered path entries (19 distinct strings) completed, with 24 exact FileFinder cache rows and two cached-None rows. Fourteen selected module bindings were absent at the captured moment. The corrected SDK-free controls passed 14/14. The original packet was rejected before execution; its gate remains false and it never ran.

This is prerequisite metadata, with zero newly typed functions/methods, existing-signature improvements, property corrections, discovered owners, native usage or installed usage. No wheel, checker, build or installation ran. Historical links remain 803 native / 825 installed; cumulative newly typed unique owners 166; historical unresolved identities 499. The full public unique denominator remains unknown.

The capture followed named standard-library bootstrap imports and preceded explicit SDK imports. It was sequential, not atomic. Recorded meta-path and loader names do not establish exact identities or unchanged implementations. Hook closure values, finder cache contents and builtin/frozen membership were not measured. PySide6 initializes Shiboken and replaces its module dictionary, and the wrapper imports QtGui before its later package walk. This earlier snapshot therefore does not prove later import selection, initializer safety, a graphical context or a complete public inventory. Scene/context preservation starts at the explicitly later baseline.

Remaining completion milestones: a versioned unique public SDK-default inventory with alias/exclusion/configuration bounds; precise annotations per owner with properties separate; independent finite native and installed usage evidence; fresh reproducible whole hou+pdg generation and packaging. All four remain open.

The smallest justified next pass compares physical candidates for only QtAsyncio, scripts and support under the newly captured exact-FileFinder roots and the fixed SDK PySide6 directory. It invokes no resolver, hook, loader or SDK code, retains cached-None/archive uncertainty and earns zero owner credit. This concrete missing discovery prerequisite takes priority over another unrelated usage-only slice. It cannot establish the later import state after parent initialization.

The fixed comparison completed 26 ordered rows, inspecting 792 exact unqualified file/directory candidates across 24 FileFinder rows; all were absent at comparison time. The three qualified PySide6 directories and their initializers were present. Two cached-None rows were skipped. These are current physical facts, not saved cache contents or actual import resolution. The wrapper imports each qualified submodule after pkgutil yields its name and before the generator resumes its unqualified recursive import, so each initializer can change the later state. This bounded comparison is now stopped.

Next: Stop the completed three-name comparison. Assess the next ready annotation-precision defect with the sole medium reviewer; otherwise select a bounded known-owner task while retaining the unresolved post-initialization Qt discovery prerequisite.

### Describe the transport socket's constant timeout result

The public transport socket getter always returns integer zero, while its previous annotation allowed any integer. The existing haio overlay and shipped stub now return Literal[0], with the same call shape. Exactly one existing return signature improves; zero newly typed functions/methods, property corrections or discovered owners. The wrapper returns a constant without consulting operating-system timeout state; this does not describe arbitrary socket implementations, subclass overrides or monkeypatched bindings.

One licensed two-core native child completed in 13.425784358987585 seconds and called the pinned public getter once on a newly owned unbound UDP socket with no bind, connect or traffic. Public method/source/line 237 and actual providers matched; the result was exact int zero, excluding bool False and float zero. Descriptor identity and inheritance flag stayed unchanged, and the original handle closed with fileno -1. Constructor, descriptor/flag reads and cleanup are uncredited helpers. All 13 SDK-free binding, wrong-value, partial-retention, fatal and cleanup controls passed.

Before changing annotations, one actual unchanged installed baseline confirmed the old int return fails assert_type against Literal[0] at actual line 4, column 5; the extra-argument rejection was line 3, column 5. Its complete report passed the expected baseline contract, with 26 providers including hrecipes.rtypes and 2165 matching wheel/installed stub files. This is preserved pre-correction evidence, not corrected positive admission. No baseline or native replay occurred.

The existing merger and library annotation normalizer changed only the selected return and a necessary Literal import in each of two files. Exact AST comparison preserves all other annotations, docstrings and existing NoReturn corrections. Reapplication without duplicating the already present focus import is byte-stable; full pinned SDK-source overlay application has no unmatched entries. No new constant-return inference rule or whole-generation promotion was introduced.

One reviewed own wheel was built and installed offline without dependencies into the prepared uv-managed consumer using explicit --python and disabled system packages. Its SHA256 is 56473e389ae5b0b8f0f411e3f48a8b1a33fcfc1bfcaa76904607e04ef910a8b2. Only the haio stub and RECORD changed from the prior candidate. Both actual installed SDK-Qt and default profiles pass one Literal[0] contract and reject one checker-only extra argument; the invalid call never ran natively. Actual 26 providers include hrecipes.rtypes; all 2165 source/wheel/installed files and 2168 RECORD entries match. Preserved inheritance/constructor/matrix/quaternion/reset/look-at/random/plane/local/scalar/scheduler/polling/export regressions pass. Source shadow is not installed validation.

Process/source/input custody, one-child/two-core/8 GiB prelaunch gate, bounded deadlines, owned cleanup and licensing endpoint restoration passed. Scene/context comparisons cover immediate obj children and named PDG contexts, not a complete scene. Unchanged native regression evidence is reused; no unrelated Hython retry or third-party installation occurred.

One first native and one first installed historical link yield 804 native / 826 installed. Cumulative newly typed unique functions/methods remains 166; historical unresolved remains 499; five new-target installed rows and zero new-target native rows remain separate. Full unique public SDK-default denominator is unknown. All four milestones remain open: unique versioned public inventory with alias/exclusion/configuration bounds; precise per-owner annotations with properties separate; independent finite native and installed usage; fresh reproducible whole hou+pdg generation/package. The completed startup snapshot and three-name physical comparison do not prove the later Qt initializer/resolver state or GUI correspondence; Tractor prerequisites also remain unresolved. This demonstrated precision defect outranked another unrelated usage-only slice.

Completed: native exact integer-zero calls 1/1; corrected actual installed profiles 2/2, each 1/1 positive contract and 1/1 checker-only rejection; 2165/2165 bytes and 2168/2168 RECORD. New unique typing 0; existing signatures improved 1; new native/installed owner links 1 each.

Next: Assess the next ready public-discovery or annotation-precision gap with the existing sole medium reviewer before another usage-only fallback; preserve the unresolved later Qt initializer/resolver state, GUI and Tractor prerequisites without unchanged probes. Full public goal remains open.

### Describe socket transport end-of-file support precisely

The public socket transport capability method always returns True, while its previous annotation allowed either boolean value. The existing haio overlay and shipped stub now return Literal[True], preserving the call shape. Exactly one existing return signature improves; zero newly typed functions/methods, property corrections or discovered owners. No inference about arbitrary overrides, monkeypatched bindings, pipe transports or other implementations follows.

One licensed two-core native child completed in 14.048726569046266 seconds and called the pinned public method once on an exact AsyncioTransport initialized through an owned virgin HoudiniEventLoop and owned IPv4 loopback TCP sockets. The return was exact bool True, excluding integer or float one. The accepted transport/protocol/socket identities, connection-lost callback, closing/closed state, detached Python socket and EBADF descriptor check passed. Endpoints closed and owned tasks drained. The effective owned loop.close returned with is_closed false; this known limit is retained without flag repair, and normal isolated child exit disposes remaining native internals. Setup and cleanup methods earn no separate usage credit.

The original packet was rejected before execution because the EOF observation lacked cleanup metadata required by the actual shared preservation helper. An SDK-free reproduction captured KeyError cleanup. The original helper-contract gate remains false and original native packet executed remains false. The corrected observation starts with pending cleanup and receives the actual socket lifecycle completion before unchanged preservation. All 22 controls passed, including actual helper success, cleanup failure, already-failed result and scene mismatch followed by JSON serialization. This verifies the specific local repair, not general recurrence prevention.

Before changing annotations, one actual unchanged installed baseline confirmed the old bool return fails assert_type against Literal[True] at line 4, column 5; the extra-argument rejection was line 3, column 5. Its complete report passed that expected baseline contract, with 26 actual providers including hrecipes.rtypes and 2165 matching wheel/installed stub files. This preserved pre-correction evidence is not corrected positive admission. No native or baseline replay occurred.

The current constructor function code separately matched the pinned SDK source, and the misspelled AsycnioWritePipe name was absent from its exact module globals and actual function builtins dictionaries. This is lookup metadata only: no helper value, pipe endpoint, constructor or pipe method was invoked. No WritePipeTransport owner is admitted or annotated by that observation. A separate proposal requires independently reviewed failed-receiver cleanup controls and a legitimate owned-input constructor packet before any attempt; it does not delay this accepted socket correction.

The existing merger and library annotation normalizer changed only the selected return in each of two files, reusing the existing Literal import. AST comparison preserves every other annotation and docstring. Focus reapplication is byte-stable and full pinned SDK-source overlay has zero unmatched entries. No global singleton inference or whole-generation promotion was introduced.

One reviewed own wheel was built and installed offline without dependencies into the prepared uv-managed consumer using explicit --python and disabled system packages. Its SHA256 is 9b4e476378f9f4549bcfd42c19ca3d94e54e046ecc4d3a9de0b9074a18c8f584. Only the haio stub and RECORD changed from the prior candidate. Both actual installed SDK-Qt and default profiles pass one Literal[True] contract and reject one checker-only extra argument; that invalid call never ran natively. Actual 26 providers include hrecipes.rtypes; all 2165 source/wheel/installed files and 2168 RECORD entries match. Preserved timeout/inheritance/constructor/matrix/quaternion/reset/look-at/random/plane/local/scalar/scheduler/polling/export regressions pass. Source shadow is not installed validation.

Process/source/input custody, one-child/two-core/8 GiB available prelaunch gate, deadlines, owned cleanup and licensing endpoint restoration passed. Scene/context checks cover immediate obj children and named PDG contexts only. Unchanged native regression evidence is reused; no unrelated Hython retry or third-party installation occurred.

One first native and one first installed historical link yield 805 native /827 installed. Cumulative newly typed unique functions/methods remains 166 and historical unresolved 499; five new-target installed rows and zero new-target native rows remain separate. The full unique public SDK-default denominator is unknown. All four milestones remain open: unique versioned public inventory with alias/exclusion/configuration bounds; precise per-owner annotations with properties separate; independent finite native and installed usage; fresh reproducible whole hou+pdg generation/package. The startup snapshot and three-name physical comparison do not prove later Qt initializer/resolver state or GUI correspondence; Tractor prerequisites remain unresolved. This demonstrated annotation defect outranked another unrelated usage-only slice.

Completed: native exact True calls 1/1; corrected actual installed profiles 2/2, each 1/1 positive contract and 1/1 checker-only rejection; 2165/2165 bytes and 2168/2168 RECORD. New unique typing 0; existing signatures improved 1; new native/installed owner links 1 each.

Next: Prepare the separately reviewed write-pipe constructor cleanup controls and exact owned-input packet before any constructor attempt; if that prerequisite fails, select the next safe public-discovery or annotation-precision gap with the sole reviewer before a usage-only fallback. Keep Qt initializer/resolver, GUI and Tractor prerequisites open without unchanged probes. Full public goal remains open.

### Describe the write-pipe constructor failure precisely

The pinned SDK write-pipe constructor evaluates the absent name AsycnioWritePipe before its base initializer. Its existing None annotation incorrectly permitted a normal return. The existing overlay and shipped stub now say NoReturn, preserving every argument/default/docstring. This improves one existing signature and adds zero newly typed functions/methods, discovered public owners or property annotations. It does not repair SDK code or describe a monkeypatched module.

One licensed two-core native child completed in 14.200539165991358 seconds with an owned virgin HoudiniEventLoop, real writable binary pipe and Protocol. The actual public constructor raised exact builtin NameError naming AsycnioWritePipe: expected failures1/1, normal returns0/1. Pinned code/default/MRO/global/builtin checks passed. The partially allocated receiver was identified in its exact constructor frame, minimally disposed through a verified builtin dictionary descriptor, detached from its exception traceback and confirmed released by weak reference after scope. This is one legitimate-input failure case, not successful pipe initialization, pipe-method usage or exhaustive arbitrary input coverage.

Owned binary file and both descriptors closed, EBADF checks passed, owned tasks drained, scene/context/source/process/input custody and license endpoint restoration passed; no child remained. The known loop.close flag remained false after close returned and loop stopped; no flag repair occurred. Normal isolated child exit disposes remaining native internals. Emergency exit was not required and no retained failure roots remained.

All original failed preparation gates remain false: helper syntax import, unsupported control fixture, packet control and rejected original native launch. No original native packet executed. Corrected cleanup controls13/13, field-guard packet controls13/13 and terminal controls6/6 passed separately; a refused synthetic receiver remained rooted until failed child emergency exit. These bounded controls support the local lifetime contract, not general recurrence prevention or native owner credit.

Before source correction, the actual unchanged installed baseline reproduced the old annotation error in a function declared NoReturn at line6,column1 (misc), while the unexpected keyword was rejected at line6,column5 (call-arg). The complete expected-baseline report passed with26 actual providers including hrecipes.rtypes and2165 matching wheel/installed files. That baseline is not corrected positive admission; no baseline or native replay occurred.

The existing merger and annotation normalizer changed only the constructor return in each of two files, reusing existing NoReturn imports. Structural comparison preserves all other annotations and docstrings, focused reapplication is byte-stable, and the full pinned source overlay has zero unmatched entries. No global inference mechanism or whole-generation promotion was introduced.

One reviewed own wheel SHA256 ca2c59b10c979f92b87a17ef5546e29a96b4669c81af94275ab403ef4790ca35 was installed offline without dependencies using uv explicit --python in the prepared consumer with disabled system packages. Only haio stub and RECORD changed. Both actual installed SDK-Qt and default profiles pass one NoReturn caller and reject one checker-only unexpected keyword; the invalid call never ran natively. Actual26 providers include hrecipes.rtypes, all2165 source/wheel/installed files and2168 RECORD entries match. Preserved EOF/timeout/inheritance/matrix/quaternion/reset/look-at/random/plane/local/scalar/scheduler/polling/export regressions pass. Source shadow is not installed validation.

One first native and one first installed historical owner link yield806 native /828 installed. Cumulative newly typed unique owners remains166 and historical unresolved499; five new-target installed rows and zero new-target native rows stay separate. Full unique public SDK-default denominator remains unknown. All four full milestones stay open: unique public inventory with aliases/exclusions/configuration limits, precise per-owner annotations with properties separate, independent finite native and installed usage, and fresh reproducible whole hou+pdg generation/package. Later Qt initializer/resolver and GUI/Tractor prerequisites remain open without unchanged probes. This demonstrated annotation defect outranked unrelated usage-only work.

Completed: native expected named failures 1/1, normal returns 0/1, released partial receiver 1/1; corrected actual installed profiles 2/2, each 1/1 positive contract and 1/1 checker-only rejection; 2165/2165 bytes and 2168/2168 RECORD. New unique typing 0; existing signatures improved 1; new native/installed owner links 1 each.

Next: Select the smallest ready public-discovery or annotation-precision discriminator with the existing sole reviewer before another unrelated usage-only slice. Preserve unknown full denominator and unresolved later Qt initializer/resolver, GUI and Tractor prerequisites without unchanged probes. Full public goal remains open.

### Check two- and four-component vector sequence operations

Eight existing owners now have finite sequence-operation evidence: Vector2 and Vector4 construction, indexed component read/write and setTo. All were already typed. Newly typed unique functions/methods, existing-signature/property improvements and public discovery credit are zero. This task follows the sole medium discovery-priority assessment: no newly ready owner-producing discovery or demonstrated precision discriminator was established in those inspected inputs, not an exhaustive claim about missing annotations.

One licensed two-core child completed in 13.585531897027977 seconds. Ten selected calls passed across eight owners: default zero and fixed tuple construction plus one last-component read, one index-zero write and one tuple reset per class. Results have exact vector/float/None types and fixed full component snapshots. Independent fresh read/write/reset receivers avoid state dependencies. Six setup constructors, sixteen length and forty-eight component readbacks are separately counted and earn no extra owner credit. Arbitrary sequences, all index domains, copy independence and other vector operations remain unproved; no invalid compiled call ran.

The original prepared observer lost earlier component values when a later read failed. Its publication retention gate remains false and original native packet executed remains false. Corrected snapshots attach before inspection and retain bounded observed counts, indices, type/value prefixes, nonfinite/unknown tags and exception metadata. Twenty-six SDK-free controls include the original RED, ordinary/fatal later reads, bad values, mutation failures and independent later rows. These demonstrate the local repair, not general recurrence prevention. An initial SDK-free checker calibration also failed because project file selection conflicted with -c; that original gate remains false. An explicit isolated calibration supplied only the later diagnostic forecast, not installed proof.

Both actual installed SDK-Qt and default profiles pass ten positive assertions and four exact index/assignment rejections. Actual26 providers include hrecipes.rtypes, all2165 source/wheel/installed files and2168 RECORD entries match. The unchanged reviewed wheel ca2c59b10c979f92b87a17ef5546e29a96b4669c81af94275ab403ef4790ca35 was reused; zero builds, installations or third-party dependencies. The complete prior caller/regression cohort passes; unchanged native evidence is reused. Source shadow is not installed validation.

One-child/two-core/8GiB prelaunch gate, owned deadlines/process cleanup, source/input custody and license endpoint restoration pass. Scene/context checks cover immediate obj children and named PDG contexts only. These pure owned numeric values do not create scenes, files, services or UI resources.

Eight first native and eight first installed historical links yield814 native /836 installed. Cumulative newly typed remains166 and historical unresolved499; five new-target installed/zero new-target native rows stay separate. Full unique public SDK-default denominator remains unknown. All four milestones remain open: unique inventory/aliases/exclusions/configuration bounds; precise owner annotations with properties separate; independent native/installed usage; fresh reproducible whole hou+pdg generation/package. Later Qt initializer/resolver and graphical correspondence plus Tractor prerequisites remain unresolved, without unchanged repeats.

Completed: eight native owners8/8, selected calls10/10; actual installed profiles2/2, each ten assertions10/10 and four rejections4/4;2165/2165 bytes and2168/2168 RECORD. New typing/signature/property/discovery credit0.

Next: Assess the next smallest ready public-discovery or annotation-precision discriminator with the sole medium reviewer; retain concrete Qt later-initializer/graphical and Tractor prerequisites. If none is established, select a bounded unvalidated existing-owner task with honest zero typing/discovery credit. Full public goal remains open.

### Check vector component counts with retained length observations

Two existing typed owners receive separately reviewed finite public len behavior evidence: hou.Vector2.__len__ and hou.Vector4.__len__. Sixteen previously uncredited supporting reads are selected by exact JSON paths from the accepted vector sequence run: eight observed counts 2 and eight counts 4 across default/tuple construction and before/after indexed read/write/reset snapshots. The executed observer explicitly calls builtin len after exact public class checks; pinned SDK source maps these public operations to their class __len__ definitions. No new native call or run was performed.

Builtin len validates and normalizes its special-method result. This proves the retained public len behavior and builtin int counts, not direct __len__ raw return identity, integer-subclass behavior or separately recorded callable identity metadata. The original vector sequence evidence remains immutable: eight admitted sequence owners, ten selected calls, six setup constructors, sixteen supporting length and forty-eight component reads. Its supporting reads are separately adjudicated here, never relabeled newly executed. Arbitrary implementations, other vector operations and complete length domains remain unproved.

Both actual installed SDK-Qt and default profiles pass four exact builtin len int assertions on default/tuple Vector2/Vector4 forms and reject two checker-only string assignments at exact positions. No invalid input runs natively. All 26 actual providers include hrecipes.rtypes. The complete current caller cohort passes; this is not every historical fixture or all dependency-provider validation. All 2,165 source/wheel/installed files and 2,168 RECORD entries match unchanged wheel ca2c59b10c979f92b87a17ef5546e29a96b4669c81af94275ab403ef4790ca35. Zero build or installation; source shadow is not installed proof.

The original reused native run passed its one-child/two-core/8GiB gate, source/input/process custody, owned cleanup and endpoint restoration. These describe the accepted original run, not a new resource probe. Scene/context preservation covers immediate obj children and named PDG contexts. An original recorder attempt also stopped before any source write because vector_length fixture/evidence filenames belonged to the earlier mathematical length task. Those files remain unchanged. New vector_sequence_length fixture names are byte-identical aliases of the actual external caller files; diagnostic keys retain the actual executed basenames. The original recorder filename gate remains false. The first installed length attempt failed before caller checking because its expectation map omitted the positive caller entry. Its wheel-byte check passed 2,165 files, but no caller/provider proof was completed; original_installed_expectation_key_gate_passed remains false. A corrected packet adds that empty expectation and checks the exact caller-name set before either profile. Original observer-retention and language-calibration failures remain false in their original evidence; this admission does not rewrite them.

Two first native and two first installed historical links yield 816 native / 838 installed. Newly typed unique functions/methods 0, existing-signature improvements 0, property improvements 0 and discovered unique public owners 0. Cumulative newly typed stays 166 and historical unresolved 499; five new-target installed/zero native stays separate. Full unique SDK-default public denominator remains unknown. All four milestones remain open: unique inventory/aliases/exclusions/configuration bounds; precise per-owner annotations with properties separate; independent native/installed usage; reproducible fresh whole hou+pdg generation/package.

The sole medium priority review supports reuse of retained exact observations over another unrelated licensed run. It established no newly ready owner-producing discovery or demonstrated precision discriminator in its bounded inputs, not global annotation exhaustion. The completed Qt startup snapshot and three-name physical comparison do not establish later initializer/resolver state or graphical public bindings. Those concrete prerequisites and Tractor context remain open; no unchanged repeat follows. A ready discovery discriminator or demonstrated annotation defect outranks subsequent usage fallback.

Completed: 16/16 retained builtin len calls under 2/2 owners; 2/2 actual installed profiles, each 4/4 assertions and 2/2 checker-only rejections; 2,165/2,165 files and 2,168/2,168 RECORD. New native calls/runs 0; new unique typing 0; signatures improved 0; first linked native/installed owners 2 each.

Next: Prepare the separately reviewed four-owner fixed-length return precision task for Vector2, Vector3, Vector4 and Quaternion before another usage-only slice. The SDK headers specify constants 2/3/4/4; direct-method native and installed literal results still require independent proof. Keep the full public denominator unknown and preserve the concrete Qt later-initializer/graphical and Tractor prerequisites without unchanged retries. Full public goal remains open.

### Describe fixed vector component counts precisely

Four existing public methods now return precise component counts: Vector2.__len__ Literal[2], Vector3.__len__ Literal[3], Vector4.__len__ and Quaternion.__len__ Literal[4]. Each previously returned int. This improves four existing signatures, adds zero newly typed unique functions/methods, property annotations or discovered owners, and leaves builtin len statically int.

One licensed child completed in 13.299078108044341 seconds. Four independently bound direct public __len__ calls returned exact builtin int values 2/3/4/4 on four fresh tuple-constructed receivers. Four constructors, eight supporting builtin len reads and 26 component reads are setup/preservation evidence, not additional owner admissions. Source/provider/binding, receiver preservation, scene/context/input/process custody and license endpoint restoration passed; no child remained. One two-core child and 8 GiB available gate were retained. These finite cases do not prove arbitrary subclasses, mutation or full input domains.

The actual unchanged installed baseline reproduced four direct Literal assertion failures at lines 5–8, column 5 and accepted four builtin len int assertions; four wrong Literal[99] assignments were rejected at column 28. This baseline is separate from corrected installed admission. The original native-child syntax and SDK-free diagnostic forecast gates remain false. Neither original native packet executed; the original calibration stdout was not retained. Its separate identical reproduction is labelled reproduction, not the lost original output.

The existing annotation merger changes only four returns in two source files. AST comparison preserves all other contracts and focused reapplication is byte-stable. All 149 preexisting unmatched full-SDK overlay entries remain unresolved; focused success is not whole-generation success or promotion.

One own wheel 6fdd4f77eece1656a626ec54fbc867af31924392937651671021ef678f8a7440 was built and installed offline without dependencies through uv explicit --python in the prepared isolated consumer with system packages disabled. Only hou stub and RECORD differ from the prior wheel. Both actual installed SDK-Qt and default profiles accept four direct Literal assertions and four builtin len int assertions and reject four checker-only wrong literal assignments. Invalid calls never run natively. Actual 26 providers include hrecipes.rtypes; 2,165 source/wheel/installed files and 2,168 RECORD entries match. The preserved 51-caller cohort passes. Source shadow is not installed validation.

Three selected owners already had native and installed usage links. Their prior evidence references are preserved here and refreshed with direct precision proof. Only Quaternion.__len__ gains first links: historical totals 817 native/839 installed, not four new links. Cumulative newly typed stays 166, historical unresolved 499, and five new-target installed/zero native remain separate. Full public unique SDK-default denominator remains unknown.

All four completion milestones remain open: unique public inventory with canonical owners/aliases/exclusions/configuration bounds; precise per-owner annotations with properties separate; independent finite native and installed usage; reproducible fresh whole hou+pdg generation/package. The smallest identified public-discovery pass remains an actual SDK-default graphical hou.qt factory/class/member/alias correspondence after independently admitted provider/GUI initialization. Later qualified initializer/resolver state and compatible graphical runtime remain prerequisites; no unchanged probe is justified. The demonstrated fixed-return defect was prioritized above another usage-only slice, not evidence of discovery exhaustion.

The original deterministic recording check failed after source evidence writes because the raw fingerprint list included the mutable task receipt that the recorder then updated. The immutable original packet and failed gate remain preserved. The corrected record excludes that mutable status receipt from immutable evidence fingerprints; actual native and installed inputs/results are unchanged.

Completed: 4/4 direct native methods; 2/2 actual installed profiles, each 4/4 direct Literal assertions, 4/4 builtin len int support assertions and 4/4 checker-only rejections; 2,165/2165 files and 2,168/2168 RECORD. New typing 0; existing signatures improved 4; first native/installed links 1 each.

Next: Assess the next concrete public-discovery prerequisite or demonstrated annotation defect with the existing sole medium reviewer before selecting further usage-only work; preserve full denominator unknown and GUI/Tractor prerequisites without unchanged probes. Full public goal remains open.

### Check quaternion construction and component reads

Two existing typed owners receive separate finite usage evidence: hou.Quaternion.__init__ and hou.Quaternion.__getitem__. The accepted fixed-length run constructed the actual public class once with tuple (1, 2, 3, 4), then its bounded observer read indices 0..3 before and after the direct length call. One saved construction and eight actual indexed reads are selected by exact JSON pointers, with exact public result type and finite float values 1/2/3/4. Eight reads repeat four indices on one receiver, not eight independent input cases.

Original fixed-length evidence and its four selected direct length calls, four setup constructors, eight supporting len reads and 26 component reads remain immutable. This task retrospectively adjudicates nine previously uncredited supporting operations; no new native call or run occurred. Exact public class, pinned wrapper/provider/source and actual construction/subscript code support public behavior. Constructor/getitem callable metadata and a direct initializer None result were not separately measured. Other constructor overloads, mutation, negative/invalid indices, arbitrary subclass/sequence behavior and full input domains remain unproved.

Both actual installed SDK-Qt and default profiles pass five exact assertions: the finite constructor result is Quaternion and indices 0..3 return float. Both reject two checker-only incompatible string assignments to the constructor and component results. No invalid input runs natively. The complete current cohort has 53 distinct caller keys, including all previous 51. Actual 26 providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match unchanged wheel 6fdd4f77eece1656a626ec54fbc867af31924392937651671021ef678f8a7440. Zero build or installation; source shadow is not installed proof.

The original licensed run passed its one-child/two-core/8 GiB gate, source/input/process custody, owned cleanup and endpoint restoration. These describe the accepted original run, not new resource measurements. Scene/context preservation covers immediate obj children and named PDG contexts only. Original fixed-length syntax, diagnostic forecast and mutable task-fingerprint recording gates remain false in the immutable basis; no replay or retroactive repair of those gates.

Two first historical native and two first installed links yield 819 native / 841 installed. New public-function/method typing, existing-signature improvements, property annotations and discovered unique owners are all zero. Cumulative newly typed remains 166 and historical unresolved 499; five new-target installed/zero native stay separate. Full public unique SDK-default denominator remains unknown and no overall percentage is claimed.

All four milestones remain open: unique public inventory with canonical owners/aliases/exclusions/configuration bounds; precise per-owner annotations with properties separate; independent finite native and installed usage; reproducible fresh whole hou+pdg generation/package. The smallest identified discovery pass remains actual SDK-default graphical hou.qt factory/class/member/alias correspondence. Startup branch/path observations are admitted finite prerequisites; later qualified initializer effects, unqualified resolution and compatible graphical binding remain unproved. No unchanged startup/UI/Tractor replay or redundant inventory follows. The sole medium priority review established no new ready discovery or annotation discriminator in its selected inputs; this is not exhaustion. Reusing retained observations avoids an unrelated native run, and a concrete ready discovery discriminator or annotation defect takes priority over further fallback.

Completed: 1/1 retained public construction and 8/8 indexed reads; 2/2 actual installed profiles, each 5/5 assertions and 2/2 checker-only rejections; 2,165/2,165 files and 2,168/2,168 RECORD. New native calls/runs 0; builds/installs 0; new typing/signature/property/discovery credit 0; first native/installed links 2 each.

Next: Continue the full public goal through the next concrete ready discovery discriminator or demonstrated precision gap, using the existing sole medium reviewer; if neither is ready, select a bounded remaining known-owner usage gap with explicit priority justification. No unchanged UI/Tractor/startup replay. Full public goal remains open.

### Check quaternion arithmetic and component writes

Five already typed Quaternion owners now have finite usage proof: addition, subtraction, scalar multiplication, indexed component write and setTo. New public-function/method typing, existing-signature/property improvements and discovered unique owners are all zero. The reviewed priority decision found no newly ready discovery or demonstrated precision discriminator in its selected inputs; this is not exhaustion of the full public scope.

One licensed two-core child completed in 13.481126685044728 seconds. Five selected calls use fresh (1,2,3,4) receivers: addition/subtraction with (5,6,7,8) return exact Quaternion components (6,8,10,12)/(-4,-4,-4,-4), scalar multiplication by 2.0 returns (2,4,6,8), index 0 write returns exact None and changes only the first component to 9.0, and setTo returns exact None with (5,6,7,8). Arithmetic preserves both operands where present. Seven setup constructors, seventeen supporting length calls and sixty-eight component reads are separately counted without extra owner credit. Actual class-declared wrapper metadata, bound-function identity and provider bytes are retained.

Quaternion-operand multiplication is excluded: the SDK Python wording and UT Hamilton-product implementation do not establish the selected HOM overload behavior without an independent discriminator. Rotation composition, other overloads, arbitrary inputs and full domains remain unproved. No invalid compiled call ran. Scene/context preservation covers immediate obj children and named PDG contexts only; owned numeric values require no scene or native-handle cleanup.

The original synthetic control fixture leaked a selected result fault into unrelated fake owner cases. Its gate remains false and original native packet executed remains false; the actual child did not change. Separate tagged reproduction and 29 corrected SDK-free controls support the local fixture repair, not general recurrence prevention. Original diagnostic forecast and parser gates also remain false: actual special-method codes differ from the initial forecast, and a bracket parser initially captured tuple text. The existing checker full-line parser now reads the exact persisted command/output, without another unchanged mypy forecast. These preparation failures are distinct from the later actual installed results.

Both actual installed SDK-Qt and default profiles pass five exact positive assertions and five checker-only wrong-argument rejections: three operator, one assignment and one arg-type diagnostic. All 55 distinct caller keys include the previous 53. Actual 26 providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match unchanged wheel 6fdd4f77eece1656a626ec54fbc867af31924392937651671021ef678f8a7440. Zero builds, installations or dependencies. Source shadow is not installed validation. Unchanged earlier native evidence is reused.

Five first historical native and five first installed links yield 824 native /846 installed. Cumulative newly typed remains 166 and historical unresolved 499; five new-target installed/zero new-target native remain separate. The full unique public SDK-default denominator remains unknown; no overall completion percentage is claimed.

All four completion milestones remain open: unique public inventory with canonical owners/aliases/exclusions/configuration bounds; precise per-owner annotations with properties separate; independent finite native and installed usage; reproducible fresh whole hou+pdg generation/package. The smallest identified discovery pass remains actual SDK-default graphical hou.qt factory/class/member/alias correspondence. Admitted startup branch/path facts do not prove later initializer/resolver effects or compatible GUI bindings. No unchanged Qt/UI/Tractor replay or redundant census follows; a concrete ready discovery discriminator or annotation defect takes priority over another fallback usage slice.

Completed: native owners 5/5 and selected calls 5/5; actual installed profiles 2/2, each assertions 5/5 and checker-only rejections 5/5;2165/2165 bytes and 2,168/2168 RECORD. New typing/signature/property/discovery credit 0.

Next: Assess the next smallest ready public-discovery or annotation-precision discriminator with the sole medium reviewer; retain concrete Qt later-initializer/graphical and Tractor prerequisites. If none is established, select a bounded unvalidated existing-owner task with honest zero typing/discovery credit. Full public goal remains open.

### Record Qt initialization state before package discovery

The one licensed attempt retained new finite dependency context for the full public hou.qt inventory, then failed its optional application-query guard. Its original complete, measurement and prefix gates remain false. The saved result is admitted only as partial prerequisite evidence; it does not meet full native acceptance. No retry was performed.

In 13.62177813402377 seconds, both requested real parent/QtGui import stages returned. Two bounded metadata snapshots completed; both QAction/QActionGroup objects matched their stored QtGui class entries and all five selected actual binding providers matched. The ordinary-list parent package path contained the same single pinned SDK root after parent import and again after QtGui. Scene/context checks, owned cleanup, source/input custody and license endpoint restoration passed, with no remaining child.

A separately labelled source-only comparison of the saved JSON finds identical 26-entry ordered sys.path, three recorded meta-path descriptors, two recorded path-hook descriptors and 26 ordered importer-cache metadata rows. Working directory and the three unqualified stored-module records also match; QtAsyncio, scripts and support are absent at both sample points. Qualified PySide6.support changed from absent to present. Generic capture marks the replaced parent SubModule unresolved; separate base-descriptor provider and package-path checks succeeded. Equal metadata does not prove live object identity, equivalent implementation or effective resolution.

The safe direct QCoreApplication class-binding assertion stopped before descriptor lookup or calling the instance getter. Its rejected value and type were not saved. Application state, a missing/lazy-binding diagnosis and cross-snapshot live machinery identity are therefore unproved. Instance samples and invoked getters are 0/1; cross-snapshot live comparisons are 0/1. The child never created selected_state_comparison; the separately derived JSON comparison must not be mistaken for that missing child result.

The earlier missing-helper and missing-parent-package-path prelaunch gates remain false and both earlier packets were unexecuted. Their original packets and NoGo reviews are preserved. A recording preflight also stopped before any source write because its basis revision field was at the wrong schema location; that original recording gate remains false. The actual revision is read from the retained installed/native input plans. The corrected shared helper/terminal path and bounded stored-path controls passed 34/34 SDK-free cases before the actual attempt. Those controls do not establish compiled optional-getter compatibility or general recurrence prevention.

Existing PR438 native evidence and both actual installed profiles are reused unchanged: 55 caller keys, 26 providers including hrecipes.rtypes, 2,165 matched source/wheel/installed files and 2,168 RECORD entries. Packaged stubs have no source diff from that proof. No new checker, build, installation or dependency occurred. Reused actual installed validation is historical proof, not a new Qt exercise or source-shadow check.

New public-function/method typing, existing-signature/property improvements, discovered owners and native/installed owner-link deltas are all zero. Counts stay 824 native / 846 installed historical links, cumulative newly typed 166 and historical unresolved 499; five installed-only new-target rows remain separate. Full unique SDK-default denominator remains unknown.

All four milestones remain open: canonical public owners/aliases/exclusions/configuration bounds; precise annotations with properties separate; independent finite native and installed usage; reproducible fresh whole hou+pdg generation/package. The next source assessment may target the first later per-yield qualified initializer as a distinct intervention. Current application state, live identities, closures, full cache contents, later resolution, graphical correspondence and Tractor prerequisites remain unresolved. No unchanged runtime or repaired-getter probe follows.

Completed: prefix stages 2/2, metadata snapshots 2/2, selected stored bindings 2/2, actual selected providers 5/5, parent-path samples 2/2 and SDK-free controls 34/34. Current-instance samples 0/1, invoked instance getters 0/1, cross-snapshot live comparisons 0/1 and full native attempts passed 0/1. Two actual installed profiles are reused; new checker/build/install counts are zero. All owner/typing/signature/property deltas are zero.

Next: Assess the primary source and exact import sequence of the first later per-yield qualified initializer as a distinct possible intervention, using the retained parent package root and sampled metadata. Do not rerun this prefix or probe the rejected optional getter. Preserve unknown current application state, cross-snapshot live identities, closures, full cache contents and effective resolver behavior; no further runtime is authorized. Full public goal remains open.

### Check arithmetic on vectors with two or four components

Thirteen already typed Vector2/Vector4 public wrappers now have finite usage proof: add/subtract, scalar multiplication from each side, true division and direct legacy __div__, plus Vector2 negation. New public-function/method typing, existing-signature/property improvements and discovered unique owners are all zero. The bounded primary annotation check established no defect for these finite branches; it is not annotation exhaustion.

One licensed two-core child completed in 13.48919269896578 seconds. Thirteen selected calls use fresh Vector2 (2,-4) or Vector4 (2,-4,6,-8) receivers; add/subtract use independent (1,3) or (1,3,-2,4) operands. Exact expected finite float components were frozen from primary component arithmetic before execution. Scalar multiply by 2.0, reflected multiply, slash division by 2.0 and direct legacy division are distinct exercised wrappers. Every result has the exact public class, all inputs remain unchanged, and Vector2 negation is separately checked. Seventeen setup constructors, forty-seven supporting length reads and 138 component reads earn no extra owner credit. Actual class-declared wrapper metadata, bound function identities and provider bytes are retained.

Matrix multiplication branches, zero division, other numeric protocols, in-place operations, arbitrary inputs and full domains remain unproved. No invalid compiled call ran. Scene/context preservation covers immediate obj children and named PDG contexts only; owned numeric values require no scene/native-handle cleanup. Forty-seven SDK-free controls check dimensions, exact dispatch, faults, operand mutation, partial retention, fatal propagation and fresh-case isolation; they establish no SDK behavior or general recurrence claim.

Both actual installed SDK-Qt and default profiles pass thirteen positive assertions and thirteen checker-only wrong forms: ten operator, two arg-type and one call-arg diagnostic per profile. All 57 distinct caller keys preserve the prior 55. Actual 26 providers include hrecipes.rtypes; all 2,165 source/wheel/installed files and 2,168 RECORD entries match unchanged wheel 6fdd4f77eece1656a626ec54fbc867af31924392937651671021ef678f8a7440. Zero builds, installations or dependencies. Source shadow is not installed validation; earlier unchanged native regressions are reused.

Thirteen first historical native and thirteen first installed links yield 837 native / 859 installed. Cumulative newly typed remains 166 and historical unresolved 499; five new-target installed/zero native remain separate. Full unique SDK-default public denominator remains unknown; no overall completion percentage is claimed.

The preceding reviewed discovery assessment inspected one named Qt3DAnimation compiled entry and grounded five direct import edges. Delegated dependency/type/converter/signature/cleanup initialization remains unbounded, so no full wrapper or owner census runtime was admitted. The compact static assessment remains external, with no serial module snapshots or negative-accounting delivery. Prior PR440 raw native failure and unmeasured application/getter/live identity remain unchanged and separate from this successful arithmetic packet.

All four completion milestones remain open: canonical public inventory/aliases/exclusions/configuration bounds; precise per-owner annotations with properties separate; independent finite actual native/installed usage; fresh reproducible whole hou+pdg generation/package. The smallest identified missing discovery pass remains actual graphical hou.qt factory/class/member/alias correspondence after admitted initialization/provider/GUI prerequisites. No unchanged prefix/getter/UI/Tractor retry follows. A ready concrete annotation defect or owner-producing discovery barrier preempts more usage fallback.

Completed: native owners 13/13 and selected calls 13/13; actual installed profiles 2/2, each assertions 13/13 and checker-only rejections 13/13;2165/2165 bytes and 2,168/2168 RECORD. New typing/signature/property/discovery credit 0.

Next: Assess the next smallest ready public-discovery or annotation-precision discriminator with the sole medium reviewer; retain concrete Qt later-initializer/graphical and Tractor prerequisites. If none is established, select a bounded unvalidated existing-owner task with honest zero typing/discovery credit. Full public goal remains open.

### Check vector and quaternion comparison results

The actual native packet completed measurement but failed its full contract. Only Quaternion.isAlmostEqual passed both equal/default and clearly different/explicit-tolerance cases: 1/5 owners and 2/10 selected calls. Four deprecated almostEqual methods were rejected at binding admission before invocation, so 8/10 cases remain unattempted. Measurement completion and process exit 0 are not native acceptance.

The actual class functions for the four deprecated methods point to hou.py line 123849, while the frozen plan expected their original class-body definitions. Primary source __finishImport replaces these methods with __deprecated warning wrappers, using functools.update_wrapper. The original native gate remains false. No wrong API result or annotation defect was established for the uncalled methods. A reviewed wrapper-provenance repair is the next discriminating prerequisite; no unchanged retry.

The one licensed two-core child ran in 13.621526279952377 seconds. The two successful Quaternion.isAlmostEqual calls returned exact bool True/False, preserved both inputs and used 4 constructors, 8 supporting length reads and 32 component reads. Source/provider/input custody, immediate obj-child and named PDG-context preservation, owned-group cleanup and licensing restoration passed. No child remained. No supporting method earns owner credit.

Both actual installed SDK-Qt and default profiles pass ten bool assertions and ten checker-only arg-type rejections each across all five selected methods. All 59 caller keys preserve the previous 57; 26 actual providers include hrecipes.rtypes. All 2,165 source/wheel/installed files and 2,168 RECORD entries match unchanged wheel 6fdd4f77eece1656a626ec54fbc867af31924392937651671021ef678f8a7440. Zero builds, installations or dependencies. Source shadow is not installed validation; prior unchanged native regressions are reused.

One first historical native link and five first installed links yield 838 native / 864 installed. Cumulative newly typed remains 166 and historical unresolved 499. Five new-target installed/zero native remain separate. New typing, existing-signature/property improvements and discovered unique owners are zero. Full unique SDK-default public denominator remains unknown; no overall completion percentage.

Seventy-six SDK-free controls passed, but did not reproduce real deprecation-wrapper replacement; they do not establish SDK behavior or generalized prevention. Initial packet preparation also failed because an owner count overwrote the owner list; dependent installed preparation then stopped on the absent native plan. Both original gates remain false in the hash-bound archive. The field repair preserved all ten cases, received separate review, and reused the unchanged diagnostic forecast.

No comparison metric, tolerance boundary, sign-equivalent or non-normalized quaternion, NaN/infinity, arbitrary tolerance or invalid compiled-input claim. Retain original Vector2/3/4.isAlmostEqual proof unchanged. Graphical hou.qt discovery remains behind admitted normal initialization/provider/GUI prerequisites; the bounded Qt static trace remains stopped at delegated dependencies and callbacks. Do not replay unchanged Qt prefix/getter/UI/Tractor probes or serial module snapshots.

All four completion milestones remain open: canonical public inventory/aliases/exclusions/configuration bounds; precise annotations with properties separate; independent finite native and installed usage; reproducible fresh whole hou+pdg generation/package. A ready concrete annotation defect or owner-producing discovery barrier preempts usage fallback.

Completed: native owners 1/5 and selected calls 2/10; full native contract 0/1; actual installed profiles 2/2, each assertions 10/10 and checker-only rejections 10/10;2165/2165 bytes and 2,168/2168 RECORD. New typing/signature/property/discovery credit 0.

Next: Review the exact deprecation-wrapper provenance and a changed four-owner/eight-call packet. Reuse the two successful Quaternion.isAlmostEqual calls and all installed proof unchanged; retain the original failed gate. Keep all four full-goal milestones and the unknown denominator visible. Full public goal remains open.

### Check deprecated numeric comparison wrappers

Four deprecated public comparison wrappers now pass eight finite calls: equal operands with default tolerance and clearly distinct operands with explicit tolerance. The actual exposed wrappers returned exact bool True/False and preserved all sixteen independently constructed operands. Wrapper/original code, hou globals, defaults, wrapped-function identity, closure cells and literal replacements matched the pinned primary source before each call. The compiled source was never executed; ordinary warning behavior was retained.

The changed licensed two-core child completed in 13.804528092034161 seconds, using 16 setup constructors, 32 attached snapshots/length reads and 104 component reads. Actual providers, source/input custody, immediate object-child and named PDG-context preservation, owned-group cleanup and endpoint restoration passed. Supporting constructors/readbacks and provenance predicates earn no extra owner credit.

No fresh installed checker, package build or installation was needed. Both prior actual installed profiles remain hash-bound and relevant: 59 additional caller keys plus two baseline keys (61 total), 26 actual providers including hrecipes.rtypes, 2,165 matching source/wheel/consumer files and 2,168 RECORD entries. Relevant input pins and exact current bytes were verified; only the prior reviewed map evidence admission changed. Source-shadow checks are not installed validation.

The original comparison packet remains immutable and failed: 1/5 native owners, 2/10 calls and full native gate false. These eight newly attempted cases complete the other four owners under a separately reviewed changed provenance prerequisite; they do not rewrite the original gate. Prior successful Quaternion.isAlmostEqual calls and Vector2/3/4.isAlmostEqual evidence were reused without replay.

Four first historical native links yield 842 native / 864 installed; installed link delta is zero. Newly typed delta, existing-signature improvements, property improvements and discovered unique owners are all zero. Cumulative newly typed stays 166; historical unresolved stays 499. Five new-target installed/zero-native owners remain separate. The full SDK-default public unique denominator is unknown; no overall completion percentage is asserted.

One hundred three SDK-free controls discriminate finite result, mutation, dispatch, wrapper/code/globals/defaults/closure faults and fatal propagation. The controls use the exact primary compiled wrapper CodeType with synthetic original functions and three closure cells, without executing the SDK module or factory. Two malformed closure controls are Python construction refusals, not exercise-observed rejections. The first changed native packet completed measurement but rejected all eight cases before allocation because its hand-transcribed closure shape omitted warnings; its full gate remains false. This failed run took 14.07763956906274 seconds, in addition to the separately reviewed changed run. The architecture assessment and sole independent revised design PASS are retained. The original control syntax error and two read-only reuse-verifier failures remain false gates in the retained raw artifacts. Corrected controls and reuse verification establish their stated local predicates only, not SDK behavior or generalized prevention.

No tolerance metric/boundary, arbitrary input, quaternion sign-equivalence/non-normalization, NaN/infinity, invalid compiled input or full-domain claim. No change to annotations, generated stubs, callers, checker, wheel or dependencies.

All four full-goal milestones remain open: canonical SDK-default public owners/aliases/exclusions/configuration bounds; precise annotations with properties separate; independent finite native and installed usage; fresh reproducible whole hou+pdg generation/package. The smallest missing owner-producing pass remains actual graphical hou.qt factory/class/member/alias correspondence under admitted normal initialization/provider/GUI prerequisites. The bounded initializer trace stopped at delegated dependencies/callbacks; no unchanged Qt/UI/Tractor retry or serial module snapshots. A ready precise annotation defect or coherent discovery barrier preempts another usage-only fallback.

Completed: native owners 4/4 and calls 8/8; prior actual installed profiles reused 2/2; source/wheel/installed files 2165/2165 and RECORD entries 2168/2168. New typing, signature/property improvements and discovered-owner credit are all zero.

Next: At the next safe checkpoint, reassess a concrete annotation defect or coherent owner-producing public discovery barrier before selecting further usage-only work; retain unknown full denominator and all four milestones. Do not replay unchanged Qt/UI/Tractor or successful native comparisons. Full public goal remains open.

### Validate current hou and PDG typing changes through generation

The current corrections survive their selected generation steps: all 19 changed hou annotation groups and all 10,196 shipped declaration groups match after five cleanup steps from the verified retained pre-overlay artifact. One guarded cleanup child completed in 54.28 seconds, with eight builtin metadata queries, zero target SDK API calls and no constructor probes. Native frontends and unchanged prefix phases were reused.

One source-only PDG frontend pass refreshed all 59 modules together in 28.76 seconds. Exactly five staged/raw files changed; the other 54 raw outputs matched. Two packaging passes in one 13.07-second process produced identical 62-file outputs using the verified retained compiled cleanup artifact. All 4,571 declaration groups and 60 non-import ASTs match shipped contracts. Seven class exports, three relay exports, both private polling results and both private scheduler dependencies survive.

Fourteen previously reviewed typing-support import differences and six unresolved Tractor exports remain unpromoted; both sides of their earlier byte comparisons still match. Hou retains recorded declaration ordering and duplicate/unused import differences. Whole-file promotion and fresh whole hou+pdg generation remain false. The 149 raw-SDK merge diagnostics are phase differences, not 149 demonstrated generation defects.

Shipped stubs, the current wheel and all 2,165 installed files are unchanged. Both prior actual installed profiles are reused with their original limits: 59 additional caller keys plus two baseline keys and 26 providers including hrecipes.rtypes per profile. No new wheel, installation or checker run; the generated candidates were not installed.

Newly typed public functions/methods, existing-signature/property improvements, discovered unique owners and native/installed usage deltas are zero. Cumulative newly typed remains 166; historical links 842 native/864 installed, unresolved historical identities 499, and new-target links five installed/zero native. The full public unique denominator is unknown. Inventory, annotation precision, independent usage and reproducible whole generation remain four open milestones. The stale audit selection checkpoint is reconciled with this result; the prior checkpoint remains historical.

Completed: hou groups 19/19 and cleanup 5/5; PDG sources 59/59, selected modules 60/60 and packaging outputs 2/2; declarations 10,196/10,196 and 4,571/4,571; unchanged distributed files 2,165/2,165. Original failed gates remain failed.

Next: After this current-generation checkpoint, sole-review the next concrete public-discovery or annotation prerequisite before selecting further usage-only work. Keep unresolved Qt initializer/graphical and six Tractor export prerequisites explicit; do not replay unchanged frontends or successful native/installed cases.

### Keep connection indices and names distinct in type checks

Default and false connection reads now expose integer port indices; true reads expose string names. Dynamic booleans retain a sound union of the two homogeneous list types. Four existing public declaration contracts are refined on Node and NetworkDot; these share two SDK function implementations. Newly typed unique owners, properties and public discoveries remain zero.

One reviewed native child passed 16/16 calls across four public spellings in 13.73 seconds on an owned node/dot chain. Live code/provider/default/global bindings, returned values and native handle identity were checked; cleanup and endpoint restoration passed. No Apex instance, VOP/COP label, subnet or fanout behavior is claimed.

Both actual installed profiles pass with 63 additional caller keys plus two baseline keys: 24 precise-result assertions, four inherited Apex assertions, four read-only Sequence assignments and 12 new checker-only rejections each. All 2,165 source/wheel/consumer files match, with actual providers including hrecipes.rtypes. The unchanged historical Apex fixture retains two expected exact-type assertion differences; broad mutable-list assignment compatibility is not preserved or claimed.

The single own wheel was installed offline without dependencies in the existing isolated uv consumer. Its SHA256 is 9dea0c48ff8445adfb071b678d111ca689fb793ceff3b6ac44d40c396cba381a. Only the hou stub changed. Original preparation NoGos and the unexecuted object-identity packet remain recorded; no native retry occurred. SDK-free observer controls pass 23/23.

Only two historical rows concern Apex aliases. They gain installed evidence, while their actual Apex native receiver gap stays open. Historical links are 842 native/866 installed; cumulative newly typed stays 166, unresolved identities 499, and the separate new-target cohort remains five installed/zero native. Full unique denominator is unknown. All four completion milestones remain open; focused generator continuity does not establish fresh whole generation.

Completed: declaration groups 4/4; finite native calls 16/16; installed profiles 2/2; distributed bytes 2,165/2,165; observer controls 23/23. New typing delta 0; existing-signature improvements 4.

Next: Continue sole-reviewed public discovery or concrete annotation prerequisites before another usage-only slice. Full canonical public denominator remains unknown; preserve unresolved graphical initializer/provider and Tractor export boundaries without unchanged native retries.

### Check inherited connection readers on an Apex graph

Two inherited connection readers now have finite proof on actual Apex instances. One owned Float Value chain passed eight calls: default and false return integer port indices; true keyword and positional reads return the literal names value and parm. Native node equality/session IDs, public source/code/provider bindings, exact one-edge metadata and cleanup passed. Two first historical native links yield 844 native/866 installed. Newly typed unique functions/methods, existing-signature/property improvements and discovered owners remain zero; cumulative newly typed stays 166.

The root and two children were tracked immediately, destroyed in reverse ownership order and all three known session IDs no longer resolved. Immediate obj children and named PDG contexts were preserved; this does not prove global Apex graph preservation or internal storage release. No cook/evaluation, UI, fanout, variadic or arbitrary graph claim. One two-core native child used the existing licensed owned-process and memory/deadline gates.

Both prior actual installed profiles are reused after 75 input pins, 2,165 source/wheel/consumer files and 2,168 wheel RECORD entries matched. No checker/build/install repeated; prior providers including hrecipes.rtypes and all 65 caller keys remain under their original actual reports. No new installed links. 61 SDK-free lifecycle/binding/setup controls pass; two syntax-only preparation failures remain preserved and are not native attempts.

Completed: actual Apex owners 2/2; finite calls 8/8; known owned IDs absent 3/3; lifecycle controls 61/61; prior actual installed profiles reused 2/2; unchanged files 2,165/2,165. Historical unresolved 499 and separate new-target installed 5/native 0 remain visible. Full unique SDK-default denominator is unknown. Canonical inventory, per-owner annotation precision, independent usage and fresh whole hou+pdg generation/package remain open.

Next: Assess the next concrete public discovery or annotation prerequisite with the sole reviewer; no automatic usage slice or unchanged graphical/Tractor probe. Full unique denominator remains unknown.

### Describe transport socket calls that cannot return

The transport wrapper rejects blocking mode and an unlimited timeout. Literal True for setblocking and None for settimeout now tell the checker that the call cannot return normally. False/zero and dynamic bool/float/optional callers remain accepted. Both methods were already typed: two existing-signature improvements, zero newly typed owners.

One native child passed 6/6 cases with exact None returns or ValueError, unchanged socket state and owned descriptor cleanup; SDK-free controls 25/25. The installed pre-edit baseline reproduced 4 implicit-return errors; the corrected own wheel passes both actual installed profiles 2/2, four control-flow functions, eight compatibility assertions and four invalid-call rejections. Actual provider paths, including hrecipes.rtypes, package bytes 2165/2165 and RECORD 2168/2168 pass; preserved regressions retain their explicit expected diagnostics. No source-shadow installed claim.

Historical native links 846, installed links 868; cumulative newly typed 166, unresolved historical 499. New-target installed 5/native 0 stays separate. Full unique public denominator remains unknown. Canonical discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones.

Next: Continue sole-reviewer selection of the next specific public discovery or annotation gap. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Require checks before using transport socket addresses

The transport socket wrapper accepts socket-like inputs without restricting their address family. Actual Unix socket getters return strings, which contradicted the old IP-tuple-only result types. Both getters now return object, so callers must check the value before using its shape. The shared IP alias and other methods remain unchanged. Two existing signature corrections; zero newly typed owners.

One native child passed 6/6 fresh/cached reads: four Unix empty strings and two IPv4 tuples. All three owned sockets remained valid and independently closed; SDK-free controls passed 32/32. The actual installed pre-edit baseline reproduced two result-type mismatches. Both corrected actual installed profiles pass 2/2, with two object-boundary assertions, four narrowed-usage assertions and two rejected unchecked result uses. All preserved callers, 26 providers including hrecipes.rtypes, stub bytes 2165/2165 and RECORD 2168/2168 pass.

Historical native links 848, installed links 870; cumulative newly typed 166, unresolved historical 499. New-target installed 5/native 0 stays separate. Full unique public denominator remains unknown. Canonical discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones.

Next: Continue sole-reviewer selection of the next specific public discovery or annotation gap. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Accept documented buffers in geometry attribute setters

Six existing point, primitive and vertex float/integer setters accepted only bytes in their annotations despite documented buffer and text support. Their values parameter now accepts Buffer | str; existing names, numeric enum/defaults and None results remain unchanged. Six signature improvements; zero newly typed owners.

The actual installed baseline rejected 18 array/memoryview/text callers and accepted 6 bytes callers. One native child passed 24/24 calls on owned scalar attributes, with unchanged input bytes, exact readback, six view releases and geometry clearing 7/7. SDK-free controls 27/27 cover late failures and bounded observation. Both corrected installed profiles pass 2/2 with 24 positive assertions, 12 misuse rejections, all preserved callers, 26 actual providers including hrecipes.rtypes, source/wheel/consumer bytes 2165/2165 and RECORD 2168/2168. Buffer cannot express runtime contiguity, size, format or geometry writability.

Historical native links 854, installed 876; cumulative newly typed 166, unresolved historical 499. New-target installed 5/native 0 stays separate. Full unique public denominator remains unknown. Canonical discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones.

Smallest owner-producing discovery: normal public hou.qt class/member dictionaries, MRO and aliases without widgets. It needs a supported changed bootstrap or compatible graphical device; bounded inspection has not established either. The callable-variable index lead resolves one already typed correspondence and was deferred by the sole reviewer because of historical provenance cost; its 88-artifact potential incoming-hash surface is an upper bound, not an edit estimate. This batch fixes concrete annotation defects rather than automatically selecting more usage-only work.

Next: Continue sole-reviewer selection of the next specific public discovery or annotation gap. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Accept buffer inputs when setting volume voxels

The two public Volume setters now accept Buffer | str for values, matching documented arrays and native text conversion. Slice plane/index and None results are preserved. Two existing signature improvements; zero newly typed owners.

The actual installed baseline rejected six documented buffer/text forms and accepted two bytes forms. One native child passed 8/8 calls on owned one-voxel scalar volumes: every result was None, readback was the expected float 1.25, and input bytes were preserved. Both memoryviews released and geometry cleared, 3/3 cleanup attempts. New setup/dispatch/terminal controls passed 19/19; the unchanged 27 retention controls were reused. Both actual installed profiles pass 2/2 with eight positive assertions, six misuse rejections, all preserved expectations, 26 providers including hrecipes.rtypes, stub bytes 2165/2165 and RECORD 2168/2168. Other axes, dimensions, integer/multichannel formats and arbitrary buffers remain unproved.

Historical links are 856 native and 878 installed; cumulative newly typed stays 166 and historical unresolved stays 499. Separate new-target installed 5/native 0 remains unchanged. Full unique public denominator is unknown. Canonical owner discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones. The smallest owner-producing discovery pass remains normal public hou.qt class/member/MRO/alias inventory, pending a supported changed bootstrap or compatible device. This concrete annotation mismatch took priority over automatic usage-only work.

Next: Continue sole-reviewer selection of the next specific public discovery or annotation gap. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Match the public image-layer buffer setter arguments

The public ImageLayer setter now accepts values alone or values with storage type and channel count. Its previous length argument belonged to the opaque C++ call, while the public wrappers derive length internally. Values accept Buffer | str; None results and positional arguments remain. One existing-signature improvement; zero newly typed owners or discoveries.

The actual installed baseline rejected all eight selected valid forms with 18 diagnostics. One native child passed 8/8 calls on owned one-pixel Float32 single-channel layers, with exact None/1.25 readbacks and unchanged input bytes. The 16 owned original/frozen layers closed and two memoryviews released, 18/18 cleanup. SDK-free controls 43/43 cover bounded setup and raw byte readbacks and independent ordinary/fatal paths; unchanged 27 retention controls reused. Native log records an OpenCL device selection warning and built-in CPU fallback; internal initialization and allocation remain outside the claim. Both actual installed profiles pass 2/2 with 8 positive assertions, 6 misuse rejections, all preserved callers, 26 providers including hrecipes.rtypes, stub bytes 2165/2165 and RECORD 2168/2168. Other dimensions/storage/channels/buffer layouts remain unproved.

Historical links are 857 native and 879 installed; cumulative newly typed stays 166 and historical unresolved stays 499. Separate new-target installed 5/native 0 is unchanged; full unique public denominator unknown. Canonical public owner discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open. Normal public hou.qt class/member/MRO/alias correspondence still needs a supported changed bootstrap or compatible device. The finite header-family pass yields 13 already mapped names and zero owner discoveries; it selected a concrete annotation mismatch over automatic usage-only work.

Next: Continue sole-reviewer selection of the next specific public discovery or annotation gap. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Accept buffers when preloading geometry edits

GeometryDelta.setPointPositionsFromString now accepts Buffer | str in its existing positions argument. The optional positional numeric storage argument and None result remain. This corrects one existing signature; newly typed owners and public discoveries stay zero.

The installed baseline accepted two bytes calls but rejected six supported nonbytes calls alongside six misuse controls. One native child passed 8/8 calls through actual owned one-point Edit SOP deltas with default and explicit Float32. Bytes, array, memoryview and UTF-8/surrogateescape text produced cooked positions [1.25, 2.5, 3.75] and None results, preserving input payload and original stashed/detached positions. Four independent cleanup attempts completed: two view releases, owned container destruction and detached geometry clear. Native log is empty. SDK-free controls pass 16/16; prior unchanged retention controls 27/27 are reused. Both actual installed profiles pass 2/2 with 8 positive assertions, 6 misuse rejections, all preserved callers, 26 providers including hrecipes.rtypes, stub bytes 2165/2165 and RECORD 2168/2168. Other point counts, storage, edit operations and buffer layouts remain unproved.

Historical links are 858 native and 880 installed; cumulative newly typed stays 166 and historical unresolved stays 499. Separate new-target installed 5/native 0 is unchanged; full unique public denominator unknown. Canonical public owner discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open. Normal public hou.qt class/member/MRO/alias correspondence still needs a supported changed bootstrap or compatible device. The bounded header-family pass exposes already mapped names, with zero discovery credit; this concrete annotation defect outranked automatic usage-only work.

Next: Review the documented DetachedAttrib numeric creation/CopVerb fixture lead with the sole reviewer before selecting the next concrete annotation correction. Smallest owner discovery is normal public hou.qt class/member/MRO/alias correspondence; it needs an evidenced supported changed bootstrap or compatible graphical device. No unchanged UI/prefix/Tractor retry or automatic usage-only priority.

### Accept text when restoring detached numeric attribute values

DetachedAttrib.setFromRawDetachedAttrib now accepts Buffer | str in its existing values argument. The None result remains. This corrects one existing signature; newly typed owners and discoveries stay zero.

The installed baseline accepted bytes, array and memoryview but rejected the supported text call alongside four misuse controls. One metadata-only native probe established the public Attribute verb configuration. A separate target child passed 4/4 calls on fresh frozen Float32 scalar attributes: bytes, array, memoryview and UTF-8/surrogateescape text returned None and read back 2.5, preserving the input bytes and original zero value. Actual minNumInputs() = 1 is retained although the one empty-input producer execution succeeded. Two distinct alias wrappers and four frozen copies closed once, plus one view released 7/7. SDK-free metadata and target controls each pass 23/23. The 148-byte native log reports OpenCL CPU fallback; actual source onCPU=false/onGPU=true and clone onCPU=true/onGPU=true flags are retained at their measurement times. No GPU-free behavior is claimed. Both actual installed profiles pass 2/2 with 4 positive assertions, 4 misuse rejections, all preserved callers, 26 providers including hrecipes.rtypes, source/wheel/consumer bytes 2165/2165 and RECORD 2168/2168. Other storage, lengths and buffer layouts remain unproved.

Historical links are 859 native and 881 installed; cumulative newly typed stays 166 and unresolved historical stays 499. Separate new-target installed 5/native 0 remains; full unique public denominator unknown. Canonical public owner discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones. This concrete existing annotation defect outranked automatic usage-only work. Normal public hou.qt class/member/MRO/alias correspondence remains the smallest owner-producing pass; bounded inspection has established no supported changed bootstrap or compatible device.

Next: Prepare the sole-reviewed NanoVDB annotation lead through existing bounded metadata helpers: exact SOP VDB bounds and Geometry to Layer::2.0 signatures, output/primitive indexing and input requirements, stopping before configuration or execution. Densify=false alone does not bound memory; dimensions/extents, grid count and storage need explicit limits. Publication and native launch remain separate exact reviews. Normal public hou.qt owner discovery still needs a supported changed bootstrap or compatible device. No unchanged native/UI retries or automatic usage-only priority.

### Accept buffers when restoring serialized sparse volumes

NanoVDB.setFromRawNanoVDB now accepts Buffer | str in its existing values argument. The None result remains. This corrects one existing signature; newly typed owners and discoveries stay zero.

The installed baseline accepted bytes but rejected array, memoryview and text alongside four misuse controls. One metadata-only native child established the two public verb configurations. Three target preparation failures remain: unsupported nested Vector4 observation before configuration, rejected string menu request before producer execution, and unexpected output aliases after both producers executed. The fourth target child passed 4/4 setters on fresh frozen empty Float32 fog grids: bytes, array, memoryview and UTF-8/surrogateescape text returned None and read back the same 800-byte serialization. Input bytes, original NanoVDB and SOP grid were preserved. Two distinct aliases, four clones and SOP geometry cleaned once, plus one view released 8/8. SDK-free target controls pass 82/82 and metadata controls 23/23. Actual source and clones were onCPU=true/onGPU=false. Missing unused visualization/vector options and OpenCL CPU fallback remain in the log; no GPU-free behavior is claimed. Both actual installed profiles pass 2/2 with 4 positive assertions, 4 misuse rejections, all preserved callers, 26 providers including hrecipes.rtypes, source/wheel/consumer bytes 2165/2165 and RECORD 2168/2168. Other grids, data, lengths and buffer layouts remain unproved.

Historical links are 860 native and 882 installed; cumulative newly typed stays 166 and unresolved historical stays 499. Separate new-target installed 5/native 0 remains; full unique public denominator unknown. Canonical public owner discovery, annotation precision, independent usage and fresh whole hou+pdg generation remain open milestones. This concrete existing annotation defect outranked automatic usage-only work. Normal public hou.qt class/member/MRO/alias correspondence remains the smallest owner-producing pass; no supported changed bootstrap or compatible device is established.

Next: Assess the existing Cop2Node cooking-plane Buffer annotation lead with the sole reviewer: establish a documented session-owned Python COP callback and deletion/uninstall before any ticket or native execution. Normal public hou.qt owner discovery still needs a supported changed bootstrap or compatible device. No unchanged native/UI retries or automatic usage-only priority.

### Accept buffers when writing compositing pixels

Cop2Node.setPixelsOfCookingPlaneFromString now accepts Buffer | str in its existing values argument. Other arguments, defaults and None results remain. This is one existing-signature improvement and zero newly typed owners or discoveries.

The actual installed baseline accepted bytes and rejected array, memoryview and text, plus four misuse controls. Four native preparations stopped before selected calls: source enrichment binding, actual receiver parent category, raw-versus-rendered section hash references and the installed-type requirement for parameter edits. The fifth child passed 4/4 selected payloads in the actual Python COP cook callback. Four fresh receivers independently verified one-component 1x1 Float32 alpha zero, then alpha 2.5 and separate C-plane zero. None results, unchanged inputs, one memoryview release and seven cleanup actions passed; original sample, scene, contexts and library state were preserved. SDK-free outer controls pass 114/114 and rendered callback controls 54/54; these read pinned SDK source but import no SDK and do not substitute for runtime proof. Both actual installed profiles pass 2/2 with four positive assertions, four misuse rejections, preserved callers, 26 actual providers including hrecipes.rtypes, source/wheel/consumer bytes 2165/2165 and RECORD 2168/2168. Other planes, dimensions, depths, lengths and buffer layouts remain unproved.

Historical evidence links are 861 native and 883 installed; cumulative newly typed stays 166 and unresolved historical stays 499. Separate new-target installed 5/native 0 remains; full unique public denominator unknown. Canonical public owner discovery, annotation precision, independent finite usage and fresh whole hou+pdg generation remain open milestones. This reproduced annotation defect outranked automatic usage-only work. Normal public hou.qt stored class/member/MRO/alias inventory remains the smallest identified owner-producing discovery pass; supported changed startup or a compatible graphical device is not established.

Next: Reassess remaining concrete annotation defects and a supported owner-producing public discovery route with the sole medium reviewer before another usage-only slice. Normal public hou.qt stored class/member/MRO/alias inventory still requires a supported changed bootstrap or compatible graphical device. No unchanged native/UI retries; full public owner denominator and fresh whole generation remain open.

### Accept the vertical flip option when saving images

The existing saveImageDataToFile annotation now accepts the optional fifth flip_vertical bool, preserving input types, None result and the inherited generated positional-only convention. One existing-signature improvement; zero newly typed owners or discoveries.

The installed baseline accepted two default calls and rejected four valid explicit flip calls. Final native evidence passes six float/bytes default/false/true writes with exact RGBA endpoint rows, explicit Int8 eight-byte 1x2 readback, None and input preservation. Six files and their directory were removed 7/7. Two failed children remain preserved: the first stopped at an enum guard before files/calls; the second reached one default write and rejected assumed loader row order. The final test uses a precommitted black/white default pipeline readback and requires false equality and true row reversal; it makes no physical file scanline claim. SDK-free controls pass 35/35. Both actual installed profiles pass 2/2: six positive assertions, three misuse rejections, preserved regressions, 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer stub files and 2168 RECORD entries. Other dimensions, formats, depths, payloads and keyword calls remain unproved.

Historical links are 862 native/884 installed, cumulative newly typed 166 and unresolved historical 499 remain separate. New-target installed 5/native 0 remains separate; full public unique denominator unknown. Canonical discovery, annotation precision, independent finite usage and fresh whole hou+pdg generation remain open milestones. The demonstrated missing argument outranked automatic usage-only slicing. Smallest identified owner-producing discovery remains normal public hou.qt stored class/member/MRO/alias inventory; supported changed bootstrap or compatible device is not established.

Next: Reassess remaining concrete annotation defects and a supported owner-producing discovery route with the sole medium reviewer before another usage-only slice. Full public unique denominator remains unknown; no unchanged UI/native retry. Continue safe in-scope work autonomously.

### Accept the prototype baking option in crowd procedurals

The existing crowd procedural signature now includes the required bake_prototype_agents bool between optimize_identical_poses and bake_all_agents, preserving other argument types, keyword support and None result. One existing-signature improvement; zero newly typed owners or discoveries.

The actual installed baseline rejected all four valid complete forms and falsely accepted omission of the required option. Native proof passes 4/4 positional/keyword false/true calls on owned in-memory stages with Camera prims and explicitly empty selections, preserving complete authored layers and edit targets. Eight anonymous layers were released 8/8. The first native attempt failed before selected calls at an incorrect tuple guard; its empty-list observation matches the existing stub and is retained with cleanup. SDK-free controls pass 69/69, including actual snapshot export failures and strict JSON retention. Both actual installed profiles pass 2/2 with four accepted assertions, three exact misuse errors, preserved regressions, 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Empty-selection acceptance does not prove deformation, prototypes or materials; existing opaque USD stage typing is unchanged.

Historical links are 863 native/885 installed. Cumulative newly typed 166 and unresolved historical 499 remain separate; the latter is not an annotation-gap count. New-target installed 5/native 0 remains separate and the full public unique denominator is unknown. Reviewed source discovery accounts for 24 documented TreeView methods (23 direct correspondences and 1 inherited compatible typed contract/prior finite compiled behavior); all 23 original annotation audit rows now pass the existing presence check. These do not complete canonical discovery or precision. Annotation precision, independent finite usage and fresh whole hou+pdg generation also remain open.

Resume under ADR0001 standing autonomous scope and generated-own-wheel offline/no-dependency uv authority; historical approvals remain evidence. No new batch decision, third-party dependency or merge is authorized by a checkpoint. Next: Continue the full public hou+pdg goal autonomously under ADR0001 standing authority; no new batch approval or merge. Assess the parent scout main-thread forwarding lead next with a cheap actual installed nonliteral bool and reserved work_item baseline, preserving literal/ParamSpec precision and reusing unchanged retained native evidence if applicable. Keep dirty-handler dispatch as a separate candidate. Full public unique denominator and all four completion milestones remain open; no unchanged UI/native retry.

### Accept changing wait flags when forwarding main-thread callbacks

The scheduler now accepts a bool variable with explicit work_item=None or an owned work item. The added overload preserves the callback result union; both literal routes and all three ParamSpec routes remain unchanged. One existing-signature improvement, zero newly typed owners, discoveries or added usage links.

The actual installed baseline rejected both valid variable-wait calls. Corrected source checks and both actual installed profiles pass seven assertions while preserving the earlier five assertions and three misuse diagnostics. Actual providers, exports, regressions, 2165 source/wheel/consumer files and 2168 RECORD entries pass. The unchanged wrapper and exercise support reuse of the four prior native bool/work-item cases; no Hython run or duplicate native credit. Reserved-keyword forwarding still cannot verify arbitrary callback argument shape. Worker-thread queues, cancellation, exceptions and concurrency remain unproved.

Historical links stay 863 native/885 installed, cumulative newly typed 166, historical unresolved 499 and new-target installed 5/native 0. The full public unique denominator is unknown; canonical discovery, annotation precision, independent finite usage and fresh whole hou+pdg generation/package remain open.

Resume: Read the queued parent argument scout at this completed-task boundary, retaining held UI prerequisites; assess dirty-handler callback dispatch readiness from existing source owners before narrowing its Python arguments or result. Continue the full public hou+pdg goal autonomously under ADR0001 and managed own-wheel offline/no-deps authority. No unchanged UI/native retry, new third-party package or merge.

### Check arguments delivered to PDG dirty callbacks

Dirty callback typing now distinguishes per-item WorkItem arguments from global None, with list[File] inputs and unchanged object callback results. Four overloads preserve default/false, positional true, keyword true and changing bool calls. One existing-signature improvement; zero newly typed owners or discoveries.

One isolated native run passes 2/2 owned no-cook operations, 4/4 mode cases and 6/6 notifications. Per-item nonempty lists contain private File objects; both global lists were empty, so their element type is source-supported rather than nonempty native proof. Registered files were deleted and the unregistered control preserved, with 3/3 releases and scene/context/library/builtin-registry/endpoint preservation. UUID definitions and filtered handlers persist until normal child disposal. No cooks, jobs, services or callback server were used.

The actual old installation falsely accepted two invalid callback arities. Both corrected actual installed profiles pass 12 assertions and 6 exact misuse rejections, all preserved callers, 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. The source-shadow check is separate; its initial diagnostic-code/column expectation error is retained and corrected from completed output without another run. Global nonempty lists, callback result conversion, concurrency and other filter/handler modes remain unproved.

Historical links are 864 native / 886 installed. Cumulative genuinely newly typed owners remain 166; unresolved historical 499 is not an annotation-gap count. New-target installed 5/native 0 and unknown full public denominator remain separate. Canonical discovery, annotation precision, independent finite usage and fresh whole hou+pdg generation remain open.

Resume: At this safe delivery boundary, rejoin the existing discovery dispositions with the sole medium reviewer: the 153-page PDG documentation census and source/path cohorts are already accounted for. A new owner-producing normal hou.qt pass still needs a supported public-root bootstrap or changed compatible graphical prerequisite; do not repeat source censuses, native/UI probes or recursive initializer scans. Assess whether any concrete prerequisite changed, then select the next named ready precision or finite usage gap with an explicit priority reason. Keep the unknown full public denominator and all four completion milestones visible; continue autonomously without merge or new third-party dependencies.

### Keep exact types when reading PDG file fields

PDG file indexing now preserves exact types for literal indexes 0/1 (str), 2 (int) and 3 (bool), while general integer indexes keep the existing union. One existing-signature improvement; zero newly typed owners or discoveries.

One isolated native run passes 2/2 metadata cases and 8/8 selected nonnegative index reads, with exact tuple/public-field agreement including false/true ownership. Owned metadata references were released; scene/context/libraries and licensed endpoint preserved. No graph, cook, registration or intended file I/O. Negative indexes, boolean indexes, slices, exceptions and destructor behavior remain unproved.

The old actual installation rejected four fixed-index assertions; its dynamic integer union control passed. Both corrected actual installed profiles pass 5/5 assertions and 5/5 exact misuse rejections, all preserved 90 additional caller keys (92 additional/94 total), 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Source-shadow validation remains separate.

Historical links are 865 native / 887 installed; cumulative newly typed remains 166. The 499 unresolved historical identities are not an annotation-gap count. New-target installed 5/native 0 separate; full public unique denominator unknown. Canonical discovery, precision, independent finite usage and fresh whole hou+pdg generation remain open.

Resume: At this safe delivery boundary, rejoin the existing discovery dispositions with the sole medium reviewer: the 153-page PDG documentation census and source/path cohorts are already accounted for. A new owner-producing normal hou.qt pass still needs a supported public-root bootstrap or changed compatible graphical prerequisite; do not repeat source censuses, native/UI probes or recursive initializer scans. Assess whether any concrete prerequisite changed, then select the next named ready precision or finite usage gap with an explicit priority reason. Keep the unknown full public denominator and all four completion milestones visible; continue autonomously without merge or new third-party dependencies.

### Preserve non-None defaults when reading PDG dictionaries

PDG Dictionary get/pop now preserve non-None defaults in their result types. Omitted, explicit-None and optional defaults remain nullable. Two existing-signature improvements; zero newly typed owners or discoveries.

One native run passes 12/12 selected calls (6/6 per method): existing integer values, missing defaults by identity, get preservation and pop removal. Owned references released; scene/context/libraries and licensed endpoint preserved. No graph/cook/registry/GUI action. Other stored-value families and None insertion were not re-enumerated.

The original installed package rejected four non-None checks; six default controls passed. Both corrected installed profiles pass 10/10 positive checks and 6/6 diagnostics across 5/5 misuse statements, all 92/92 prior additional callers (94 additional/96 total), 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Source shadow remains separate; its initial five-diagnostic expectation failed and the unchanged six-diagnostic output was reviewed without rerun.

Historical links are 867 native / 889 installed; cumulative newly typed remains 166. The 499 unresolved historical identities are not an annotation-gap count. New-target installed 5/native 0 remains separate; full public unique denominator unknown. Canonical discovery, precision, independent finite usage and fresh whole hou+pdg generation remain open.

Resume: At this safe boundary, use the sole medium reviewer to assess a named remaining annotation precision or ready discovery/generation prerequisite before another usage-only slice. The packaged PDG census is complete; actual public hou.qt discovery remains held on unchanged supported-root/graphics prerequisites. Preserve PR447 mixed-freshness and unpromoted-generation limits. Continue safe source work autonomously; no unchanged native/UI retry, merge or new third-party installation. Full public unique denominator and all four completion milestones remain open.

### Expose six PDG types in Tractor scheduler type checks

The Tractor scheduler stub now explicitly exposes CookError, attribFlag, scheduleResult, serviceState, tickResult and workItemExecutionType as aliases of their canonical PDG types. Six static export repairs; zero newly typed unique owners, signature improvements or discoveries.

The installed baseline rejected all six aliases; six canonical controls passed. Both corrected installed profiles pass 12/12 alias/canonical assertions and 6/6 incompatible-result rejections, all 94/94 prior additional callers (96 additional/98 total),26 actual providers including prtractor and hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Source shadow is separate from actual installed proof.

The guarded 59-source frontend and two selected packaging passes complete:59/59 fresh raw outputs match retained outputs,62/62 package files reproduce,4571/4571 declaration groups agree with shipped stubs, and all six aliases match generated context exactly once. The compiled frontend/cleanup artifact is reused. Fourteen unrelated typing-support import differences remain unpromoted; whole fresh hou+pdg generation stays open.

Actual Tractor runtime alias admission remains 0/6 held; no SDK body or native process ran. Historical links stay 867 native/889 installed, cumulative newly typed 166 and unresolved historical 499 (not an annotation-gap count). New-target installed 5 / native 0 remains separate. Full public unique denominator is unknown; discovery, precision, independent finite usage and whole fresh generation remain open.

Resume: At the next safe boundary assess a named remaining annotation precision or ready discovery/generation prerequisite with the sole medium reviewer. Keep full public owner discovery and unique denominator visible; no repeat of completed PDG census, unchanged UI/Tractor/native probe or whole-generation claim. Continue autonomous source work and meaningful managed own-wheel validation above this stack tip.

### Check PDG dictionary views and key iteration

Four already typed public Dictionary owners now have finite native and actual installed caller proof: items, keys, values and key iteration. Zero newly typed owners, signature improvements or public discoveries.

The first native attempt failed its live-view expectation after 4/4 empty collections. That result and its failed full exercise remain preserved. The changed discriminator validates dictionary state before acquiring unconsumed views and after replacement/removal, then compares retained and fresh views. It passes 8/8 public calls, 8/8 bounded collections and 3/3 state snapshots. Retained-view observations in this fixture: items: current state; keys: current state; values: current state. Fresh views and direct iteration match current dictionary state. No general view reuse, invalidation, concurrent mutation or stored-value completeness claim.

Both actual installed profiles pass 8/8 exact result assertions and 4/4 incompatible-result rejections, all 96/96 prior additional callers (98 additional/100 total), 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Existing reviewed wheel reused; no build, installation, source shadow or fresh generation in this task.

Two sequential bounded native children preserve source custody, scene/contexts/libraries and license endpoint; no child remains. Reference release is checked without claiming separate destruction proof. Historical links are 871 native / 893 installed, cumulative newly typed remains 166 and unresolved historical identities remain 499 (not an annotation-gap count). New-target installed 5/native 0 stays separate; full public unique denominator is unknown. Discovery, precision, independent finite usage and fresh whole generation remain open.

Resume: At the next safe boundary assess a named ready annotation precision or discovery/generation prerequisite with the sole medium reviewer before another usage-only slice. Completed PDG census and current source-generation context remain accounted for; held public hou.qt/color-editor and Tractor runtime prerequisites remain unchanged. Keep full public denominator and all four milestones visible. Continue safe autonomous work above this draft stack; no merge or new third-party dependency.

### Check which mappings PDG dictionaries accept

PDG Dictionary construction and fromDictionary now reject arbitrary mappings in type checks, matching the observed concrete Python dict boundary. A bounded value TypeVar preserves pretyped dict inputs; a private empty TypedDict arm preserves skip_invalid=True TypedDict callers. Two existing-signature improvements; zero newly typed owners or discoveries.

One owned native run classifies 16/16 calls: 8/8 built-in dict/subclass successes and 8/8 UserDict/MappingProxyType TypeErrors across skip_invalid False/True. Caller and peer preserved; four refused fromDictionary receivers preserved. Scene, contexts, libraries, source custody and licensed endpoint preserved. Reference release is not destructor proof. No graph/cook/UI/registration action.

The old installed annotations accepted all eight invalid broader-mapping calls. Both corrected actual installed profiles reject 8/8, preserve 20/20 accepted argument calls and 8/8 prior rejected inputs, all 98/98 prior caller files (101 additional/103 total), 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. These are argument-domain checks with zero result-type assertions. Source shadow is separate; 10/10 new inference controls also matched old installed acceptance.

Default TypedDict and key-subtype exclusions remain unchanged; nested mapping aliases and other Dictionary methods were not corrected here. TypedDict/inference compatibility is static evidence rather than fresh native proof. The focused merger is byte-stable, without a whole fresh generation claim. Historical links are 873 native/895 installed; cumulative newly typed 166, unresolved historical 499 (not an annotation-gap count), new-target installed 5/native 0 separate. Full public denominator unknown; discovery, precision, independent usage and fresh whole generation remain open.

Resume: At this safe boundary assess a named ready annotation precision or discovery/generation prerequisite with the sole medium reviewer before another usage-only slice. Completed PDG census/source cohorts stay accounted for. Public hou.qt/color-editor and Tractor runtime prerequisites remain held; no unchanged native/UI probe. Full unique denominator and fresh whole hou+pdg generation remain open. Continue autonomously above the current draft tip; no merge or new third-party dependency.

### Check mappings passed to PDG dictionary setters

Four existing PDG Dictionary methods now require concrete Python dictionaries in six scalar and array input branches. All 24 overloads remain. The change preserves pretyped dictionaries, mixed literals and the other scalar and native Dictionary alternatives. Four existing-signature improvements; zero newly typed owners or discoveries.

The changed native check classified 24/24 calls: 12 concrete dict/subclass successes and 12 broader-mapping exceptions. Scalar set and direct __setitem__ UserDict calls raised KeyError(0); the other ten refusals raised TypeError. All measured receiver, caller, peer, scene, context, library, source and endpoint checks passed. Direct __setitem__ calls do not prove bracket-syntax usage. The first attempt failed after three attempted calls and two classified controls; its raw evidence remains intact.

Both actual installed profiles reject 12/12 new broader-mapping calls, preserve 42/42 accepted argument calls and 24/24 prior exclusions, and pass all 101 prior additional callers (104 additional, 106 total). They verify 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. These argument checks contain zero result-type assertions. Source-shadow checks are separate. The old installed TypedDict baseline rejected all 24 cases; the incorrect prediction of six acceptances is retained as a failed raw harness report with a separate adjudication.

Nested mapping aliases, AttributeOwner and the global generator helper remain unchanged. TypedDict and key-literal exclusions remain known static limits; inference compatibility is not fresh native proof. The focused overlay merge is byte-stable. Historical links are 877 native / 899 installed; cumulative newly typed 166, unresolved historical identities 499 (not an annotation-gap count), new-target installed 5 / native 0 separate. The full public denominator is unknown. Public discovery, annotation precision, independent usage and fresh whole generation remain open.

Resume: At this safe boundary assess a named ready annotation precision or discovery/generation prerequisite with the sole medium reviewer before another usage-only slice. Completed PDG census/source cohorts stay accounted for. Public hou.qt/color-editor and Tractor runtime prerequisites remain held; no unchanged native/UI probe. Full unique denominator and fresh whole hou+pdg generation remain open. Continue autonomously above the current draft tip; no merge or new third-party dependency.

### Check nested mappings passed to PDG dictionaries

The current annotation accepts nested mappings that PDG refuses. The 16/16 native classifications comprise eight concrete dict/subclass successes and eight broader-mapping exceptions (two KeyError(0), six TypeError). All four refused fromDictionary calls cleared the receiver. Caller, peer and cleanup checks passed; these exceptions were not atomic.

The unchanged actual installed wheel accepts all 16 original calls. It also accepts 24/24 additional concrete compatibility calls; these extra shapes and skip_invalid=True have static evidence only. A source-shadow candidate rejected all eight broader calls but lost 20/32 previously accepted concrete calls, so it was discarded without source adoption or installation. The recursive precision defect remains open.

Zero newly typed owners, existing-signature improvements, discoveries or first evidence links. Counts remain 877 native / 899 installed, cumulative newly typed 166, unresolved historical identities 499; new-target installed 5 / native 0 separate. No build or installation was needed. Prior PR489 provider, byte/export and regression checks are reused for unchanged inputs. The full public unique denominator is unknown; public inventory, annotation precision, independent usage and fresh whole generation remain open.

Resume: Keep issue490 open for a compatibility-preserving recursive input correction. Assess and measure the smallest remaining recursive consumer boundary with the sole medium reviewer, then revisit a shared annotation design. Continue safe full public hou+pdg work autonomously; held UI prerequisites remain unchanged.

### Check nested inputs to PDG dictionary setters

The installed annotations accept nested mapping inputs that the six measured Dictionary setter branches refuse. One native run classified 24/24 calls: twelve concrete dict/subclass successes with exact stored meaning, six UserDict KeyError(0) exceptions and six proxy TypeError exceptions. All twelve refused receivers retained their prior contents; caller, peer and cleanup checks passed. Direct __setitem__ calls do not establish bracket-syntax usage.

The unchanged actual installed wheel accepts all 24 calls, including the twelve refused natively. This recursive precision defect remains open. The prior simple recursive narrowing lost 20/32 valid constructor calls and stays rejected; no alias change, new build or installation occurred. Prior PR489 provider, byte/export and regression proof is reused for unchanged inputs. Inner mapping arrays, deeper inputs and AttributeOwner behavior are outside this native packet.

Zero newly typed owners, existing-signature improvements, discoveries or first evidence links. Counts remain 877 native / 899 installed, cumulative newly typed 166, unresolved historical identities 499; new-target installed 5 / native 0 separate. The full public unique denominator remains unknown, and all four completion milestones remain open.

Resume: Assess the separate top-level AttributeOwner.setDictAttrib input contract with the sole medium reviewer. Keep issue490 recursive precision open with the measured concrete-dict invariance limit; do not add artificial protocols or finite-depth overloads to exclude examples. Continue the full public hou+pdg goal autonomously; held UI prerequisites unchanged.

### Check mappings passed to PDG dictionary attributes

One existing PDG AttributeOwner.setDictAttrib signature now separates scalar and array native Dictionary alternatives from concrete Python dictionary alternatives. Four overloads preserve the parameter names, defaults and measured inference compatibility. One existing-signature improvement; zero newly typed owners or public discoveries.

Native evidence classifies 10/10 calls: six concrete/subclass/native successes and four broader-mapping refusals. Scalar UserDict raises KeyError(0); the other three refusals raise TypeError. All four refused receivers and measured caller, peer, scene, context, library, source and endpoint state checks are preserved. No fresh native run was needed for installed validation.

Both actual installed profiles retain 18/18 current valid arguments, reject 4/4 broader calls, preserve all 104 previously registered additional callers and three earlier nested fixtures with 64 accepted argument calls (109 additional, 111 total keys). They verify 26 actual providers including hrecipes.rtypes, 2165 source/wheel/consumer files and 2168 RECORD entries. Current argument fixtures contain zero result-type assertions. The rejected first source-shadow candidate lost two valid controls; the adopted separated-overload candidate loses none. Both reports remain evidence.

Recursive mapping precision remains open. Static compatibility does not prove unmeasured native inputs; the focused merge does not prove fresh whole generation. Historical links are 878 native / 900 installed; cumulative newly typed 166 and unresolved historical identities 499. The full public denominator is unknown. New-target installed 5 / native 0 remain separate. All four full-goal milestones remain open.

Resume: At this safe boundary assess a named ready annotation precision or discovery/generation prerequisite with the sole medium reviewer before another usage-only slice. Completed PDG census and source cohorts stay accounted for. Supported UI/public hou.qt and Tractor runtime prerequisites remain held; no unchanged native/UI probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or third-party dependency.

### Preserve fixed component counts in matrix and vector state results

Six existing Matrix2/3/4 and Vector2/3/4 state getter returns now preserve their fixed float-tuple dimensions: 4/9/16 and 2/3/4. Six existing-signature improvements; zero newly typed owners, discoveries or usage links. Setters and all unrelated declarations remain unchanged.

Retained native records observe six initialized getter states. New exact native implementation evidence shows matrix state helpers call their fixed-size tuple getters, while vector helpers allocate and copy exactly 2/3/4 doubles. The newly pinned current library hash is separate from the older native records. No new Hython process, pickle loading or reconstruction proof is claimed.

Both actual installed profiles remove six original precision failures, pass six exact-type assertions and six variadic-compatible assignments, and reject twelve dimension/element mismatches. All 109 prior registered expectations remain unchanged. Three additions produce 112 additional/114 total keys; the retained historical geometry-state fixture intentionally reports six obsolete broad-type equality failures, with its bytes and other setter/round-trip calls preserved. Twenty-six actual providers include hrecipes.rtypes; 2165 source/wheel/consumer files and 2168 RECORD entries verify.

The first actual installed profile retained twelve assignment exclusions but failed because the expected error columns pointed at the wrong expression. Its report remains intact; corrected expectations required no source change, rebuild, reinstall or native retry. The first off-tree render blocked unintended setter type changes; applying the existing float-sequence generation pass fixed the preparation error. The exact six-return change is byte-stable under the focused merger. No fresh whole-generation claim. Historical links remain 878 native / 900 installed; cumulative newly typed 166 and unresolved historical identities 499. New-target installed 5/native 0 separate; full unique denominator unknown and all four milestones open.

Resume: Assess the next named ready annotation precision or public-discovery/generation prerequisite with the sole medium reviewer before another usage-only slice. Completed census/source cohorts remain accounted for. UI/public hou.qt and Tractor prerequisites held; no unchanged probe. Full public denominator and fresh whole generation remain open. Continue autonomously above this draft tip, without merge or third-party dependency.

### Preserve component counts in image-layer metadata results

Four existing ImageLayer metadata getter returns now preserve their fixed float-tuple dimensions: pixelScale 2, cameraPosition 3, clippingRange 2 and shutter 2. Four existing-signature improvements; zero newly typed owners or discoveries. Setters and unrelated declarations remain unchanged.

Exact native main and exception bodies establish successful component counts. The changed native attempt passed eight target observations and four setup diagnostics; both layers closed and all provider, scene, graph-context, source and endpoint-restoration checks passed. The first attempt remains failed at seven of eight value expectations. Diagnostic readbacks show the initial scale request already yielded (1,1); final reapplication after window setup yielded (2,3). No general window-reset claim. Two native attempts total, one passed and one failed.

Both actual installed profiles remove four original precision failures, pass four exact assertions and four compatible assignments, and reject eight dimension/element mismatches. All 112 prior registered expectations remain unchanged, including six intentional obsolete historical broad state equalities. There are 114 additional/116 total keys, 26 actual providers including hrecipes.rtypes, 2165 matching source/wheel/consumer files and 2168 verified RECORD entries. One combined own-wheel build and offline/no-dependencies uv installation; no source-shadow validation or fresh whole-generation claim.

Four newly linked historical rows per independent measure bring counts to 882 native / 904 installed. Cumulative newly typed stays 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate; full unique denominator unknown and all four milestones remain open.

Resume: Assess the seven separately unproved ImageLayer coordinate-factor getter layouts against ready public-discovery/generation prerequisites with the sole medium reviewer before selecting another usage-only slice. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue autonomously above this draft tip, with no merge or third-party dependency.

### Preserve two-component image-layer coordinate factors

Seven existing ImageLayer coordinate getter returns now preserve float pairs. Seven existing-signature improvements; zero newly typed owners or discoveries. Setters and unrelated declarations remain unchanged.

Exact current main/cold implementations establish successful pair layouts. One native attempt passed 14/14 finite tuple-pair and float-kind observations over two owned layers, with both closes and provider, scene, graph-context, source and endpoint restoration checks passing. Only bufferToPixelScale=(2,3) and textureToBufferScale=(3,2) have independent configured value expectations; other values remain observations. Shared native code does not establish Python alias identity or merge owners.

Both actual installed profiles remove seven original precision failures, pass seven exact assertions and seven compatible assignments, and reject fourteen dimension/element mismatches. All 114 prior registered expectations remain unchanged, including six intentionally obsolete historical broad state equalities. There are 116 additional/118 total keys, 26 actual providers including hrecipes.rtypes, 2165 matching source/wheel/consumer files and 2168 verified RECORD entries. One combined own-wheel build and offline/no-dependencies uv installation. No source-shadow validation or fresh whole-generation claim.

Seven newly linked historical rows per measure bring counts to 889 native / 911 installed. Cumulative newly typed stays 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate. Full unique denominator unknown; all four completion milestones remain open.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Preserve component counts in pixel and performance-event results

Two existing return annotations now preserve component counts: four floats for ImageLayer.bufferIndexV4 and two for PerfMonEvent.stop. Two existing-signature improvements; zero newly typed owners or discoveries. Other declarations remain unchanged.

Exact current main/cold implementations separately establish the successful dimensions. One native attempt passed 3/3 finite results: two independently specified RGBA pixels and one recorded event. Both owned layers closed and the active owned profile was cancelled after the event stopped once. Provider, code/library, recording-state, scene, graph-context, source and endpoint checks passed. No exact elapsed-time, positivity, memory-sign or performance claim.

Both actual installed profiles remove two original precision failures, pass two exact assertions and two broad assignments, and reject four dimension/element mismatches. All 116 prior registered expectations remain unchanged, including six intentionally obsolete broad state equalities. There are 118 additional/120 total caller keys, 26 actual providers including hrecipes.rtypes, 2165 matching source/wheel/consumer files and 2168 verified RECORD entries. One own-wheel build and offline/no-dependencies uv installation. No source-shadow validation or fresh whole-generation claim.

Two newly linked historical rows per measure bring counts to 891 native / 913 installed. Cumulative newly typed stays 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate. Full unique denominator unknown; all four completion milestones remain open.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Preserve three-component volume dimensions and voxel indices

Four already typed returns improve: Volume and VDB resolution and posToIndex preserve integer triples. Four existing-signature improvements, zero newly typed owners or discoveries; parameters, setters and other declarations unchanged.

Complete exact main/cold implementations separately establish successful three-integer layouts in the pinned current library. VDB.resolution SDK prose mentioning Vector3 conflicts with executable implementation and actual native tuple; no alias identity or future-build guarantee.

One native attempt passed six finite results on two owned geometries. Dense volume resolution independently matches configured 2,3,4. Two positions per receiver establish integer-triple shape only, without a numerical transform correctness claim. Sparse receiver is one empty/uniform Float32 fog density grid with active voxels zero; no nonempty sparse behavior claim. Existing first SOP producer only, no COP or NanoVDB. Both geometries cleared and independently empty; provider/code/library, scene/context/source and endpoint checks passed.

Both actual installed profiles remove four original precision failures, accept four exact assertions and four broad assignments, reject eight length/element mismatches. All 118 prior registered expectations preserved, including six intentionally obsolete broad state equalities; 120 additional and 122 total caller keys.

Twenty-six actual providers include hrecipes.rtypes. All 2165 source/wheel/consumer files and 2168 RECORD entries verify. One combined own-wheel build and offline/no-dependencies uv installation in the existing isolated consumer. No source-shadow or third-party dependency approval inferred.

Focused merge reapplication is byte-stable with exactly four return changes. Full public unique denominator and fresh whole hou+pdg generation remain open.

Four newly linked historical rows per independent measure bring counts to 895 native and 917 installed. Cumulative newly typed remains 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate. All four completion milestones remain open; UI/public hou.qt and Tractor prerequisites unchanged.

Completed: four return refinements, native 6/6 finite target observations, independently configured resolution 1/1, actual installed profiles 2/2, four exact assertions and four broad assignments plus eight exclusions per profile; preserved prior expectations 118/118.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Preserve three-component HSV pixel results

One already typed return improves: Cop2Node.getPixelHSVByUV preserves three floats. One existing-signature improvement, zero newly typed owners or discoveries; both inputs, interpolation default, setters and all other declarations unchanged.

Complete exact main/cold implementations separately establish successful three-float layout in the pinned current library. No alias identity or future-build guarantee.

One native attempt passed two finite results on an owned built-in color image. Parameter metadata, bounded one-by-one size configuration and both readbacks passed before cook-causing calls. Actual resolution was one by one and C plane had three components. Default interpolation and explicit False sampled separately. Values are observations, without independent numerical HSV or interpolation-correctness claims. The child and container were independently destroyed; provider/code/library, scene/context/source and endpoint checks passed.

Both actual installed profiles remove the original precision failure, accept one exact assertion and one broad assignment, and reject two length/element mismatches. All 120 prior registered expectations preserved, including six intentionally obsolete broad state equalities; 122 additional and 124 total caller keys.

Twenty-six actual providers include hrecipes.rtypes. All 2165 source/wheel/consumer files and 2168 RECORD entries verify. One own-wheel build and offline/no-dependencies uv installation in the existing isolated consumer. No source-shadow or third-party dependency approval inferred.

Focused merge reapplication is byte-stable with exactly one return change. Full public unique denominator and fresh whole hou+pdg generation remain open.

One newly linked historical row per independent measure brings counts to 896 native and 918 installed. Cumulative newly typed remains 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate. All four completion milestones remain open; UI/public hou.qt and Tractor prerequisites unchanged.

Completed: one return refinement, native 2/2 finite target observations, pre-cook parameter readbacks 2/2, independent owned-node cleanup 2/2, actual installed profiles 2/2, one exact assertion and one broad assignment plus two exclusions per profile; preserved prior expectations 120/120.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Preserve component counts in camera and NanoVDB resolutions

Three already typed returns improve: Camera and CameraPrim resolution preserve two integers, and NanoVDB resolution preserves three. Three existing-signature improvements, zero newly typed owners or discoveries; inputs, defaults, setters and all other declarations unchanged.

Complete exact current implementations separately establish successful fixed integer layouts: Camera main, CameraPrim main/virtual thunk and cold cleanup, and both valid NanoVDB handle routes with throwing invalid-handle cold path. NanoVDB SDK prose mentioning Vector3 conflicts with the executable Python tuple representation. No alias identity or future-build guarantee.

One fresh camera-only native attempt passed four exact integer pairs on owned standalone Camera and in-memory CameraPrim. Two explicitly configured literal pairs per receiver were compared independently. Owned geometry was cleared and empty; actual wrapper/native targets, mapped UT/OPZ libraries, scene/context/source and endpoint checks passed. No renderer, image, scene node, graphical bootstrap or new NanoVDB run.

Retained NanoVDB metadata is reused from the previous admitted buffer delivery: one owned frozen empty Float CPU grid reported integer tuple(0,0,0), exact SDK wrapper/default/native target checks and independent cleanup passed. This does not establish nonempty topology, other storage, GPU or numerical dimension semantics. Current OPZ structural evidence is separate: do not retroactively claim the old native process pinned or mapped OPZ. Preserve its original log, unused-option warnings and CPU OpenCL fallback; no GPU-free execution claim. Its original five-child history, including metadata and failed preparations, remains historical, not new executions in this task.

Both actual installed profiles remove three original precision failures, accept three exact assertions and three broad assignments, and reject six length/element mismatches. All 122 prior registered expectations preserved, including six intentionally obsolete broad state equalities; 124 additional and 126 total caller keys.

Twenty-six actual providers include hrecipes.rtypes. All 2165 source/wheel/consumer files and 2168 RECORD entries verify. One combined own-wheel build and offline/no-dependencies uv installation in the existing isolated consumer. No source-shadow or third-party dependency approval inferred.

Focused merge reapplication is byte-stable with exactly three return changes. Full public unique denominator and fresh whole hou+pdg generation remain open.

Three newly linked historical rows per independent measure bring counts to 899 native and 921 installed. Cumulative newly typed remains 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 5/native 0 separate. All four completion milestones remain open; UI/public hou.qt and Tractor prerequisites unchanged.

Completed: three return refinements, fresh camera native 4/4 configured pairs, reused empty NanoVDB resolution 1/1, no fresh NanoVDB run, actual installed profiles 2/2, three exact assertions and three broad assignments plus six exclusions per profile; preserved prior expectations 122/122.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Accept color editor options in type checks

One existing signature gains its fifth optional options argument, reusing the existing partial color-editor options TypedDict. First four parameters/defaults, callback and None return, helper and all other declarations are unchanged. One existing-signature improvement; zero newly typed owners or public discoveries.

Primary source support is the executable SDK forwarding wrapper and public SWIG keyword header declaration: the fifth std::map argument defaults to an empty map and is forwarded unchanged. Explicit None remains unproved and is not added. Source evidence does not establish graphical behavior.

No Hython, graphical bootstrap, UI call or callback was run. Native argument acceptance, callback dispatch and cleanup remain 0/held under the existing supported graphical lifecycle prerequisite. No native evidence link or acceptance/refusal claim. Reuse prior native evidence unchanged; do not repeat an unchanged UI probe.

The actual installed baseline rejected four options calls and accepted two existing calls. Both candidate profiles accept all six calls: omitted options, existing four positional arguments, keyword empty map, documented boolean option, fifth positional map and typed options variable. Three checker exclusions preserve the existing TypedDict policy for unknown keys/wrong values and unproved None; these are annotation boundaries, not native refusal observations.

All 124 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 126 additional and 128 total caller keys. Twenty-six actual providers include hrecipes.rtypes; all 2165 package source/wheel/consumer files and 2168 RECORD entries match. One reviewed own wheel was installed offline without dependencies in the existing isolated uv consumer; no source-shadow credit.

The existing new-target declaration gains its first actual installed link: six separately installed new-target owners and zero native. Historical rows and links remain 9744 rows, 899 native and 921 installed. Cumulative newly typed remains 166; 499 unresolved historical identities are not 499 annotation defects. Full public denominator and all four completion milestones remain open.

The known already-typed PDG Callable index representation limit remains deferred after sole medium cost review found a 49-path historical-reference migration. No API defect, source edit or new discovery was claimed for that assessment. Held UI/public hou.qt and Tractor prerequisites remain visible.

Completed: one existing argument correction; actual installed profiles 2/2, six positive calls and three annotation exclusions per profile, prior expectations 124/124. Native graphical acceptance/callback/cleanup 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Preserve one-component pixel results

One already typed method improves: Cop2Node.getPixelByUV now preserves a one-float tuple for finite Literal r, g, b and uppercase A component arguments. One existing-signature improvement, zero newly typed owners or discoveries. The str-or-None fallback retains omitted, None, empty and dynamic-string inputs and their variable-length float tuples; interpolation defaults and unrelated declarations remain unchanged.

Complete exact main/cold implementation bodies independently distinguish null or empty component names from matched nonempty names. A matched name selects one float; null and empty names copy all plane components. Unknown names or failed reads throw. Finite literals are a conservative subset; arbitrary strings are not narrowed. No future-build guarantee.

The corrected second native attempt passes seven finite shape/kind results on an owned built-in one-by-one color image: C:r, C:g, C:b and A:A are singleton floats; omitted, None and empty C components return three floats. Both default and explicit interpolation forms occur, without numerical color or interpolation-correctness claims. Pre-cook parameter metadata and exact constant readbacks, actual 1x1 resolution, C:r/g/b and A:A metadata passed. Both owned nodes were independently destroyed; actual wrapper/code/library, scene/image/graph context, source and licensed endpoint checks passed. No unknown-component exception test.

The first native preparation failed before any of the seven target calls at the lowercase alpha-name expectation. Both owned nodes were destroyed and all recorded preservation checks passed. Its complete log, exercise, plan, receipt and result remain separate evidence; two attempts overall, one passing.

Both actual installed profiles remove four precision failures from the corrected uppercase-alpha baseline, accept four named singleton assertions and four broad fallback controls, and reject two dimension/element assignments. All 126 prior registered expectations are unchanged, including six intentionally obsolete broad state equalities; 128 additional and 130 total caller keys.

Twenty-six actual providers include hrecipes.rtypes. All 2165 source/wheel/consumer files and 2168 RECORD entries verify. One own-wheel build and offline/no-dependencies uv installation in the existing isolated consumer. No source-shadow or third-party dependency approval inferred.

Focused merge reapplication is byte-stable with one existing method replaced by two overloads. The full public unique denominator and fresh whole hou+pdg generation remain open.

One first historical link per independent measure brings counts to 900 native and 922 installed. Cumulative newly typed stays 166; 499 unresolved historical identities is not an annotation-gap count. New-target installed 6/native 0 separate. All four completion milestones remain open; native UI color-editor/public hou.qt and Tractor prerequisites unchanged.

Completed: one method precision improvement, native 7/7 shape cases (four singletons/three broad controls), pre-cook readbacks 2/2, owned-node cleanup 2/2, actual installed profiles 2/2, four singleton assertions/four broad controls/two exclusions per profile; preserved 126/126 prior expectations.

Resume: Assess remaining named annotation defects against ready public-discovery and generation prerequisites with the sole medium reviewer. Full denominator and fresh whole generation remain open. Held UI/public hou.qt and Tractor prerequisites unchanged; no unchanged probe. Continue the full public hou+pdg goal autonomously above this draft tip; no merge or new third-party dependency.

### Preserve component counts in viewport camera results

Five existing viewport camera return annotations now preserve component counts: translation and pivot return three floats; clipPlanes, windowOffset and windowSize return two. Parameters, defaults, docstrings, setters and unrelated declarations are unchanged. Five existing-signature improvements; zero newly typed unique owners or public discoveries.

Pinned SDK wrappers describe these dimensions. All five complete main implementation bodies allocate a fixed three-double or two-double vector before either stored-value or live-view branch; both paths preserve the length. All five cold bodies only free and unwind. This is source implementation evidence, not a native getter observation or numerical correctness proof.

No Hython, SDK fixture execution, UI bootstrap, viewport factory or getter was run. Native graphical usage remains 0/held because a supported graphical viewport lifecycle has not been admitted. The public class has no constructor. No injected module, fabricated receiver or private factory was substituted; no unchanged graphical probe or new native link.

The actual installed pre-edit baseline rejected five exact-tuple assertions while accepting five broad tuple assignment controls. Both installed candidate profiles accept all ten positive statements and reject ten wrong-dimension or wrong-element assignments. These exclusions describe annotation policy, not observed native refusal. The checker-only fixtures receive an already typed camera argument and are never executed against the SDK.

The first off-tree renderer stopped before writing a candidate because its expected annotation AST appended methods after stash while its text inserted them before stash. The original renderer and failure receipt are retained. A versioned renderer corrected only the expected insertion order and passed exact five-return AST and byte-stable focused merge checks. No source was adopted from the failed preparation; the baseline was not rerun.

All 128 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 130 additional and 132 total caller keys. Twenty-six actual providers include hrecipes.rtypes; all 2165 source/wheel/consumer package files and 2168 RECORD entries match. One own wheel was installed offline without dependencies in the isolated uv consumer under standing authorization; source shadow checks receive no installed credit.

Five existing historical rows gain their first actual installed links: 900 native and 927 installed historical links. Six separate new-target installed owners and zero native remain unchanged. Cumulative newly typed stays 166; 499 unresolved historical identities are not 499 annotation defects. Full public unique denominator and canonical discovery, per-owner precision, independent native/installed usage and fresh whole hou+pdg generation remain four open milestones.

This concrete annotation correction outranked another usage-only slice. The known already-typed PDG Callable index representation limit remains deferred after the sole medium review found a 49-path historical-reference migration. Actual public hou.qt discovery, color-editor graphical native acceptance and Tractor prerequisites remain held; no ready discovery prerequisite was replaced by another finite inventory.

Completed: five existing return corrections; actual installed profiles 2/2, five exact assertions and five broad controls plus ten annotation exclusions per profile, prior expectations 128/128. Native graphical getter observations 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native viewport camera, color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Preserve viewport and texture dimensions

Six existing viewport and texture getters now preserve integer component counts: GeometryViewport.size, GeometryViewport.geometry and SceneViewer.geometry return four integers; GeometryViewportSettings.spriteTextureLimit and textureMaxRes2D return two; textureMaxRes3D returns three. The existing sprite setter overload, all parameters, defaults, documentation and unrelated declarations are unchanged. Six existing-signature improvements; zero newly typed unique owners or public discoveries.

Pinned SDK wrappers and headers identify integer sequences. All six complete main implementation bodies retain four, two or three integers respectively; twelve main/cold paths were reviewed. Cold paths free or unwind. This is source implementation evidence for successful result widths, not a native getter observation, numerical correctness or graphical behavior proof. The old size prose calls its result doubles; the integer wrapper/header and retained integer element annotation govern this correction.

No Hython, SDK fixture execution, UI bootstrap, viewport factory or getter was run. Native graphical usage remains 0/held because a supported graphical viewport lifecycle has not been admitted. No injected module, fabricated receiver or private factory was substituted; no unchanged graphical probe or new native link.

The actual installed pre-edit baseline rejected six exact-tuple assertions while accepting six broad tuple assignment controls. Both installed candidate profiles accept all twelve positive statements and reject twelve wrong-dimension or wrong-element assignments. These exclusions describe annotation policy, not observed native refusal. The checker-only fixtures receive already typed viewport, viewer and settings arguments and are never executed against the SDK.

The first off-tree renderer stopped before candidate or source writes because it required a unique annotation class block, but GeometryViewport and SceneViewer annotations intentionally occupy two and three blocks. The original renderer and failure receipt remain. A separately reviewed version pins the measured fragment counts, rejects conflicting selected declarations across all fragments and preserves both sprite overloads. The passing candidate changes exactly six compiled getter returns and has byte-stable focused merge output. The baseline was not rerun. This finite repair makes no generalized prevention claim.

The publication reviewer amended its original receipt before learning that publication had consumed it. The original digest was verified at consumption and is retained as a reported historical digest, but the original receipt bytes were not retained. The amended receipt and separate renderer reviews disclose this provenance limit; they do not reconstruct or replace the original bytes. Current source, build, actual installed evidence and final delivery are bound by their own immutable reviews.

All 130 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 132 additional and 134 total caller keys. Twenty-six actual providers include hrecipes.rtypes; all 2165 source/wheel/consumer package files and 2168 RECORD entries match. One own wheel was installed offline without dependencies in the isolated uv consumer under standing authorization; source shadow checks receive no installed credit.

Six existing historical rows gain their first actual installed links: 900 native and 933 installed historical links. Six separate new-target installed owners and zero native remain unchanged. Cumulative newly typed stays 166; 499 unresolved historical identities are not 499 annotation defects. Full public unique denominator and canonical discovery, per-owner precision, independent native/installed usage and fresh whole hou+pdg generation remain four open milestones.

This concrete annotation correction outranked another usage-only slice. The known already-typed PDG Callable index representation limit remains deferred after the sole medium review found a 49-path historical-reference migration. Actual public hou.qt discovery, color-editor graphical native acceptance and Tractor prerequisites remain held; no ready discovery prerequisite was replaced by another finite inventory.

Completed: six existing return corrections; actual installed profiles 2/2, six exact assertions and six broad controls plus twelve annotation exclusions per profile, prior expectations 130/130. Native graphical getter observations 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native viewport and texture getters, color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Check current PDG transforms through packaging

Current transforms and finite combined packaging now reproduce the shipped declaration contracts from retained successful frontend output: one compiled file and 59 source files. Neither frontend was repeated. Both package passes produce identical 62-file manifests; 41 files byte-match the shipped package. All 4573 class, function and value declaration groups match the shipped contracts, including every overload. The non-import syntax is identical in 58 modules; two files differ only in docstrings and placement of existing private dictionary support declarations. Fourteen modules differ in import-statement layout or bindings. Nine have binding/multiplicity deltas, all exactly matching the retained prior dispositions; other byte differences are formatting. No generated differences were promoted. All 104 constructor rejection contracts match in both passes; generic candidates, constructor probes and constructor-phase runtime lookups are zero. Thirty focused SDK-free guard controls pass.

The single runtime transform child used two cores, passed the 8 GiB available-memory gate, and restored its process group, source custody and license endpoint. This is generation evidence, with zero new API usage, discoveries, newly typed owners or existing-signature improvements. No new wheel, install or checker was needed. The independent outcome review records 14 files with unpromoted import differences; retained installed and native API evidence remains unchanged.

Historical links remain 900 native / 933 installed; cumulative newly typed stays 166, unresolved historical identities 499, and new-target installed/native 6/0. Full public unique denominator remains unknown. Discovery, precision, independent finite usage and fresh whole hou+pdg generation all remain open. UI and Tractor runtime prerequisites remain held.

Resume: Continue the next reviewed source precision or ready public-discovery/generation gap above this single draft stack. The supported thirteen viewport-setting return refinements remain a candidate; keep all four full-goal milestones open and preserve held UI/Tractor prerequisites. No merge or new third-party dependency.

### Preserve viewport lighting, fog and grid components

Thirteen existing GeometryViewportSettings getters now preserve component counts: four float triples, six float pairs and three integer pairs. Parameters, defaults, documentation, setters and unrelated declarations are unchanged. Thirteen existing-signature improvements; zero newly typed unique owners or public discoveries.

Pinned SDK wrappers and HOM header retain the existing element types. All thirteen complete main and thirteen cold implementation bodies were reviewed, including orthographic and UV subtype fallbacks. Successful result widths agree with the new annotations. UV pixel spacing prose says float, but its executable wrapper, header and existing annotation use integers. This is source implementation evidence, not an observed native getter result or numerical correctness claim.

No Hython, SDK fixture execution, UI bootstrap, viewport factory or getter was run. Native graphical usage remains 0/held because a supported graphical viewport lifecycle has not been admitted. No injected module, fabricated receiver or private factory was substituted; no unchanged graphical probe or new native link.

The actual installed pre-edit baseline rejected thirteen exact-tuple assertions while accepting thirteen broad tuple assignment controls. Both installed candidate profiles accept all twenty-six positive statements and reject twenty-six wrong-dimension or wrong-element assignments. These exclusions describe annotation policy, not observed native refusal. Checker fixtures receive already typed settings arguments and are never executed against the SDK.

The first off-tree renderer passed with exactly thirteen compiled return-annotation changes, thirteen canonical overlay additions and byte-stable focused merge output. All unrelated syntax remains unchanged. One combined wheel changed only the Houdini declarations and archive manifest. Validation-plan preparation initially stopped on a singular header-field mismatch before installation or candidate checker execution; the corrected preparer verifies the exact HOM header against the retained lead hash.

All 132 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 134 additional and 136 total caller keys. Twenty-six actual providers include hrecipes.rtypes; all 2165 source/wheel/consumer package files and 2168 RECORD entries match. One own wheel was installed offline without dependencies in the isolated uv consumer under standing authorization; source shadow checks receive no installed credit.

Thirteen existing historical rows gain their first actual installed links: 900 native and 946 installed historical links. Six separate new-target installed owners and zero native remain unchanged. Cumulative newly typed stays 166; 499 unresolved historical identities are not 499 annotation defects. Full public unique denominator and canonical discovery, per-owner precision, independent native/installed usage and fresh whole hou+pdg generation remain four open milestones.

This concrete annotation correction followed the delivered current-transform PDG packaging check and outranked another usage-only slice. It does not mean all generation or discovery work is exhausted or UI-blocked. The known already-typed PDG Callable index representation limit remains deferred after review of 49 affected provenance paths. Public hou.qt discovery, graphical native usage and Tractor prerequisites remain held; no ready discovery prerequisite was replaced by another finite inventory.

Completed: thirteen existing return corrections; actual installed profiles 2/2, thirteen exact assertions and thirteen broad controls plus twenty-six annotation exclusions per profile, prior expectations 132/132. Native graphical getter observations 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native viewport and texture getters, color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Check current Houdini corrections through generation

Five current cleanup suffix steps reproduce all 10,196 shipped declaration groups and all 72 groups changed since the previous proof. Frontend and preceding cleanup output are retained verified inputs, not new frontend runs. Declaration groups are not a unique public owner denominator.

Full non-import syntax, documentation and bodies match within same-name declaration groups, preserving overload order. Distinct declarations move at six recorded scopes; two more than the earlier proof. All imports are top-level, with exact unchanged binding multiplicity differences: one duplicate typing import added, duplicate Callable and MutableMapping bindings and unused type_check_only omitted. No generated file was promoted.

One licensed two-core child completed in 57.67 seconds, passed the 8 GiB available-memory gate and restored source/tool inputs, process group, profile, helpers, alarm and license endpoint. Eight builtin metadata records and 118 actual providers are generation evidence; no SDK API usage, constructor probe, frontend, UI probe, checker, wheel build or installation. The unchanged exercise and controls are reused.

The comparison review caught a missing nested-import boundary before first comparator execution. The comparator now explicitly rejects nested imports and pins the reused comparison functions, source assessment and corrected prior disposition. Its first execution passed. The earlier multiplicity comparison failure remains historical and is not relabeled.

Actual installed proof from PR521 remains unchanged under its original limits: both profiles, 26 providers including hrecipes.rtypes, 134 additional and 136 total caller keys, and 2165 source/wheel/consumer files. This task reuses that proof; it does not claim installed validation of the unpromoted generated file.

Zero newly typed unique owners, signature improvements, discoveries or native/installed API links. Historical native 900 / installed 946, cumulative newly typed 166, unresolved historical identities 499 and separate new-target installed 6 / native 0 remain unchanged. Full public unique denominator and canonical discovery, precision, independent usage and fresh whole hou+pdg generation are four open milestones. Graphical public hou.qt/viewport/color-editor lifecycle and Tractor prerequisites remain held.

Completed: cleanup 5/5; current changed groups 72/72 and whole-file declaration groups 10,196/10,196; full same-name body/documentation groups match, exact import differences retained. No generated promotion or new API usage.

Resume: Assess ready public-discovery and concrete precision prerequisites after current hou and PDG transform checkpoints. Full public unique denominator and all four milestones remain open. Keep graphical public hou.qt, viewport/color-editor and Tractor prerequisites explicit; no unchanged probe or frontend repeat. Continue autonomously above the single draft stack; no merge or new third-party dependency.

### Preserve pane and grid size pairs

Three already typed getters now preserve fixed pairs: hou.PaneTab.size returns two integers; hou.ConstructionPlane.cellSize and hou.ReferencePlane.cellSize return two floats. Exactly three compiled return annotations and three canonical overlay entries change; parameters, defaults, documentation, setters and unrelated syntax are unchanged. Three existing-signature improvements, zero newly typed owners or public discoveries.

Pinned SDK wrappers, three HOM headers and all six complete main/cold implementation bodies were independently reviewed. Successful implementations append exactly two components, including allocation and lock/control alternatives; error/cold paths do not return alternate widths. This is source implementation evidence, not observed native values, numerical correctness, graphical lifecycle or cleanup proof.

No Hython, SDK fixture, pane/grid getter, UI bootstrap or private factory ran. Native graphical observations remain 0/held pending a supported graphical pane/grid lifecycle. No fabricated receiver, injected SDK module or unchanged graphical prerequisite probe was substituted.

The actual installed pre-edit baseline rejected three exact-pair assertions while accepting three broad tuple controls. Both installed candidate profiles accept all six positive statements and reject six wrong-width or wrong-element assignments. Exclusions describe annotation policy, not observed native refusal; fixtures receive typed arguments and never run against the SDK.

One off-tree render passed with exact full-AST differences and stable focused reapplication through the existing merger. One combined wheel changed only hou declarations and archive manifest. One own wheel was installed offline without dependencies into the isolated uv consumer under standing authorization; source shadow checks earn no installed credit.

All 134 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 136 additional and 138 total caller keys. Twenty-six actual providers include hrecipes.rtypes; all 2165 source/wheel/consumer files and 2168 RECORD entries match.

Three existing historical rows gain their first actual installed links: 900 native and 949 installed historical links. Separate new-target installed six/native zero are unchanged. Cumulative newly typed stays 166 and unresolved historical identities 499. Full unique public denominator remains unknown; canonical discovery, per-owner precision, independent native/installed usage and fresh whole hou+pdg generation remain four open milestones.

Three concrete precision defects followed the delivered current hou cleanup and PDG transform checks and outranked another usage-only slice. This does not establish that discovery or generation is complete or wholly UI-blocked. Public hou.qt discovery and graphical/Tractor prerequisites remain held. Configurable parm defaults and variable-width IPR pixels were excluded; internal clone imageSize awaits canonical public owner correspondence.

Completed: three existing return corrections; actual installed profiles 2/2, three exact assertions and three broad controls plus six annotation exclusions per profile, prior expectations 134/134. Native graphical getter observations 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native viewport and texture getters, color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Preserve badge and text result components

Four existing return signatures now retain component counts: both NetworkEditor badge methods return variable tuples of four-string rows, TextDrawable.size returns two floats, and ui.selectParmTag returns two strings including cancellation. Exactly four compiled return annotations and four overlay entries change; element types, parameters, defaults, decorators, documentation and unrelated AST are preserved. Zero newly typed owners or public discoveries.

Pinned SDK source, three HOM headers, eight complete implementation main/cold bodies and four complete badge wrapper main/cold bodies were independently reviewed. Both badge implementations construct four strings and Python conversion retains all four, contradicting stale three-string prose. Other successful paths preserve pairs; error/cold paths do not supply alternate successful widths. This is source evidence, not observed native values or graphical lifecycle proof.

No Hython, graphical bootstrap, badge/getter/chooser execution, fabricated receiver or private factory ran. Native graphical observations remain 0/held pending supported UI lifecycle. Generic null/huge-string conversion fallbacks do not prove an added normal return family. Existing string types are preserved.

Actual installed pre-edit baseline rejected four exact-shape assertions and accepted four broad controls. Both candidate installed profiles accept eight positive statements and reject eight wrong-width/element assignments. Exclusions describe annotation policy, not native rejection; fixtures never execute against the SDK.

Installed input preparation first failed on the nested implementation-body manifest key after writing the expected diagnostics and command, before creating the plan or running a checker/install. The failed driver/receipt are retained; corrected preparation passed with the same expectations. This was one failed preparation, not a failed source render, checker, build or install.

One off-tree source render and repeated focused merge passed with exact full-AST differences. One combined own wheel changed only hou declarations and RECORD; installed offline without dependencies in the existing isolated uv consumer under standing authority. Source shadow checks earn no installed credit.

All 136 prior registered additional expectations survive, including six intentionally obsolete broad state equalities; 138 additional and 140 total caller keys. Twenty-six actual providers include hrecipes.rtypes; 2165 source/wheel/consumer files and all 2168 RECORD entries match.

Three historical rows gain first installed links: 900 native and 952 installed historical links. The separate already-annotated new-target ui.selectParmTag row gains its first installed link, increasing new-target installed six to seven; native stays zero. Cumulative newly typed remains 166 and unresolved historical identities 499. Full public unique denominator remains unknown. All four completion milestones stay open.

Four concrete source-supported annotation defects outranked another usage-only slice. This does not establish global discovery exhaustion or whole-generation completion. Known graphical public hou.qt and Tractor prerequisites remain held; no unchanged probe. RopNode dependency-result prose transpose was rejected from its actual wrapper; clone imageSize remains held for public alias correspondence.

Completed: four existing return corrections; actual installed profiles 2/2, four exact assertions and four broad controls plus eight annotation exclusions per profile, prior expectations 136/136. Native graphical getter observations 0/held.

Resume: Continue the next reviewed source/typing or justified finite usage gap against ready public-discovery and generation prerequisites. Full public denominator and fresh whole generation remain open. Native viewport and texture getters, color editor, public hou.qt and Tractor prerequisites remain held; no unchanged graphical probe. Continue autonomously on the single draft stack; no merge or new third-party dependency.

### Preserve the clone image-size pair

One existing return signature now preserves two integers in hou.clone.Connection.imageSize, on canonical owner hou._clone_Connection.imageSize. Exactly one compiled return annotation and one canonical overlay entry change; public alias, parameters, documentation and unrelated AST stay unchanged. Zero newly typed owners or public discoveries.

Pinned SDK initializer and clone module establish the normal public alias route; complete implementation and converter main/cold bodies support exactly two integer components on successful returns. Missing manager/clone raises. Source structural evidence covers successful shape; it does not establish connected-image values.

One licensed two-core Hython attempt passed in 16.3197 seconds with the 8 GiB available-memory gate. Actual normal public alias, ten wrapper code/default bindings and seven providers/library were verified before publicfactory mutation. Initially empty registry, one new valid disconnected object, one imageSize call returning exact integer tuple (0, 0), owned deletion returning None and isValid false afterward. Registry, scene nodes, graph contexts, direct child processes and socket descriptors matched at observation boundaries. Hip dirty state was true before and after and was observed without reset or a general restoration claim. Endpoint restored, no owned process remained, source/input custody unchanged.

Native evidence covers only one disconnected no-image default, not connected/rendered images, pixels, resizing, numerical rendering correctness, networking or UI. Child/socket snapshots prove boundary preservation only; they do not exclude transient activity. Only public factory/getter/delete methods were invoked; no private constructor, clone launch/connect or fabricated receiver.

The first exact native packet received a prelaunch NoGo because setup observations were asserted before retention. Original child/plan/launcher and immutable NoGo remain retained. The repaired packet stores bounded metadata before constraints and passed one separately reviewed attempt; this is one prelaunch repair and zero failed native attempts, with no repeated native probe.

Actual pre-edit installed baseline rejected the exact-pair assertion and accepted one broad tuple control. Both corrected installed profiles accept two positive statements and reject two wrong-width/element assignments. Exclusions state annotation policy, not native rejection. All 138 prior registered additional expectations survive, including six obsolete broad state equalities; 140 additional and 142 total caller keys.

One off-tree source render with stable focused merge, one combined own wheel and one offline/no-dependencies installation in the existing uv consumer passed. Twenty-six actual providers include hrecipes.rtypes; 2165 source/wheel/consumer files and 2168 RECORD entries match. Source-shadow checks earn no installed credit.

One historical owner gains its first build 508 native and installed links:901 native and 953 installed historical links. Separate new-target links remain seven installed and zero native. Cumulative newly typed stays 166; 499 historical identities still need mapping or inherited-signature dispositions, not 499 missing annotations. Full unique public denominator remains unknown and all four completion milestones stay open.

This concrete annotation defect became ready when normal public alias initialization and the documented disconnected no-process factory were established. It outranked another usage-only slice; no global discovery-exhaustion claim follows. After delivery consume the parent completion-accounting audit and select the next finite task against the four full-goal milestones and existing deferrals. Do not repeat that audit or unchanged graphical/native probes.

Completed: one existing return correction; native disconnected default 1/1, actual installed profiles 2/2, one exact assertion and one broad control plus two annotation exclusions per profile; prior expectations 138/138. No connected/rendered-image or full-inventory claim.

Resume: Consume the parent completion-accounting audit at this safe delivery boundary, then select a finite completion task against canonical public inventory, annotation precision, independent native/installed usage and whole fresh generation. Reuse existing deferrals and do not repeat the accounting audit or unchanged graphical probes. Continue autonomously on the single draft stack; no merge or third-party installation.


### Typed callable fields in the public comparison

The comparison index now recognizes conservatively imported class-scoped `ClassVar[Callable[parameters, result]]` fields. One already annotated declaration, `_pdg.NodeInterface.topNode`, was omitted before; it is now included without changing package annotations. The historical `pdg.FeedbackBegin.topNode` row resolves through its already recorded `pdg.NodeInterface.topNode` public exposure. Both retained defining-provider records independently reconcile to that same existing owner; no inherited alias was invented.

The current historical map has 9,246 coarsely annotated mapped rows and 498 unresolved mapping identities. The saved 499-disposition assessment remains a historical cohort, not a count of missing annotations. Six old resolver/test references keep their exact original bytes through existing revision-qualified references; downstream evidence digests are reconciled without rerunning or rewriting old observations. See [callable-field index evidence](../tests/integration/callable-field-index-evidence.json).

This earns zero newly typed owners, existing-signature improvements, discoveries and native/installed API-use links. Cumulative newly typed stays 166; historical native 901 / installed 953 and separate new-target installed 7 / native 0 are unchanged. No SDK, native child, package build or installation was needed. All four completion milestones remain open and the full unique public-owner denominator is unknown. Resume autonomous finite completion work against the saved discovery/generation prerequisites; do not reinterpret the remaining dispositions as an annotation backlog or repeat unchanged graphical probes.


### Check one compiled extension through current generation

One licensed two-core Hython child inspected `_alembic_hom_extensions` and applied current pre-export transforms in 14.744 seconds. The actual pinned SDK module had twenty builtin functions, zero classes and no custom lookup hooks. One inspect-mode frontend produced twenty raw function declarations and zero classes. Current guarded transforms reproduced the shipped declaration file and py.typed marker exactly; no generated output was promoted. See [selected generation evidence](../tests/integration/alembic-generation-evidence.json).

The existing 303-name implicit-import catalog matched before transforms and uncached at exit. All 117 observed tool/SDK providers matched their pinned files. Target API calls, constructor probes/lookups, nested Python processes and unselected compiled imports were zero. Source/input custody was unchanged, the licensing endpoint was restored and no owned process remained. These are observed Python/owned-process boundaries, not universal prevention of native initializer effects.

Export reconciliation was explicitly deferred: zero export passes and one deferred owner invocation. Declaration comparison excludes function bodies/docstrings and groups statement ordering by category; the independent byte comparison also passed. This is selected metadata/generation proof, not ordinary API use, installed validation or whole-generator completion. Two preparation defects were repaired before the single successful launch: export accounting and catalog pinning. No unchanged native retry, package build or installation ran.

New public function/method typing delta and existing-signature improvements are zero. Cumulative newly typed remains 166; mapped coarse annotations 9,246/9,246, selected new-target annotations 593/593, live unresolved mappings 498 and frozen dispositions 499 are unchanged. Historical native/installed links remain 901/953 and separate new-target installed/native links 7/0. Completed selected frontends 1/1, observed builtin functions 20/20 and pre-export transform 1/1; export reconciliation 0/deferred. These selected ratios do not supply the full public unique-owner denominator.

Resume: reuse this exact retained proof for unchanged inputs. Assess a sufficient export context or a concrete remaining generation/discovery prerequisite before another usage-only slice. Canonical public inventory, per-owner precision, independent native/installed usage and fresh whole hou+pdg generation/package remain open. Public UI and Tractor prerequisites remain held; continue autonomously on the linear draft stack without merge or new third-party dependencies.


### Check eight recent Houdini corrections through generation

The task is bound to eight already delivered public hou return corrections. Only the canonical overlay and shipped comparison stub changed among 122 prior input/tool rows. Other bundled modules are outside this task; they require a concrete public hou/pdg dependency or necessary shared-generator uncertainty.

Existing successful frontend and pre-overlay prefix are retained unchanged. Exactly five affected suffix stages ran; this is not fresh whole hou+pdg generation or full public owner discovery. Declaration groups are not unique owners.

All 10,196 same-name declaration groups, including the eight changed groups, match. Full nonimport nodes including bodies/docs and ordered overloads match; distinct declaration placement and exact import multiplicity differences retain explicit observed dispositions. No generated output was promoted.

One licensed two-core child passed the 8 GiB available-memory gate, exact provider/input and profile/helper/alarm/process/endpoint restoration checks. Eight builtin metadata observations are generation evidence, not API behavior. No target or expansion calls, constructor probes, frontend, graphical probe, checker, build or installation.

The prior Alembic component observation remains preserved as finite shared-owner evidence. No public dependency justified a further isolated export check; none ran and no program to validate every bundled support module is selected.

New public typing, existing-signature improvements, discoveries and native/installed API links are zero. Cumulative newly typed remains 166; 498 live mapping identities and frozen 499 dispositions remain separate. Full public unique denominator and all four milestones remain open.

Completed: cleanup 5/5, changed public groups 8/8, whole-file same-name declaration groups 10,196/10,196, builtin metadata 8/8 and actual providers 118/118. Historical native/installed links remain 901/953; separate new-target installed/native 7/0. Runtime duration 57.989 seconds. No generated promotion or API-use credit.

Resume: Select the next finite public hou/pdg contract or a shared generator uncertainty those contracts require. Bind support modules to a concrete dependency; do not validate every bundled module. Reuse unchanged frontend/PDG/native/installed proof; no further Alembic export work. Keep unknown unique denominator, four milestones and existing graphical/Tractor prerequisites visible; continue autonomously on one draft stack without merge or third-party installation.


### Check creation of Houdini curves and surfaces

The first native attempt stopped after one accepted Face return because an auxiliary Geometry-wrapper equality assertion was false. The pinned SDK Geometry has object base and no equality override; a reviewed oracle repair retains that observation and checks original-geometry primitive equality instead. The failed result/log/receipt/child/plan are preserved separately and earn zero completed native links. The corrected five-case attempt is distinct.

Five existing direct-public hou.Geometry creation contracts: two default four-point/order4 open curves and three keyword4x4 default-open surfaces on separate owned mutable Geometry. Two Face and three Surface returns, ownership, one primitive, point/vertex counts and open state observed; surface4x4 dimensions do not discriminate transposition.

Independent actual installed consumer: five exact return assertions and five text-count argument exclusions. Native cases establish acceptance only; static exclusions do not establish runtime refusal. Exact unchanged wheel/source/consumer2165bytes match; two prior full-profile provider/export/regression reports retain original scope and are not rerun.

Constructors, wrapper metadata, topology readbacks and cleanup are controls, not additional owner credit. Each geometry cleared with empty readback; scene/context/alarm and owned-process/license endpoint custody preserved. No nodes, UI, cooks, jobs, rendering, closed/invalid/read-only branches or arbitrary size/order coverage.

Zero newly typed unique owners, signature improvements or discoveries. Five finite native/installed historical owner links only; cumulative newly typed166 unchanged. Full public unique denominator unknown,9246mapped/593selected annotation cohorts not full target. Live498 mapping identities and frozen499 dispositions remain separate.

ADR4 binds this task directly to public hou contracts. Preserved Alembic shared-generator evidence is not rerun; no bundled-module validation program is selected. All four completion milestones and existing graphical/Tractor prerequisites remain open.

Completed: native methods5/5, installed returns5/5, static exclusions5/5, owned clear/readback5/5, source/wheel/consumer bytes2165/2165. Historical native/installed links906/958; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Identify the remaining public Houdini generation gaps

The source-only reader completed after one retained-input drift refusal. It checked 61 public-context roots, parsed64 modules, recorded15 direct packaged dependency boundaries and203 mutation-relevant edges. Three historical artifact handoffs match; seven pin groups were checked, with two occurrences of one changed prtractor overlay in older source/packaging plans. That drift is real relative to those old plans, but does not establish a missing current generation run.

Supplemental read-only outcome review reconciles the newer retained current-transform run: current prtractor overlay7fa74dd86217790dd762f1731f7b9b3d47ae5e895a4b4e61d5e7cef8271b6409 is pinned in both overlay cohorts; all59 retained source raw/staging inputs and current compiled raw feed two actual package_stubs passes with identical62-file manifests. The three external pdgd requests are all PythonCallback, already a top-level exported class in shipped and both generated callback artifacts; the existing add_reexports bound-name branch therefore needs no new mutation for these requests. No missing current compiled/prtractor-to-combined-packaging handoff is established by this assessment. These are composed finite generation observations, not full public runtime discovery, native lifecycle coverage, output promotion or automatic completion.

The assessment read61 public-context modules and retained phase artifacts. Exact retained handoffs3/3 match; all7 phase-input groups were checked and changed pins remain explicitly reported in the evidence. Two prior62-file PDG packaging manifests match within their recorded inputs. These are source/artifact observations, not a fresh generator replay, runtime-owner discovery or installed validation of unpromoted candidates.

Zero newly typed owners, signature improvements, discoveries or native/installed API links. Cumulative newly typed166; historical native/installed906/958, separate new-target installed/native7/0, live498 mapping identities and frozen499 dispositions unchanged. The full public unique-owner denominator remains unknown. No native, generator, checker, package build or installation ran. Existing graphical and Tractor limits retain their exact scopes.

Resume: Reuse the reconciled current PDG two-pass context and latest hou suffix; do not rerun frontends or packaging for the older-reader omission. Within this delivery retain direct/external dependency and graphical/Tractor limits explicitly. Next select only a demonstrated public hou/pdg defect or genuinely uncovered selected dependency boundary; neither wholemain/all22 negative historical prose nor the three already-bound PythonCallback requests creates a new execution requirement. Keep the unknown unique denominator and other three progress measures separate; no bundled-module validation program.


### Check creation of tetrahedra and hexahedra

Four existing direct public Geometry methods create tetrahedra and hexahedra on four separate owned mutable geometries. Ordinary methods allocate four/eight points; InPlace methods reuse supplied nondegenerate points. Prim families, primitive kinds, original geometry ownership, point/vertex counts and supplied point identities observed. Vertex iteration order is an observation only, not an annotation requirement.

Independent actual installed consumer checks four Prim return assertions and two text-instead-of-Point argument exclusions. Static exclusions are not runtime refusal evidence. Exact unchanged wheel/source/consumer2165bytes match; prior full final/default provider/export/regression reports retain their original scope without rerun.

Point creation, constructors, wrapper metadata, topology and coordinate readbacks, and cleanup are controls, not additional owner credit. Supplied coordinates are retained before and after each InPlace target. Four geometries are cleared with empty readbacks; scene/context/alarm/process/license endpoint custody is checked. No node/UI/cook/job/service, invalid/read-only/degenerate geometry or arbitrary topology claim.

The first native packet review refused incomplete failure observations during point setup. It was repaired before execution and the NoGo is retained as preparation history; it is not a failed native attempt. Prior Geometry-wrapper equality failure informs this fixture: wrapper comparison is observation only; original geometry primitive equality establishes ownership.

Zero newly typed owners, existing-signature improvements and discoveries. Four finite native/installed historical owner links only; cumulative newly typed166 unchanged. Full public unique denominator unknown. Coarse annotation cohorts9246mapped/593selected do not supply that denominator;498 live mapping identities differ from499 frozen dispositions.

Priority follows the source-only public generation assessment: latest current PDG packaging and hou suffix are retained; no missing replay boundary was established. Discovery/UI/Tractor prerequisites remain held and unchanged. This task uses direct public hou contracts; no support-module expansion or Alembic replay. All four full-goal measures remain separate and open.

Completed: native methods4/4, installed returns4/4, static exclusions2/2, owned clear/readback4/4, source/wheel/consumer bytes2165/2165. Historical native/installed links910/962; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check bulk geometry attribute reads and writes

Eighteen already-typed public Geometry methods cover scalar float/integer/string bulk reads and writes for points, primitives and vertices. One owned geometry has four points, two triangles and six vertices, distinguishing element owners. Nine attributes use matching scalar types; tuple inputs, exact tuple outputs and setter None returns observed. This does not establish coercion, array/list/vector/buffer, empty/invalid/read-only or arbitrary topology behavior.

Independent per-element attribValue reads verify literal values after each of nine writes, while all other attribute values remain unchanged. The bulk getter/setter pair is not its own only oracle. Setup, attribute metadata, point/polygon/vertex construction, independent reads and cleanup receive no extra owner credit. Every scalar/default state and result used for guards is retained in the raw report.

The actual installed consumer independently checks nine scalar-tuple return types and nine None setter returns, with eighteen wrong argument exclusions. Static exclusions do not show native refusal. Exact source/wheel/consumer2165bytes and actual hou provider match. Prior full final/default provider/export/regression reports retain original scope without rerun. No wheel build or installation.

The owned geometry is cleared with zero point/primitive/vertex readbacks, scene/PDG contexts and alarm restored, and source/process/licensing endpoint custody checked. One licensed two-core native child and one focused installed checker only; no nodes, cooks, UI, jobs, services or files.

Zero newly typed unique owners, existing-signature improvements and discoveries. Eighteen finite native and eighteen installed historical method links only; cumulative newly typed166 unchanged. Full public unique denominator unknown. Coarse mapped9246/selected593 annotations do not establish that denominator;498 live mapping identities differ from499 frozen dispositions.

This related public usage gap follows the existing priority audits and current generation composition assessment. No ready missing packaging replay boundary was established; known graphical/Tractor discovery and UI-only precision prerequisites remain unchanged and held. This does not assert discovery or precision work exhausted. No support-module validation expansion or Alembic replay; all four full-goal progress measures remain separate.

Completed: native methods18/18, installed assertions18/18, static exclusions18/18, independent attribute states10/10, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links928/980; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check bulk reads of geometry array attributes

Nine already-typed public Geometry getters return nested tuples for float/integer/string array attributes on points, primitives and vertices. One owned geometry has four points, two triangles and six vertices. Point/vertex arrays cover inner lengths0/1/2; primitive arrays cover0/1 only. Literal scalar types and element boundaries are observed; no coercion, nonunit tuple_size, dictionary/buffer, invalid/read-only or arbitrary topology claim.

Independent per-element attribValue reads verify all nine attributes at ten states, including initial empty arrays and after each attribute is populated through per-element setter controls. Literal expected values and unrelated attribute preservation are independent of bulk getter returns. Setup, metadata, element writes/reads, topology and cleanup earn no additional target owner credit.

Actual installed consumer checks nine nested-tuple return assertions and eighteen integer/Attrib argument exclusions for string-only attribute names. Static exclusions do not establish native refusals. Actual hou provider and2165source/wheel/consumer files match. Prior full final/default provider/export/regression reports retain their original scope without rerun. No wheel build or install.

One owned Geometry cleared with zero point/primitive/vertex readbacks; scene/PDG contexts, alarm, source/process and licensing endpoint state preserved. One licensed two-core native child and one focused installed checker only. No nodes, cook, UI, job or service.

Zero newly typed unique owners, existing-signature improvements and discoveries. Nine finite native and nine installed historical method links only; cumulative166newlytyped unchanged. Full public unique-owner denominator unknown; mapped9246/selected593 coarse annotations and498live/499frozen dispositions are separate measures.

Priority reviewed at completed scalar delivery against existing public precision/discovery/generation assessment. No concrete ready higher-priority defect established; held graphical/Tractor prerequisites unchanged. This is not discovery/precision exhaustion. Direct public hou contracts only, no support-module expansion or Alembic replay. All four full-goal milestones remain open.

Completed: native methods9/9, installed assertions9/9, static exclusions18/18, independent attribute states10/10, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links937/989; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check geometry attribute creation, renaming, copying and removal

Eight already-typed public attribute contracts cover one integer Point array creation, four scalar-owner renames, matching-topology copy of one float Point and two integer Prim/string Vertex attributes, and removal of the owned non-P/Pw array attribute. Two independently owned mutable geometries have four points, two triangles and six vertices each. Only selected literal values/types and matching contexts are covered; no coercion, mismatch/conflict, missing destination, invalid/read-only, nonunit array size or other array type claim.

Nine independent before/after snapshots each read four scalar attributes on both source and destination geometries, retaining names, ownership/data-type/size and literal values, plus4/2/6counts, literal point positions and triangle vertex-point connectivity. Fresh name lookups verify old-name absence and new-name presence. Destination values after copies and unchanged source/unrelated values are checked directly through original owned geometries/elements. Array creation records metadata and selected per-element array values; removal uses fresh absence lookup and never dereferences the deleted handle. Setup/control methods receive no additional target owner credit.

Actual installed consumer checks one Attrib creation return and seven None mutation returns, with seven wrong-argument exclusions. These static exclusions do not establish native refusal. Actual hou provider and2165source/wheel/consumer files match. Prior full final/default provider/export/regression reports retain their original scope without rerun. No wheel build or install.

Both owned geometries are cleared with zero point/primitive/vertex readbacks. Scene, PDG contexts, alarm/helper/source/process/licensing endpoint state preserved. One reviewed licensed two-core native child and one focused installed checker; no nodes, cook, UI, job or service.

Zero newly typed unique owners, existing-signature improvements and discoveries. Eight additional distinct native and installed historical owner links; cumulative166newlytyped unchanged. Full public unique-owner denominator unknown. Coarse9246mapped/593selected declarations,498live mappings and499frozen dispositions remain separate measures.

Priority reviewed against retained annotation/owner/public-generation composition evidence. No concrete ready higher-priority defect established, without claiming those milestones exhausted. Graphical/Tractor prerequisites unchanged and held. Only direct public hou contracts selected; preserved Alembic evidence is not rerun and support modules are not expanded. All four full-goal milestones remain open.

Completed: native methods8/8, installed assertions8/8, static exclusions7/7, independent attribute states9/9, owned clear/readback2/2, source/wheel/consumer bytes2165/2165. Historical native/installed links945/997; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check geometry change counters and attribute data identifiers

Twelve already-typed public geometry change-counter and attribute data-identifier methods are checked on one owned mutable four-point/two-triangle/six-vertex geometry with one float Point attribute. Six snapshots and five explicit identifier/counter mutations produce71selected invocations across12uniqueowners. Calls and owner links are separate measures; setup/readback controls earn no additional owner credit.

Snapshots retain integer modification counters, variable-length integer-tuple geometry identifiers, AttribDataId handles for primitive intrinsics/topology/one Point attribute, boolean validity and their immutable integer tuples. Validity values are observed rather than assumed universally true. Identifiers are compared only within this single process/session; no exact layout, universal+1, ordering, cross-geometry/session uniqueness or full cache correctness claim.

The documented modification counter increases after incrementModificationCounter and incrementAllDataIds; corresponding immutable identifiers change after incrementPrimitiveIntrinsicsDataId and incrementTopologyDataId. The default True/True add/remove flag branch is recorded without inventing other counter relationships. All five mutators return None. Other flag combinations, attribute contexts and invalid/refusal branches are not covered.

All six states independently preserve4/2/6counts, literal point positions, triangle vertex-point connectivity and four literal float Point values. Owned geometry is cleared with zero counts; scene, PDG contexts, alarm/helper/source/process/licensing endpoint state preserved. One reviewed licensed two-core child; no nodes, cooks, UI, jobs or services.

Actual installed consumer passes twelve return assertions and three static argument exclusions (two boolean flags, one no-argument counter method). Static exclusions do not establish native refusal. Actual hou provider and2165source/wheel/consumer files match. Prior full final/default provider/export/regression reports retain their original scope without rerun. No wheel build/install.

Zero newly typed unique owners, existing-signature improvements or discoveries. Twelve finite native and installed historical owner links; cumulative166newlytyped unchanged. Full public unique-owner denominator unknown;9246mapped/593selected coarse annotations,498live mappings and499frozen dispositions remain separate measures.

Retained precision/discovery/generation assessments support this finite public contract without establishing exhaustion. Graphical/Tractor prerequisites unchanged and held. Earlier fixed vexAttribDataId tuple-length narrowing lead remains rejected; variable tuples retained without binary sweep. Direct public hou scope only; Alembic evidence preserved without rerun or support-module expansion. All four full-goal milestones remain open.

Completed: native owners12/12 and invocations71/71, installed assertions12/12, static exclusions3/3, independent geometry/value states6/6, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links957/1009; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check geometry and primitive intrinsic metadata

Eleven existing public methods read computed geometry and primitive metadata. One owned mutable geometry contains four points, two triangles and six vertices. Seventeen explicit calls cover three primitive-type catalogs and names, values, sizes and read-only flags on the geometry and its first triangle. Calls and distinct owner links are counted separately; setup and readback controls earn no extra owner credit.

Geometry pointcount is the integer 4 and the first triangle vertexcount is the integer 3, each with scalar size 1. Both bounds are exact six-float tuples (0,1,0,1,0,0), in the documented minimum/maximum x,y,z order, with size 6. These values follow independently from literal point positions and triangle connections. Read-only flags are observed booleans; no writable-intrinsic or native-refusal claim.

Primitive names, labels and icon identifiers are complete bounded string tuples for this process, with aligned lengths. Tuples are limited to 256 entries and strings to 128 characters. Their exact ordering, membership, registration completeness and icon rendering or file availability are not established. The catalog is not a public callable-owner inventory and earns no discovery credit.

The actual Polygon receiver resolves the four selected methods to the verified Prim defining functions. Before and after the reads, counts, literal point positions and both triangle connections are preserved. The owned geometry is cleared with zero counts; scene, PDG contexts, alarm, source, process and licensing endpoint state are preserved. One licensed two-core child only; no nodes, cooking, UI, jobs or services.

The actual installed consumer passes eleven exact return assertions, two narrowed integer-use assertions and six wrong-name argument exclusions. Static exclusions do not prove native refusal. The actual hou provider and all 2,165 files match across source, wheel and consumer. Prior full provider, export and regression reports retain their original scope without rerun. No wheel build or installation.

Zero newly typed unique owners, signature improvements or public discoveries. Eleven additional historical native and installed owner links; the cumulative newly typed count remains 166. The full unique public-owner denominator is unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measurements.

Existing precision, discovery and public-generation assessments support this finite task without showing that those milestones are exhausted. Graphical and Tractor prerequisites remain unchanged and held. Only direct public hou contracts are selected; Alembic evidence is preserved without rerun or support-module expansion. Packed, volume, custom HDK, dictionary-helper, missing-name and writable-intrinsic behavior remain outside this task. All four full-goal milestones remain open.

Completed: native owners11/11 and invocations17/17, installed assertions13/13, static exclusions6/6, independent geometry states2/2, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links968/1020; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check public geometry dictionary and point helpers

Three existing public methods are defined in Python and attached to hou.Geometry or hou.Prim. Geometry.intrinsicValueDict and Prim.intrinsicValueDict are distinct defining functions, despite their shared name. Prim.points is a third function. One owned geometry has four literal points, two triangles and six vertices; each selected public helper is called once. Setup, dictionary-internal intrinsic calls and independent readback controls earn no additional owner links.

Both results are exact dictionaries with complete bounded string keys matching intrinsic-name controls. Geometry pointcount is exactly integer 4 and the first triangle vertexcount is integer 3; both bounds are exact six-float tuples (0,1,0,1,0,0), independently determined by literal positions and connections. Other returned values retain bounded kind observations, without asserting universal value kinds. Capture limits are 256 dictionary or sequence items, 128 characters per string and four nested levels, with 2,048 observation nodes per captured return. A bounded observation with length, safe prefix and explicit limit/path flags is retained before any incomplete capture fails; no truncated observation can pass.

Prim.points returns an exact three-element list of hou.Point values in the literal first-triangle order, with point numbers (0,1,2) and the expected positions. This is one triangle acceptance case, not proof for every primitive kind or missing/invalid inputs. Static exclusions do not establish native refusal.

Actual loaded companion source modules, class function identities, source code, defaults, closures, globals, imported _addMethod identity and bound receivers are checked. Selected underlying HOM wrapper/native targets are also verified. The two same-named dictionary functions remain distinct owners; no fabricated native dictionary wrapper or inherited duplicate credit. Before/after topology and point positions agree; owned geometry clear returns zero counts and scene, PDG contexts, alarm, source, process and licensing endpoint state are preserved.

The actual installed consumer passes three exact helper return assertions and two narrowed integer-use assertions, plus three extra-argument exclusions for no-argument methods. Existing dictionary unions remain unchanged. The actual hou provider and all 2,165 files match across source, wheel and consumer. Prior full provider, export and regression reports retain original scope without rerun. No wheel build or installation.

Zero newly typed unique owners, existing-signature improvements or public discoveries. Three additional historical native and installed owner links; cumulative newly typed remains 166. The full unique public-owner denominator remains unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measurements.

This task is bound directly to three public hou contracts under ADR0001 principle4. Companion module code supplies their defining implementation, not a new validation goal for bundled support modules. Existing 82-file companion discovery evidence is reused rather than rescanned; retained precision and generation assessments establish no concrete ready higher-priority repair without proving exhaustion. Normal graphical and Tractor prerequisites remain held unchanged. Preserve Alembic evidence without rerun. All four full-goal milestones remain open.

Completed: native owners3/3 and invocations3/3, installed assertions5/5, static exclusions3/3, independent geometry states2/2, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links971/1023; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check change identifiers for geometry groups

Eight existing direct public methods read or explicitly increment group-content change identifiers on PointGroup, PrimGroup, VertexGroup and EdgeGroup. One owned geometry contains four literal points, two triangles and six vertices, with one nonempty group of each kind. Twelve selected calls cover before/after dataId reads and one incrementDataId notification per group; controls and setup earn no additional owner links.

Every dataId result is an AttribDataId and every incrementDataId result is None. Identifier tuples are captured immediately as immutable bounded integer tuples before later mutations; each group's before/after tuples differ. Validity is observed as bool only. No fixed tuple length, exact increment of one, universally valid initial identifiers, cross-process equality, relationship among different groups or cache correctness is established.

Five independent states preserve the four literal memberships, geometry counts, point positions and both triangle connections: before notifications and after each selected notification. Point and primitive memberships are number0; the vertex is the first triangle's first vertex at point0; edge endpoints are canonically (0,1), independent of direction and wrapper identity. Twenty group membership readbacks are controls, not twenty newly validated methods.

Actual defining wrapper code, defaults, globals, extension targets and bound group receivers are verified. Observations retain bounded type, length, safe prefixes and explicit limit/path flags before rejecting incomplete captures; no truncated observation passes. The first primitive vertex generator is bounded to four captured items before requiring three; the pre-execution review refusal and repair are preserved, with zero native attempts before repair. Owned geometry clear returns zero counts; scene, PDG contexts, alarm, source, process and licensing endpoint state are preserved.

The actual installed consumer passes four AttribDataId and four None return assertions, with eight extra-argument exclusions for no-argument methods. Static exclusions do not prove native refusal. The actual hou provider and all 2,165 files match across source, wheel and consumer. Prior full provider, export and regression reports retain original scope without rerun. No wheel build or installation.

Zero newly typed unique owners, existing-signature improvements or public discoveries. Eight additional historical native and installed owner links; cumulative newly typed stays166. Full public unique-owner denominator remains unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measurements.

ADR0001 principle4 binds this task directly to public hou group contracts. Existing companion discovery and precision/generation assessments are reused, without claiming exhaustion. Normal graphical and Tractor prerequisites remain held unchanged; Alembic evidence is preserved without rerun or independent support-module validation. All four full-goal milestones remain open.

Completed: native owners8/8 and invocations12/12, installed assertions8/8, static exclusions8/8, independent geometry states5/5, group membership readbacks20/20, identifier changes4/4, owned clear/readback1/1, source/wheel/consumer bytes2165/2165. Historical native/installed links979/1031; separate new-target installed/native7/0. Zero newly typed/signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check numerical keyframe values and curve controls

Thirty-four existing direct public hou.Keyframe methods are exercised on three fresh, owned, unattached numerical keyframes: value, slope and acceleration. Sixty-seven selected invocations comprise 61 returns and six documented KeyframeValueNotSet errors. Constructors, clock reads and other controls earn no extra owner links.

Exact binary literals check incoming values initialize unset outgoing values, later outgoing edits preserve incoming values, and unsetting incoming values restores tied state while preserving outgoing values. Set, tied and used flags are checked. Outgoing and incoming slope auto flags are toggled after literal tests. Acceleration ratio interpretation is disabled before literal edits and enabled afterward; this proves the flag, not Animation Editor adjustment semantics. evaluatedType matches the numerical Float enum by type and equality, without requiring wrapper identity.

Every selected receiver is bound to its actual defining function. Wrapper code, defaults, globals and extension targets are bound to the retained SDK sources and providers. Results and documented or unexpected errors are retained before classification; incomplete bounded observations fail. Unexpected errors and deadlines propagate. Three local objects are discarded at isolated child exit; there is no allocation reclamation claim. Time, FPS, scene, PDG contexts, alarm, source, process and license endpoint state are preserved.

Actual installed validation checks 34 exact return annotations and 34 wrong-argument exclusions. Static exclusions do not prove native argument refusal. The actual hou provider and all 2,165 files match across source, wheel and consumer. Prior full provider, export and regression reports retain their original scope without rerun. No wheel build or installation is needed.

Zero newly typed unique owners, existing-signature improvements or public discoveries. Thirty-four additional historical native and installed owner links; cumulative newly typed remains 166. The full public unique-owner denominator remains unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measurements.

ADR0001 principle 4 binds this task directly to public hou.Keyframe contracts. Companion discovery and public generation assessments are reused, without claiming exhaustion. Graphical and Tractor prerequisites remain held unchanged. Alembic evidence is preserved without rerun; any future support-module export or generation task must name a concrete hou/pdg dependency or a shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners 34/34 and invocations 67/67 (61 returns, six documented errors), installed assertions 34/34, static exclusions 34/34, three keyframe families 3/3, source/wheel/consumer bytes 2165/2165. Historical native/installed links 1013/1065; separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check keyframe expression storage and timing

Eleven existing public defining owners are exercised on three fresh owned unattached objects: ten methods defined by hou.BaseKeyframe on numerical keyframe receivers, and the distinct hou.StringKeyframe.evaluatedType method on a string keyframe. Twenty-five selected invocations comprise 21 returns and four documented KeyframeValueNotSet errors. Inherited subclass exposures, constructors and controls earn no extra owner links.

The time case retains initial unset flags/errors, stores 0.5 seconds and checks frame conversion against 1 + 0.5 times the independently observed positive finite FPS. It then stores frame 1.0 and checks time 0.0. The expression case retains initial unset flags/errors, stores literal 1.25 with explicit Python language, then literal 2.5 with explicit Hscript language, and checks exact string and language readbacks plus set flags. Expressions are not evaluated. The string keyframe type is checked by equality and type against parmData.String without wrapper identity assumptions.

Inherited receiver bindings resolve to actual BaseKeyframe functions, not duplicated subclass owners. Defining wrapper code, defaults, globals, extension targets and constructors are bound to pinned SDK sources/providers. Results and errors are retained before classification, incomplete observations fail, and unexpected errors/deadlines propagate. Three owned objects are discarded at child exit without allocation reclamation claims. Time, FPS, scene, PDG contexts, alarm, source, process and license endpoint state are preserved. No channel attachment, interpolation, generated code, serialization or UI is tested.

Actual installed validation checks eleven exact return annotations and eleven wrong-argument exclusions. Static exclusions do not prove native refusal. The actual hou provider and all 2,165 files match across source, wheel and consumer. Prior full provider, export and regression reports retain original scope without rerun. No wheel build or installation.

Zero newly typed unique owners, existing-signature improvements or public discoveries. Eleven additional historical native and installed owner links; cumulative newly typed stays 166. Full public unique-owner denominator remains unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measurements.

ADR0001 principle 4 scope is these direct public hou contracts. Existing precision/discovery/public-generation assessments are reused; no exhaustion claim. The smallest retained owner-producing discovery path is normal public hou.qt initialization and selected factories/classes/members, whose graphical prerequisite remains held unchanged. Tractor is also held. Alembic evidence remains preserved without rerun; future support-module export/generation work must identify a concrete hou/pdg dependency or shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners 11/11 and invocations 25/25 (21 returns, four documented errors), installed assertions 11/11, static exclusions 11/11, owned cases 3/3, source/wheel/consumer bytes 2165/2165. Historical native/installed links 1024/1076; separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check quaternion rotation construction and conversion

Nine existing direct public hou.Quaternion methods are exercised through 31 selected invocations, all returning normally. Four independent setter cases cover identity Matrix3, positive-Z quarter-turn angle/axis and explicit xyz Euler values, and positive-X to positive-Y vector alignment. Twelve selected rotate calls check all three basis vectors after those setters. Setup constructors and component/matrix controls earn no owner links.

Three slerp calls use explicit unit identity and positive-Z quarter-turn endpoints with positive dot product, avoiding half-turn direction ambiguity. Fractions 0, 0.5 and 1 produce independently expected 0, 45 and 90 degree rotation effects, checked by nine additional selected rotate invocations. Both endpoint component snapshots remain unchanged. Quaternion component signs are not a semantic oracle.

The three extractors use the established identity rotation only. Matrix3 extraction retains all nine finite float components and checks the identity matrix, without inferring nonzero matrix conventions. Angle/axis extraction retains the complete pair, finite float angle and three finite axis components; angle modulo a full turn proves identity, without claiming a canonical angle or meaningful unit axis in this degenerate case. Euler extraction retains three finite floats and reconstructs identity on all three basis vectors with elementary explicit xyz rotations; no unique angle tuple is assumed. Absolute component tolerance is 1e-6 with zero relative tolerance.

Exact defining wrapper code, defaults, globals, extension targets and bound receivers are checked against retained SDK sources/providers. Bounded observations are retained before guards; incomplete captures, unexpected errors and deadlines fail without fallback. Ten owned local fixtures plus returned objects remain in the isolated child; no allocation reclamation proof. Time, FPS, scene, PDG contexts, alarm, source, process and licensed endpoint state are preserved. No Matrix4 overload, general transform decomposition, antiparallel alignment, arbitrary rotation accuracy, scene channel or UI is tested.

Actual installed callers check nine exact return annotations and nine constrained wrong-argument exclusions. Static exclusions do not prove native refusal. Actual hou provider and all 2,165 files match across source, wheel and consumer; prior full provider, export and regression reports retain original scope without rerun. No wheel build or installation.

Zero newly typed owners, existing-signature improvements or public discoveries. Nine additional historical native and installed owner links; cumulative newly typed remains166. Full public unique-owner denominator is unknown; 9,246 mapped/593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures.

ADR0001 principle4 scope is these direct public hou rotation contracts. Retained precision/discovery/public-generation assessments establish no ready higher-priority defect, without claiming exhaustion. Normal public hou.qt owner discovery and Tractor remain held at unchanged prerequisites. Alembic evidence is preserved without rerun; future support-module work requires a concrete hou/pdg dependency or a shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners 9/9 and invocations 31/31, installed assertions 9/9, static exclusions 9/9, setters 4/4, interpolation fractions 3/3, basis rotation readbacks 21/21 and identity extractors 3/3, source/wheel/consumer bytes 2165/2165. Historical native/installed links 1033/1085; separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check geometry component selections and set operations

Twelve existing direct public hou.Selection methods are exercised through23selected returns against one owned geometry containing four literal points,two triangles and six vertices. Nine local selections support matching-type point,primitive,vertex and edge getters plus copy/clear,complement,explicit primitive-to-point conversion and same-type point union. Constructors and independent topology controls earn no owner links; every selected accessor readback is charged as an invocation.

Complete tuples are checked for declared component compatibility and independent number identities, retaining concrete wrapper classes. Initial members are point0,primitive0,first-triangle vertex0 at point0 and edge endpoints canonically(0,1); order and wrapper identity are not semantic oracles. Point selection type/count and numeric single-point string are checked. Both original and frozen copy contain point0 before copy clear; afterward original remains point0 and copy is empty. Complement gives points1,2,3; explicit primitive0 conversion gives points0,1,2; Add union gives points0,1 while preserving the other point1 operand. Both operands are captured before comparison guards.

Five independent geometry snapshots retain counts,all literal positions and both triangle connections before operations and after copy clear,invert,convert and combine. Only selections mutate. The first primitive vertex generator is boundedly materialized before indexing. One owned geometry clear has zero-count readback. Scene,PDG contexts,time/FPS,alarm,source,process and licensed endpoint are preserved. Local selections are discarded in the child; no allocation reclamation proof.

Actual defining wrapper code,defaults,globals,extension targets and bound receivers match pinned SDK sources/providers. Bounded observations are retained before guards; incomplete captures,unexpected errors and deadlines fail without fallback. The pre-execution refusal and exact prior child/plan are retained: initial copy membership observations were added,and Geometry constructor defaults corrected before any native attempt. One actual native attempt passes; review refusal is not a failed native run.

Actual installed callers check twelve exact return annotations and twelve constrained wrong arguments. Static exclusions do not prove native refusal. Actual hou provider and all2,165source/wheel/consumer files match; prior full provider,export and regression reports retain original scope without rerun. No wheel build or installation.

No boundary,grow,shrink,implicit getter conversion,mixed-type combination,other pick modifiers,group/attribute expressions,geometry-owned read-only selections,viewport or UI is tested. Zero newly typed owners,existing-signature improvements or public discoveries. Twelve additional historical native and installed owner links;cumulative newly typed166 is unchanged. Full public unique-owner denominator is unknown;9,246mapped/593selected coarse declarations,498live mappings and499frozen dispositions remain separate.

ADR0001 principle4 scope is these direct public hou component-selection contracts. Retained precision/discovery/public-generation assessments are reused,without exhaustion claims. Normal public hou.qt owner discovery and Tractor remain held at unchanged prerequisites. Alembic evidence is preserved without rerun; any future support-module work must identify a concrete hou/pdg dependency or a shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners12/12 and invocations23/23,installed assertions12/12,static exclusions12/12,independent geometry states5/5 and owned clear/readback1/1, source/wheel/consumer bytes 2165/2165. Historical native/installed links1045/1097; separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check numeric parameter defaults and limits

Twenty-eight already typed defining methods on public hou.IntParmTemplate and hou.FloatParmTemplate are exercised through 36 returns on two fresh local three-component templates. Each class contributes fourteen distinct owners: minimum/maximum values and strict flags, default values, stored expressions and stored expression languages, with their setters. Constructors and inherited controls earn no owner links.

Integer limits -7 and 23 and float limits -2.5 and 4.25 have exact scalar-kind and literal readbacks. Each strict flag is set true then false and observed both ways. Complete default tuples are (2,-3,5) and (0.5,-1.25,2.75). Three nonempty numeric expression strings are stored before explicit Python/Hscript/Python language tuples. Both stored string and language tuples match all three entries. No expressions are executed; no node or parameter is created, and actual clamping is not tested.

Pinned SDK providers, defining wrapper code, defaults, globals, extension targets and bound receivers are checked before calls. Every selected invocation has a bounded complete result recorded before assertions. Unexpected exceptions, incomplete observations and deadlines fail without fallback. Scene, PDG contexts, clock/FPS, alarm, source, process and licensed endpoint are preserved. Two local templates are discarded at child exit; no allocation reclamation proof.

One actual native attempt passes all 36 selected returns and 28 owners. One actual installed check passes 28 return assertions and 28 independently constrained wrong-argument exclusions. The initial report parser rejected five supporting notes attached to an expected error; exact finalization reuses the retained completed checker output with no second checker run. Static exclusions do not establish native refusal. The actual installed hou provider and all 2,165 source/wheel/consumer files match. Prior full provider, export and two-profile regression reports retain their original scope without rerun. No wheel is built or installed.

Only local three-component numeric templates and the recorded complete tuples are covered. Empty, short or long tuple normalization, invalid runtime inputs, menu properties, callbacks, expression evaluation, created parameter behavior, UI, broader constructors and inherited methods remain unproved. Variable-length tuple annotations are preserved; three observed entries do not justify a fixed-length annotation.

Twenty-eight additional historical native and installed usage links; zero newly typed owners, signature improvements or public discoveries. Cumulative newly typed owners remain 166. The full public unique-owner denominator is unknown; 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures.

ADR0001 principle 4 scope is these direct public hou numeric parameter-template contracts. Retained precision, discovery and generation assessments are reused without exhaustion claims. Normal public hou.qt discovery and Tractor stay held at unchanged prerequisites. Alembic evidence is preserved without rerun; future support-module work must identify a concrete hou/pdg dependency or shared generator uncertainty required by hou/pdg. All four completion milestones remain open.

Completed: native owners 28/28 and returns 36/36; installed assertions 28/28 and static exclusions 28/28; local template cases 2/2; source/wheel/consumer byte matches 2165/2165. Historical native/installed links 1073/1125, separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check parameter menu items and script storage

Forty already typed defining methods on public hou.IntParmTemplate, hou.MenuParmTemplate and hou.StringParmTemplate are exercised through 56 returns on three fresh local templates. Fourteen integer, fourteen menu and twelve string-template methods cover menu items, labels, icon names, menu type, stored generator script and script language; integer/menu templates also cover token flags. Constructors and inherited controls earn no links.

Before any generator script is stored, item tuples (a,b), labels (Alpha,Beta) and icon-name strings (MISC_python,MISC_python) match complete exact-string readbacks. Integer/menu types roundtrip Normal and Mini, string types StringReplace and StringToggle, with exact enum identities. Token flags roundtrip true and false on integer/menu templates. A harmless literal generator script is then stored and its complete text observed; stored language roundtrips Python and Hscript. No menu item/label/icon getter is called after script storage.

Pinned SDK providers, defining wrapper code, defaults, globals, extension targets and bound receivers match before calls. Each selected call and complete bounded return is retained before comparison guards. Unexpected errors, incomplete observations and deadlines fail without fallback. Scene, PDG contexts, time/FPS, alarm, source, process and licensed endpoint are preserved. Three local templates are discarded at child exit; no allocation reclamation proof.

One native attempt passes all 56 returns across forty owners. One actual installed check passes forty return assertions and forty independently constrained wrong-argument exclusions, with actual hou provider and all 2,165 source/wheel/consumer bytes matching. Static exclusions do not establish native refusal. Prior full provider, export and two-profile regression proof retains original scope without rerun; no wheel build or install.

This checks local metadata storage only: no icon resolution/rendering, script or callback evaluation, actual token/index evaluation, created node/parameter, menu contents after script storage or UI behavior. No normalization, short/long/empty menu tuple branches, broader constructors or inherited methods are proved. Variable-length tuple annotations remain unchanged; two observed entries do not justify fixed-length types.

Forty additional historical native and installed usage links; zero newly typed owners, signature improvements or public discoveries. Cumulative newly typed owners remain 166. Full public unique-owner denominator remains unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures.

ADR0001 principle 4 scope is these direct public hou parameter-menu contracts. Retained precision, discovery and public-generation assessments are reused without exhaustion claims. Normal public hou.qt discovery and Tractor remain held at unchanged prerequisites. Preserve Alembic evidence without rerun; any future support-module task must identify a concrete hou/pdg dependency or shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners 40/40 and returns 56/56; installed assertions 40/40 and static exclusions 40/40; local template cases 3/3; source/wheel/consumer byte matches 2165/2165. Historical native/installed links 1113/1165, separate new-target installed/native 7/0. Zero newly typed owners or signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check digital asset option flags without editing assets

Twenty-four already typed direct public hou.HDAOptions defining methods are exercised through 96 returns on two fresh local data objects. Twelve exact bool getter/None setter pairs cover external links, compression flag, outside parameter links, locked contents, initial defaults, VEX parameter generation, dropped label/name prefixes, cached code, initial parameter/content saving, spare parameters and unlocking new instances. Constructors and custody controls earn no links.

For each target flag, true and false have exact bool readbacks and setters return None. Each setter is followed by independently captured target and corresponding control getters before comparison guards. Twelve initial control getters, 48 target setter/getter calls, 24 intermediate control getters and twelve final control getters total 96 selected calls. All control values match the captured initial defaults; defaults are retained rather than guessed. Intermediate reads discriminate shared state even when a flag ends back at its default.

The controls establish corresponding inter-object separation and final control preservation. They do not establish every cross-flag independence rule within the target. No digital asset is created or edited; HDADefinition.setOptions is never called. Actual link checking, compression, locking, saving or parameter generation is not exercised. Compression-type methods, equality/hash/representation, asset files, nodes and UI remain outside scope.

Pinned SDK providers, defining wrapper code, defaults, globals, extension targets and bound receivers match before calls. Complete bounded results are retained before comparison guards. Unexpected errors, incomplete observations and deadlines fail without fallback. Scene, PDG contexts, time/FPS, alarm, source, process and licensed endpoint are preserved. Two local objects are discarded at child exit without allocation reclamation proof.

One native attempt passes all 96 returns and 24 owners. One actual installed check passes 24 return assertions and 24 signature-constrained wrong-argument exclusions, with actual hou provider and all 2,165 source/wheel/consumer files matching. Static exclusions do not prove native refusal. Prior full provider/export/two-profile regression proof retains original scope without rerun. No wheel build or installation.

Twenty-four additional historical native and installed usage links; zero newly typed owners, existing-signature improvements or public discoveries. Cumulative newly typed owners remain 166. Full public unique-owner denominator is unknown. The 9,246 mapped and 593 selected coarse declarations, 498 live mapping identities and 499 frozen dispositions remain separate measures. The prior callable-field topNode index omission is already resolved and is not a current missing implementation.

ADR0001 principle 4 scope is these direct public hou option-data contracts. Existing precision, discovery and generation assessments are reused without exhaustion claims. Normal public hou.qt discovery and Tractor remain held at unchanged prerequisites. Preserve Alembic evidence without rerun; any future support-module task must name a concrete hou/pdg dependency or shared generator uncertainty required by hou/pdg. All four full-goal milestones remain open.

Completed: native owners 24/24 and returns 96/96; installed assertions 24/24 and static exclusions 24/24; flag cases 12/12 and complete control snapshots 2/2; source/wheel/consumer byte matches 2165/2165. Historical native/installed links 1137/1189, separate new-target installed/native 7/0. Zero newly typed owners or existing-signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check PDG work item environment metadata

Four already typed, deprecated compatibility methods on public pdg.WorkItem, defined by _pdg.WorkItem, are exercised through 20 returns on two independent committed work items. Historical BatchWorkItem aliases, constructors, holder operations and custody controls earn no additional owners.

The fresh target clearEnvironment returns None; removal of existing entries and inheritance are unproved. An initially absent literal key returns false from hasEnvironmentVar and None from envLookup. Three additions preserve exact integer 7, float 1.25 and string checked values, with None setter returns and true existence reads. Replacing the integer value returns 11; the independent control remains false/None and final target reads preserve 11, 1.25 and checked. Results are captured before comparison guards. Arbitrary coercion, native refusals and modern EnvExport behavior are unproved.

The existing owned injectStaticItems route commits two work items without cooking, scheduling or callbacks. Actual hou, _hou, pdg and _pdg providers, compiled defining descriptors and bound receivers match their pins. Target mutations use the existing write-lock route; control reads use its read lock. Owned references are released and the owned network is destroyed. Scene, contexts, libraries, time, FPS, alarm, source, process and licensed endpoint are preserved. No process environment values are collected or changed. This is not allocation reclamation proof.

One native attempt and one actual installed check cover 20 returns across four owners, four exact return annotations and four wrong-argument exclusions. Actual pdg and _pdg installed providers and 2,165 source/wheel/consumer files match. Static exclusions do not prove native refusal. Prior full provider, export and two-profile regression proof is retained unchanged. No package build or installation.

Four historical native and installed usage links are added. Newly typed owners, existing-signature improvements and public discoveries each have zero delta; cumulative newly typed owners remain 166. The 9,246 mapped and 593 selected coarse declarations, 498 live mapping identities and 499 frozen dispositions are separate measures. The full public unique-owner denominator remains unknown and all four completion milestones stay open. The old topNode index lead is already resolved.

ADR0001 principle 4 scope is these direct public pdg compatibility contracts; _pdg is their compiled defining provider. Normal public hou.qt and Tractor prerequisites remain held unchanged. Retain current precision, discovery, generation and Alembic evidence without rerun. Any future support-module task must identify a concrete hou/pdg dependency or a specific shared generator uncertainty required by those contracts. The goal does not require validating every bundled module.

Completed: native owners 4/4 and returns 20/20; installed assertions 4/4 and static exclusions 4/4; literal cases 3/3 and owned committed items 2/2; source/wheel/consumer byte matches 2165/2165. Historical native/installed links 1141/1193, separate new-target installed/native 7/0. Zero newly typed owners or existing-signature improvements.

Resume: Select the next demonstrated public hou/pdg precision, discovery or finite usage gap using existing evidence. Reuse unchanged generation/native/installed proof. Keep full unique denominator unknown and four milestones open; no unrelated bundled module work or unchanged graphical/Tractor probe. Continue the sole-writer linear draft stack without merge or new third-party packages.


### Check PDG output-file metadata and path collections

Eight already typed public pdg.WorkItem methods for output-file metadata are defined by _pdg.WorkItem. Two bulk setters now use a private protocol instead of Sequence[str], excluding plain strings that both native methods reject. Other parameters, overloads, returns, decorators and documentation are preserved. This improves two existing signatures and adds zero newly typed owners or discoveries. The four private helper members earn no public credit.

The original licensed child records 27 attempts: 25 returns and two classified TypeErrors for isolated plain strings. The main target/control sequence has 21 returns across eight owners, covering expected and actual file additions, tag queries, the first path and both clears. Returned File path, tag, hash and ownership observations are captured incrementally before checks. The two refusal probes establish unchanged diagnostic query observations, not exhaustive metadata preservation. own=False and absent paths avoid file creation.

A second child answers the new compatibility question: UserList[str] and a proper Sequence[str] are accepted by both bulk setters. All four cases have exact two-file path, tag and ownership readbacks, with unchanged supplied collections. Its 12 returns reuse three of the eight owners and add no owner links. The two children total 39 attempts, 37 returns and two TypeErrors. Constructors, File properties and custody controls earn no additional owner credit. No unchanged native run was repeated.

Both actual installed profiles pass 12 return assertions, 14 argument exclusions and all 140 preserved additional caller cases (142 additional files, 144 total). The SDK profile originally stopped because two dictionary errors used arg-type at column 25 instead of the predicted call-overload at column 5. The failed report and completed checker output are preserved. Independent review admits only those two expectation corrections; a separate finalizer checks the retained actual provider logs and bytes without rerunning mypy. Unchanged module-export proof is explicitly reused. The default profile completes its first full run with corrected expectations. Both profiles verify 26 providers, including hrecipes.rtypes, and 2,165 source/wheel/consumer files. The wheel also passes all 2,168 RECORD checks. Both dictionary key families remain statically excluded. Static exclusions for dictionaries, bytes and other arguments do not establish native refusal; universal compatibility with custom collections remains unproved.

One combined own wheel was built with existing managed tools and installed offline without dependencies into the existing uv consumer, with system site packages disabled, under standing operator authorization. The build first stopped at import preflight because the selected typing environment lacked hatchling; the existing isolated build environment then built the wheel successfully without installing anything. Source-only protocol experiments and retained-stub rendering do not count as installed validation. Review rejected the three-member protocol because it structurally admitted integer-keyed dictionaries. The selected four-member protocol preserves the demonstrated collection forms and excludes both dictionary key families. One source-only diagnostic prediction was corrected from retained raw output without a checker rerun.

The generated stub differs only by one private helper and three paths annotations; its selected signatures match the durable overlay. This is a focused correction to the retained stub, not fresh frontend or full PDG generation proof. Earlier whole-generation evidence is historical where the changed overlay is an input. ADR0001 principle 4 binds this task to direct public pdg contracts and their defining _pdg dependency. Alembic evidence is preserved without rerun; validating every bundled support module is outside the goal.

Eight historical native and installed links bring the totals to 1,149 and 1,201. Separate new-target installed/native links remain 7/0; cumulative newly typed unique owners remain 166. The 9,246 mapped and 593 selected coarse declarations, 498 live mapping identities and 499 frozen dispositions are separate measures, not missing-type counts. The full public unique-owner denominator is unknown. Discovery, precision, native/installed usage and required public generation milestones remain open. UI/Qt and Tractor prerequisites remain held unchanged.

Completed: existing signature improvements 2/2; native owners 8/8, attempts 39/39, returns 37/39 and classified TypeErrors 2/2; supported collection cases 4/4. Installed profiles 2/2, each with assertions 12/12, exclusions 14/14 and preserved additional callers 140/140. File matches 2165/2165; RECORD checks 2168/2168. Historical native/installed links 1149/1201; new-target installed/native 7/0; newly typed delta 0, cumulative 166.

Resume: Assess the smallest affected _pdg generation pass for the changed public pdg.WorkItem overlay before another usage-only slice. Reuse retained raw frontend and unchanged public pdg source/dependency evidence; do not expand into bundled modules or rerun Alembic. This concrete dependency gap is generation milestone work, with zero additional typing/usage credit. Full unique-owner discovery remains unknown and normal UI/Qt/Tractor prerequisites held. Continue sole-writer linear draft stack; no merge or third-party packages.


### Check generation of PDG bulk output-file paths

The defining _pdg annotation overlay changed for two public pdg.WorkItem bulk-file methods. Their installed and native callers already passed; the earlier generation evidence used the prior overlay. This task closes that changed-input compiled-transform uncertainty using the retained build-508 raw frontend, without regenerating frontends or unrelated modules. ADR0001 principle 4 binds it directly to public PDG contracts. Alembic evidence remains preserved without rerun.

The existing merger first compared previous and current overlays on the retained original raw. Unrelated AST, imports, unmatched entries, the private helper and selected parameters were preserved. That source-only diagnostic did not establish runtime-dependent prefix or suffix steps. One licensed child then executed the normal thirteen compiled transformation phases in order and retained each phase input/output fingerprint. It completed in 23.018 seconds with the two-core/memory/deadline/provider/cleanup gates green. All 104 constructor contracts were preserved, with zero generic constructor candidates, constructor probes, fresh frontends, package/source/export replay or target API usage calls.

Complete AST comparison classifies every difference from shipped bytes: generated Dictionary initializer/fromDictionary overloads retain frontend docstrings; the two addOutputFiles overloads use ellipses and equivalent typing.overload spelling; two unchanged private declarations appear at the merger insertion boundary. Exact normalization of only these differences yields whole-module AST equality. All three corrected paths annotations, both tag overloads, other parameters/defaults/returns and the private helper's four members survive. No generated output is promoted. This is one retained-input compiled boundary, not fresh whole-public generation or a second installed validation.

Prelaunch review rejected phase capture that could lose a failed transform and a cached exit catalog check. Both were repaired before the only child ran, and earlier script bytes remain archived. A review/hash timing race is disclosed: the original NoGo findings describe the archived original script, while its hash captured the already repaired script. Both byte versions exist. Separately, PR573's historical outcome-review publisher bytes are unavailable; its final review supersedes only that obsolete publisher pin. Validation evidence is unchanged and no tests were repeated for that provenance limit. Future mutable script revisions must be archived before edits.

Completed: retained compiled transform children 1/1; captured phases 13/13; constructor contracts 104/104; selected public owner parameter contracts 2/2; paths annotations 3/3; private helper members 4/4; classified differing AST groups 4/4. New public typing, existing-signature improvements, discoveries and usage links each have zero delta. Historical native/installed links remain 1,149/1,201; separate new-target installed/native remains 7/0; cumulative newly typed owners remain 166. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Full unique-owner denominator remains unknown; discovery, precision, native/installed usage and required public generation milestones remain open. Normal graphical and Tractor prerequisites remain held unchanged.

Resume: Select the next finite direct public hou/pdg discovery, precision or usage gap against the four open milestones. The current changed-overlay compiled boundary is evidenced; fresh whole-public generation and full unique-owner inventory remain unproved. Reuse unchanged evidence and held graphical/Tractor prerequisites; no bundled-support sweep or Alembic rerun. Continue autonomous sole-writer linear draft stack without merge.


### Check PDG work item labels, frames and command strings

Five already typed public pdg.WorkItem metadata owners are defined by _pdg.WorkItem. This adds five native and installed owner links; zero newly typed, signature-improvement or discovery credit.

One licensed child records twelve successful calls: two label replacements, omitted/explicit frame-step cases, an inert common command and three platform command strings, with six platformCommand readbacks. Exact return values are captured before assertions; bool setter checks establish type, not a universal success guarantee.

Nine property snapshots cover label, frame, frameStep and command; independent control checks cover these four properties only. Owned items, lock/context setup, enum properties and custody calls earn no owner credit. No graph cook, scheduler run or command execution was requested; shell=False, zero audited nested-process attempts and normal cleanup. This is metadata storage proof, not shell/farm/platform worker behavior.

One actual installed focused consumer run records seven return assertions and six wrong-type exclusions, with actual pdg/_pdg/hrecipes.rtypes providers and 2,165 source/wheel/consumer matches. Static exclusions are not native refusals. Two unchanged full installed profiles retain 140 prior caller cases and 26 providers under their original scope; they are reused, not rerun. No wheel build, reinstall, dependency or source-shadow validation.

The current combined own wheel remains aac26d82a0e8a8e35bb7cf2732c2246e17c216bb5ec484d6d2f6cc4691cafb55 in the isolated uv-managed consumer. Source annotations and shipped stubs are unchanged.

Historical native/installed links become 1,154/1,206; separate new-target installed/native 7/0; cumulative newly typed 166. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures. Full public unique-owner denominator unknown; discovery, precision, usage and generation milestones open.

ADR0001 principle 4 binds this task directly to public PDG contracts. Affected compiled generation boundary from PR575 is reused unchanged. Normal graphical owner discovery and Tractor prerequisites remain held; existing alias/star resolver capability does not justify another generic census closure ticket. Parent accounting and resolved source scouts are reused, without an exhaustion claim. Alembic evidence preserved without rerun.

Completed: native owners 5/5, returns 12/12 and owned committed items 2/2; actual installed focused run 1/1, return assertions 7/7, static exclusions 6/6 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +5/+5.

Resume: Select the next demonstrated direct public hou/pdg discovery, precision or finite usage gap against all four open milestones. Keep full public unique-owner denominator unknown, reuse unchanged generation/native/installed proof, and retain held graphical/Tractor prerequisites. No bundled support sweep, Alembic rerun, merge or third-party package. Continue autonomous sole-writer linear draft delivery.


### Check geometry point, primitive, vertex and edge selections

Four already typed public hou.Geometry selection owners add four native and four installed owner links. Newly typed, existing-signature improvement and public discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child observes nine valid local pattern calls on one owned four-point/two-triangle geometry: point numbers, range, named group with omitted and explicit ordered option, an out-of-range point no-match, primitive numbers and named group, named vertex group and named edge group. Exact member identities and edge endpoints are checked. Concrete primitive subclasses are accepted through the declared Prim contract. Before/after positions, topology and four groups are preserved, then owned geometry is cleared. No node creation, cook, file import, command execution or UI; zero audited nested-process attempts.

One actual installed focused check observes five return assertions and five wrong-type exclusions using the actual hou stub provider in the isolated uv consumer. All 2,165 source/wheel/consumer files match. Static exclusions are not native refusals. The two unchanged full installed profiles retain their prior 140 caller cases, 26 providers and RECORD/export results; they are reused, not rerun. No wheel build, install, dependency or source shadow validation.

The SDK globPrims wrapper contains misplaced vertex prose; the help globVertices and globEdges cppname tags also name globPrims. Four distinct actual wrappers and native targets are bound explicitly. This documentation limit does not earn a typing correction or prove full selection grammar, exception semantics or arbitrary geometry behavior.

The initial native packet was rejected before execution because Prim.vertices is a generator and observations could be lost during a failing member/state traversal. Original child, plan and launcher bytes were archived before repair; the separately reviewed repaired packet bounds the vertex materialization and captures incremental observations. Only the admitted actual child is runtime evidence.

Current hou generation is reused under the source-only priority assessment: 122 current input pins, eight retained fresh-prefix and five current-overlay suffix artifacts verified, with 10,196 declaration groups and eight changed contracts equal. This is retained composition evidence, not a new generation run or whole-file byte equality. The older library drift is limited to the verified unchanged InProcessModuleInspect class and restored tool slots.

Historical native/installed links become 1,158/1,210; separate new-target installed/native remains 7/0. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Full public unique-owner denominator remains unknown; public discovery, per-owner precision, native/installed usage and necessary generation milestones remain open. Graphical discovery and Tractor prerequisites remain held unchanged; no support-module sweep, repeated generic audit or Alembic rerun.

Completed: native owners 4/4, returns 9/9 and owned geometry 1/1; actual installed focused run 1/1, return assertions 5/5, static exclusions 5/5 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +4/+4.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Check binary numeric attribute reads on points, primitives and vertices

Six already typed public hou.Geometry binary numeric attribute getters add six native and six installed owner links. Newly typed, existing-signature improvement and discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child captures twelve binary getter calls across point, primitive and vertex float/integer attributes on one owned four-point/two-triangle/six-vertex geometry. Each attribute has two components with distinct literal values. Default Float32/Int32 and explicit Float64/Int64 bytes are captured before length, decode and independent packed-byte checks; explicit64 output has twice the byte length. Native-endian standard widths =f/d/i/q are pinned. This proves conversion width, not 64-bit attribute storage precision.

Independent per-element attribValue two-tuples and fixture reference identities are captured before and after, in addition to bulk literal readbacks, positions and topology. Owned geometry is cleared after checks. No node creation, cook, file import, command or UI; zero audited nested-process attempts. Setup and helper readbacks earn no owner credit.

One actual installed focused check passes twelve return assertions and twelve wrong-type exclusions using the actual hou stub provider in the isolated uv consumer; all 2,165 source/wheel/consumer files match. Static exclusions are not native refusals. The unchanged two full installed profiles retain their previous 140 caller cases, 26 providers and RECORD/export proof; reused, not rerun. No build, installation, dependency or source-shadow validation.

All six SDK Python wrappers use *args/**kwargs with no Python defaults. The pinned HOM_Geometry.h declares Float32/Int32 dispatch defaults; actual omitted-argument bytes verify those widths. The initial packet was rejected before execution for assuming Python enum defaults and using only bulk helper readbacks; child, plan and launcher were archived before correction and separately reviewed. Only the admitted child is runtime evidence. The prior binary setter task explicitly excluded getter helper credit; its six owners are not counted again.

Finite two-component scalar attributes, default32 and explicit64 conversion only. No Float16/Int8/Int16, arrays, string attributes, malformed-input, arbitrary geometry, cross-endian or full inventory claim. Reuse current hou generation composition and affected public PDG generation unchanged; no support-module sweep or Alembic rerun.

Historical native/installed links become 1,164/1,216; separate new-target installed/native remains 7/0. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Full public unique-owner denominator remains unknown. Discovery, per-owner precision, native/installed usage and required generation milestones remain open; graphical and Tractor prerequisites remain held unchanged.

Completed: native owners 6/6, returns 12/12 and owned geometry 1/1; actual installed focused run 1/1, return assertions 12/12, static exclusions 12/12 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +6/+6.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Check copying and merging point, primitive and edge groups

Six already typed public hou.Geometry group-transfer owners add six native and six installed links. Newly typed, existing-signature improvement and discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child passes twelve returns across copyPoints/copyPrims/copyEdges/mergePoints/mergePrims/mergeEdges, each with omitted group and explicit source-owned selected group. One four-point/two-triangle donor and twelve fresh marker destinations make observed replacement versus append behavior discriminating. Exact point memberships, primitive-coordinate memberships and multiplicities, and edge endpoint pairs are retained before guards. No result-numbering, point-sharing, primitive traversal order, winding, attribute transfer or data-ID guarantee is inferred.

Thirteen donor snapshots preserve positions, topology and three group memberships after each target call. All thirteen owned geometries clear to zero point/primitive/vertex counts; scene, contexts, alarm, source/provider/default/keyword bindings and license endpoint are preserved. No node creation, cook, file operation, command or UI; zero audited nested-process attempts. Fixture and helper owners earn no new credit.

One actual installed focused run passes twelve return assertions and twelve wrong-source/group-type exclusions using the actual hou stub provider in the isolated uv consumer. All 2,165 source/wheel/consumer files match. Static exclusions are not native refusals. Existing two full installed profiles retain their prior 140 caller cases, 26 providers and RECORD/export proof; reused, not rerun. No build, install, dependency or source-shadow validation.

The six SDK wrappers explicitly bind geometry and nullable points/prims/edges defaults to distinct native targets. Omitted-group all-element behavior and copy replacement are finite observed results on this fixture, not universal promises for arbitrary geometry. The separate edge segments are checked against five literal donor edges or one selected edge. Existing group mutation/selection evidence is reused for fixture design only, with no duplicate transfer credit.

Finite valid source-owned groups and detached geometry only; no cross-geometry invalid arguments, readonly destinations, conflict policy, arbitrary topology, shared-point layout, file IO, attribute/data-ID semantics or full public inventory claim. Current hou/PDG generation and unchanged installed regressions are reused. No support-module sweep, repeated generic audit, Alembic rerun or unchanged prerequisite probe.

Historical native/installed links become 1,170/1,222; separate new-target installed/native remains 7/0. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures. Full public unique-owner denominator remains unknown; discovery, per-owner precision, native/installed usage and necessary generation milestones remain open. Graphical and Tractor prerequisites remain held unchanged.

Completed: native owners 6/6, returns 12/12 and owned geometries 13/13 and donor snapshots 13/13; actual installed focused run 1/1, return assertions 12/12, static exclusions 12/12 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +6/+6.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Preserve tuple results from geometry point normals

Geometry.pointNormals now preserves the documented tuple[Vector3, ...] return in its existing overlay and shipped declaration. Arguments, positional-only marker, bodies and unrelated declarations are unchanged. One existing-signature improvement; zero newly typed owners and zero discoveries. Cumulative newly typed unique owners remains 166.

The current installed baseline produced two exact assert-type failures plus the expected wrong-input exclusion. Its original harness report remains failed because the file diagnostics arrived in a different order; an independently reviewed exact-multiset disposition resolves only that order-sensitive gate without a checker retry.

Two actual licensed children are retained. The first returned tuple6/Vector3 but stopped because the fixture wrongly predicted positive normal signs. This is an oracle failure, not an SDK defect. Its original child/plan/launcher bytes and raw signed observations remain pinned. The separately reviewed changed-oracle run passes five calls: list, tuple, PointGroup and empty list/group. Exact outer tuple, Vector3/float components, lengths and independent absolute-component unit-axis multisets pass; orientation, winding and input ordering are unproved.

Six state snapshots preserve the passing fixture positions, topology and groups. Both attempts clean their owned geometry; scene, contexts, alarms, provider/source/default bindings, resource caps and licensing endpoint restore. No node, cook, file API, UI or audited nested process. Helpers earn no duplicate owner credit.

The changed hou overlay is checked through five existing cleanup suffix phases starting from the retained verified fresh-prefix output. All declaration groups and all non-import nodes match the shipped candidate, including the eight prior corrections and this ninth corrected contract; the previously classified import multiplicities remain unchanged. No unchanged frontend, PDG replay, unrelated bundled module or whole-public generation claim.

One reviewed own wheel changes only hou-stubs/__init__.pyi and RECORD relative to the preceding wheel, with 2,165 source files and all 2,168 RECORD entries checked. It is installed offline/no-dependencies through explicit uv --python into the existing isolated candidate consumer under standing own-package authority. No third-party dependency is installed.

Both actual installed profiles pass 154 caller files each, including 142 preserved prior additional files, the four recent metadata/geometry usage cohorts, two new point-normal callers and two core files. Each profile checks two tuple assertions, one new static exclusion, actual providers including hrecipes.rtypes, source/wheel/consumer bytes and exports. Static exclusions are not native refusals; source shadow checks earn no installed credit.

Historical native/installed links become 1,171/1,223; separate new-target installed/native stays 7/0. Coarse annotation cohorts remain 9,246 mapped / 593 selected; 498 live mappings and 499 frozen dispositions remain separate measures. Full public unique-owner denominator is unknown, all four milestones remain open, and held graphical/Tractor prerequisites are unchanged.

Completed: one existing signature corrected; native five/five calls in the changed-oracle attempt (one passing / two total attempts); generation five/five suffix phases and nine/nine selected contracts; installed two/two profiles, 154/154 callers per profile, two/two new tuple assertions and one/one new exclusion each, 2165/2165 files and 2168/2168 RECORD entries. Newly typed/discovery delta zero; signature improvement one; native/installed links +1/+1.

Resume: Select the next demonstrated direct public hou/pdg discovery, precision or finite usage gap under standing autonomy. Keep full unique-owner inventory, per-owner precision, finite native/installed usage and necessary generation milestones open; full public denominator remains unknown. Reuse unchanged evidence and held graphical/Tractor prerequisites. Sole writer, one two-core Hython child and 8 GiB gate, managed own-wheel validation, linear draft delivery and no merge; no new third-party dependencies.


### Check matrix transforms of geometry and selected primitives

Two already typed public Geometry transform owners gain two native and two actual installed links. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child captures three None returns: whole detached geometry, a first-primitive list, and a source-owned second-primitive group. Each fresh fixture contains six points and two disconnected triangles. A literal diagonal scale of 2, 3 and 4 is compared against independent literal expected coordinates, including unchanged unselected points. Six before/after geometry snapshots preserve topology/group membership, and the sixteen matrix components remain unchanged. All three geometries clear to zero counts; scene/contexts/alarm/source/provider/code bindings and licensed endpoint are preserved. No audited nested processes.

One actual installed focused check passes three return assertions and six invalid-argument exclusions. Actual hou provider and all 2,165 source/wheel/consumer files match current reviewed wheel. The two existing 154-file installed profiles retain 26 providers and RECORD/export proof under unchanged bytes; reused, not rerun. No build/install, source-shadow validation, generation rerun or third-party dependency.

Finite diagonal transforms of detached disconnected polygons only. No normal/attribute/data-ID, shared-point, rotation/translation convention, winding, packed/volume, invalid native arguments, file/cook/UI or arbitrary geometry guarantee. Static exclusions are checker refusals only. Setup/helper owners earn no additional owner credit.

Full public unique-owner denominator remains unknown and all four milestones remain open. Historical native/installed links become 1,173/1,225; cumulative newly typed 166 and separate new-target installed/native 7/0 unchanged. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Bounded saved-binding assessment found no demonstrated ready nonduplicate discovery or precision correction; it did not prove inventory exhausted or all unknowns prerequisite-held. Existing UI/Vulkan and Tractor deferrals remain unchanged.

Completed: native owners 2/2, returns 3/3 and owned geometries 3/3; actual installed focused run 1/1, return assertions 3/3, static exclusions 6/6 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +2/+2.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Check geometry serialization to bytes and loading from bytes

Two already typed public geometry byte serialization owners gain two native and two actual installed links. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners remains 166.

One licensed child captures Geometry.data returning exact nonempty bytes and Geometry.load returning None. One fresh detached six-point, two-disconnected-triangle donor with one primitive group and one empty destination check literal position/topology/group reconstruction and unchanged donor state. Three geometry state snapshots and cleanup of both owned geometries pass. Scene, contexts, alarm, source/code/provider identities and licensed endpoint are preserved; no audited nested processes.

One actual installed focused check passes two return assertions and three invalid-argument exclusions. Actual hou provider and all 2,165 source/wheel/consumer files match the existing reviewed wheel. Both existing 154-file full installed profiles retain 26 providers and RECORD/export evidence under unchanged bytes, reused without rerun. No build, installation, dependency, generation rerun or source-shadow validation.

One small trusted in-memory payload only. No geometry file operation, node creation, cook or UI. This does not establish stable encoding, deterministic serialization, arbitrary attribute/data-ID equivalence, invalid native inputs or arbitrary geometry support. The fixture payload size guard is a local resource bound, not an API limit. Static exclusions are checker refusals only; setup/helper owners earn no additional credit.

Historical native/installed links become 1,175/1,227; cumulative newly typed 166 and separate new-target installed/native 7/0 remain unchanged. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Full public unique-owner denominator is unknown; all four milestones remain open. Existing bounded saved-binding assessment does not establish inventory exhaustion. UI/Vulkan and Tractor deferrals remain held; no unchanged prerequisite probe or support-module sweep.

Completed: native owners 2/2, returns 2/2 and owned geometries 2/2; actual installed focused run 1/1, return assertions 2/2, static exclusions 3/3 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +2/+2.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Check volume creation, voxel values and voxel sizes

Five already typed public Geometry/Volume owners gain five native and five actual installed links. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners remains 166. Prior resolution and buffer-setter improvements earn no duplicate credit.

The first native attempt remains failed: all six target returns were captured and five event-level checks passed, but exact voxelSize comparison failed at (1.0,1.9999998807907104,3.0) versus mathematical (1,2,3). Its raw aggregate completion and all five method gates remain false. Four owners retain successful event-level evidence: default/explicit volume creation, writing 24 literal floats, reading the exact tuple with 24 indexed cross-checks and reading 96 independently packed native float32 bytes. Both original geometries cleared, with scene/context/alarm/source/provider/license controls preserved. Original final geometry/input-bounds post-states were not reached and remain unproved.

One separately reviewed narrow follow-up makes one selected voxelSize call. Its two volume creations and one setter call are three explicitly recorded setup calls with zero extra owner credit. Exact Vector3 and three finite float components are compared with literal (1,2,3) using rel_tol=2**-22 and abs_tol=0; raw errors and budgets are retained. Both final geometry states, input bounds and cleanup belong to fresh follow-up fixtures only. This is a finite rounding oracle, not an SDK defect or universal precision guarantee. No bulk getter, binary read or indexed-voxel replay was needed.

Across the two sequential licensed children there are seven selected invocations plus three uncredited repeated setup invocations of previously selected contracts. Five owner links are qualified from exact per-attempt observations; neither raw attempt is relabelled. Both attempts preserve process/resource/source/provider/scene/context/alarm/license controls; four owned geometry clear readbacks pass. No concurrent Hython children.

One actual installed focused check passes six return assertions and five static exclusions with actual hou provider and all 2,165 source/wheel/consumer files. The original passing check is reused without rerun. Both existing 154-file full profiles, 26 providers, RECORD/export and current generation proof are retained unchanged. No build/install/dependency, source shadow, full bulk replay or new framework.

Finite untapered scalar float volumes only; no integer/multichannel/packed/arbitrary precision, portable binary serialization, invalid native input, geometry file, cook, node or UI claim. Historical native/installed links become 1,180/1,232; cumulative newly typed 166 and separate new-target installed/native 7/0 remain unchanged. The 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate. Full public unique-owner denominator is unknown; all four milestones remain open and existing UI/Vulkan/Tractor deferrals remain held. No inventory exhaustion or support-module expansion claim.

Completed: qualified native owners 5/5; original returns captured 6/6 with event checks 5/6 and aggregate 0/1; changed-oracle selected call 1/1 and aggregate 1/1, three setup calls uncredited, four geometry clear readbacks. Actual installed run 1/1, assertions 6/6, exclusions 5/5, package files 2165/2165. Current typing/signature/discovery delta 0; native/installed links +5/+5.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Check volume minimum, maximum and average values

Six already typed public Volume aggregate methods gain six native and six actual installed links. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child reads twelve aggregate returns across six distinct public defining methods: computeMin/Max/Average and volumeMin/Max/Average, each with omitted channel and explicit channel=0. One fresh detached 2x3x4 scalar float volume contains 24 literal quarter-step values from -3 to 2.75. Independent literal minima -3.0, maxima 2.75 and means -0.125 pass with exact float returns. Before/after geometry ownership, single-primitive topology, bounds, resolution and all values remain as specified; one owned geometry clears. Source/code/provider/default, scene/context/alarm/process/license controls pass. Setup/readback methods earn no additional owner credit.

One actual installed focused run passes twelve return assertions and six wrong-channel-type exclusions, with actual hou provider and all 2,165 source/wheel/consumer files matching the current reviewed wheel. Both retained 154-file full profiles, 26 providers including hrecipes.rtypes, RECORD/export and affected generation proof are reused without rerun. No source-shadow validation, build, installation, dependency or generation replay.

Finite default-channel and explicit channel-zero scalar float fixture only. Exact extrema and mean here do not establish arbitrary numeric precision, integer-storage return types, multichannel/tapered/packed volumes or arbitrary geometry. SDK min/max documentation still mentions int-or-float whereas the existing annotation is float; this fixture does not resolve that broader return domain or earn signature credit. No invalid native input, file, node, cook or UI operation. Documented equivalent families remain distinct observed defining methods, not a runtime identity/alias claim. Static exclusions are checker refusals only.

Historical native/installed links become 1,186/1,238. Cumulative newly typed 166, separate new-target installed/native 7/0, 9,246 mapped and 593 selected coarse declarations, 498 live mappings and 499 frozen dispositions remain separate measures. Full public unique-owner denominator remains unknown and all four milestones remain open. Retained bounded assessment has not demonstrated a ready nonduplicate discovery/precision correction; it does not establish inventory exhaustion or that every unknown is held. Existing UI/Vulkan, Tractor and recursive Mapping deferrals remain held; no support-module sweep.

Completed: native owners 6/6, returns 12/12, omitted/explicit channel calls 6/6 each, owned geometry 1/1 and before/after states 2/2; actual installed focused run 1/1, return assertions 12/12, static exclusions 6/6 and file matches 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +6/+6.

Resume: Select and execute the next demonstrated direct public hou/pdg discovery, precision or finite usage gap, under standing autonomy. Reuse unchanged generation/native/installed evidence; full public unique-owner denominator remains unknown and all four milestones remain open. Preserve held graphical and Tractor prerequisites, sole writer, resource caps and linear draft delivery; no merge or third-party dependency.


### Determine whether volume minimum and maximum methods can return integers

The SDK permits int-or-float extrema and integer volume storage, while four existing Volume extrema annotations return float. This is a concrete precision uncertainty, not a demonstrated annotation defect. The prior scalar-float aggregate proof remains valid for its recorded fixture and does not settle integer storage.

One licensed read-only prerequisite child observed one fresh 2x2x2 volume with Float storage, one channel and all 34 intrinsic names. Five storage/type-related intrinsic value/read-only pairs were captured. volumetypeid is integer 1 and read-only. The writable selected fields are volumebordertype=streak and volumetypeinfo=none; no supported storage conversion follows from their writeability. The two exact installed node-help entries checked separately describe border/semantic metadata and a half-float option without establishing an integer producer. This bounded check does not exhaust all possible public producer routes.

No intrinsic write, integer producer, integer extrema call, signature correction, source overlay/generator change, build, install or new checker run. No private extension, ctypes, C++ injection, node, cook, external fixture or invented geometry payload. Zero newly typed, existing-signature, discovery, native-owner and installed-owner link deltas. Helper observations receive no extra owner credit.

The one owned geometry remains one volume with resolution 2x2x2, eight float zeroes and unchanged storage/channel observations, then clears to zero counts. Scene/context/alarm/source/code/default/provider/process/license controls pass. An earlier tuple-string capture bound was corrected before the first execution; archived original bytes and original NoGo remain separate. No retry was needed.

Existing current wheel, both actual installed full profiles, provider/RECORD/export and generation proof remain unchanged and retain their own finite scopes. No new installed validation is claimed for this native prerequisite. Historical native/installed links stay 1,186/1,238, cumulative newly typed unique owners 166 and separate new-target installed/native 7/0. Mapped 9,246 and selected 593 coarse declarations, 498 live mappings and 499 frozen dispositions are separate measures. Full public unique-owner denominator is unknown; all four milestones remain open, with UI/Vulkan and Tractor prerequisites held unchanged.

Completed: read-only packet 1/1, names 34/34, selected metadata pairs 5/5, owned clear 1/1. Supported integer producer 0/1; integer extrema cases executed 0/4. New checker/build/install runs 0; typing/signature/discovery/native-link/installed-link deltas all 0. The four return-domain questions remain unresolved.

Resume: Preserve the four potential extrema return-domain gaps until a primary-supported public integer-volume producer is established. Do not retry this unchanged read-only packet or guess storage mutations. Select and execute the next demonstrated safe public hou/pdg discovery, precision or finite usage gap under standing autonomy; full public unique-owner denominator remains unknown and all four milestones remain open. No merge, unrelated support module or new third-party dependency.


### Check volume voxel and storage reads using saved native evidence

Three already typed public Volume readers gain three first native links from explicitly qualified saved observations and three actual installed links. Newly typed/signature/discovery deltas are zero; cumulative newly typed unique owners stays 166. No new native run or invocation occurs in this task.

Volume.voxel reuses 24 completed integer-coordinate reads, each exact float equal to its literal quarter-step fixture value. The original attempt remains FAILED, all original aggregate method gates remain false and original final poststates remain unreached. Only completed indexed observations, exact source/code/provider binding and recorded cleanup qualify this owner; no mutation-preservation inference.

Volume.storageType initially returned exact EnumValue with name Float. Its final chained storageType().name() returned Float; no separately captured final EnumValue type or enum-constant identity/membership check exists. Volume.channelCount returned exact int 1 before and after on the saved scalar 2x2x2 Float fixture. These finite observations do not establish integer/multichannel storage or arbitrary volumes.

One actual installed focused check passes three return assertions and three checker-only argument exclusions against the actual hou provider and 2,165 matching source/wheel/consumer files. Both retained 154-file full profiles and 26 providers including hrecipes.rtypes, RECORD/export and necessary generation evidence are reused unchanged. No source-shadow validation, native rerun, wheel build, installation, dependency or full-profile replay.

Historical native/installed links become 1,189/1,241; cumulative newly typed 166, separate new-target installed/native 7/0, mapped coarse declarations 9,246 and selected coarse declarations 593, live mappings 498 and frozen dispositions 499 remain separate measures. Full public unique-owner denominator remains unknown. Four integer-extrema questions are unresolved: public integer producer 0/1 and integer cases 0/4; no annotation defect has been proved. UI/Vulkan, Tractor and recursive Mapping deferrals remain held. No inventory exhaustion or support-module sweep claim.

Completed: qualified saved native owners 3/3, voxel reads 24/24, initial EnumValue 1/1, final chained name 1/1, channel readbacks 2/2; current native runs/invocations 0. Actual installed focused run 1/1, return assertions 3/3, static exclusions 3/3, files 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +3/+3.

Resume: Continue the full public hou/pdg discovery, precision, finite usage and necessary generation goal under standing autonomy. Four integer-extrema questions remain at a primary-supported public integer-producer prerequisite; no unchanged retry or guessed mutation. Full public unique-owner denominator remains unknown and all four milestones remain open. No merge or third-party dependency.


### Check individual volume writes and index bounds

Two existing public Volume owners gain two first native and two actual installed links. Newly typed, existing-signature and public-owner discovery deltas are zero; cumulative newly typed unique owners remains 166.

One licensed child on a fresh detached scalar Float 2x3x4 volume observes eight exact bool isValidIndex results: two valid opposite corners and six single-axis negative/upper-bound coordinates. Two setVoxel calls target only valid corners, return exact None and change the intended cell to 8.5 then -9.25. Complete 24-float readbacks match independently written literal expectations after each write; the other cells retain their specified values. Four geometry snapshots preserve one primitive, source-owned volume, resolution and bounds; one owned geometry clears. Setup/readback helpers earn no additional owner credit. Geometry-wrapper equality is recorded only, not asserted.

One actual installed focused run passes four return assertions and three exact checker-only argument exclusions, actual hou provider and 2,165 source/wheel/consumer byte matches. Both retained 154-file full profiles, 26 providers including hrecipes.rtypes, RECORD/export and necessary generation evidence are reused unchanged. No build, installation, dependency or full-profile replay; source shadow checks do not count.

Finite tuple-indexed scalar Float bounds and corner writes only. No invalid native setter calls or exception guarantee, list dispatch, arbitrary numeric precision, integer/multichannel/tapered/packed storage, storage conversion, node/cook/file/UI or support-module expansion. Static exclusions prove checker refusals only.

Historical native/installed links become 1,191/1,243; cumulative newly typed 166, separate new-target installed/native 7/0, mapped 9,246 and selected 593 coarse declarations, live 498 mappings and frozen 499 dispositions remain distinct measures. Full public unique-owner denominator is unknown; all four milestones remain open. Four integer-extrema questions remain unresolved, supported public integer producer 0/1 and integer cases 0/4, no annotation defect proved. Retained bounded priority assessment does not prove inventory exhaustion. Existing UI/Vulkan, Tractor and recursive Mapping deferrals remain held.

Completed: native owners 2/2, returns 10/10, bool bounds 8/8, corner writes 2/2, full voxel write poststates 2/2, geometry snapshots 4/4, owned geometry 1/1. Actual installed focused check 1/1, return assertions 4/4, static exclusions 3/3, matching files 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +2/+2.

Resume: Continue the full public hou/pdg discovery, precision, finite usage and necessary generation goal under standing autonomy. Four integer-extrema questions remain at a primary-supported public integer-producer prerequisite; no unchanged retry or guessed mutation. Full public unique-owner denominator remains unknown and all four milestones remain open. No merge or third-party dependency.


### Check volume window metadata updates and reset

Ten existing public Volume window metadata owners gain ten first native and ten actual installed links. Newly typed, existing-signature and public-owner discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child observes 21 target calls on one detached scalar Float volume: two exact None clearWindow returns, three exact bool hasWindow states (cleared False, explicit True, restored False), four Vector3 getters with three float components at cleared baseline/immediate setter readback/restored baseline, and four exact None setter returns. Each immediate getter matches its distinct independent literal payload; restored getters equal their measured cleared baselines. Three geometry snapshots preserve the one source-owned volume, resolution and all 24 literal voxel values; one owned geometry clears. Geometry-wrapper equality is observation only; setup/readback helpers earn no extra owner credit.

One actual installed focused check passes ten return assertions and ten exact checker-only wrong-argument exclusions, actual hou provider and all 2,165 source/wheel/consumer byte matches. Both retained 154-file full profiles, 26 providers including hrecipes.rtypes, RECORD/export and necessary generation evidence are reused unchanged. No source-shadow validation, build, installation, dependency or full-profile replay.

Finite scalar Float window metadata update/reset cases only. Default component values are measured baseline observations, not an invented universal default. Immediate corresponding getter readbacks do not prove simultaneous independence of the four fields, world-space bounds, graphical display, arbitrary volumes, integer/multichannel/tapered storage or invalid native exceptions. No node, cook, file, graphical initialization, intrinsic mutation or support-module expansion. Static exclusions prove checker refusals only.

Historical native/installed links become 1,201/1,253. Cumulative newly typed 166, separate new-target installed/native 7/0, mapped 9,246 and selected 593 coarse declarations, live 498 mappings and frozen 499 dispositions remain separate measures. Full public unique-owner denominator is unknown; all four milestones remain open. Four integer-extrema questions are unresolved at supported public integer producer 0/1 and integer cases 0/4, no annotation defect proved; window metadata is not integer-storage conversion. Retained bounded priority assessment does not establish inventory exhaustion. UI/Vulkan, Tractor and recursive Mapping prerequisites remain held.

Completed: native owners 10/10, returns 21/21, literal setter/readback pairs 4/4, reset getter baselines 4/4, window flags 3/3, clear calls 2/2, fixture snapshots 3/3 and owned geometry 1/1. Actual installed focused check 1/1, return assertions 10/10, static exclusions 10/10, matching files 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +10/+10.

Resume: Continue the full public hou/pdg discovery, precision, finite usage and necessary generation goal under standing autonomy. Four integer-extrema questions remain at a primary-supported public integer-producer prerequisite; no unchanged retry or guessed mutation. Full public unique-owner denominator remains unknown and all four milestones remain open. No merge or third-party dependency.


### Check volume sample positions and gradient direction

Three existing public Volume spatial readers gain three first native and three actual installed links. Newly typed, existing-signature and public-owner discovery deltas are zero; cumulative newly typed unique owners stays 166.

One licensed child observes eight target returns on a detached scalar Float 4x4x4 volume with 64 explicit quarter-step values representing the linear field x+2y+4z. Two indexToPos calls return independently specified interior center Vector3 values. Four sample calls at separate literal positions return the independent exact dyadic scalar expectations. Two gradient calls return finite three-float Vector3 values with positive x component and increasing direction ratios 1:2:4 under a predeclared relative tolerance 2^-20 and absolute tolerance 0; gradient magnitude is unclaimed. Source-owned volume, bounds, resolution and every literal voxel value remain unchanged across two fully captured 64-value states; one geometry clears. Geometry-wrapper equality is observation only, setup/readbacks earn no additional owner credit.

One actual installed focused run passes three return assertions and three exact checker-only wrong-argument exclusions, actual hou provider and all 2,165 source/wheel/consumer byte matches. Both retained 154-file full profiles, 26 providers including hrecipes.rtypes, RECORD/export and necessary generation proof are reused unchanged. No source-shadow validation, build, installation, new dependency or full-profile replay.

Finite tuple-input interior scalar Float linear-field cases only. Direction tolerance is declared for this fixture and is not a general floating error bound; no gradient-magnitude, arbitrary precision, boundary-condition, invalid native exception, integer/multichannel/tapered volume or complete sampling guarantee. No node, cook, file, graphical initialization, intrinsic mutation or support-module expansion. Static exclusions prove checker refusals only.

Historical native/installed links become 1,204/1,256. Cumulative newly typed 166, separate new-target installed/native 7/0, mapped 9,246 and selected 593 coarse declarations, live 498 mappings and frozen 499 dispositions remain separate measures. Full public unique-owner denominator is unknown and all four milestones stay open. Four integer-extrema questions remain supported public integer producer 0/1 and integer cases 0/4, no annotation defect proved. No unchanged retry, guessed conversion or invented integer geometry. Retained bounded priority assessment does not establish inventory exhaustion. UI/Vulkan, Tractor and recursive Mapping prerequisites remain held.

Completed: native owners 3/3, returns 8/8, center positions 2/2, independent scalar samples 4/4, finite positive gradient directions 2/2, complete 64-value states 2/2, one owned geometry clear 1/1. Actual installed focused check 1/1, return assertions 3/3, static exclusions 3/3, matching files 2165/2165. Newly typed/signature/discovery delta 0; native/installed links +3/+3.

Resume: Continue the full public hou/pdg discovery, precision, finite usage and necessary generation goal under standing autonomy. Four integer-extrema questions remain at a primary-supported public integer-producer prerequisite; no unchanged retry or guessed mutation. Full public unique-owner denominator remains unknown and all four milestones remain open. No merge or third-party dependency.


### Check whether integer VDB conversion preserves dense volume storage

Two exact shipped node types supply 63 parameter templates and static menu identifiers; menu generators were not executed. The read-only metadata proof has one preserved failed category guard followed by one changed successful run; r3 was held and never executed. The parent helper established insufficient documentary storage-preservation specification, not route rejection. Metadata/helper observations earn no new owner/type/usage credit.

One separately reviewed licensed two-core child executes two public geometry verbs on three detached geometries. The intermediate primitive is Int VDB with eight active voxels, active resolution 2x2x2 and exclusive active bounds (0,0,0)..(2,2,2). Both count and extent were bounded before dense conversion. The converted primitive is dense Volume with Float storage. This exact route does not establish an integer dense producer; no extrema calls or annotation correction follow. It does not rule out other public routes.

Two complete literal eight-value source states and both verb configuration readbacks are preserved; all three geometries clear to zero counts. Geometry-wrapper equality is observed false and is not an ownership gate. Retained primitive membership, code/default/provider, source custody, scene/context/alarm/process/license-endpoint controls pass. Original unexecuted conversion NoGo and repaired admission bytes remain immutable.

No annotations, shipped stubs, generator, current own wheel or consumer change. No new checker, build, installation, third-party dependency or unaffected native replay. Prior actual installed full profiles and byte/provider/export/RECORD evidence retain their original finite scopes; no installed proof is claimed for this prerequisite. Newly typed, existing-signature, public-owner discovery, native/installed owner-link deltas are zero.

Historical native/installed links remain1204/1256 and cumulative newly typed166; separate new-target installed/native7/0. Mapped9246 and selected593 coarse declarations, live498 mappings and frozen499 dispositions are separate measures. Full public unique-owner denominator remains unknown and all four completion milestones remain open. Existing UI/Vulkan, Tractor and recursive Mapping limits remain unchanged.

Completed: metadata types2/2 and templates63/63, one failed and one successful metadata attempt; conversion packet1/1 with operations2/2, integer VDB witness1/1, bounded region1/1 and clears3/3. Integer dense producer0/1 and integer extrema owners0/4 (returns0/8) remain unresolved. Typing/signature/discovery/native/installed-link deltas0.

Resume: Keep the four integer-extrema precision questions open with this exact negative route evidence. No unchanged conversion retry, guessed storage mutation or global route rejection. At the next boundary assess a distinct supported correction or concrete discovery lead; otherwise continue the preserved reviewed finite volume-slice task. Full public hou/pdg discovery, precision, usage and necessary generation milestones remain open; unique denominator unknown. No merge or unrelated module/dependency.


### Check volume slice reads and writes

Three existing public Volume slice owners gain first native and installed links with zero typing, signature or discovery credit. Six fresh target calls cover only setVoxelSlice and voxelSliceAsString across xy/xz/yz. The third owner voxelSlice uses eight qualified saved one-voxel tuple observations from four prior buffer forms in one historical attempt, not eight new calls or multi-voxel ordering evidence.

One fresh licensed child owns three scalar Float 2x3x4 fixtures with 24 literal baseline values. Each tuple setter returns None and changes only the independently specified plane at index1, with complete 24-value before/after-write states. Three byte readers return 24/32/48 bytes; guarded actual struct builtins decode 6/8/12 finite floats equal to independent literal payloads. Payloads, topology, ownership, bounds and resolution pass; three geometries clear. The complete after-write state precedes the byte read; no separate post-reader purity state is claimed. Geometry-wrapper equality is observation only. Provider/code/default/scene/context/alarm/source/process/license controls pass.

One actual installed focused check passes 3 return assertions, 3 exact checker-only argument exclusions, actual hou provider and 2165 source/wheel/consumer byte matches. Current wheel, both prior 154-file full profiles, 26 providers including hrecipes.rtypes,RECORD/export and generation proof are reused unchanged. No build/install/dependency/full-profile replay. Static exclusions prove checker refusals only.

Finite tuple-write/scalar Float plane cases and current-host 32-bit float byte reads only. No list-write, arbitrary byte portability, integer/multichannel volumes, unsupported native inputs/exceptions, every slice boundary or saved-reader multi-voxel ordering guarantee. No node/cook/file/UI/intrinsic mutation/support-module expansion. The original native/installed NoGo packets were never run; corrected scope and baseline/config pins were separately admitted.

Historical links become 1207 native/1259 installed; cumulative newly typed 166 and separate new-target installed/native 7/0. Mapped 9246 and selected 593 coarse declarations, 498 live mapping dispositions/499 frozen cohort are separate measures. Full public unique-owner denominator unknown; four milestones open. Four integer-extrema questions remain: exact Int VDB conversion yields dense Float, integer dense producer 0/1/extrema 0/4. Existing UI/Vulkan, Tractor and recursive Mapping limits unchanged. No inventory exhaustion claim.

Completed: fresh native owners 2/2 and returns 6/6, saved owner 1/1 and observations 8/8 with zero new executions, combined owner links 3/3, before/after-write full states 6/6, byte decodes 3/3, clears 3/3; actual installed assertions 3/3, exclusions 3/3 and bytes 2165/2165. New typing/signature/discovery 0, native/installed links +3/+3.

Resume: Continue the full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation goal under standing autonomy. Preserve the tested Int VDB-to-dense Float result and four integer-extrema questions; no unchanged route retry or guessed settings. At the next boundary select a specific supported correction/discovery lead before further usage-only work; full public unique-owner denominator remains unknown and all four milestones open. No merge or unrelated dependency/module.


### Check volume transforms and origin ownership

Three already typed public Volume methods gain their first native and actual installed evidence links. One detached scalar Float volume has resolution 2x3x4 and 24 literal values. Three fresh calls check an explicit diagonal Matrix4, all nine returned Matrix3 components, independently specified bounds and the retained origin point. The stored values, topology, resolution and input matrix remain unchanged. The one geometry clears. Geometry-wrapper equality is an observation only. Source, defaults, providers, scene, contexts, alarm, process and license controls pass.

One actual installed focused checker passes three return assertions and three precise static exclusions, verifies the actual hou provider and matches all 2,165 source, wheel and consumer files. The current wheel, both retained 154-file profiles with 26 providers including hrecipes.rtypes, RECORD, exports and necessary generation evidence keep their original scopes. No build, installation, new dependency or full-profile replay occurred. Source shadow checks receive no installed credit. Static exclusions prove checker refusals only.

This is one finite nonuniform diagonal scale case. Translation, rotation, shear, taper, arbitrary transform conventions, invalid native inputs and constructor behavior remain unproved. Helpers earn no owner credit. No node, cook, file, graphical UI, intrinsic write or unrelated support module is exercised.

Historical native and installed links become 1,210 and 1,262. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners remains 166. Separate new-target installed/native links remain 7/0. Coarse mapped and selected declarations remain 9,246 and 593; live mapping dispositions and the frozen cohort remain 498 and 499. The full public unique-owner denominator is unknown and all four completion milestones remain open. No integer dense producer or integer extrema owner has been proved: the tested Int VDB converts to a dense Float volume. UI/Vulkan, Tractor and recursive Mapping limits remain unchanged. The bounded comparison of ten Volume declarations found no new defect; it does not establish inventory exhaustion.

Completed: native owners 3/3 and returns 3/3, complete 24-value states 2/2,16 Matrix4 components before/after and 9 Matrix3 components, retained origin membership 1/1, clear 1/1; actual installed assertions 3/3, exclusions 3/3, bytes 2165/2165. Native/installed links +3/+3; typing/signature/discovery 0.

Resume: Continue the full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation goal under standing autonomy. Preserve the tested Int VDB-to-dense Float result and four integer-extrema questions; no unchanged route retry or guessed settings. At the next boundary select a specific supported correction/discovery lead before further usage-only work; full public unique-owner denominator remains unknown and all four milestones open. No merge or unrelated dependency/module.


### Check volume window sizes and shape flags

Six already typed public Volume methods gain first native and actual installed evidence links. One detached scalar Float volume has resolution 2x3x4 and 24 literal values. dataWindowSize returns Vector3 with independent components (2,3,4) in the default state, (1,6,12) after window scale (0.5,2,3), and (2,3,4) after clearing. Five other fresh calls return exact False for isSDF and isHeightField, finite floats 1.0 for both tapers, and the public Smoke visualization enum. These are eight selected returns across six owners. Streak border and visualization metadata are captured independently; the latter encoding is retained without guessing its meaning.

Three complete fixture states preserve all 24 values, resolution, topology, bounds, origin and primitive membership. Window presence and scale match the default, changed and restored expectations. The one geometry clears; source, defaults, providers, enum bindings, scene, contexts, alarm, process and license controls pass. Geometry-wrapper equality is an observation only. Window setters, presence, scale reads, clear and other supporting methods earn no repeat owner credit; the earlier ten-owner window lifecycle remains under its original evidence.

One actual installed focused checker passes six return assertions and six precise unexpected-argument exclusions, verifies the actual hou provider and matches all 2,165 source, wheel and consumer files. The current wheel, both retained 154-file full profiles with 26 providers including hrecipes.rtypes, RECORD, exports and necessary generation evidence keep their original scopes. No build, installation, new dependency or full-profile replay occurred. Source shadow checks receive no installed credit; static exclusions prove checker refusals only.

One finite default-shape scalar Float fixture and one explicit window-scale change only. Positive SDF and heightfield cases, alternate visualization, non-unit tapers, arbitrary window combinations, invalid native inputs and constructor behavior remain unproved. No intrinsic write, node, cook, file, graphical UI or unrelated support module is exercised.

Historical native and installed links become 1,216 and 1,268. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed unique owners remains 166. Separate new-target installed/native links remain 7/0. Coarse mapped and selected declarations remain 9,246 and 593; live mapping dispositions and the frozen cohort remain 498 and 499. The full public unique-owner denominator is unknown and all four completion milestones remain open. The exact Int VDB route yields a dense Float volume; no integer dense producer or integer extrema owner is proved. UI/Vulkan, Tractor and recursive Mapping limits remain unchanged. The bounded ten-Volume declaration comparison found no new defect; this is not inventory exhaustion.

Completed: native owners 6/6 and returns 8/8, independent window sizes 3/3, complete 24-value states 3/3, five default-shape returns and one clear; actual installed assertions 6/6, exclusions 6/6, bytes 2165/2165. Native/installed links +6/+6; typing/signature/discovery 0.

Resume: Continue the full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation goal under standing autonomy. Preserve the tested Int VDB-to-dense Float result and four integer-extrema questions; no unchanged route retry or guessed settings. At the next boundary select a specific supported correction/discovery lead before further usage-only work; full public unique-owner denominator remains unknown and all four milestones open. No merge or unrelated dependency/module.


### Check integer VDB voxel-range reads

Five already typed public VDB methods gain first native and actual installed links through eight explicit returns. Three metadata methods are called before and after two range readers. One detached Float 2x2x2 source with eight literal values (-4,-3,-2,-1,1,2,3,4) is converted once to Int VDB using the exact previously admitted public convertvdb configuration. No second dense conversion is repeated. The generic Int dispatch is independently specified by HOM_VDB.h.

The converted VDB reports the public Int enum, active count8 and exclusive box (0,0,0)..(2,2,2) before and after reads. voxelRangeAsInt and voxelRange each return eight exact ints matching the independent literal multiset. Observed order is retained without a general ordering claim. All original source values, bounds, resolution, topology, origin and membership remain intact; destination ownership/topology/origin are retained. Both geometries clear. The first reviewed attempt stopped before selected calls on an unsupported converted-point world-zero assumption. Its observed (-0.5,-0.5,-0.5), complete cleanup and all original bytes are retained. The separately reviewed r2 instead checks finite bounded converted starting position and preservation across reads; it does not replace the oracle with the observed number. Two new native children and two producer operations total: one failed setup, one passing fixture; no installed rerun. Source/default/provider/parameter/scene/context/alarm/process/license controls pass. Setup, conversion and helper reads earn no extra owner credit; prior producer observations receive no duplicate credit.

One actual installed focused checker passes five return assertions and five precise missing/unexpected argument exclusions, verifies the actual hou provider and matches all2165 source/wheel/consumer files. The unchanged wheel, both retained154-file full profiles with26providers including hrecipes.rtypes, RECORD/exports and necessary generation evidence keep their original scopes. No build, installation, dependency or full-profile replay. Source shadow receives no installed credit and static exclusions prove checker refusals only.

One finite scalar Int2cube and its full admitted active box only. Other storage dispatches, arbitrary bounds, ordering, interpolation and conversion overloads are unproved. No node, cook, file, graphical UI, intrinsic write or unrelated support module. The exact prior Int-VDB-to-dense route returned Float; integer dense storage and four Volume int-or-float extrema domains remain unresolved. This task supplies no new annotation defect or producer-absence conclusion.

Historical native and installed links become1221 and1273. Newly typed, existing-signature and discovery deltas are zero; cumulative newly typed166, separate new-target installed/native7/0. Coarse mapped/selected declarations remain9246/593; live mapping dispositions/frozen cohort498/499. Full public unique-owner denominator remains unknown and all four completion milestones open. Bounded source priority review found no ready nonduplicate correction/discovery displaced; this does not establish inventory exhaustion. UI/Vulkan, Tractor and recursive Mapping limits remain unchanged.

Completed: native owners5/5, returns8/8, integer ranges2/2, before/after metadata6/6, complete source states2/2 and clears2/2; actual installed assertions5/5, exclusions5/5, bytes2165/2165. Native/installed links+5/+5; typing/signature/discovery0.

Resume: Continue the full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation goal under standing autonomy. Preserve the tested Int VDB-to-dense Float result and four integer-extrema questions; no unchanged route retry or guessed settings. At the next boundary select a specific supported correction/discovery lead before further usage-only work; full public unique-owner denominator remains unknown and all four milestones open. No merge or unrelated dependency/module.


### Check scalar Float VDB values and sample positions

Eight already typed public VDB methods gain first native and actual installed usage links through eleven explicit returns. One detached Float source with resolution 2x2x2 and the eight literal values (-4,-3,-2,-1,1,2,3,4) is converted once to Float VDB through the validated public convertvdb configuration. Active statistics return minimum -4.0, maximum 4.0 and average 0.0. The full Float range contains eight exact floats matching the independent literal multiset, without a general ordering claim.

The voxel-size vector has components (1,1,1), independently derived from the original two-unit dense extent and resolution 2. Opposite index positions (0,0,0) and (1,1,1) return cell centres (-0.5,-0.5,-0.5) and (0.5,0.5,0.5). Voxel values at those indices and samples at those literal centres return -4.0 and 4.0. Sample and voxel expectations come from the independent source literals, not other target outputs. All original source data, bounds, resolution, topology, point identity and origin are preserved. Destination Float storage, active count 8, exclusive box 0..2, topology, point identity and finite starting position are preserved. Both geometries clear and all source, defaults, providers, parameter, scene, context, alarm, process and license controls pass.

One new native child performs one producer operation and eleven selected calls across eight owners. Supporting metadata, conversion and cleanup earn no extra credit. The earlier integer-range task failed an unsupported world-zero requirement before its selected calls; those historical bytes remain pinned, and this task preserves the converted starting position without imposing or fitting a numeric value. No old native attempt is repeated or counted as a new Float result.

One actual installed focused checker passes eight return assertions and eight precise missing/unexpected argument exclusions, verifies the actual hou provider and matches all 2,165 source, wheel and consumer files. The unchanged wheel, both retained 154-file full profiles with 26 providers including hrecipes.rtypes, RECORD, exports and necessary generation proof retain their original scopes. No build, installation, new dependency or full-profile replay. Source shadow receives no installed credit; static exclusions prove checker refusals only.

One finite scalar Float 2x2x2 fixture and its full active box, unit voxel size and two opposite cell centres only. Arbitrary positions, interpolation away from centres, other storage branches, range ordering, arbitrary ranges and conversion overloads remain unproved. No second dense conversion, node, cook, intrinsic write, graphical UI, file or unrelated support module. The exact prior Int-VDB-to-dense route returned Float, leaving four Volume integer-return domains and the public integer dense producer unresolved.

Historical native and installed links become 1,229 and 1,281. Newly typed, signature-improvement and discovery deltas are zero; cumulative newly typed owners remains 166. Separate new-target installed/native links remain 7/0. Coarse mapped and selected declarations remain 9,246 and 593; live mapping dispositions and frozen cohort remain 498 and 499. Full public unique-owner denominator remains unknown and all four milestones open. Bounded primary-source comparison found no ready nonduplicate annotation/discovery repair displaced; this is not inventory exhaustion. UI/Vulkan, Tractor and recursive Mapping limits remain unchanged.

Completed: native owners 8/8, returns 11/11, statistics 3/3, range 1/1, voxel size 1/1, index centres 2/2, voxel/sample values 4/4, source/destination states 2/2 and clears 2/2; installed assertions 8/8, exclusions 8/8 and bytes 2165/2165. Native/installed links +8/+8; typing/signature/discovery 0.

Resume: Continue the full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation goal under standing autonomy. Preserve the tested Int VDB-to-dense Float result and four integer-extrema questions; no unchanged route retry or guessed settings. At the next boundary select a specific supported correction/discovery lead before further usage-only work; full public unique-owner denominator remains unknown and all four milestones open. No merge or unrelated dependency/module.


### Inspect dense volume storage in a geometry file

Two already typed public Geometry methods gain finite native and actual installed usage links. One fresh detached 2x2x2 Float Volume with eight independent literal values (-4,-3,-2,-1,1,2,3,4) is saved once to a new regular owned .geo file and that exact unchanged file is loaded once into a second detached Geometry. Both selected returns are None. Two donor states and the loaded destination independently match all original literal values, resolution, bounds, origin and one-point/one-primitive/one-vertex topology; both geometries clear.

The exact writer file is 1,668 bytes, SHA256 501f7987416e97cdfd0efea3431ff3e4becb2ff4c330c502f0f81af672adc511. All 153 JSON nodes are captured without truncation. The actual Volume record uses sharedvoxels/sharedprimitivedata and has no explicit storage field in this finite record; point attribute storage entries belong to P. Voxel data uses integer-looking JSON numerals but the unchanged load returns Float storage. This establishes neither integer encoding nor an integer producer or annotation defect. No file field is modified or invented. Raw file is retained off-tree and fingerprinted. Regular/non-symlink identity, size and exact bytes/hash pass immediately before and after load.

One new licensed two-core native child passes two selected calls with preserved source/code/provider/default, scene/context/alarm/process/license checks. Original packet received prelaunch NoGo for incomplete-capture qualification and file-identity rechecks; fresh r2 repaired both and passed separate admission. The original and draft bytes remain pinned. The rejected original was never executed: one current runtime attempt passed, zero runtime failures.

One actual installed focused checker passes two None-return assertions and two precise invalid-path-type exclusions. Actual hou provider and all 2,165 source/wheel/consumer files match the unchanged reviewed wheel. Both 154-file full profiles retain 26 providers including hrecipes.rtypes and RECORD/export/generation evidence within their original scopes. No build, install, new dependency, full-profile replay or source-shadow installed credit; static exclusions are not native refusals.

Only one self-produced Float dense 2x2x2 file is established. No arbitrary format, path, malformed/native-error behavior, stable serialization encoding, integer/vector producer, metadata mutation, extrema call, node, cook, graphical UI or support-module expansion. Four documented int-or-float Volume return domains remain unresolved. This direct annotation-prerequisite assessment was prioritized before another usage-only slice; it is a finite negative specification result, not a rejection of every serialization or integer route.

Historical native/installed links become 1,231/1,283; newly typed, existing-signature and discovery deltas zero, cumulative newly typed 166. Separate new-target installed/native 7/0; mapped 9,246/9,246 and selected 593/593 pass coarse annotations. Live 498 mapping dispositions and frozen 499 cohort are not missing types. Full public unique-owner denominator remains unknown and all four milestones open. UI/Vulkan, Tractor and recursive Mapping prerequisites stay unchanged.

Completed: native owners 2/2, returns 2/2, exact file write/load 1/1, JSON nodes 153/153, donor states 2/2, loaded destination 1/1, clears 2/2; installed assertions 2/2, exclusions 2/2, bytes 2165/2165. Native/installed links +2/+2; typing/signature/discovery zero.

Resume: Continue full public hou/pdg discovery, annotation precision, finite native/actual-installed usage and necessary generation work under standing autonomy. This specific supported serialization lead exposes no integer storage token; retain the Float file and earlier Int VDB-to-dense Float result without replay. Four extrema domains remain open, not an all-work blocker. Select the next concrete supported direct public task; no guessed serialization field, merge, dependency or unrelated module. Full unique-owner denominator remains unknown and all four milestones open.


### Check vector VDB values and shape reads

Ten already typed direct public VDB methods gain first native and actual installed links. One detached Float 2x2x2 source with eight literal values (-4,-3,-2,-1,1,2,3,4) is converted once with the supported vec3f token, precision 32 and class No Change. The Vector3 VDB retains eight active voxels, resolution 2x2x2 and exclusive box 0..2. All eight range vectors and their 24 components match the independent literal triple multiset (v,v,v), with no range-order claim. Samples at independently specified opposite centres (-.5,-.5,-.5) and (.5,.5,.5) are (-4,-4,-4) and (4,4,4); both complete vectors precede numerical checks.

Three flags isEmpty/isHeightField/isSDF are False, taper is exact float 1.0, and all nine Matrix3 scale/rotation components match the predeclared unit axis-aligned fixture hypothesis. The exact public data-type enum is Vec3f, matching vector Float 32 storage. Visualization is observed as the actual extension-bound Smoke enum initially and at preservation recheck, without fitting or assuming that mode beforehand. vertex(0) and vertex(-1) return actual Vertex objects whose point and primitive belong to the retained owned VDB. No wrapper-identity oracle or invalid native call.

One new licensed two-core child passes thirteen explicit selected returns across ten owners: range 1, samples 2, flags 3, taper 1, matrix 1, data-type enum 1, visualization 2 and vertex 2. Both visualization invocations are recorded, but its repeated return earns no second owner link. All original dense values/bounds/resolution/topology/origin and destination storage/active extent/topology/starting point are preserved around selected reads; both geometries clear. Source/default/provider/parameter/scene/context/alarm/process/license controls pass. No failed current runtime attempt or unchanged native replay.

One actual installed focused checker passes ten return assertions and ten precise missing/unexpected-argument exclusions, actual hou provider and all 2,165 source/wheel/consumer byte matches. The unchanged reviewed wheel, both retained 154-file full profiles with 26 providers including hrecipes.rtypes, RECORD/export and necessary generation proof retain original scopes. No build, install, dependency or full-profile replay. Source shadow earns no installed credit; static exclusions are not native refusals.

Finite vector Float 32 2x2x2 range, two opposite centres, untapered unit transform, two legal indices and observed visualization only. Other storage/ranges/order/interpolation, transforms, modes, invalid native errors or arbitrary shapes remain unproved. The stale taper prose says int while the SDK C++ return is double and shipped annotation is already float; observed float does not earn a correction. The specific public .geo storage-prerequisite assessment was completed before this usage family and produced no integer token or producer. Four Volume extrema domains remain unresolved; no guessed serialization field, file mutation or global route rejection. No node, cook, UI, file operation or unrelated support module.

Historical native/installed links become 1,241/1,293. Newly typed, signature-improvement and discovery deltas zero; cumulative newly typed unique owners 166. Separate new-target installed/native 7/0; coarse mapped 9246/9246 and selected 593/593. Live 498 mapping dispositions and frozen 499 cohort are not missing types. Full public unique-owner denominator remains unknown and all four milestones open. This coherent family groups ten readers into one tiny producer, without claiming inventory exhaustion or dropping graphical/Tractor/recursive-Mapping deferrals.

Completed: native owners 10/10, returns 13/13, range vectors 8/8/components 24/24, samples 2/2, flags 3/3, matrix 9/9, visualization 2/2, vertices 2/2, source/destination states 2/2 and clears 2/2; installed assertions 10/10, exclusions 10/10 and bytes 2165/2165. Native/installed links +10/+10; typing/signature/discovery zero.

Resume: Continue full public hou/pdg discovery, annotation precision, native/actual-installed usage and necessary generation work under standing autonomy. Assess the two remaining direct VDB read gaps in this finite saved cohort, gradient and voxelRangeAsBool, using exact primary contracts and supported bounded producers before selecting execution; this is not full public inventory completion. Preserve four unresolved integer Volume domains, tested Float serialization and prior Int VDB-to-dense Float evidence without unchanged replay or guessed fields. Full public unique-owner denominator remains unknown and all four milestones open. No merge, third-party dependency or unrelated support module.


### VDB gradient and Boolean range observations

Native attempt failed after 16.913831542013213 seconds on the predeclared Boolean range hypothesis. One 64-value positive Float affine donor was converted to separate Float and Boolean VDBs. Both actual public storage bindings, 64 active voxels, resolution 4x4x4 and exclusive index bounds 0..4 passed before selected reads. The Boolean range reader returned the complete actual empty tuple, contradicting the expected 64 values. No Boolean values were returned, so their truth conversion was not measured. The tuple result does not contradict tuple[bool,...] typing; no annotation defect or API-wide rejection follows.

Two gradient calls returned complete actual Vector3 values (1,2,4) at (0,0,0) and (.125,-.125,.125), satisfying the independently predeclared direction ratios under relative tolerance 2^-20 and absolute tolerance zero. No magnitude claim. The later Boolean assertion prevented both destination-after metadata observations. Both native method gates remain incomplete and neither owner earns a native evidence link. Original donor values/bounds/resolution/topology/origin were preserved in both states; both verb configurations, all 40 source/default bindings and provider/input controls passed, all three geometries cleared, scene/context/alarm/process/license custody restored. One failed attempt, no retry.

One actual installed managed-consumer check passed two return assertions and two exact argument-type exclusions, actual hou provider and all 2,165 unchanged source/wheel/consumer byte matches. The unchanged wheel, both retained full profiles with 154 files/26 providers including hrecipes.rtypes, RECORD/export and necessary generation evidence keep their original scopes. No checker replay, build or installation. Source shadow earns no installed credit; static exclusions are not native refusals.

The installed owners gain two first static links only. Historical native/installed links become 1,241/1,295; current deltas 0/+2. Newly typed, existing-signature-improvement and discovery deltas zero; cumulative newly typed unique owners 166. This task remains incomplete: native owner acceptance 0/2, selected hypotheses 2/3, destination-after metadata 0/2. An empty tuple is recorded as an unexpected observation, not adopted as a successful oracle.

Primary HOM documentation describes range values and gives a scalar voxel-reading explanation; its shown pseudocode incorrectly unpacks a BoundingBox and is not admitted executable code. Generic voxelRange dispatches to the same Boolean reader in HOM_VDB.h and cannot independently corroborate it. A separately reviewed bounded diagnostic is needed to distinguish stored values from range implementation; this result alone does not establish the cause. Four integer dense Volume domains remain unresolved. Coarse mapped 9246/9246 and selected 593/593 are finite cohorts; live 498 mapping dispositions/frozen 499 cohort are not missing types. Full public unique-owner denominator remains unknown and all four milestones open.

Completed ratios: {"actual_installed_focused_checks": "1/1", "boolean_range_expected_values": "0/64", "complete_source_states": "2/2", "destination_metadata_after": "0/2", "destination_metadata_before": "2/2", "fresh_native_owners_credited": "0/2", "gradient_direction_hypotheses": "2/2", "installed_return_assertions": "2/2", "installed_static_exclusions": "2/2", "new_native_attempts_passed": "0/1", "owned_geometry_clears": "3/3", "selected_return_hypotheses_passed": "2/3", "selected_returns_captured": "3/3", "source_wheel_consumer_files": "2165/2165"}.

Resume: Continue issue619: review a minimal changed Boolean-only diagnostic using source-supported independent scalar voxel reads to distinguish unavailable voxel values from range-reader behavior. Do not repeat the unchanged failed fixture, adopt an empty-tuple oracle or credit missing native preservation. Retain both observed gradient directions, but their complete destination-after gates remain unproved. Installed proof is complete and reusable. Reassess a concrete public-discovery or annotation-precision gap before another usage family; full public unique-owner denominator remains unknown, all four milestones and four integer Volume extrema questions remain open. No merge, dependency or unrelated support-module expansion.


### Boolean VDB scalar diagnostic

One new Boolean-only diagnostic completed in 15.146613869001158 seconds. The independent Float4x4x4 donor retained all64 positive affine values; one supported Boolean conversion created an actual Boolean VDB with64 active voxels, resolution4x4x4 and exclusive index bounds0..4. Public hou.VDB.voxel returned the exact float0.0 independently at(0,0,0) and(3,3,3). These are observations, not adopted expected values or successful new owner gates.

Both complete donor states and both destination metadata states passed, including actual public Boolean storage binding, retained point/topology/counts/resolution/bounds. All41 source/default/initializer/module binding guards, provider/input custody and verb parameter preservation passed; both geometries cleared and scene/context/alarm/process/license restoration passed. No child remains. No gradient or range replay.

Two readable scalar cells distinguish availability there from the earlier empty range result. They do not establish all64 values, Boolean conversion truth semantics, why the range is empty, a supported exception contract, purity or a Houdini-wide defect. Float return observations agree with the existing scalar annotation. The original failed native attempt and missing destination-after evidence remain immutable; issue619 native owner acceptance stays0/2.

No new checker, build or installation. Reuse the actual installed scalar/VDB evidence, PR620 two-reader proof and both retained full profiles with2165 unchanged package bytes and hrecipes.rtypes provider checks. Source-shadow checks earn no installed credit. Native and installed owner-link deltas0/0; newly typed, signature and discovery deltas0; delivered totals1241/1295 and166 cumulative newly typed unique owners unchanged.

Coarse mapped9246/9246 and selected593/593 are finite cohorts, not the full public denominator; live498 mapping dispositions/frozen499 cohort are not missing annotations. All four completion milestones and four integer dense Volume extrema questions remain open. No route rejection or unsupported public-denominator completion claim follows from this diagnostic.

Completed ratios: {"builds": "0/0", "checker_runs": "0/0", "classified_scalar_observations": "2/2", "destination_metadata_states": "2/2", "diagnostic_attempts_complete": "1/1", "installations": "0/0", "new_owner_gates": "0/1", "owned_geometry_clears": "2/2", "source_states": "2/2"}.

Resume: Reassess one concrete full-public discovery or annotation-precision gap using the retained completion assessment before another usage family. Boolean scalar availability at two cells is established; Boolean conversion semantics and the failed range hypothesis remain unresolved. No unchanged range replay, fitted zero-value oracle or annotation correction. Issue619 native owners remain0/2 and installed2/2. Preserve four integer dense Volume questions and all four full-goal milestones; full public unique-owner denominator unknown. Continue autonomously on the actual stack tip.


### Preserve integer volume extrema in the return types

Four existing hou.Volume declarations computeMin, computeMax, volumeMin and volumeMax now preserve int | float. Public Integer storage produced eight exact Python int 3 returns, with omitted channel and explicit channel=0. Retained prior Float native results establish the other return alternative. This is four signature precision improvements and zero first-time typed owners, public discoveries or new usage links; cumulative first-time typed stays 166.

A bounded public node-type metadata pass inspected volume and convertvolume: 44 templates and 24 guards. The static type menu maps index 1 to int/Integer. One scalar 2x2x2 detached Volume fixture uses this discovered selector and literal constant initialization 3, with exact parameter readbacks. No guessed menu token, scene node, input cook or support-module expansion.

The first integer attempt reached actual Int storage but failed on allVoxels before any target call: the float extractor refuses integer volumes. Its exact child, plan, admission, log and partial result remain pinned. The separately reviewed changed fixture removes this unsupported helper, not a target hypothesis. It preserves structure, storage, bounds, channel count, origin and configuration before/after eight reads; full voxel-value readback and preservation are unobserved. No general value-range or rounding claim.

One actual installed baseline discriminated eight union assert-type failures, with four average assertions and six argument exclusions preserved. computeAverage and volumeAverage remain float; inherited VDB extrema declarations remain unchanged. Source changes contain only the four selected return annotations per overlay/generated stub.

Affected generation reuses the verified retained frontend/prefix and runs five current-overlay cleanup suffix phases. All declaration groups and non-import nodes match the shipped candidate, including 13 selected corrected contracts; the prior import multiplicity disposition is unchanged. This is not full fresh combined generation or a full public export inventory.

One own wheel changes only hou-stubs/__init__.pyi and RECORD versus its predecessor. All 2165 source/wheel/consumer files, 2168 RECORD entries, exports and 26 actual providers including hrecipes.rtypes pass. Offline/no-dependencies installation uses explicit uv --python in the prepared isolated consumer under standing own-package authority. Both actual installed profiles pass 156 callers each, including 152 prior additional files, two affected caller files and two core files. Eight union assertions, four averages and six invalid-argument cases pass per profile. No source-shadow installed credit or new dependency.

Historical native/installed links remain 1241/1295, separate new-target installed/native stays 7/0. Mapped 9246 and selected 593 coarse annotation cohorts are not the full public denominator. Live 498 mappings and frozen 499 dispositions are not missing annotations. The full public unique-owner denominator remains unknown and all four full-goal milestones stay open; held graphical/Tractor prerequisites remain explicit. These four previously open Volume precision questions are now resolved without inflating first-time typing.

Completed ratios: {"actual_installed_profiles": "2/2", "affected_generation_suffix_phases": "5/5", "caller_files_per_profile": "156/156", "corrected_existing_signatures": "4/4", "generation_selected_contracts": "13/13", "integer_guards": "38/38 passing attempt", "integer_native_attempts": "1 passed / 2 total", "integer_native_owners": "4/4", "integer_native_returns": "8/8", "metadata_guards": "24/24", "metadata_templates": "44/44", "source_wheel_consumer_files": "2165/2165", "static_argument_exclusions_per_profile": "6/6", "unchanged_average_assertions_per_profile": "4/4", "union_extrema_assertions_per_profile": "8/8", "wheel_RECORD_entries": "2168/2168"}.

Resume: Before another usage family, reassess the remaining concrete public-owner annotation/precision contracts and the open full-public unique-inventory milestone using existing residual evidence. Select a finite descriptor-safe discovery question or demonstrated precision defect; record exact owners, expected edits or missing prerequisite. Do not repeat generic censuses or count inherited annotations as new typing. Keep autonomous direct public hou/pdg work moving, sole writer, one two-core Hython child/8 GiB gate, managed own-wheel validation, medium sole review, linear draft chain, no merge or new third-party dependencies.


### Detached attribute extrema diagnostic

Two public Cop attribute verb fixtures created Float32 scalar3.5 and Int32 scalar3, each length1/tupleSize1/channelCount1. All eight extrema calls returned Python floats: four3.5 on Float32 and four3.0 on Int32. The exact-int hypothesis failed, owner gates0/2. Raw complete=false, returncode1 and assertion failure are preserved. These observations do not justify widening existing float annotations.

Both independent before/after raw bytes, storage metadata and verb configurations passed. Four distinct wrappers closed once each;22 source/default/module guards and provider/input/source/scene/context/alarm/process/license controls passed. CPU residency changed after extraction. OpenCL CPU fallback and minimum-input1 versus successful empty-input discrepancy remain explicit limits.

SDK docs say int or float; the C++ interface uses a dynamic value. One Int32 and one Float32 scalar cannot establish every storage width, producer or global return guarantee. Retain float annotations and the documentation/runtime discrepancy, without fitting a passing oracle or rejecting the route.

One actual installed baseline against unchanged own wheel07cb150b8f19fe074cf3056659b81fd021e1e7aef4cfe6290a18a77e38059c15 rejected four proposed union assert_type assertions and preserved five existing narrowing/average/length assertions plus four invalid-channel exclusions. Actual hou provider and2165 source/wheel/consumer byte matches passed. Rejected proposed assertions establish the installed declaration, not a typing defect or installed owner gate. Both prior156-caller profiles and26 actual providers including hrecipes.rtypes are retained without rerun; no source-shadow credit.

One native attempt and one installed checker baseline; no annotation mutation, generation, build or installation. Off-tree union candidates/applier/generation/builder are shelved unexecuted. Typing, signature precision, discovery and native/installed owner-link deltas0; totals1241/1295 and166 cumulative first-time typed owners remain unchanged.

Full public unique-owner denominator remains unknown; all four milestones remain open. Coarse mapped9246/9246 and selected593/593 are finite cohorts;498 live mapping dispositions and499 frozen records are not missing types. Two NanoVDB extrema questions remain. UI/Qt normal-registration and41 Tractor records retain named prerequisites; no unchanged probe or unrelated support-module expansion.

Completed ratios: {"actual_return_observations": "8/8", "builds": "0/0", "checker_runs": "1/1", "expected_integer_return_owner_gates": "0/2", "fixture_data_and_configuration_preserved": "2/2", "installations": "0/0", "installed_baseline_diagnostics": "8/8", "installed_unchanged_control_assertions": "5/5", "native_attempts_completed": "1/1", "owned_handles_closed": "4/4"}.

Resume: Before another usage family, assess the two remaining NanoVDB extrema return-contract questions against exact saved public producer metadata and primary contracts. Retain current DetachedAttrib float annotations; no unchanged retry or union promotion. Then advance a concrete finite full-public unique-inventory milestone, naming exact owner identities or UI/Tractor/compiled-lazy prerequisites without repeating generic censuses. Full unique-owner denominator remains unknown; all four milestones remain open. Continue autonomously at the actual stack tip.


### NanoVDB extrema and public owner priority checkpoint

Two nonempty public pipelines independently validated dense eight-cell source geometry, converted Float/Int32 VDB storage and exact eight values, advertised background0 within literal extrema, then Float/Int32 NanoVDB metadata. Eight extrema results were Python floats: Float minima/maxima -4.5/4.5 and Int32 -4.0/4.0, each omitted and explicit channel0. The expected-int hypothesis fails, owner gates0/2; raw complete=false and assertion failure remain preserved. Retain existing float signatures and shelve union candidates.

Both fixtures preserve source cells/geometry/name, converted VDB state/values, Nano metadata/raw hashes and both full typed verb configurations before/after. Raw hashes prove Nano byte preservation, not independent decoding of every Nano voxel. All62 source/delegate/default/module guards and eight supported resource closes passed; scene/context/alarm/input/source/process/license restoration passed. Residency observations are excluded from physical preservation; OpenCL CPU fallback remains recorded.

Three earlier setup-only failures are preserved: pre-import addAttrib identity assumption, string default used as assigned name, and bespoke bool-versus-int configuration readback. Their successive exact repairs passed independent guards/readbacks. Final packet reuses existing pinned request/config helpers with bounded actual templates;12 pure accepted/rejected wire cases prove helper semantics only. Four native attempts total, one reaching four producer operations/eight target returns; no unchanged retry or fitted oracle.

Actual installed baseline ran once against unchanged own wheel07cb150b8f19fe074cf3056659b81fd021e1e7aef4cfe6290a18a77e38059c15: four proposed union assertions rejected, five unchanged controls accepted, four invalid-channel exclusions retained. Actual hou provider and2165 source/wheel/consumer byte matches passed in isolated uv3.13.15. These baseline failures establish installed float declarations, not defects or installed-owner credit. Two prior156-caller profiles/26 providers remain hash-bound without replay. No source-shadow evidence.

No annotation edit, generation, build or installation. New typing, signature precision, discovery and native/installed owner-link deltas0; totals1241/1295 historical links and166 cumulative first-time typed owners unchanged. A source-only exact10owner disposition records four previously delivered Volume precision improvements separately from first-time typing, two already-correct ImageLayer returns and four tested retain-float decisions. Tested Int32/Float cases do not establish every width/producer or resolve SDK int-or-float documentation globally.

Full public unique-owner denominator remains unknown; all four completion milestones remain open. Coarse mapped9246/9246 and selected593/593 are finite cohorts;498 current mapping dispositions/499 frozen records are not missing annotations. Reviewed startup DSO hook runs before retained capture, but source ordering/provider labels are not registration manifests. Do not replay capture/hook, reclassify already-dispositioned exclusions or include custom HDK samples as default contracts. UI/Qt normal registration and41 Tractor records retain named prerequisites; no claim all unknown public work is blocked.

Completed ratios: {"actual_return_observations": "8/8", "builds": "0/0", "checker_runs": "1/1", "expected_integer_return_owner_gates": "0/2", "fixture_data_and_configuration_preserved": "2/2", "installations": "0/0", "installed_baseline_diagnostics": "8/8", "installed_unchanged_control_assertions": "5/5", "meaningful_producer_attempts": "1/1", "native_attempts_completed": "4/4", "owned_handles_closed": "8/8", "setup_failures_preserved": "3/3"}.

Resume: Continue full public hou/pdg discovery, annotation precision, finite native and actual-installed usage, and necessary generation under standing autonomy. Before another usage family select a concrete primary-supported public discovery or precision question. Current exact ten-owner return family has no remaining supported edit: Volume4 corrected, ImageLayer2 already correct, DetachedAttrib2 and NanoVDB2 retain float after actual Int32 observations. Startup extension-hook source assessment does not expose a missing owner or close full inventory; no generic census, hook replay or blanket provider reclassification. Full unique public denominator unknown, all four milestones open. No merge or third-party dependency.

### Shipped plug-in startup exports

The public hou startup hook asks the DSO cache for the exact HOMextendLibrary callback. A source-only ELF inspection of the91 shared objects in the shipped houdini/dso directory found no defined dynamic exports with that name. All91readers succeeded;182raw output members and16881saved symbol records match their hashes. No library was loaded or executed.

This closes only that directory's own-export question. It does not show the complete startup cache, dependency-resolved symbols, package paths, normal UI registration or full public owner inventory. No annotation edit or owner discovery follows. Typing, signature precision and native/installed usage deltas0; cumulative first-time typed owners166 and historical links1241/1295 unchanged. No native/checker/generation/build/install runs.

Bounded follow-up source inspection traces the null-library callback lookup through the immediate loader helper to dlsym. The installed manual permits dependency-tree resolution; this is a concrete reason own-export absence cannot establish callback absence. No additional library, dependency tree or cache was inspected.

Resume: The exact shipped-root own-export and immediate dependency-lookup questions are now recorded. Before another usage family, select only a concrete primary-supported public annotation/discovery contract and compare its current declaration. Retained exact10owner extrema family has no supported remaining edit. The known openColorEditor options=None question still needs normal graphical acceptance; its fifth options parameter is already annotated and earns no new typing. Full unique public inventory remains OPEN/unknown; do not treat UI/Tractor as proof all unknown work is blocked, and do not repeat the root symbol pass, loaded census or hook.


### Check matrix translation, scale and shear results

Three already typed public Matrix4 getters gain three native and three actual installed links. New typing, existing-signature improvement and discovery deltas are zero; cumulative first-time typed owners remains 166.

One literal nonuniform affine Matrix4 has diagonal scale 2,3,4 and translation 5,6,7. Six default/explicit-srt zero-pivot calls return Vector3 translation (5,6,7), scale (2,3,4) and shear (0,0,0), under declared absolute tolerance 1e-12 and relative tolerance zero. All sixteen matrix components and both zero pivots remain unchanged in twelve bounded state snapshots. Result components are retained before independent numerical judgments. Constructors/readbacks receive no additional owner credit.

Source wrapper/code/default/provider bindings, immediate /obj children, named PDG contexts, alarm handler, input/source/process custody and licensed endpoint restoration pass. Numeric objects create no scene nodes and require no public close. This is partial preservation, not whole-scene state proof.

One actual installed focused check passes six return assertions and nine checker-only order/pivot exclusions, actual hou provider and 2,165 source/wheel/consumer byte matches. Unchanged reviewed wheel07cb and two retained156-caller installed profiles with26providers including hrecipes.rtypes and RECORD/export evidence are reused; no build/install/generation or full-profile replay. Source-shadow checks are not installed proof.

No general rotation/shear decomposition, negative scale, nonzero pivots, singular matrices, all-order or invalid-native behavior is established. Current source signatures already match the primary SDK, so no annotation edit is justified. The preceding91-file startup export result and immediate dependency-search semantics do not establish actual callbacks or full public inventory. Known UI explicit-None prerequisite remains held; no global absence or all-work-blocked claim.

Historical native/installed links become1,244/1,298; cumulative first-time typed166, new-target installed/native7/0 and498live/499frozen dispositions remain separate. Full public unique-owner denominator remains unknown and all four milestones remain open.

Completed: native owners3/3, returns6/6, input states12/12; actual installed focused check1/1, assertions6/6, checker exclusions9/9, file matches2165/2165. Typing/signature/discovery0; native/installed links+3/+3.

Resume: Reassess a concrete primary-supported public annotation/precision defect or owner-producing inventory boundary before another usage family. Keep exact current/source contracts and expected edits or missing evidence explicit; no generic census or inherited typing credit. Full unique public denominator remains unknown and four milestones open. Continue direct public hou/pdg work autonomously, sole writer, medium review, one two-core Hython child/8 GiB gate, managed own-wheel validation and linear draft chain; no merge or new third-party dependency.


### Check already loaded public hou extension callbacks

One licensed child checked the same 91 plugin paths. Each of the 64 already loaded handles returned an undefined-symbol error for HOMextendLibrary, and all 64 handle references closed successfully. The other 27 paths had no loaded handle and remain unobserved. They are not proved callback-free. No HOM callback or startup hook was invoked, and no absent plugin was loaded.

Loaded file-backed mappings before/after match. Exact SDK providers, startup wrapper code/default/builtin target, ctypes Python and native _ctypes bridge, five actual libc API providers, source/input custody, immediate /obj children, named PDG contexts, alarm handler, owned process cleanup and licensed endpoint restoration pass. This is partial preservation, not whole-scene or historical cache proof.

dlsym can run a GNU IFUNC resolver; no claim that no code can execute. The HOM callback address is never called. The query occurs after normal import and ctypes setup and does not reproduce startup lookup history, discover public function owners or traverse dependency namespaces/directories.

Original execution NoGo exposed late provider observation attachment and missing native _ctypes identity. Original packet bytes and review remain preserved. Repaired packet receives distinct review; four inert pure retention controls reproduce old lost observations and preserve new records. Controls are not SDK or ABI behavior proof.

This task adds zero first-time typed owners, signature improvements, property refinements, public-owner discoveries or native/installed usage links. It runs no checker, generation, build or installation and adds no dependency. Historical links remain 1,244 native and 1,298 installed; cumulative first-time typed owners remain 166. The full public unique-owner denominator remains unknown and all four completion milestones remain open.

Five current public return contracts and the retained ten-owner extrema family have scoped source/evidence dispositions, not a complete remaining-annotation worklist. The known color-editor explicit-None question needs normal graphical initialization. The retained graphics log already lists both SwiftShader and llvmpipe and the required missing semaphore extension; no unchanged UI or driver retry is justified.

Completed: 91/91 candidate observations; 64/64 symbol lookups, all with undefined-symbol outcomes; 64/64 balanced closes; 27 absent, unobserved handles; 5/5 loader-provider checks; 7/7 startup-wrapper guards. First-time typing, signature improvements, discovery and native/installed usage deltas are all zero.

Resume: Continue the full public hou/pdg goal by assessing a concrete annotation defect or a finite unresolved inventory boundary before another usage family. Preserve the 64 negative handle lookups and leave the 27 absent handles unobserved; do not repeat the query, force loading or invoke callbacks. This narrows one registration question but does not close normal UI registration, the complete startup cache, its history or configuration, or the full unique public inventory. These exact contracts establish no ready annotation edit. Keep cumulative first-time typing at 166, usage links at 1,244 native and 1,298 installed, and all four milestones open. Continue with one writer, medium review, managed environments, one Hython child on two cores, at least 8 GiB available memory and linear draft delivery. No merge or new third-party dependency.


### Resolve plugin paths used by public hou startup

The five plugin search-path categories used by the public hou startup hook now have a source-grounded configuration record. A fresh, explicitly scoped hconfig process reports eight ordered path entries. Three shipped package plugin directories are outside the earlier 91-file candidate root; the image, audio, PDG and PDGD subpaths are inside that root. These three additional directories are concrete discovery leads, not newly discovered public functions.

The configuration output still includes shipped package paths despite the supplied package-suppression variable. No suppression claim is made. This fresh tool result does not reconstruct the earlier hou process cache, callback history, all configurations or normal graphical registration. Two earlier unscoped CLI failures are retained as reconstructed observations, not raw-log fingerprints. Two separate pre-dispatch assertion failures did not launch configuration commands; these are pilot-reported without archived original raw output. Corrected HFS/HHP scoping produced help, five named descriptions and the help-confirmed path query; all three commands passed. No setup was sourced and PATH was unchanged.

Completed: five of five categories resolved, eight of eight path entries recorded, three outside the earlier candidate root, and three of three configuration commands passed. No Hython, checker, build or installation was needed. First-time typing, existing-signature/property improvements, public-owner discovery and native/installed API-usage deltas are zero. Cumulative first-time typing remains 166; historical usage links remain 1,244 native and 1,298 installed. The full public unique-owner denominator remains unknown and all four completion milestones remain open.

Resume: Assess only the three newly identified shipped package plugin directories as potential registration sources for public hou. Review a bounded direct-file/export inspection before any enumeration; do not validate support-module APIs, import modules, load absent plugins, invoke callbacks or repeat the earlier 91-file and 64-handle queries. A concrete supported annotation correction takes priority. Keep all four full-public milestones open and the unique-owner denominator unknown.


### Check public hou registration in package plugins

Three configuration-derived package plugin directories now have a bounded public hou startup registration-source record. All seven direct entries were classified: four new regular ELF libraries and three names excluded from shared-library inspection. All four symbol readers passed; eight raw streams retain 75,042 bytes. None of the four libraries defines the exact HOMextendLibrary export. Directory/file identity, byte stability and source custody checks passed. No plugin was loaded or callback invoked.

This result covers own defined exports only. It does not exclude dependency-resolved registration, constructors, prior process caches, UI initialization or excluded descendants. End this loader-metadata sequence here; a negative own-export table cannot complete the full public inventory.

The original execution review rejected late observation attachment and incomplete file identity checks. Its exact script bytes and NoGo remain retained. Four inert controls discriminate the known local failures: post-stat/hash results survive, same-byte inode replacement is rejected, and final custody errors are recorded. The repaired packet passed a separate review before its single execution. These controls are local evidence; there is no untouched holdout or generalization claim. Save completed tool observations before validating file state, and compare file identity and bytes separately.

Completed: three of three roots, seven of seven direct entries, four of four new candidates/readers and eight of eight raw streams. New typing, existing-signature/property improvements, public-owner discovery and native/installed usage deltas are zero. Cumulative first-time typing remains 166; historical native/installed links remain 1,244/1,298, with separate new-target 0/7. Current498 and frozen499 identity dispositions are not missing types. The full public unique-owner denominator is unknown; inventory, annotation precision, per-owner usage and generation/package completion milestones remain open. Normal UI/Qt and Tractor boundaries remain explicit prerequisites. The current wheel and prior native/installed evidence are unchanged. No Hython, checker, build or installation ran.

Resume: Stop the loader metadata sequence. Prepare a finite, separately reviewed Matrix4 pivot tuple/list conversion diagnostic for these five already-typed owners before another usage-only family. Retain nominal Vector3 declarations until actual per-owner evidence supports a precise widening; do not substitute a generic _FloatSequence annotation merely because it already exists.


### Check accepted pivot inputs for matrix decomposition

The five Matrix4 pivot-input precision questions are resolved for zero-valued three-element tuples and lists. In one licensed two-core child, all five nominal Vector3 controls passed the independent identity-decomposition expectations. All twenty tuple/list cases raised builtins.TypeError at the exact const-vector parameter. Both pivot keywords were tested separately for every defining method. All fifty matrix-state snapshots and twenty-five supplied-input preservation checks passed; source, providers, scene, contexts, alarm, process and license endpoint custody passed. The child completed in 17.71011306194123 seconds.

Keep the existing Vector3 pivot annotations. Neither tuple/list widening nor arbitrary _FloatSequence acceptance is supported. These are measured refusals, not missing annotations. Nearby Matrix2/3/4 setTo declarations already match the positional-only source wrappers; the inspected bounding/quaternion/vector setter keyword names also match. These finite comparisons do not establish global annotation completeness.

Completed: five of five owners and nominal controls, twenty of twenty experimental cases classified, twenty-five of twenty-five outcomes, fifty of fifty matrix states and twenty-five of twenty-five preserved inputs. New typing, existing-signature/property improvements, public-owner discovery and new usage links are zero. All five owners already have prior usage links; repeated controls and experimental refusals earn no new links. Cumulative first-time typing remains 166; historical native/installed links remain 1,244/1,298 and separate new-target native/installed 0/7. Current 498/live and 499/frozen identity dispositions are not missing types. No checker, source annotation edit, generation, wheel build or installation followed these rejected forms; unchanged installed/provider/byte evidence retains its original scope.

The full public unique-owner denominator remains unknown and all four completion milestones stay open. The exact held precision question is hou.ui.openColorEditor fifth options explicit None, with at most one existing-signature improvement and zero new owners if later proved. Normal UI/Qt registration needs a changed functioning graphical route beyond the retained pre-script Vulkan extension failure; Tractor retains its unavailable runtime prerequisite. These named prerequisites do not classify every unknown public boundary. The earlier own-export loader series is complete and stopped.

Resume: Retain the five Matrix4 pivot and pivot_rotate Vector3 contracts: all twenty measured tuple/list alternatives were rejected. Record this zero-credit diagnostic without another run or annotation change. Then prepare and separately review the already-typed Matrix4.extractRotationMatrix3 value contract using one positive nonuniform diagonal affine fixture and one documented singular zero-scale identity fallback, with independent nine-component outputs, sixteen-component input preservation and actual installed proof. Do not resume loader metadata or infer that all unknown public work is blocked; keep the full unique denominator unknown and all four milestones open.


### Match saved hou callable groups to current types

This records 24,482 saved public hou callable/function routes in 7,341 capture-qualified binding groups. Of those, 7,283 have SDK provenance and 58 are foreign-only exclusions. These groups are not a full public SDK owner denominator.

All 7,016 distinct currently referenced declarations pass the existing coarse annotation check; 6,657 are established declaration targets under the existing conservative method-owner rule. Neither number is first-time typing. Current annotation overlays, shipped stubs, public integration map and wheel are unchanged.

The exact residual queue has 672 groups: 355 unresolved, 243 function metadata/index correspondences, 52 route-only correspondences and 22 groups retaining conflicting declaration routes. The 650 groups without frozen established owners are not 650 missing annotations. Known specialization evidence stays attached; no old disposition is reopened as an annotation defect. The 28 derived hou alias routes reference observed members and add no observations or groups.

The first pure-data exercise passed eight controlled tests and then stopped at an overly strict canonical-prefix guard. A public hou.webServer exception route shares pdg.AttribError.__init__ through builtins.Exception. The repair preserves the exact saved key and foreign exclusion. The revised exercise passes eight tests and all 126 input pins. Both attempts and the separate correction of an initially misstated origin remain preserved. No SDK import, native child, installed checker, generation, build or installation ran.

Current UI contracts are already annotated. The only named conditional UI precision edit is explicit None for openColorEditor options, which still needs functioning normal graphical initialization and owned callback cleanup. The five Matrix4 pivot contracts retain Vector3 after twenty measured tuple/list refusals. A closed TypedDict for explode is not justified by the existing mutable-dictionary contract.

Normal public UI/Qt, unavailable Tractor, properties and unobserved compiled/lazy/dynamic/source-only boundaries remain explicit. Full public unique owner denominator is unknown and all four completion milestones remain open. No annotation, signature, discovery, native or installed credit; campaign first-time typed owners remains 166. Existing native and actual installed evidence retains its original scope without replay.

Completed: saved route membership 24,482/24,482; capture-qualified groups 7,341/7,341; current referenced declarations 7,016/7,016 under the coarse annotation check; revised controlled tests 8/8 and input pins 126/126. Two pure-data exercise attempts, one successful; zero SDK/native/checker/build/install runs. Historical native/installed links remain 1,244/1,298; new-target installed/native remains 7/0.

Resume: Review the saved public pdg callable-binding complement and same-capture overlap with this hou cohort as the next finite inventory step, using existing JSON/AST owners and exact source/disposition records. Do not sum overlapping groups, repeat runtime collection or old disposed scouts, or infer annotation defects from unresolved correspondence. Before more usage, select a demonstrated correction or justify its prerequisite from exact current contracts. Full public unique denominator remains unknown and all four milestones open.


### Match saved pdg callable groups to current types

The saved pdg capture has 9,965 callable/function routes in 2,538 groups: 2446 SDK-provenance groups and 92 foreign-only exclusions. These are binding groups, not a full public owner denominator.

All 2,329/2,329 current referenced declaration targets pass the existing coarse annotation check. Existing signatures are not new typing. The exact unresolved queue has 256 groups; correspondence gaps are not annotation defects.

The 5,228 derived pdg alias routes retain their exact observed representatives. The delivered hou cohort and this pdg cohort share 32 capture-qualified keys; their union is 9,847 groups. Both observed route memberships remain explicit. No cross-capture, name, source or declaration-target identity merging occurs.

Ten controlled pure-data tests and all 127 pinned inputs pass. One saved-data exercise; no SDK import, native child, installed checker, generation, build or installation. Shipped stubs, annotation overlays, integration map and wheel remain unchanged.

The 41 unavailable Tractor source records, normal public UI/Qt prerequisites, properties and unobserved compiled/lazy/dynamic/source-only frontiers retain their original scope. Full public unique denominator is unknown and all four completion milestones remain open. First-time typed owners remains 166; historical native/installed links remain 1,244/1,298; new-target installed/native stays 7/0.

Completed: saved route membership 9,965/9,965; binding groups 2,538/2,538; exact overlap 32/32; controlled tests 10/10; pinned inputs 127/127.

Resume: Inspect the exact unresolved saved callable groups against current declarations and existing source dispositions for a demonstrated annotation or precision edit; record exact owners/contracts or the precise missing evidence. Select the smallest remaining public inventory frontier from existing records if no correction is supported. Do not repeat a census, reopen disposed conflicts or return automatically to usage-only work; full public unique denominator remains unknown.


### Preserve enum domains for public cvar reads

Known public `hou.cvar` lookups now retain their specific enum domains, so the checker rejects cross-domain enum arguments that the generic fallback previously accepted. The authoritative overlay and shipped stub declare 1,098 known-name read projections; existing write rejection and the generic/private lookup fallback remain.

The one observed initialized Houdini 22.0.508 proxy lists exactly the 1,101 source names. This does not establish all future extension states or the full public SDK owner denominator.

All 1,101 stored class aliases are EnumValue objects. No proxy getter or setter was invoked; source assignment correspondence and category metadata are distinct from runtime getter usage.

The 1,098 public known lookup names now preserve source-established enum domains through readonly static property syntax. Three private _ik names and generic unknown lookup fallback retain prior behavior. This is 1,098 lookup-precision projections, not 1,098 new unique owners or native property descriptors.

The actual installed before-state lost all three selected enum domains and accepted two wrong-domain calls; after-state exact types and all 1,098 public lookup assertions pass and those two calls are rejected. All three existing rejected write sites and two private/unknown fallback controls remain; physical immutability is not claimed.

Only the hou stub and RECORD wheel members changed. All 2,165 source/wheel/consumer files and 2,168 RECORD entries verified. Both preserved profiles pass, each with 156 callers and 26 providers, including actual hrecipes.rtypes; SDK Qt static profile is not graphical runtime proof.

One licensed two-core native metadata child, one source fixture exercise, one baseline checker, one wheel build, one offline no-deps own-wheel install and three candidate checker runs. No unchanged native retry. First-time typed owners remains 166; function/method signature, native usage and installed usage deltas are all zero.

Historical namespace-object-dispositions evidence is preserved under its original scope; this current cvar disposition supersedes only its formerly unestablished proxy-contents result. Other dispositions retain their original limits.

Full public unique owner denominator is unknown. Canonical inventory, per-owner precision, independent usage and fresh whole generation remain four open milestones; selected lookup and usage counters are not completion denominators.

Completed: source alias declarations 1101/1101; observed compiled names matched 1101/1101; stored alias enum categories 1101/1101; public lookup exact types 1098/1098; class field exact type controls 1098/1098; controlled source tests 5/5; installed profiles 2/2; preserved callers per profile 156/156; providers per profile 26/26; source wheel installed files 2165/2165; wheel RECORD entries 2168/2168.

Resume: Before another usage family, use the sole medium reviewer to select a finite remaining public-inventory closure step or demonstrated annotation-precision correction from the named existing frontiers. Preserve the exact pdg residual source dispositions, conditional UI/Qt and source-only prerequisites, and separate callable/property/alias measures. Do not repeat a census, reopen disposed conflicts or count inherited/synthetic signatures as first-time typing. Full public unique denominator and all four completion milestones remain open.


## Complete current cvar overlay cleanup

The cvar domain correction now survives the complete current hou overlay and all five normal cleanup suffix phases, starting from the exact verified retained pre-overlay artifact. Only overlay and shipped-stub inputs changed from the prior successful packet; all 111 tool providers and frontend/prefix dependencies remain unchanged. No frontend, prefix phase, constructor probe or target API usage was repeated.

All 1,098 public cvar property names and exact enum domains, the generic fallback, the thirteen prior selected corrections and all 11294 declaration groups match current shipped output. The stronger comparison also checks non-import bodies/docstrings and ordered overloads, retaining the existing precise import multiplicity and distinct declaration placement dispositions. Generated output stays external and unpromoted. Evidence: `tests/integration/public-cvar-generation-evidence.json`.

One isolated licensed two-core child completed; source, tools, scene/context, alarm/profile/helpers, process and license-restoration gates passed. The unchanged distributed package retains actual focused installed proof and two regression profiles for wheel SHA256 28678b07cdb4c639e91d315e146493bf99113332eed07603f807e436a0338db7. These are prior actual observations; they do not validate an unpromoted generated candidate as installed. No new checker, build or install ran.

New public function/method typing delta: zero. Existing-signature and property improvements, unique public owners and native/installed API-usage links added by this validation: zero. Prior lookup-domain precision improvements remain 1,098; cumulative first-time typed owners remains 166. Historical usage links remain 1,244 native / 1,298 installed, with separate new-target 0/7. The 498 current and 499 frozen unresolved identity dispositions are not missing annotations.

The exact two bare enum identities are deliberate: SDK ordering permits cross-domain EnumValue operands, and unknown cvar names need a generic fallback. No annotation narrowing is justified. The fifth options argument of hou.ui.openColorEditor still has a conditional explicit-None question requiring functioning normal graphical initialization. The full public unique-owner denominator remains unknown; canonical inventory, annotation precision, independent usage and full generation/package completion remain open.

Resume: Reassess the precise remaining full-public inventory frontier or a demonstrated annotation correction before another usage family. Retain normal UI/Qt and unavailable Tractor prerequisites, deliberate enum comparator/fallback contracts, source-only and dynamic bounds; do not repeat disposed cohorts or unchanged generator/native checks. Full public unique denominator and all four milestones remain open.


## Check extracted rotation matrices and singular fallback

Finite literal positive nonuniform scale+translation, nontrivial quarter-turn+translation and singular zero-scale+translation only. Complete 27returned components pass independent predeclared values under absolute tolerance 1e-12 and relative tolerance 0; six source states equal the predeclared sixteen-component inputs exactly.

The nontrivial quarter-turn rejects an always-identity implementation. The singular identity result is supported by the primary method documentation; arbitrary singularities, ill-conditioning, decomposition conventions and general numerical accuracy are not proved.

One exact public defining owner receives one first native and one first installed link. Constructors and helper readbacks earn no additional usage credit; checker exclusions are static refusals, not native error behavior.

The method was already typed Matrix3 and remains unchanged. All first-time typing, existing-signature/property and owner-discovery deltas are zero; cumulative first-time 166 and prior 1,098 lookup-domain precision improvements remain separate.

One actual focused installed caller proves the Matrix3 return, two exclusions, actual hou/hrecipes.rtypes providers and 2,165 source/wheel/consumer bytes. Both prior 156-caller/26-provider profiles and RECORD/export proof remain hash-bound reuse of the unchanged wheel, not new profile runs. No build, install or new dependency.

Current supported enum ordering accepts cross-domain operands; unknown cvar lookup stays generic. The fifth openColorEditor options=None precision question retains its normal graphical prerequisite. No supported current annotation correction was displaced by this selection.

The saved callable group union is not a full public unique-owner denominator. Full inventory, annotation precision, finite per-owner usage and generation/package milestones remain open; this does not classify all unknown surfaces as blocked.

Completed: native owner 1/1, returns 3/3, independent components 27/27, complete preserved input states 6/6; actual installed check 1/1, return assertion 1/1, checker exclusions 2/2, providers 2/2 and byte matches 2,165/2,165. One native and one installed owner link bring historical totals to 1,245/1,299; zero new typing, signature/property or public-owner discovery.

Resume: At the next selection boundary, inspect a concrete remaining annotation-precision or public-inventory prerequisite before another usage family. Retain exact comparator/fallback contracts, the conditional normal-UI color-editor question and unavailable Tractor scope; no duplicate census, metric-only edits or unchanged probes. Full public unique denominator and all four milestones remain open; continue safe direct hou/pdg work autonomously.


## Check parameter-change callback argument types

One existing public owner, hou.OpNode.addParmCallback, changes from a two-positional-argument Callable to the existing _NodeEventParmTuple protocol. Native dispatch used zero positional arguments and the three named keywords event_type, node and parm_tuple. Both authoritative annotation and shipped stub reuse the same protocol; no other signature or protocol changes.

One owned scalar spare-parameter change produced one notification. Callback registration and removal returned None; a further change after removal produced no notification. The owned node was destroyed, immediate scene children and PDG context names were preserved, and licensing/process cleanup passed. Full scene content restoration and every callback event are not established.

The protocol permits parm_tuple=None because primary documentation describes grouped parameter changes. This child observed one non-None ParmTuple only; the broader documented case is not labelled native proof.

Actual installed before-state rejected both valid keyword-compatible callbacks and accepted the incompatible positional-only callback. After the correction, both valid forms are accepted and only the positional-only form is rejected. Two return assertions and one checker refusal are finite static proof; the refusal is not a native exception observation.

One generated local wheel was built and installed offline without dependencies in the existing uv-managed consumer with system packages disabled. All 2,165 package files match source, wheel and consumer; wheel RECORD/export checks passed. Both preserved profiles were rerun on these changed bytes, each with 158 caller keys and 26 actual providers. No new third-party dependency or fresh native rerun.

This is one existing-signature precision improvement and zero first-time typed owners. Cumulative newly typed owners remain 166; the prior 1,098 cvar lookup-domain projections remain separate. One first native and one first installed link are admitted for this owner after outcome review, not inferred from the original diagnostic packet.

The full public unique-owner denominator remains unknown. The saved 9,847 callable-group union and selected usage counters are finite captures, not inventory completion. Exact remaining frontiers include source-only UI spellings and Qt classes, unavailable Tractor runtime functions, and compiled/lazy/dynamic export registration uncertainty; these do not establish that every unknown is blocked.

Completed: corrected owner 1/1; observed notification 1/1 and keyword arguments 3/3; installed before/after checks 2/2, return assertions 2/2, checker refusal 1/1, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 158/158 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes. Historical links now 1,246 native / 1,300 installed.

Resume: Before another usage family, reassess one exact public annotation-precision or discovery frontier using primary source contracts. Preserve the conditional normal-UI options question and unavailable Tractor runtime prerequisite. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No generic census, metric-only signature edits, dependency expansion or unchanged native probes.


## Preserve numeric and string stamp fallback types

One existing public owner, hou.OpNode.stampValue, now correlates float defaults with float results and string defaults with string results through two positional-only overloads. Integer defaults are accepted by Python numeric typing and the observed runtime returned float. Other AST, parameter order, positional-only status and original method documentation/body remain unchanged.

One native child made three fallback reads on an owned unconnected Copy SOP: 1.25 returned float 1.25, integer 7 returned float 7.0, and the string default returned the same string. No cook or active stamping network was exercised. The owned subtree was destroyed, immediate scene children and PDG context names were preserved, and process/licensing cleanup passed. Full scene-content preservation is not established.

The installed old wheel reproduced the defect: both numeric assert_type calls reported str; the string assertion passed, the wrong numeric-to-string assignment was accepted, and the wrong string-to-float assignment was refused. The changed installed wheel accepts all three result assertions and refuses both wrong assignments. Static refusals are not native exceptions.

One generated local wheel was built and installed offline without dependencies in the prepared uv-managed consumer with system packages disabled. All 2,165 package files agree among source, wheel and consumer, with 2,168 RECORD entries verified. Both changed-wheel preserved profiles pass with 160 caller keys and 26 providers each. Selected SDK-free full-AST overlay merging is verified; no fresh whole-frontend generation is claimed.

This corrects one existing signature, with zero first-time typed owners and cumulative first-time owners remaining 166. One first native and one first installed owner link are admitted only after outcome review; the original diagnostic packet carried zero automatic credit. The prior 1,098 cvar lookup-domain projections remain separate.

The full public unique-owner denominator remains unknown. The saved 9,847 callable groups and selected usage counters are finite captures. Source-only UI/Qt owners, unavailable Tractor runtime and compiled/lazy/dynamic registration frontiers retain their precise limits; all four completion milestones remain open.

The parent-requested receipt assessment recommends one current task fact projection and explicit compatibility-field dispositions in this task reconciler. Exact authority and immutable preimages are preserved. All known recurrence instances were already examined; no holdout or general prevention claim is made.

Completed: corrected owner 1/1; native fallback cases 3/3; installed before/after checks 2/2, return assertions 3/3, checker refusals 2/2, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 160/160 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes. Historical links now 1,247 native / 1,301 installed.

Resume: Before another usage family, reassess one exact public annotation-precision or discovery frontier using primary source contracts. Preserve the conditional normal-UI options question and unavailable Tractor runtime prerequisite. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No generic census, metric-only signature edits, dependency expansion or unchanged native probes.


## Preserve string fallback types for environment reads

Two existing public owners, hou.getenv and hou.getEnvConfigValue, now correlate a required string fallback with a string result. An omitted or None fallback retains str|None. The final getenv callable is _hou.getenv and remains positional-only; getEnvConfigValue retains its keyword-capable Python wrapper. Other AST, names, parameter order and original documentation/body remain unchanged.

One native child observed eight cases on one unique absent unmanaged variable: omitted and explicit None defaults returned None; nonempty and empty string defaults returned those strings for each function. No environment or configuration writes, node creation or cooking. In-memory environment equality, immediate scene children, PDG contexts, source/provider identity, process and licensing restoration passed. Present values, managed defaults/clamping and unset-path behavior remain primary documentation rather than sampled native proof.

The installed old wheel reproduced four false-positive assert_type errors on explicit string fallbacks; four omitted/None assertions were already correct and six unsafe forms were refused. The changed installed wheel accepts all eight assertions and retains six refusals. Integer-default refusals now use call-overload at the call, as independently predicted from the installed checker source before installation; original baseline and rejected prospective oracle are preserved. Static refusals are not native exception observations.

One meaningful generated local wheel combines both owner corrections. It was built and installed offline without dependencies in the prepared uv-managed consumer with system packages disabled and other distribution versions unchanged. All 2,165 package files agree across source/wheel/consumer and all 2,168 RECORD entries verify. Both preserved profiles pass 162 caller keys and 26 providers each. Selected existing-merger full-AST equivalence passed; no fresh whole-frontend generation claim.

This improves two existing signatures, with zero first-time typed owners and cumulative first-time owners 166. Two native and two installed historical owner links are admitted only after outcome review. Prior 1,098 cvar lookup-domain projections remain separate; full public unique-owner denominator remains unknown and all four completion milestones stay open.

The full public inventory retains precise source-only UI/Qt and compiled/lazy/dynamic registration bounds; 9,847 saved callable groups are a finite capture. Retained final builtin metadata disproved unnecessary getenv keyword widening without another probe. The rediscovered HOM extension-registration route already has completed evidence: 91 shipped libraries had no own callback export, 64 loaded handles had negative callback lookups, and 27 absent handles remain unobserved. Reuse those original outcomes; no repeat symbol/loader pass, new owner discovery or complete registration claim follows.

On resume, derive current receipt facts and compatibility aliases from the actual current task and reports. Classify inherited current fields before writing; unknown current aliases stop reconciliation. Preserve exact operator authority, historical fields and archived preimages. This continues the bounded reviewed writer change; synthetic checks do not establish general recurrence prevention.

Completed: corrected owners 2/2; native fallback cases 8/8; installed before/after checks 2/2, return assertions 8/8, checker refusals 6/6, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 162/162 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes. Historical links now 1,249 native / 1,303 installed.

Resume: Before another usage family, the sole medium reviewer assesses the exact hou.nodeType category/name argument correlation against two primary overloads, current source and retained final builtin metadata. No narrowing or new native run is admitted by this delivery; preserve actual accepted forms. Reuse completed startup symbol and loaded-handle evidence without rerunning. Preserve the conditional normal-UI options question and unavailable Tractor runtime prerequisite. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No generic census, metric-only signature edits, dependency expansion or unchanged native probes.


## Check the two node-type lookup argument forms

One existing public owner, hou.nodeType, now has two correlated positional-only overloads: a full-name string alone, or a NodeTypeCategory with a required str|None name. Both retain NodeType|None results. Other AST, parameter names and original documentation/body remain unchanged.

One licensed native child captured eight argument observations: two known lookups returned SopNodeType; two missing lookups and category/None returned None; category alone, two strings and full-name/None raised TypeError. Seven initial hypotheses matched, while category/None disproved the eighth and is preserved as an accepted form. This mismatch is evidence, not a failed child or a reason to retry. One stock SOP category/type and a unique missing name do not prove every category.

The old installed wheel passed two return assertions and accepted all four candidate calls. Three were false acceptances against observed TypeErrors; category/None was valid. The changed installed wheel passes the two result assertions, refuses exactly those three forms and retains nullable-name acceptance. Static refusals are not additional native exceptions.

One generated local wheel was built and installed offline/no-deps in the prepared uv consumer, with disabled system packages and unrelated distribution identities unchanged. All 2,165 package files agree across source/wheel/consumer and all 2,168 RECORD entries verify. Both preserved profiles pass 164 caller keys and 26 providers each. Selected existing-merger full-AST equivalence passed; no new whole-frontend generation claim.

This improves one existing signature with zero first-time typed owners and cumulative first-time owners 166. One first native and one first installed historical owner link bring totals to 1,250/1,304. Prior 1,098 cvar lookup-domain projections remain separate. Full public unique-owner denominator remains unknown and all four completion milestones stay open.

On resume, derive current receipt facts and compatibility aliases from the actual current task and reports. Classify inherited current fields before writing; unknown current aliases stop reconciliation. Preserve exact operator authority, historical fields and archived preimages. This continues the bounded reviewed writer change; synthetic checks do not establish general recurrence prevention.

Completed: corrected owners 1/1; native observations 8/8, initial hypotheses 7/8, successful returns 5/5 and TypeErrors 3/3; installed before/after checks 2/2, return assertions 2/2, checker refusals 3/3, preserved nullable-name control 1/1, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 164/164 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes. Historical links now 1,250 native / 1,304 installed.

Resume: Continue bounded primary-supported public annotation precision and discovery work before another usage-only family. Reuse completed startup library/export/loaded-handle evidence; no repeat loader or unchanged native query. Retain normal-UI options prerequisite, Tractor runtime and compiled/lazy/dynamic registration limits. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No generic census, metric-only signature edits or dependency expansion.


## Check category asset calls without a name

One existing public method, hou.OpNodeTypeCategory.createDigitalAsset, now correlates its name with the result: omitted or None name returns None; a string name retains the existing OpNodeType result. Keyword-capable parameters, defaults, full other AST and original documentation/body remain unchanged.

One licensed native child observed two None results: name omitted and name explicitly None, both using the same owned absolute HDA filename and description=None. The owned directory stayed empty; 1,275 selected registry keys/runtime classes, immediate scene/contexts, dirty state and environment were preserved. This is not full registry metadata identity, all-default filename proof, named asset creation or a universal C++ side-effect guarantee.

The old actual installed wheel failed three of four result assertions and accepted two unsafe nonoptional assignments. The named-result assertion already passed. The changed actual installed wheel passes all four result assertions and rejects exactly the two unsafe assignments. Named-result and optional-name checks are static evidence; named creation was not executed.

One generated local wheel was built and installed offline/no-deps in the prepared uv consumer, system packages disabled and unrelated distributions unchanged. All 2,165 package files agree across source/wheel/consumer; all 2,168 RECORD entries verify. Both preserved profiles pass 166 caller keys and 26 providers each. Selected existing-merger full-AST equivalence passed; no new whole-frontend generation claim.

One existing signature improved, zero first-time typed owners and cumulative first-time owners 166. One first native and one first installed historical owner link bring totals to 1,251/1,305. Prior 1,098 cvar lookup-domain projections remain separate. Full public unique-owner denominator is unknown and all four completion milestones remain open.

On resume, derive current receipt facts and compatibility aliases from the actual current task and reports. Classify inherited current fields before writing; unknown current aliases stop reconciliation. Preserve exact operator authority, historical fields and archived preimages. For future execution packets, reuse only named environment constants and derive task facts; do not inherit an entire previous task dictionary. This is a bounded reviewed writer change, not general prevention proof.

Completed: corrected owners 1/1; native no-name observations and None returns 2/2; installed before/after checks 2/2, return assertions 4/4, unsafe assignments refused 2/2, preserved named-result static control 1/1, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 166/166 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes. Historical links now 1,251 native / 1,305 installed.

Resume: Continue bounded primary-supported public annotation precision and discovery work before another usage-only family. Reuse completed startup library/export/loaded-handle evidence; no repeat loader or unchanged native query. Retain normal-UI options prerequisite, Tractor runtime and compiled/lazy/dynamic registration limits. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No generic census, metric-only signature edits or dependency expansion.


## Keep scalar and color ramp values separate

One existing public method, hou.Ramp.values, now returns either a whole tuple of floats or a whole tuple of RGB float triples. The previous element union admitted mixed result kinds. No generic Ramp, constructor/input narrowing, other method, documentation or body changes.

One successful licensed child read values once from each of two owned two-key Linear ramps. It captured exact tuple/item types, independent input values within 1e-6 tolerance, actual hou/_hou/_pdg providers and exact wrapper/builtin bindings. Scene, graph contexts, dirty state, environment, source, process and license restoration passed. Owned input tuple preservation is not full Ramp identity or a universal basis/malformed-input claim.

There were two native child attempts: the first failed script parsing before SDK imports or target calls because two spaces were missing. Its original child, plan, Go review, raw log and receipt remain preserved. The changed r2 scripts passed SDK-free parse/compile and a fresh exact review before the successful child. No unchanged native retry or receipt-repair runtime run occurred.

The old actual installed wheel failed the whole-result assertion and wrongly rejected a homogeneous consumer; it already rejected both unsafe single-kind assumptions. The changed actual installed wheel passes the precise assertion, accepts the consumer and broader result assignment, and preserves both refusals. This is actual installed proof, with both hou and hrecipes.rtypes parser providers verified.

One generated own wheel was built and installed offline/no-deps in the prepared uv consumer, system packages disabled and unrelated distributions unchanged. All 2,165 package files agree across source/wheel/consumer and all 2,168 RECORD entries verify. Both preserved profiles pass 170 caller keys and 26 providers each: all 166 prior callers plus two focused and two retained ramp callers. The retained 14-assertion positive changes only the selected expectation; historical original callers remain immutable. Ten original negative exclusions remain. Selected existing-merger full-AST proof passed; no new whole-frontend claim.

One existing signature improves, zero first-time typed owners and 166 cumulative. Both Ramp.values owner links already existed, so zero first native/installed links: totals remain 1,251 native / 1,305 installed. The 1,098 prior cvar lookup projections stay separate. Full public unique-owner denominator is unknown and all four completion milestones remain open.

On resume, derive current facts and compatibility aliases from this task and actual reports; classify unknown current fields before writing and preserve authority/history/preimages. Reuse only named environment constants in future execution packets, not entire previous task dictionaries. This bounded finite writer repair is UNPROVEN as general prevention.

Completed: corrected owners 1/1; native homogeneous results 2/2, successful children 1/2 (first failed parsing before SDK); installed before/after 2/2, precise result assertion 1/1, practical consumer 1/1, broader compatibility 1/1, unsafe single-kind refusals 2/2, focused providers 2/2, package bytes 2,165/2,165; preserved profiles 2/2 with 170/170 caller keys and 26/26 providers each, including 14/14 retained ramp assertions and 10/10 exclusions. One build, one own-wheel install, four checker processes. Historical links remain 1,251 native / 1,305 installed.

Resume: Continue bounded primary-supported public annotation precision and discovery before another usage-only family. Reuse completed loader/export/native proof and inspect only a concrete supported gap. Retain normal-UI options prerequisite, Tractor runtime and compiled/lazy/dynamic registration limits. Saved 9,847 callable groups are not a full public unique-owner denominator; all four completion milestones stay open. No generic census, metric-only edits or dependency expansion.


## Check optional names when copying agent clips

The AgentClip copy constructor now accepts a string, explicit None or an omitted name. Only the copy overload name annotation changes in the existing overlay and shipped stub; the other four constructor forms, defaults, positional-only arguments, return annotations, documentation and all other AST remain intact.

One licensed two-core child constructed an owned three-transform rig and empty two-sample source clip, then copied it with an omitted name, None and a new string name. All three returned AgentClip objects with the independently specified names and sample counts. Actual hou/_hou/_pdg providers, exact wrapper/new-object/initializer/readback bindings, scene, contexts, dirty state, environment, source and process/license cleanup passed. Owned input lists and source name/count preservation do not prove full rig/clip identity or crowd behavior. Setup and readbacks earn no extra owner credit.

The old actual installed wheel rejected explicit None and an optional string/None name. The corrected actual installed wheel accepts both, preserves two omitted/string result assertions, and still rejects a non-string name and an invalid rig. Both hou and hrecipes.rtypes parser providers and all 2,165 source/wheel/installed bytes verify. No source shadow is counted as installed proof.

One generated own wheel was built and installed offline/no-deps in the prepared uv environment with system packages disabled; unrelated distributions stayed unchanged. All 2,168 RECORD entries verify and only hou-stubs plus RECORD differ from the preceding wheel. Both preserved profiles pass all 170 previous caller keys plus two focused keys: 172 keys and 26 providers each. Selected existing-merger full-AST proof passed before source writes; no whole-generation claim.

One existing signature improves; zero first-time typed owners and 166 cumulative. One first native and one first installed owner link bring historical totals to 1,252 native and 1,306 installed. Constructor setup and name/count readbacks do not add owners. Prior 1,098 public cvar lookup projections remain separate. Full public unique-owner denominator is unknown and all four completion milestones remain open.

Continue from actual task/report facts, derive compatibility aliases from the same facts, classify unknown current fields before writing and preserve historical authority and exact preimages. Reuse only named environment constants and explicitly preserved caller commands, never an entire prior task dictionary. The bounded receipt repair remains UNPROVEN as general prevention; no native/checker run was repeated for receipt repairs.

Completed: corrected owners 1/1; native copy forms 3/3 and successful children 1/1; installed before/after checks 2/2, omitted/string result assertions 2/2, explicit/optional None calls 2/2, invalid name/rig refusals 2/2; focused providers 2/2 and package bytes 2,165/2,165. Preserved profiles 2/2 with 172/172 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes.

Resume: Continue concrete primary-supported public annotation precision and discovery before another usage-only family. Reuse this completed constructor capture and all unchanged loader/export/native proof. Keep normal-UI options, Tractor runtime and compiled/lazy/dynamic registration limits visible. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No metric-only edits, generic census or dependency expansion.


## Check optional names when loading agent shape libraries

The AgentShapeLibrary geometry constructor annotation now accepts a string, explicit None or an omitted name. Only this name annotation changes in the existing overlay and shipped stub; the other two constructors, defaults, positional-only arguments, returns, documentation and all other AST remain intact.

One licensed two-core child created an owned empty library and its documented geometry representation, then loaded it with omitted, None and explicit string names. All three returned exact AgentShapeLibrary objects. Omitted/None names were observed empty; no name-inheritance rule is claimed. The string matched its independent owned literal. Actual hou/_hou/_pdg providers and exact constructor/new-object/initializer/data/name/shapes/data-ID bindings passed. Source empty-library name/shapes and conservative geometry data IDs were preserved; this does not prove full geometry bytes, identity or crowd behavior. Scene/context/dirty/environment/source/process/license cleanup passed. Setup and readbacks add no owner credit.

The old actual installed wheel rejected explicit None and an optional string/None name. The corrected actual installed wheel accepts both, preserves two omitted/string result assertions, and still rejects a non-string name and invalid geometry. Both hou and hrecipes.rtypes parser providers and all 2,165 source/wheel/installed bytes verify. Source shadows are not installed proof.

One generated own wheel was built and installed offline/no-deps in the prepared uv consumer with system packages disabled and unrelated distributions unchanged. All 2,168 RECORD entries verify; only hou-stubs plus RECORD differ. Both profiles preserve all 172 previous caller keys plus two focused keys: 174 keys and 26 providers each. Selected existing-merger full-AST proof passed before writes; no whole-generation claim.

One existing signature improves; zero first-time typed owners and 166 cumulative. One first native and one first installed owner link bring historical totals to 1253 native and 1307 installed. Setup and readbacks do not add owners. Prior 1,098 public cvar projections remain separate. Full public unique-owner denominator unknown; all four completion milestones remain open.

Continue from actual task/report facts, derive compatibility aliases from the same facts, classify unknown current fields before writing, and preserve authority and exact historical preimages. Keep immutable installation-stage actions historical and completed-task actions current. Reuse only named environment constants and explicitly preserved caller commands, never entire prior task dictionaries. Receipt drift prevention remains UNPROVEN with no untouched holdout; no runtime was repeated for receipt repairs.

Completed: corrected owners 1/1; native geometry-name forms 3/3 and successful children 1/1; installed before/after checks 2/2, omitted/string result assertions 2/2, explicit/optional None calls 2/2, invalid name/geometry refusals 2/2; focused providers 2/2 and package bytes 2,165/2,165. Preserved profiles 2/2 with 174/174 caller keys and 26/26 providers each. One native child, one build, one own-wheel installation and four checker processes.

Resume: Continue concrete primary-supported public annotation precision and discovery before another usage-only family. Reuse this completed constructor capture and all unchanged loader/export/native proof. Keep normal-UI options, Tractor runtime and compiled/lazy/dynamic registration limits visible. The saved 9,847 callable groups are not the full public unique-owner denominator; all four completion milestones remain open. No metric-only edits, generic census or dependency expansion.


## Check values returned by agent transform groups

Four AgentTransformGroup getters already have correct annotations: name is str, transformIndices and channelIndices are tuples of int, weights is a tuple of float. No annotation changes, no newly typed owners and no existing-signature improvements; cumulative first-time typed owners remain 166.

Four getter calls on one owned in-memory transform group: string name, two int transform indices, two exact binary float weights and an empty channel tuple. Empty channels prove only empty container, not nonempty element behavior. Owned lists and rig name/count preservation do not prove full rig/group state, identity or crowd behavior. Constructors/support readbacks add no owner credit. No files, nodes, cooks, mutators, channel creation, malformed native inputs or runtime expansion.

One licensed two-core child returned the exact owned name, two integer transform indices, two binary-exact float weights and an empty channel tuple. Actual hou/_hou/_pdg providers, wrapper/native bindings and scene/context/dirty/environment/source/process/license restoration passed. Empty channels do not establish nonempty element behavior. Setup and rig readbacks earn no owner credit.

One actual installed focused check passed four exact return assertions and refused four unsafe assignments. Both hou and hrecipes.rtypes parser providers and all 2,165 source/wheel/consumer bytes match the unchanged generated wheel. No source shadow is counted as installed evidence. No build or installation occurred. The two unchanged 174-key/26-provider profile reports are preserved evidence, not rerun profiles.

Four first native and four first installed owner links bring historical totals to 1,257 native and 1,311 installed. These are usage-link totals, separate from typing and from the unknown full public unique-owner denominator. The frozen 499-row disposition cohort is not 499 missing annotations; 498 unresolved historical identities remain. All four full-goal milestones remain open.

Receipt current facts and compatibility aliases come from this task and actual reports; immutable history and operator authority remain separate. Unknown current aliases are classified before writing. Prevention of receipt drift remains UNPROVEN without an untouched holdout; no runtime is repeated for receipt repair.

Completed: native getter values 4/4; successful native children 1/1; actual installed checks 1/1 with return assertions 4/4 and unsafe assignments refused 4/4; focused providers 2/2; package bytes 2,165/2,165. Reused profiles 2/2 retain 174/174 caller keys and 26/26 providers each; no profile rerun. One native child and one checker; zero builds/installations.

Resume: Reassess a concrete primary-supported annotation precision or finite public-discovery gap before selecting another usage-only family. Preserve the completed four-getter values and unchanged wheel/profile evidence. Full public unique-owner denominator remains unknown and all four completion milestones remain open. Do not reopen disposed inherited signatures, repeat generic censuses or unchanged probes, broaden to unrelated dependencies, or make metric-only edits.


## Check whether agent metadata can be cleared

The existing AgentDefinition.setMetadata setter now accepts AgentMetadata or None. The parameter remains required, with argument rules, return, docs and every unrelated source AST preserved. One existing signature improves; zero newly typed owners and 166 cumulative first-time typed owners.

Two setter calls on one owned modifiable in-memory definition: AgentMetadata object control then explicit None. Capture return/exception before getter/data readback. Nullable annotation justified only by successful control and normal None setter return followed by exact None getter. Refusal is diagnostic evidence, not an annotation correction. Finite rig name/count, empty library name/shape count, source metadata dictionary and input lists preserved; no full state/identity/crowd claim. Constructors/getters/data/support add zero owner credit. No files, nodes, cooks, external objects, malformed pointer objects or retry/setup alteration.

One licensed two-core child first set valid metadata and read the independent integer marker 17, then passed None: the setter returned normally and the getter returned exactly None. Both setter observations were captured before their getter readbacks. Actual hou/_hou/_pdg providers, exact wrapper/native bindings and scene/context/dirty/environment/source/process/license restoration passed. Support constructors and readbacks earn no owner credit; finite preservation does not prove full state, identity or crowd behavior.

The old actual installed wheel rejected explicit None and optional AgentMetadata|None. The corrected actual installed wheel accepts both, preserves one valid metadata result assertion and still refuses integer/string arguments. Both hou and hrecipes.rtypes parser providers and all 2,165 source/wheel/installed bytes match. Source shadows are not installed proof.

One generated own wheel was built and installed offline/no-deps in the existing uv consumer with system packages disabled and unrelated packages unchanged. All 2,168 RECORD entries verify; only hou-stubs and RECORD changed. Both changed-wheel profiles preserve all 174 previous keys plus two last-delivered getter keys and two current setter keys: 178 keys and 26 providers each. No fresh native rerun or whole-generation claim.

One first native and one first installed setter link bring historical totals to 1,258 native and 1,312 installed. These usage totals are separate from typing, 1098 prior public cvar projections and the unknown full public unique-owner denominator. The frozen 499 disposition cohort is not 499 missing annotations; 498 unresolved historical identities and all four milestones remain open.

Project current receipt facts and compatibility aliases once from the actual task/reports. Preserve immutable history/operator authority and classify unknown current aliases before writing. Keep installation-stage next actions historical and completed-task actions current. Recurrence prevention remains UNPROVEN without an untouched holdout; no runtime repeats for receipts.

Completed: corrected existing owners 1/1; native setter forms 2/2 and successful children 1/1; installed before/after 2/2, valid metadata assertions 1/1, explicit/optional None accepted 2/2, invalid metadata refused 2/2; focused providers 2/2; package bytes 2,165/2,165. Both preserved profiles 178/178 caller keys and 26/26 providers. One native child, one build, one own-wheel install and four checker processes.

Resume: Continue exact primary-supported public annotation precision and finite discovery before another usage-only family. Preserve this completed metadata clearing proof, all unchanged native/loader evidence and the 178-key profiles. Full public unique-owner denominator remains unknown and all four completion milestones remain open. Keep UI/Tractor/compiled-lazy-dynamic limits visible; no metric-only edits, generic census or unrelated dependency expansion.


## Check which arguments select agent layer bindings

The existing AgentLayer.bindings transform parameter now requires int when supplied. Its omitted default and positional-only rule remain, along with return type, docs and every unrelated source AST. One existing signature improves; zero newly typed owners and 166 cumulative first-time typed owners.

One owned empty in-memory layer: omitted argument and integer zero controls, then explicit None. Every return/exception captured before support readback. Narrow existing parameter to int only after both controls succeed and None raises exact TypeError; preserve Optional if None succeeds. No setup/oracle alterations. Empty tuple controls prove no nonempty filtering or shape binding value types. Finite names/counts/input vectors only, not full state/identity/crowd behavior. Three constructors and support readbacks add zero owner credit. No files, nodes, cooks, external objects or retry.

One licensed two-core child queried one owned empty layer without an argument and with integer zero; both returned exact empty tuples. Explicit None raised an exact TypeError at native overload dispatch. Each target outcome was captured before support readback. All three observations satisfy the independent diagnostic; the expected None exception is not a failed child. Actual hou/_hou/_pdg providers, exact wrapper/native bindings and scene/context/dirty/environment/source/process/license restoration passed. Empty tuples do not validate nonempty filtering or shape element types. Three setup constructors and readbacks earn no owner credit.

The old actual installed wheel accepted explicit None and optional int|None. The corrected actual installed wheel refuses both, preserves two omitted/integer return assertions and still refuses a string argument. Both hou and hrecipes.rtypes parser providers and all 2,165 source/wheel/installed bytes match. Source shadows are not installed proof.

One generated own wheel was built and installed offline/no-deps in the existing uv consumer with system packages disabled and unrelated packages unchanged. All 2,168 RECORD entries verify; only hou-stubs and RECORD changed. Both changed-wheel profiles preserve all 178 previous caller keys and append two current keys: 180 keys and 26 providers each. No fresh native rerun or whole-generation claim.

One first native and one first installed owner link bring historical totals to 1,259 native and 1,313 installed. Usage totals stay separate from typing, 1098 prior public cvar projections and the unknown full public unique-owner denominator. The frozen 499 disposition cohort is not 499 missing annotations; 498 unresolved historical identities and all four milestones remain open.

Project current receipt facts and compatibility aliases once from actual task/reports. Preserve immutable history/operator authority and classify unknown current aliases before writing. Keep installation-stage next actions historical and completed-task actions current. Recurrence prevention remains UNPROVEN without an untouched holdout; no runtime repeats for receipts.

Completed: corrected existing owners 1/1; native argument observations 3/3 (valid controls 2/2 and expected None refusal 1/1), successful children 1/1; installed before/after 2/2, omitted/integer assertions 2/2, explicit/optional None refused 2/2, invalid string refused 1/1; focused providers 2/2; package bytes 2,165/2,165. Both preserved profiles 180/180 caller keys and 26/26 providers. One native child, one build, one own-wheel install and four checker processes.

Resume: Continue exact primary-supported public annotation precision and finite discovery before another usage-only family. Preserve completed omitted/integer versus explicit None binding-argument evidence, all unchanged native/loader proof and the 180-key profiles. Full public unique-owner denominator remains unknown and all four completion milestones remain open. Keep UI/Tractor/compiled-lazy-dynamic limits visible; no metric-only edits, generic census or unrelated dependency expansion.
