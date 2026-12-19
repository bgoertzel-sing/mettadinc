# Name scoping for `(Import M (Only ..))` (worked examples step 12, IMPORT-NAMECLASH)

Beyond release only (`--beyond-release`); release 1 is unchanged. Rules that Ben's documents do not give are marked
**ours**, with the reason.

## What the documents give

- Grammar, spec `docs/e0/docs/01_language_specification/mettadinc_language_spec.txt` l.1714:
  `import ::= (Use library+) | (Import module-ref (Only name+))`.
- Spec l.1751-1754: "Names. Use resolves library names; Import brings selected declarations from an immutable
  module. [...] Duplicate declaration names, duplicate keyed fields, unknown fields or arguments, missing required
  arguments and conflicting imports are InvalidInput."
- Spec l.405-407: "A certificate that is valid for one machine is no evidence about another, even one with the same
  carrier, or with the same name in another module, so every result records its binding: the subject declarations,
  by module digest and name". The same name in two modules can name two different objects.
- doc05 `docs/e0/docs/05_live_memory_part2/mettadinc_live_memory.txt` l.1640-1642: "The class map sends a live claim
  to Part I's claim, and two stuttering simulations connect the live rules to Part I's machines, which the module
  imports." LiveArbitration (l.1643-1646 on) declares its own `Claim` and imports `(Only Weighted NormFirst)` from
  ClaimArbitration, whose machines run on ClaimArbitration's own `Claim`. Two `Claim`s are meant to coexist.
- Ben's reference evaluator `05_live_memory_part2/validation_bundle/ls_eval.py` l.127-134 (`World.find`): a name
  visible in a module is its own declaration first, then a name on one of its Only lists, looked up in the
  exporting module. Every lookup made while evaluating an imported declaration uses that declaration's home module
  (`fn`, l.443-452; `carrier_type`/`var`, l.455-470). So an imported declaration keeps its home meaning, and the
  names it uses that are not on the Only list are not visible in the importing module.

## The rule we implement

1. A name on the Only list that the importing module also declares is refused, as now (spec l.1753 "duplicate
   declaration names [...] conflicting imports are InvalidInput"; the admission check reports it).
2. A declaration of M that an imported one uses but that is not on the Only list (a helper) keeps its meaning in M.
   If the importing module also declares that name, differently, the two are different objects (spec l.405-407,
   doc05 l.1640-1642, ls_eval.py `find`): the local name keeps the local declaration, and the imported declarations
   use M's helper under a qualified name. Nothing in the importing module can name M's helper.
3. **ours**: the qualified name is `M.name` (e.g. `ClaimArbitration.Claim`). Reason: the engine elaborates a module
   into one flat set of declarations, so two objects need two names; `M.name` is the module-and-name binding of spec
   l.406-407. If `M.name` is itself declared in the importing module or in M, the import is refused (Unsupported,
   naming both).
4. **ours**: the renaming is applied only to occurrences that are names: a declaration's own name; the head of an
   application; the map of `(Observe o m)`, `(Action a m)`, `(Relation m)`; and type and carrier positions (`From`,
   `To`, `States`, `Of`, `Product`, `Subset`, `Reach`, `Like`, `ActionsOf`, `On`, `Source`, `Target`, the type of
   `For` and `Const`, the types under `Parameters`). Observer and action labels are not declarations and are left
   unchanged. Any other occurrence of a clashing name (a bare atom in a pattern or an expression, where spec §5.2
   lets an atom of a Symbol carrier denote itself) is refused, Unsupported, naming both declarations. Reason: in
   those places a name and an atom read alike, and guessing could change a value, so a Checked could be wrong.
5. **ours**: the renaming applies to every helper whose name this module also declares, also when the two texts are
   equal. Reason: equal text is not equal meaning when the names inside it resolve differently in the two modules;
   renaming always is never wrong, sharing can be.
6. **ours**: the declarations an import brings (the Only names and their helpers) are placed at the import, in their
   home module's order. Reason: the engine admits a declaration only after the ones it names, and the helpers were
   appended after their users, so an imported machine whose carrier is a helper was refused InvalidInput ("names no
   declared carrier") although the documents accept it. This also changes imports without any clash (gate G6).
7. **ours** (review 1, F1): two imports that bring in two different declarations with one name (helper next to
   helper, or an Only name next to another module's helper, in either order) are refused, Unsupported, naming both
   declarations and both modules. Reason: the engine kept the first one and let the second module's declarations
   run on it, so the same request answered Checked or Refuted depending on import order (a wrong Checked). By
   ls_eval.py `find` the two are different objects, so qualifying both would also follow the documents; we refuse
   because the order asks that a clash that changes meaning stay refused naming both, no document module has two
   Import lines (no row needs it), and Unsupported (not InvalidInput) because spec l.1753's "conflicting imports"
   concerns the names an import makes visible, and helpers are not visible. One declaration of one module reached
   through two of its imports is one object, and this rule does not fire on it (the admission check may still
   refuse the repeated name, InvalidInput). Gates G7, mutants `import_dup_reuses_first` and
   `twins_unchecked`.
8. In release mode none of this runs: the import of helpers itself is beyond release (WX-DPROC), and release output
   is unchanged.

## Choices the documents leave, and why this one

- The local declaration shadows the helper inside the imported declarations: refused by the documents (ls_eval.py
  evaluates in the home module) and by soundness: Part I's `Weighted` would silently run on the live `Claim`, a
  different machine from the one doc04 checked. This is the mutant `local_overrides_import` of tests/dcalc/wx_importscope/run_importscope_mutants.py; the order's mutant, the import overriding the local declaration, is `import_overrides_local`.
- Refusing every clash (the behaviour before this step): sound, but the documents say the two `Claim`s coexist, so
  it refuses what Ben's documents accept.
- Qualifying (this rule) is the documents' rule; it answers nothing by itself, it only lets the request reach its
  next check. No second sound choice gives different answers, so there was nothing to block on.
