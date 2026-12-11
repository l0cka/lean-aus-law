import AusLaw.Kernel.Types

namespace AusLaw.Kernel

def isActInForce : ActStatus → Bool
  | .inForce => true
  | _ => false

def isProvActive : ProvisionStatus → Bool
  | .active => true
  | _ => false

def isProvRepealed : ProvisionStatus → Bool
  | .repealed => true
  | _ => false

def checkActBST (tree : ActTree) (lo : Option Nat) (hi : Option Nat) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => Nat.blt l entry.actIdx
    let okHi := match hi with
      | none => true
      | some h => Nat.blt entry.actIdx h
    okLo && okHi &&
      checkActBST left lo (some entry.actIdx) &&
      checkActBST right (some entry.actIdx) hi

def isValidActTree (tree : ActTree) : Bool :=
  checkActBST tree none none

def findAct (tree : ActTree) (targetActIdx : Nat) : Option ActEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    match Nat.beq targetActIdx entry.actIdx with
    | true => some entry
    | false =>
      match Nat.blt targetActIdx entry.actIdx with
      | true => findAct left targetActIdx
      | false => findAct right targetActIdx

def checkProvBST (tree : ProvTree) (lo : Option Nat) (hi : Option Nat) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => Nat.blt l entry.pathIdx
    let okHi := match hi with
      | none => true
      | some h => Nat.blt entry.pathIdx h
    okLo && okHi &&
      checkProvBST left lo (some entry.pathIdx) &&
      checkProvBST right (some entry.pathIdx) hi

def isValidProvTree (tree : ProvTree) : Bool :=
  checkProvBST tree none none

def findProvision (tree : ProvTree) (targetPathIdx : Nat) : Option ProvisionEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    match Nat.beq targetPathIdx entry.pathIdx with
    | true => some entry
    | false =>
      match Nat.blt targetPathIdx entry.pathIdx with
      | true => findProvision left targetPathIdx
      | false => findProvision right targetPathIdx

def isRepealedActTarget (acts : ActTree) (ref : CrossRef) : Bool :=
  match findAct acts ref.targetActIdx with
  | none => false
  | some act => !(isActInForce act.status)

def isMissingProvisionInAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => true
  | some _ => false

def isRepealedProvisionInAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => false
  | some p => isProvRepealed p.status

def isDanglingInTargetAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => true
  | some p => !(isProvActive p.status)

def hasDuplicateSibling (actProvs : ProvTree) (pathIdx : Nat) : Bool :=
  match findProvision actProvs pathIdx with
  | none => false
  | some p => Nat.blt 1 p.siblingCount

def defKeyEq (a b : DefKey) : Bool :=
  Nat.beq a.actIdx b.actIdx && Nat.beq a.termIdx b.termIdx

def defKeyLt (a b : DefKey) : Bool :=
  Nat.blt a.actIdx b.actIdx || (Nat.beq a.actIdx b.actIdx && Nat.blt a.termIdx b.termIdx)

def checkDefBST (tree : DefTree) (lo : Option DefKey) (hi : Option DefKey) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => defKeyLt l entry.key
    let okHi := match hi with
      | none => true
      | some h => defKeyLt entry.key h
    okLo && okHi &&
      checkDefBST left lo (some entry.key) &&
      checkDefBST right (some entry.key) hi

def isValidDefTree (tree : DefTree) : Bool :=
  checkDefBST tree none none

def findDef (tree : DefTree) (k : DefKey) : Option DefEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    match defKeyEq k entry.key with
    | true => some entry
    | false =>
      match defKeyLt k entry.key with
      | true => findDef left k
      | false => findDef right k

def isPhantomImportedDef (defs : DefTree) (src tgt : DefKey) : Bool :=
  match findDef defs src with
  | some e =>
    match e.target with
    | some k =>
      match defKeyEq k tgt with
      | true =>
        match findDef defs tgt with
        | none => true
        | some _ => false
      | false => false
    | none => false
  | none => false

def checkCycleChain (defs : DefTree) (first : DefKey) : List DefKey → Bool
  | [] => false
  | [last] =>
    match findDef defs last with
    | some e =>
      match e.target with
      | some nxt => defKeyEq nxt first
      | none => false
    | none => false
  | curr :: nxt :: rest =>
    match findDef defs curr with
    | some e =>
      match e.target with
      | some t =>
        match defKeyEq t nxt with
        | true => checkCycleChain defs first (nxt :: rest)
        | false => false
      | none => false
    | none => false

def isCircularDefCycle (defs : DefTree) (cycle : List DefKey) : Bool :=
  match cycle with
  | [] => false
  | first :: _ => checkCycleChain defs first cycle

def inInterval (iv : Interval) (x : Nat) : Bool :=
  let okLo := match iv.lo with
    | none => true
    | some b =>
      match b.inclusive with
      | true => !(Nat.blt x b.value)
      | false => Nat.blt b.value x
  let okHi := match iv.hi with
    | none => true
    | some b =>
      match b.inclusive with
      | true => !(Nat.blt b.value x)
      | false => Nat.blt x b.value
  okLo && okHi

def isUnsatisfiableInterval (iv : Interval) : Bool :=
  match iv.lo, iv.hi with
  | some a, some b =>
    Nat.blt b.value a.value || (Nat.beq a.value b.value && !(a.inclusive && b.inclusive))
  | _, _ => false

def isBoundaryGapWitness (iv1 iv2 : Interval) (w : Nat) : Bool :=
  match iv1.hi, iv2.lo with
  | some hi1, some lo2 =>
    Nat.beq hi1.value w &&
    Nat.beq lo2.value w &&
    !(hi1.inclusive) &&
    !(lo2.inclusive) &&
    !(inInterval iv1 w) &&
    !(inInterval iv2 w)
  | _, _ => false

def isBoundaryOverlapWitness (iv1 iv2 : Interval) (w : Nat) : Bool :=
  match iv1.hi, iv2.lo with
  | some hi1, some lo2 =>
    Nat.beq hi1.value w &&
    Nat.beq lo2.value w &&
    hi1.inclusive &&
    lo2.inclusive &&
    inInterval iv1 w &&
    inInterval iv2 w
  | _, _ => false

end AusLaw.Kernel
