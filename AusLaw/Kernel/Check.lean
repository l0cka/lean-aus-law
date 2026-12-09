import AusLaw.Kernel.Types

namespace AusLaw.Kernel

def checkActBST (tree : ActTree) (lo : Option UInt32) (hi : Option UInt32) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => l < entry.actIdx
    let okHi := match hi with
      | none => true
      | some h => entry.actIdx < h
    okLo && okHi &&
      checkActBST left lo (some entry.actIdx) &&
      checkActBST right (some entry.actIdx) hi

def isValidActTree (tree : ActTree) : Bool :=
  checkActBST tree none none

def findAct (tree : ActTree) (targetActIdx : UInt32) : Option ActEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    if targetActIdx == entry.actIdx then
      some entry
    else if targetActIdx < entry.actIdx then
      findAct left targetActIdx
    else
      findAct right targetActIdx

def checkProvBST (tree : ProvTree) (lo : Option UInt32) (hi : Option UInt32) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => l < entry.pathIdx
    let okHi := match hi with
      | none => true
      | some h => entry.pathIdx < h
    okLo && okHi &&
      checkProvBST left lo (some entry.pathIdx) &&
      checkProvBST right (some entry.pathIdx) hi

def isValidProvTree (tree : ProvTree) : Bool :=
  checkProvBST tree none none

def findProvision (tree : ProvTree) (targetPathIdx : UInt32) : Option ProvisionEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    if targetPathIdx == entry.pathIdx then
      some entry
    else if targetPathIdx < entry.pathIdx then
      findProvision left targetPathIdx
    else
      findProvision right targetPathIdx

def isRepealedActTarget (acts : ActTree) (ref : CrossRef) : Bool :=
  match findAct acts ref.targetActIdx with
  | none => false
  | some act => act.status != ActStatus.inForce

def isMissingProvisionInAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => true
  | some _ => false

def isRepealedProvisionInAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => false
  | some p => p.status == ProvisionStatus.repealed

def isDanglingInTargetAct (targetProvs : ProvTree) (ref : CrossRef) : Bool :=
  match findProvision targetProvs ref.targetPathIdx with
  | none => true
  | some p => p.status != ProvisionStatus.active

def hasDuplicateSibling (actProvs : ProvTree) (pathIdx : UInt32) : Bool :=
  match findProvision actProvs pathIdx with
  | none => false
  | some p => p.siblingCount > 1

end AusLaw.Kernel
