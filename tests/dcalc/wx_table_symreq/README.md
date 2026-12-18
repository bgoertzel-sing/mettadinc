# WX-TABLE-SYMREQ (t-2026-12-18-mettadinc-wx-table-symreq): CheckBlockPartition on the table engine

Worked examples step 10 (survey row 10, cause C-REQ-SYM-GATE, mg rows 10, 11, 78-82).

- `step1_first_refusal.tsv`: the 7 mg rows at the start commit 6e1ba72 (origin/main, includes step 9 PR #82), both
  modes. Beyond: "request CheckBlockPartition is outside the M0 fragment"; release: the same for 78-80,
  "library NatArith is outside the first release" for 10, 11, 81, 82.
- Path (src): `ops_dispatch.c` sends CheckBlockPartition to `dc_req_table_partition` (`ops_bpart.c`) in beyond-release
  mode only, for a Crisp or Graded module that reaches the table branch (a `(Carriers Symbolic)` module still goes to
  the symbolic engine first, ops_dispatch.c `m->symbolic`; release mode is unchanged). The path checks the obligations
  the symbolic engine checks (ops_sym.c `sym_check_partition`: Coverage, Disjointness, Membership of each
  representative, Constancy of every observation on a block, Stability of every action into the block its Successor
  names; Successor Any as there) by exact enumeration of the `(On carrier)`. It calls nothing of the symbolic engine.
  - states: the carrier as the table engine enumerated it; when the table engine did not admit it and it is a
    `(Reach M (From e ..))` carrier, its exact reachable set by breadth-first search under M's actions, at most 4096
    states (the table engine's Product bound); beyond that Unsupported naming the bound, never truncated.
  - ports: by the machine's tables when it was tabulated; otherwise from the machine declaration (Like, ActionsOf
    followed), each map read by `dc_eval_map_at_logic` (model.c: the WX-MAPCALL reading with the Crisp logic, NatArith
    as the module opts in; the same as `dc_eval_map_at`, and also in a Graded module beyond release).
  - blocks: `(Body ($x) predicate)` read by `dc_eval_pred_at` (model.c, new): a Bool value or no value (Unsupported).
  - a value the engine cannot compute (a port or predicate with no value, a non-Reach carrier the table engine did not
    enumerate, a graded/bagged/merged port, `(Budget ..)`, `(Invariant ..)`) is Unsupported with the reason.
  - a refutation names the first obligation that fails, at the first state in enumeration order, and is replayed on
    the witness alone; a Checked answer carries a TablePartition certificate (block sizes and representatives, the
    successor map, a digest of every state's block) and is replayed by a second full pass.
- Ours (shapes the documents do not fix): Graded modules take the path only when no port of the machine carries
  `(Values Tol)` (the claim's Literal equality, every observation compared exactly); a decimal representative or Reach
  start on a `(BitVector w)` carrier is the word of that value (as ops_sym.c and doc03's reference evaluator read it);
  the envelope's Fragment is the table engine's M0-EnumeratedDeterministic.
- `run_table_symreq.py`: gates (tab, reach, dual: hand-answered fixtures; mg rows both modes; nosym: source and object
  file; xcheck: table vs symbolic on every tracked fixture with a CheckBlockPartition, plus this step's fixtures).
  `run_table_symreq_mutants.py`: a control and the mutants listed there. Both run in `tools/dcalc-run-all.sh`.
