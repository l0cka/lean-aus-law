namespace AusLaw.Kernel

inductive ActStatus where
  | inForce
  | repealed
  | ceased
  | neverEffective
  deriving DecidableEq, Repr

inductive ProvisionStatus where
  | active
  | repealed
  | uncommenced
  deriving DecidableEq, Repr

inductive FaultKind where
  | danglingInternalRef
  | repealedTargetAct
  | danglingExternalRef
  | repealedTargetProvision
  | duplicateSiblingNumber
  deriving DecidableEq, Repr

structure ActEntry where
  actIdx : UInt32
  status : ActStatus
  deriving DecidableEq, Repr

structure ProvisionEntry where
  pathIdx : UInt32
  status : ProvisionStatus
  siblingCount : UInt16
  deriving DecidableEq, Repr

inductive ActTree where
  | leaf
  | node (left : ActTree) (entry : ActEntry) (right : ActTree)
  deriving DecidableEq, Repr

inductive ProvTree where
  | leaf
  | node (left : ProvTree) (entry : ProvisionEntry) (right : ProvTree)
  deriving DecidableEq, Repr

structure CrossRef where
  refId : UInt32
  sourceActIdx : UInt32
  sourcePathIdx : UInt32
  targetActIdx : UInt32
  targetPathIdx : UInt32
  deriving DecidableEq, Repr

structure VerifiedFault where
  faultId : String
  theoremName : String
  kind : FaultKind
  deriving DecidableEq, Repr

end AusLaw.Kernel
