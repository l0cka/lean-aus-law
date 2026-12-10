namespace AusLaw.Kernel

inductive ActStatus where
  | inForce
  | repealed
  | ceased
  | neverEffective
  deriving Repr

inductive ProvisionStatus where
  | active
  | repealed
  | uncommenced
  deriving Repr

inductive FaultKind where
  | danglingInternalRef
  | repealedTargetAct
  | danglingExternalRef
  | repealedTargetProvision
  | duplicateSiblingNumber
  | circularDefinition
  | phantomImportedDefinition
  | unsatisfiableNumericInterval
  | numericBoundaryGap
  | numericBoundaryOverlap
  deriving Repr

structure ActEntry where
  actIdx : Nat
  status : ActStatus
  deriving Repr

structure ProvisionEntry where
  pathIdx : Nat
  status : ProvisionStatus
  siblingCount : Nat
  deriving Repr

inductive ActTree where
  | leaf
  | node (left : ActTree) (entry : ActEntry) (right : ActTree)
  deriving Repr

inductive ProvTree where
  | leaf
  | node (left : ProvTree) (entry : ProvisionEntry) (right : ProvTree)
  deriving Repr

structure CrossRef where
  refId : Nat
  sourceActIdx : Nat
  sourcePathIdx : Nat
  targetActIdx : Nat
  targetPathIdx : Nat
  deriving Repr

structure DefKey where
  actIdx : Nat
  termIdx : Nat
  deriving Repr

structure DefEntry where
  key : DefKey
  target : Option DefKey
  deriving Repr

inductive DefTree where
  | leaf
  | node (left : DefTree) (entry : DefEntry) (right : DefTree)
  deriving Repr

structure Bound where
  value : Nat
  inclusive : Bool
  deriving Repr

structure Interval where
  lo : Option Bound
  hi : Option Bound
  deriving Repr

structure VerifiedFault where
  faultId : String
  theoremName : String
  kind : FaultKind
  deriving Repr

end AusLaw.Kernel
