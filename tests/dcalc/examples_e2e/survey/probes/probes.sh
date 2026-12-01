#!/bin/sh
# WX-SURVEY review 3, finding 7: the exact edit behind every committed probe, as commands (survey only; edited copies,
# answers from them are NOT valid, they only expose the next cause). Each output ends with an "rc=<exit>" line
# appended by run_probe.sh. Usage: PROBE_OUT=<dir> sh probes/probes.sh [name...]   (default: all; default dir probes/)
S=$(cd "$(dirname "$0")/.." && pwd); P="sh $S/run_probe.sh"
B=03_four_worked_examples/validation_bundles; MG=04_omega_memory_goals_part1/validation_bundle
LS=05_live_memory_part2/validation_bundle; WX=06_wmtm_worked_example/validation_bundle
want() { [ $# -eq 0 ] || [ -z "$ONLY" ] || echo " $ONLY " | grep -q " $1 "; }
ONLY="$*"
NOIF='s/(If (Eq (Add $p $n) 0) (Rat 1 2) (Div $p (Add $p $n)))/(Div $p (Add $p $n))/'
NAT='s/RationalArith/NatArith/g'
NOST='s/^\( *(Use .*\) Statistics)/\1)/'
want ex1_crisp     && $P ex1_crisp     $B/ex1_belief_memory belief_memory.metta 's/(Profile Graded)/(Profile Crisp)/'
# ex1_noif, ex1_noif_ctr, ex3_cases: reconstructed edits; same status and reason counts as the committed outputs, but module digests differ (the original edit was not recorded exactly)
want ex1_noif      && $P ex1_noif      $B/ex1_belief_memory belief_memory.metta "$NOIF"
want ex1_noif_ctr  && $P ex1_noif_ctr  $B/ex1_belief_memory belief_memory.metta "$NOIF; s/^\( *(Use NatArith\))/\1 Contracts)/"
want ex3_cases     && $P ex3_cases     $B/ex3_skill_share skill_share.metta 's/(Body ($y) (Not (pillar $y)))/(Cases ((Tuple $a $b) (Not (pillar (Tuple $a $b)))))/'
want mg_sym        && $P mg_sym        $MG memory_goals.metta 's/(Profile Crisp)/(Profile (Dynamics Deterministic) (Values Crisp) (Carriers Symbolic))/'
want mg_tick       && $P mg_tick       $MG memory_goals.metta 's/(later $r)/$r/'
want ls_nat        && $P ls_nat        $LS live_memory.metta "$NAT"
want ls_nat_st     && $P ls_nat_st     $LS live_memory.metta "$NAT; $NOST"
want ls_nat_st2    && $P ls_nat_st2    $LS live_memory.metta "$NAT; $NOST" memory_goals.metta
want ls_norat     && $P ls_norat     $LS live_memory.metta "$NAT; s/ BoundedSets//"
want wx_nat        && PROBE_EDIT_ALSO=live_memory.metta $P wx_nat $WX wmtm_example.metta "$NAT" live_memory.metta memory_goals.metta
want wx_nat_st     && PROBE_EDIT_ALSO=live_memory.metta $P wx_nat_st $WX wmtm_example.metta "$NAT; $NOST" live_memory.metta memory_goals.metta
# ex1_crisp_noobs: first 12 results match the committed output byte for byte; a full rerun on protomega2 exceeds run_probe.sh's 300 s timeout (rc=124)
want ex1_crisp_noobs && $P ex1_crisp_noobs $B/ex1_belief_memory belief_memory.metta 's/(Profile Graded)/(Profile Crisp)/; s/ *(Observe \(strength\|confidence\) [a-z-]* (Values Dist01))//'
