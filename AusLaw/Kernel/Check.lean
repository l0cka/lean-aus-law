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

end AusLaw.Kernel
