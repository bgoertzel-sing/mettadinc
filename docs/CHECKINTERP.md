# CheckInterpretation on the table engine (worked examples step 11, T-CHECKINTERP)

Beyond release only (`--beyond-release`); release 1 is unchanged. The sources are Ben's documents:
doc04 (`docs/e0/docs/04_omega_memory_goals_part1/mettadinc_omega_memory_goals.txt`) §3.2 "Consumer registry",
§3.5 "Consumers and custody", §8.5 "Classifying a proposed goal change", Table 7, and its registry patch
`validation_bundle/mg_registry_patch.json` (declaration `Consumer`, request `CheckInterpretation`, witness type
`RecordWitness`). Rules the documents do not give are marked **ours**, with the reason.

## What the documents give

- `(Consumer Name (Of Machine) (Accepts ...) (Custody Frame|Agent) [(Decode map)])`. `Of`, `Accepts` and `Custody`
  are required; `Decode` is optional (patch, `declarations.Consumer`).
- `(CheckInterpretation Old New [(Via AbstractionMap)])`, Old and New consumer names (patch, `requests.CheckInterpretation`).
- The claim, the interpretation obligation: for every valid record x, that is every state of the old consumer's
  machine, `d_new(g_new(x)) = d_old(g_old(x))`; with `(Via h)`, `d_new(g_new(h x)) = d_old(g_old(x))`. g is the
  consumer's goal answer: its machine's observer, or the tuple of its observers in declaration order. d is the map
  its `Decode` field names (patch; doc04 §8.5 item 3 and 4).
- Checked, or Refuted with a `RecordWitness` (Record, OldAnswer, NewAnswer, OldDecision, NewDecision): the least
  record in carrier order whose two decisions differ (patch; doc04 l.1886 prints one).
- InvalidInput, naming the mismatch, when a consumer declares no decoder; when the two machines have different state
  carriers and no Via is given; when the map's Source or Target is not the old or the new consumer's machine; when h
  leaves the new machine's states (patch).
- A frame consumer accepts only Checked results unless the external ceremony records otherwise (doc04 §3.5 rule 1;
  patch, `Accepts`). Custody is `Frame` or `Agent` (patch, `Custody`).
- The result is bound to both consumer declarations, both machines with their observers, both decoders with their
  custody, and the records it ranges over (patch).

## How the table engine checks it

The records are the old machine's state carrier as the table engine enumerated it, in enumeration order (for a
Product carrier, the declared order of each component, the last component fastest). For each record x it computes
both answers (the tabulated observer, or the tuple of tabulated observers in declaration order), applies h when Via
is given, applies each decoder by the map evaluator the table path already uses (`dc_eval_map_at_logic`), and
compares the two decisions literally. The first record whose decisions differ is the witness; it is replayed alone.
A Checked result is confirmed by a second full pass. Nothing here calls the symbolic engine.

## Rules we had to add (ours)

1. **ours: a consumer whose machine the table engine did not admit is Unsupported, with that machine's own reason.**
   Reason: the obligation is about the machine's answers; when the engine cannot compute them for the machine itself
   (its MinimizeForQueries row is Unsupported), it cannot compute them here either, and the order forbids answering
   a row whose consumer machine is still Unsupported.
2. **ours: the Accepts check reads custody.** A `(Custody Frame)` consumer whose `Accepts` clause admits anything
   beyond `Checked` (Estimated, Conditional) is Unsupported, naming the clause. Reason: doc04 §3.5 allows it only when
   "the external ceremony records otherwise", and no form of the language records that ceremony, so this engine
   cannot see whether the record exists. Refusing is the sound choice; an `(Custody Agent)` consumer may carry such a
   clause. An `Accepts` clause outside the registry forms, or a Custody other than Frame or Agent, is InvalidInput.
3. **ours: "carrier order" is the table engine's enumeration order** (above). Reason: the patch says "least record in
   carrier order" without defining the order of a Product carrier; this order gives doc04's witnesses (Table 7:
   age 3 for the three-day change, age 0 for the negated goal, both open, normal priority, for Ben).
4. **ours: a decoder that has no value at an answer is Unsupported**, naming the decoder and the answer. Reason: the
   documents give no meaning to a partial decoder; never a wrong Checked.
5. **ours: Via with the same state carrier.** When both machines read the same carrier and Via is given, h is still
   applied. Reason: the patch defines Via as the map along which the obligation is checked, with no exception.
6. **ours: custody is recorded, not compared.** Both decoders' custody is bound into the result (patch); the two
   consumers' custody need not be equal. Reason: doc04 §3.5 rule 5 makes custody a rule about who may write a decoder,
   which is the gate's business, not this check's.
