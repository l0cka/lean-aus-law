namespace AusLaw.Kernel

structure ScopeEntry where
  scopeIdx : Nat
  depth : Nat
  parent : Option Nat

inductive ScopeTree where
  | leaf
  | node (left : ScopeTree) (entry : ScopeEntry) (right : ScopeTree)

structure ScopedDefKey where
  scopeIdx : Nat
  termIdx : Nat

structure ScopedDefEntry where
  key : ScopedDefKey
  replaces : Bool
  refs : List Nat

inductive ScopedDefTree where
  | leaf
  | node (left : ScopedDefTree) (entry : ScopedDefEntry) (right : ScopedDefTree)

structure BindingHazardSite where
  definedAt : Nat
  redefinedAt : Nat
  term : Nat
  usedTerm : Nat

def checkScopeBST (tree : ScopeTree) (lo : Option Nat) (hi : Option Nat) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => Nat.blt l entry.scopeIdx
    let okHi := match hi with
      | none => true
      | some h => Nat.blt entry.scopeIdx h
    okLo && okHi &&
      checkScopeBST left lo (some entry.scopeIdx) &&
      checkScopeBST right (some entry.scopeIdx) hi

def findScope (tree : ScopeTree) (scopeIdx : Nat) : Option ScopeEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    match Nat.beq scopeIdx entry.scopeIdx with
    | true => some entry
    | false =>
      match Nat.blt scopeIdx entry.scopeIdx with
      | true => findScope left scopeIdx
      | false => findScope right scopeIdx

def checkScopeParents (root : ScopeTree) : ScopeTree → Bool
  | .leaf => true
  | .node left entry right =>
    let ok := match entry.parent with
      | none => Nat.beq entry.depth 0
      | some p =>
        match findScope root p with
        | some parentEntry => Nat.beq entry.depth (parentEntry.depth + 1)
        | none => false
    ok && checkScopeParents root left && checkScopeParents root right

def isValidScopeTree (tree : ScopeTree) : Bool :=
  checkScopeBST tree none none && checkScopeParents tree tree

def scopedDefKeyEq (a b : ScopedDefKey) : Bool :=
  Nat.beq a.scopeIdx b.scopeIdx && Nat.beq a.termIdx b.termIdx

def scopedDefKeyLt (a b : ScopedDefKey) : Bool :=
  Nat.blt a.scopeIdx b.scopeIdx ||
    (Nat.beq a.scopeIdx b.scopeIdx && Nat.blt a.termIdx b.termIdx)

def checkScopedDefBST (tree : ScopedDefTree) (lo : Option ScopedDefKey)
    (hi : Option ScopedDefKey) : Bool :=
  match tree with
  | .leaf => true
  | .node left entry right =>
    let okLo := match lo with
      | none => true
      | some l => scopedDefKeyLt l entry.key
    let okHi := match hi with
      | none => true
      | some h => scopedDefKeyLt entry.key h
    okLo && okHi &&
      checkScopedDefBST left lo (some entry.key) &&
      checkScopedDefBST right (some entry.key) hi

def isValidScopedDefTree (tree : ScopedDefTree) : Bool :=
  checkScopedDefBST tree none none

def findScopedDef (tree : ScopedDefTree) (k : ScopedDefKey) : Option ScopedDefEntry :=
  match tree with
  | .leaf => none
  | .node left entry right =>
    match scopedDefKeyEq k entry.key with
    | true => some entry
    | false =>
      match scopedDefKeyLt k entry.key with
      | true => findScopedDef left k
      | false => findScopedDef right k

def natMem (n : Nat) : List Nat → Bool
  | [] => false
  | m :: ms =>
    match Nat.beq n m with
    | true => true
    | false => natMem n ms

def replacesAt (defs : ScopedDefTree) (scopeIdx termIdx : Nat) : Bool :=
  match findScopedDef defs { scopeIdx := scopeIdx, termIdx := termIdx } with
  | some e => e.replaces
  | none => false

def inheritsUpTo (scopes : ScopeTree) (defs : ScopedDefTree) (target termIdx : Nat) :
    Nat → Nat → Bool
  | 0, _ => false
  | fuel + 1, cur =>
    match Nat.beq cur target with
    | true => true
    | false =>
      match replacesAt defs cur termIdx with
      | true => false
      | false =>
        match findScope scopes cur with
        | some entry =>
          match entry.parent with
          | some p => inheritsUpTo scopes defs target termIdx fuel p
          | none => false
        | none => false

def usesTermAt (defs : ScopedDefTree) (scopeIdx termIdx usedTerm : Nat) : Bool :=
  match findScopedDef defs { scopeIdx := scopeIdx, termIdx := termIdx } with
  | some e => natMem usedTerm e.refs
  | none => false

def definesAt (defs : ScopedDefTree) (scopeIdx termIdx : Nat) : Bool :=
  match findScopedDef defs { scopeIdx := scopeIdx, termIdx := termIdx } with
  | some _ => true
  | none => false

def isBindingHazard (scopes : ScopeTree) (defs : ScopedDefTree) (fuel : Nat)
    (site : BindingHazardSite) : Bool :=
  match Nat.beq site.redefinedAt site.definedAt with
  | true => false
  | false =>
    inheritsUpTo scopes defs site.definedAt site.term fuel site.redefinedAt &&
      usesTermAt defs site.definedAt site.term site.usedTerm &&
      definesAt defs site.redefinedAt site.usedTerm

end AusLaw.Kernel
