# ADR 0001: Integrate Houdini contracts into the existing stub package

Date: 2026-12-04
Status: Accepted for this fork's integration work by the operator instruction to start the chain and continue.
Scope: Public `hou` and `pdg` migration and usage validation in this fork.

## Context

Type annotations describe calls a type checker accepts. A successful type check alone does not show that Houdini accepts those calls.
The earlier prototype collected annotations and native usage evidence separately. The integration prototype demonstrates a small contribution through this repository's existing package and generator.
This document records the agreed integration direction. It is the canonical architecture-principles document for this work.

The root integration prototype improves three already typed inputs and repairs one module export. It does not complete the migration.
Historical counts are 9,588/9,744 annotated (98.40%) and 5,447/9,744 with finite evidence (55.90%). Those counts retain their original version and denominator.
Houdini 22.0.508 observations are separate evidence. Full strict usage completion remains unknown.

## Principles

1. **Use one distributed package.** Deliver corrections through `types-houdini` in this repository. Keep one provider for each module in an installed consumer environment. Do not create a competing stub distribution to merge declarations implicitly.
2. **Keep corrections with the existing generator owners.** Use the annotation overlays and their existing merger. Regenerate the corresponding shipped stubs. Repair shared generation behavior in the existing generator when necessary. Avoid independent hand-maintained generated corrections.
3. **Prove native use and static use independently.** Pair meaningful accepted native calls and readbacks with strict installed-package callers. Include discriminating rejected shapes where the contract requires them. Introspection and annotation counts cannot establish runtime input or return behavior. Finite observations prove only their recorded cases.
4. **Bound the first migration to public hou and pdg.** Reconcile public identities and aliases before copying declarations. Keep concrete native callback and service types when real dispatch supports them. Other modules enter this phase only as dependencies of those public contracts.
5. **Bind evidence to versions and inputs.** Record the Houdini build, source revision or digest, package provider, tool versions and exact selected cases. Keep older evidence under its original identity. Reuse passing evidence when its relevant inputs are unchanged; rerun the affected boundary when they change.
6. **Keep progress measures separate.** Report annotated public functions/methods, finite native evidence, installed static evidence and full usage completion separately. State the denominator and newly typed public-function/method delta. An improved already typed signature or repaired module export is a separate result.

## Existing owners

- `houdini/annotation_overlays.py`: overlay merging and source staging.
- `houdini/annotations/`: durable corrections.
- `houdini/stubgen_houdini.py` and `houdini/stubgen_houdini_libs.py`: stub generators.
- `houdini/check_annotations.py`, `houdini/check_compiled_overlay.py` and `houdini/annotate/build_batches.py`: annotation checks and worklists.
- `houdini/check_hou_signatures.py` and `houdini/check_runtime_types.py`: existing signature and runtime checks.
- `houdini/pyproject.toml`: package build and development dependencies.

Build on these owners. Reuse the earlier prototype's finite native cases and strict callers as evidence and fixtures after checking their version and public-provider correspondence.
Any extra check must cover a gap these owners do not already observe.

## Delivery and resource bounds

The root draft PR contains the exact reviewed integration prototype. Later delivery PRs form one linear chain from its tip. Do not merge as part of this work.
Prepare, review and publish bounded, dependency-ordered tickets throughout the existing full public hou+pdg goal. On 6 December 2026 the operator superseded per-batch approval with standing authorization to select, prepare, publish and execute successive in-scope tasks autonomously. Batch completion is a checkpoint, not a new human decision or terminal goal. Preserve historical approvals as evidence. No merge or unrelated scope is authorized.

Keep one source writer and one medium-effort read-only reviewer. Continue independent authorized source/native tasks while a genuine installation decision is pending. Combine changed project stubs into meaningful validation candidates; source shadow checks never count as installed-package validation. On 6 December 2026 the operator also granted standing approval to install our generated local stub packages in uv-managed test environments. Verify exact wheel hashes and isolated destinations; install offline without dependencies. New third-party dependencies retain their separate explicit human approval requirement. Do not ask for approval or send reminders for generated local stub wheels in these environments. Only a real missing authority or external prerequisite blocking all safe in-scope work may stall the goal.
Use the existing licensed native launcher. Run at most one two-core Hython child, with at least 8 GiB available memory before launch.
Do not publish the prototype wheel under its unchanged upstream version. Generated local test-wheel installation follows the standing authority above; third-party package installation requires explicit operator approval. Existing committed lockfile reproduction remains allowed.

## Sources and limits

- [Python typing distribution specification](https://typing.python.org/en/latest/spec/distributing.html): module resolution and stub distribution behavior. The single-provider choice above is this project's decision.
- [Mypy stubtest documentation](https://mypy.readthedocs.io/en/stable/stubtest.html): introspection cannot verify return types.
- [SideFX verb guide](https://www.sidefx.com/docs/houdini/model/verbs.html): native geometry operations, including unwired inputs.
- [Reviewed integration prototype](https://github.com/supernecronomicon/cg-stubs/pull/1): exact five-file delivery and its stated evidence limits.

The operator's private strategy and prototype reports retain detailed historical evidence. Private evidence links do not replace reproducible checks for future contributors.
