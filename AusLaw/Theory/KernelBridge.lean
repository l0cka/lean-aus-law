import AusLaw.Kernel.Scoped
import AusLaw.Theory.Binding

namespace AusLaw.Theory

open AusLaw.Kernel

theorem bool_and_left : {a b : Bool} → (a && b) = true → a = true
  | true, _, _ => rfl
  | false, _, h => Bool.noConfusion h

theorem bool_and_right : {a b : Bool} → (a && b) = true → b = true
  | true, _, h => h
  | false, _, h => Bool.noConfusion h

theorem bool_and_intro : {a b : Bool} → a = true → b = true → (a && b) = true
  | true, true, _, _ => rfl
  | false, _, ha, _ => Bool.noConfusion ha
  | true, false, _, hb => Bool.noConfusion hb

theorem bool_or_elim : {a b : Bool} → (a || b) = true → a = true ∨ b = true
  | true, _, _ => Or.inl rfl
  | false, _, h => Or.inr h

theorem bool_or_inl : {a b : Bool} → a = true → (a || b) = true
  | true, _, _ => rfl
  | false, _, h => Bool.noConfusion h

theorem bool_or_inr : {a b : Bool} → b = true → (a || b) = true
  | true, _, _ => rfl
  | false, true, _ => rfl
  | false, false, h => Bool.noConfusion h

theorem and3_elim : {a b c : Bool} → (a && b && c) = true → a = true ∧ b = true ∧ c = true
  | true, true, true, _ => ⟨rfl, rfl, rfl⟩
  | false, _, _, h => Bool.noConfusion h
  | true, false, _, h => Bool.noConfusion h
  | true, true, false, h => Bool.noConfusion h

theorem and4_elim :
    {a b c d : Bool} → (a && b && c && d) = true → a = true ∧ b = true ∧ c = true ∧ d = true
  | true, true, true, true, _ => ⟨rfl, rfl, rfl, rfl⟩
  | false, _, _, _, h => Bool.noConfusion h
  | true, false, _, _, h => Bool.noConfusion h
  | true, true, false, _, h => Bool.noConfusion h
  | true, true, true, false, h => Bool.noConfusion h

theorem zero_le_nat : (n : Nat) → 0 ≤ n
  | 0 => Nat.le.refl
  | n + 1 => Nat.le.step (zero_le_nat n)

theorem nat_succ_le_succ {a b : Nat} (h : a ≤ b) : a + 1 ≤ b + 1 := by
  induction h with
  | refl => exact Nat.le.refl
  | step _ ih => exact Nat.le.step ih

theorem natBeq_refl : (n : Nat) → Nat.beq n n = true
  | 0 => rfl
  | n + 1 => natBeq_refl n

theorem eq_of_natBeq_true : {a b : Nat} → Nat.beq a b = true → a = b
  | 0, 0, _ => rfl
  | 0, _ + 1, h => Bool.noConfusion h
  | _ + 1, 0, h => Bool.noConfusion h
  | _ + 1, _ + 1, h => congrArg Nat.succ (eq_of_natBeq_true h)

theorem ne_of_natBeq_false {a b : Nat} (h : Nat.beq a b = false) (heq : a = b) : False := by
  subst heq
  exact Bool.noConfusion (h.symm.trans (natBeq_refl a))

theorem lt_of_natBlt_true {a b : Nat} (h : Nat.blt a b = true) : a < b :=
  Nat.le_of_ble_eq_true h

theorem nat_lt_of_succ_lt_succ {a b : Nat} (h : a + 1 < b + 1) : a < b := by
  have hle : Nat.succ (a + 1) ≤ Nat.succ b := h
  exact Nat.le_of_succ_le_succ hle

theorem natBlt_zero_succ : (b : Nat) → Nat.blt 0 (b + 1) = true
  | 0 => rfl
  | _ + 1 => rfl

theorem natBlt_true_of_lt : {a b : Nat} → a < b → Nat.blt a b = true
  | 0, 0, h => False.elim (Nat.not_lt_zero 0 h)
  | 0, b + 1, _ => natBlt_zero_succ b
  | a + 1, 0, h => False.elim (Nat.not_lt_zero (a + 1) h)
  | a + 1, b + 1, h => @natBlt_true_of_lt a b (nat_lt_of_succ_lt_succ h)

theorem natBlt_false_of_lt : {a b : Nat} → a < b → Nat.blt b a = false
  | 0, 0, h => False.elim (Nat.not_lt_zero 0 h)
  | 0, _ + 1, _ => rfl
  | a + 1, 0, h => False.elim (Nat.not_lt_zero (a + 1) h)
  | a + 1, b + 1, h => @natBlt_false_of_lt a b (nat_lt_of_succ_lt_succ h)

theorem natBeq_false_of_lt : {a b : Nat} → a < b → Nat.beq a b = false
  | 0, 0, h => False.elim (Nat.not_lt_zero 0 h)
  | 0, _ + 1, _ => rfl
  | a + 1, 0, h => False.elim (Nat.not_lt_zero (a + 1) h)
  | a + 1, b + 1, h => @natBeq_false_of_lt a b (nat_lt_of_succ_lt_succ h)

theorem natBeq_false_of_gt : {a b : Nat} → a < b → Nat.beq b a = false
  | 0, 0, h => False.elim (Nat.not_lt_zero 0 h)
  | 0, _ + 1, _ => rfl
  | a + 1, 0, h => False.elim (Nat.not_lt_zero (a + 1) h)
  | a + 1, b + 1, h => @natBeq_false_of_gt a b (nat_lt_of_succ_lt_succ h)

theorem le_of_natBlt_false : {a b : Nat} → Nat.blt a b = false → b ≤ a
  | 0, 0, _ => Nat.le.refl
  | 0, b + 1, h => Bool.noConfusion ((natBlt_zero_succ b).symm.trans h)
  | a + 1, 0, _ => zero_le_nat (a + 1)
  | _ + 1, _ + 1, h => nat_succ_le_succ (le_of_natBlt_false h)

theorem nat_trichotomy : (a b : Nat) → a < b ∨ a = b ∨ b < a
  | 0, 0 => Or.inr (Or.inl rfl)
  | 0, b + 1 => Or.inl (nat_succ_le_succ (zero_le_nat b))
  | a + 1, 0 => Or.inr (Or.inr (nat_succ_le_succ (zero_le_nat a)))
  | a + 1, b + 1 =>
    match nat_trichotomy a b with
    | Or.inl hlt => Or.inl (nat_succ_le_succ hlt)
    | Or.inr (Or.inl heq) => Or.inr (Or.inl (congrArg Nat.succ heq))
    | Or.inr (Or.inr hgt) => Or.inr (Or.inr (nat_succ_le_succ hgt))

def natMax (a b : Nat) : Nat :=
  match Nat.blt a b with
  | true => b
  | false => a

theorem le_natMax_left (a b : Nat) : a ≤ natMax a b := by
  unfold natMax
  cases h : Nat.blt a b with
  | true => exact Nat.le_of_lt (lt_of_natBlt_true h)
  | false => exact Nat.le.refl

theorem le_natMax_right (a b : Nat) : b ≤ natMax a b := by
  unfold natMax
  cases h : Nat.blt a b with
  | true => exact Nat.le.refl
  | false => exact le_of_natBlt_false h

def scopeTreeUpperBound : ScopeTree → Nat
  | .leaf => 0
  | .node _ entry right => (natMax entry.scopeIdx (scopeTreeUpperBound right)) + 1

theorem findScope_none_of_ge_bound :
    (t : ScopeTree) → {k : Nat} → scopeTreeUpperBound t ≤ k → findScope t k = none
  | .leaf, _, _ => rfl
  | .node left entry right, k, hk => by
    have hlt : entry.scopeIdx < k :=
      Nat.le_trans (nat_succ_le_succ (le_natMax_left entry.scopeIdx (scopeTreeUpperBound right))) hk
    have hright : scopeTreeUpperBound right ≤ k :=
      Nat.le_trans
        (Nat.le.step (le_natMax_right entry.scopeIdx (scopeTreeUpperBound right)))
        hk
    have hbeq : Nat.beq k entry.scopeIdx = false := natBeq_false_of_gt hlt
    have hblt : Nat.blt k entry.scopeIdx = false := natBlt_false_of_lt hlt
    change (match Nat.beq k entry.scopeIdx with
      | true => some entry
      | false =>
        match Nat.blt k entry.scopeIdx with
        | true => findScope left k
        | false => findScope right k) = none
    rewrite [hbeq, hblt]
    exact findScope_none_of_ge_bound right hright

def aboveLo (lo : Option Nat) (k : Nat) : Prop :=
  match lo with
  | none => True
  | some l => l < k

def belowHi (hi : Option Nat) (k : Nat) : Prop :=
  match hi with
  | none => True
  | some h => k < h

theorem aboveLo_trans {lo : Option Nat} {a b : Nat} (ha : aboveLo lo a) (hab : a < b) :
    aboveLo lo b := by
  cases lo with
  | none => exact trivial
  | some _ => exact Nat.lt_trans ha hab

theorem belowHi_trans {hi : Option Nat} {a b : Nat} (hab : a < b) (hb : belowHi hi b) :
    belowHi hi a := by
  cases hi with
  | none => exact trivial
  | some _ => exact Nat.lt_trans hab hb

def findRootScope : ScopeTree → Option Nat
  | .leaf => none
  | .node left entry right =>
    match findRootScope left with
    | some r => some r
    | none =>
      match entry.parent with
      | none => some entry.scopeIdx
      | some _ => findRootScope right

theorem checkScopeBST_node_elim
    {left : ScopeTree} {entry : ScopeEntry} {right : ScopeTree} :
    {lo hi : Option Nat} →
    checkScopeBST (.node left entry right) lo hi = true →
    aboveLo lo entry.scopeIdx ∧
    belowHi hi entry.scopeIdx ∧
    checkScopeBST left lo (some entry.scopeIdx) = true ∧
    checkScopeBST right (some entry.scopeIdx) hi = true
  | none, none, h =>
    let h4 := and4_elim (a := true) (b := true)
      (c := checkScopeBST left none (some entry.scopeIdx))
      (d := checkScopeBST right (some entry.scopeIdx) none) h
    ⟨trivial, trivial, h4.2.2.1, h4.2.2.2⟩
  | none, some b, h =>
    let h4 := and4_elim (a := true) (b := Nat.blt entry.scopeIdx b)
      (c := checkScopeBST left none (some entry.scopeIdx))
      (d := checkScopeBST right (some entry.scopeIdx) (some b)) h
    ⟨trivial, lt_of_natBlt_true h4.2.1, h4.2.2.1, h4.2.2.2⟩
  | some l, none, h =>
    let h4 := and4_elim (a := Nat.blt l entry.scopeIdx) (b := true)
      (c := checkScopeBST left (some l) (some entry.scopeIdx))
      (d := checkScopeBST right (some entry.scopeIdx) none) h
    ⟨lt_of_natBlt_true h4.1, trivial, h4.2.2.1, h4.2.2.2⟩
  | some l, some b, h =>
    let h4 := and4_elim (a := Nat.blt l entry.scopeIdx) (b := Nat.blt entry.scopeIdx b)
      (c := checkScopeBST left (some l) (some entry.scopeIdx))
      (d := checkScopeBST right (some entry.scopeIdx) (some b)) h
    ⟨lt_of_natBlt_true h4.1, lt_of_natBlt_true h4.2.1, h4.2.2.1, h4.2.2.2⟩

theorem findRootScope_spec :
    (t : ScopeTree) → (lo hi : Option Nat) →
    checkScopeBST t lo hi = true →
    ∀ {r : Nat}, findRootScope t = some r →
      (∃ e, findScope t r = some e ∧ e.parent = none) ∧ aboveLo lo r ∧ belowHi hi r
  | .leaf, _, _, _, _, hr => Option.noConfusion hr
  | .node left entry right, lo, hi, hbst, r, hr => by
    have h4 := checkScopeBST_node_elim hbst
    have habove : aboveLo lo entry.scopeIdx := h4.1
    have hbelow : belowHi hi entry.scopeIdx := h4.2.1
    have hbstL : checkScopeBST left lo (some entry.scopeIdx) = true := h4.2.2.1
    have hbstR : checkScopeBST right (some entry.scopeIdx) hi = true := h4.2.2.2
    have hr' :
        (match findRootScope left with
          | some r' => some r'
          | none =>
            match entry.parent with
            | none => some entry.scopeIdx
            | some _ => findRootScope right) = some r := hr
    revert hr'
    cases hL : findRootScope left with
    | some rL =>
      intro hr'
      have heq : rL = r := Option.some.inj hr'
      rewrite [← heq]
      have ihL := findRootScope_spec left lo (some entry.scopeIdx) hbstL hL
      have hlt : rL < entry.scopeIdx := ihL.2.2
      refine ⟨?_, ihL.2.1, belowHi_trans hlt hbelow⟩
      exact Exists.elim ihL.1 (fun e he => by
        refine ⟨e, ?_, he.2⟩
        change (match Nat.beq rL entry.scopeIdx with
          | true => some entry
          | false =>
            match Nat.blt rL entry.scopeIdx with
            | true => findScope left rL
            | false => findScope right rL) = some e
        rewrite [natBeq_false_of_lt hlt, natBlt_true_of_lt hlt]
        exact he.1)
    | none =>
      change (match entry.parent with
        | none => some entry.scopeIdx
        | some _ => findRootScope right) = some r →
        (∃ e, findScope (.node left entry right) r = some e ∧ e.parent = none) ∧
          aboveLo lo r ∧ belowHi hi r
      cases hP : entry.parent with
      | none =>
        intro hr'
        have heq : entry.scopeIdx = r := Option.some.inj hr'
        rewrite [← heq]
        refine ⟨⟨entry, ?_, hP⟩, habove, hbelow⟩
        change (match Nat.beq entry.scopeIdx entry.scopeIdx with
          | true => some entry
          | false =>
            match Nat.blt entry.scopeIdx entry.scopeIdx with
            | true => findScope left entry.scopeIdx
            | false => findScope right entry.scopeIdx) = some entry
        rewrite [natBeq_refl entry.scopeIdx]
        rfl
      | some _ =>
        intro hr'
        have ihR := findRootScope_spec right (some entry.scopeIdx) hi hbstR hr'
        have hgt : entry.scopeIdx < r := ihR.2.1
        refine ⟨?_, aboveLo_trans habove hgt, ihR.2.2⟩
        exact Exists.elim ihR.1 (fun e he => by
          refine ⟨e, ?_, he.2⟩
          change (match Nat.beq r entry.scopeIdx with
            | true => some entry
            | false =>
              match Nat.blt r entry.scopeIdx with
              | true => findScope left r
              | false => findScope right r) = some e
          rewrite [natBeq_false_of_gt hgt, natBlt_false_of_lt hgt]
          exact he.1)

def scopeTreeParent (scopes : ScopeTree) (s : Nat) : Option Nat :=
  match findScope scopes s with
  | some e => e.parent
  | none => none

def scopeTreeDepth (scopes : ScopeTree) (s : Nat) : Nat :=
  match findScope scopes s with
  | some e => e.depth
  | none => 0

def scopeTreeRoot (scopes : ScopeTree) : Nat :=
  match findRootScope scopes with
  | some r => r
  | none => scopeTreeUpperBound scopes

theorem scopeTreeParent_root (scopes : ScopeTree) (hValid : isValidScopeTree scopes = true) :
    scopeTreeParent scopes (scopeTreeRoot scopes) = none := by
  have hbst : checkScopeBST scopes none none = true := bool_and_left hValid
  unfold scopeTreeRoot
  cases hr : findRootScope scopes with
  | some r =>
    have hspec := findRootScope_spec scopes none none hbst hr
    exact Exists.elim hspec.1 (fun e he => by
      unfold scopeTreeParent
      rewrite [he.1]
      exact he.2)
  | none =>
    unfold scopeTreeParent
    rewrite [findScope_none_of_ge_bound scopes Nat.le.refl]
    rfl

theorem scopeEntryParentOk_spec (root : ScopeTree) (entry : ScopeEntry) :
    (match entry.parent with
      | none => Nat.beq entry.depth 0
      | some p =>
        match findScope root p with
        | some parentEntry => Nat.beq entry.depth (parentEntry.depth + 1)
        | none => false) = true →
    match entry.parent with
    | none => entry.depth = 0
    | some p => ∃ pe, findScope root p = some pe ∧ entry.depth = pe.depth + 1 := by
  cases entry.parent with
  | none =>
    intro h
    exact eq_of_natBeq_true h
  | some p =>
    change (match findScope root p with
      | some parentEntry => Nat.beq entry.depth (parentEntry.depth + 1)
      | none => false) = true →
      ∃ pe, findScope root p = some pe ∧ entry.depth = pe.depth + 1
    cases findScope root p with
    | none =>
      intro h
      exact Bool.noConfusion h
    | some pe =>
      intro h
      exact ⟨pe, rfl, eq_of_natBeq_true h⟩

theorem findScope_parent_spec (root : ScopeTree) :
    (t : ScopeTree) →
    checkScopeParents root t = true →
    ∀ {s : Nat} {e : ScopeEntry},
      findScope t s = some e →
      match e.parent with
      | none => e.depth = 0
      | some p => ∃ pe, findScope root p = some pe ∧ e.depth = pe.depth + 1
  | .leaf, _, _, _, hfind => Option.noConfusion hfind
  | .node left entry right, hpar, s, e, hfind => by
    have hpar' :
        ((match entry.parent with
            | none => Nat.beq entry.depth 0
            | some p =>
              match findScope root p with
              | some parentEntry => Nat.beq entry.depth (parentEntry.depth + 1)
              | none => false) &&
          checkScopeParents root left &&
          checkScopeParents root right) = true := hpar
    have hp := and3_elim hpar'
    have hfind' :
        (match Nat.beq s entry.scopeIdx with
          | true => some entry
          | false =>
            match Nat.blt s entry.scopeIdx with
            | true => findScope left s
            | false => findScope right s) = some e := hfind
    revert hfind'
    cases Nat.beq s entry.scopeIdx with
    | true =>
      intro hfind'
      have he : entry = e := Option.some.inj hfind'
      rewrite [← he]
      exact scopeEntryParentOk_spec root entry hp.1
    | false =>
      change (match Nat.blt s entry.scopeIdx with
        | true => findScope left s
        | false => findScope right s) = some e →
        match e.parent with
        | none => e.depth = 0
        | some p => ∃ pe, findScope root p = some pe ∧ e.depth = pe.depth + 1
      cases Nat.blt s entry.scopeIdx with
      | true =>
        intro hfind'
        exact findScope_parent_spec root left hp.2.1 hfind'
      | false =>
        intro hfind'
        exact findScope_parent_spec root right hp.2.2 hfind'

theorem scopeTreeParent_lt_depth (scopes : ScopeTree) (hValid : isValidScopeTree scopes = true) :
    ∀ {s p : Nat}, scopeTreeParent scopes s = some p →
      scopeTreeDepth scopes p < scopeTreeDepth scopes s := by
  have hParents : checkScopeParents scopes scopes = true := bool_and_right hValid
  intro s p
  unfold scopeTreeParent scopeTreeDepth
  cases hfs : findScope scopes s with
  | none =>
    intro hnone
    exact Option.noConfusion hnone
  | some e =>
    intro hpar
    have hpar' : e.parent = some p := hpar
    have hspec := findScope_parent_spec scopes scopes hParents hfs
    revert hspec
    rewrite [hpar']
    intro hspec
    exact Exists.elim hspec (fun pe hpe => by
      rewrite [hpe.1]
      change pe.depth < e.depth
      rewrite [hpe.2]
      exact Nat.le.refl)

def scopeTreeHierarchy (scopes : ScopeTree) (hValid : isValidScopeTree scopes = true) :
    ScopeHierarchy Nat where
  root            := scopeTreeRoot scopes
  parent          := scopeTreeParent scopes
  depth           := scopeTreeDepth scopes
  root_no_parent  := scopeTreeParent_root scopes hValid
  parent_lt_depth := fun hp => scopeTreeParent_lt_depth scopes hValid hp

def KeyLt (a b : ScopedDefKey) : Prop :=
  a.scopeIdx < b.scopeIdx ∨ (a.scopeIdx = b.scopeIdx ∧ a.termIdx < b.termIdx)

theorem scopedDefKeyEq_refl (k : ScopedDefKey) : scopedDefKeyEq k k = true :=
  bool_and_intro (natBeq_refl k.scopeIdx) (natBeq_refl k.termIdx)

theorem eq_of_scopedDefKeyEq_true {a b : ScopedDefKey} (h : scopedDefKeyEq a b = true) :
    a = b := by
  cases a with
  | mk sa ta =>
    cases b with
    | mk sb tb =>
      have hsa : sa = sb := eq_of_natBeq_true (bool_and_left h)
      have hta : ta = tb := eq_of_natBeq_true (bool_and_right h)
      subst hsa
      subst hta
      rfl

theorem keyLt_of_scopedDefKeyLt_true {a b : ScopedDefKey} (h : scopedDefKeyLt a b = true) :
    KeyLt a b :=
  (bool_or_elim h).elim
    (fun h1 => Or.inl (lt_of_natBlt_true h1))
    (fun h2 =>
      Or.inr ⟨eq_of_natBeq_true (bool_and_left h2), lt_of_natBlt_true (bool_and_right h2)⟩)

theorem scopedDefKeyLt_true_of_keyLt {a b : ScopedDefKey} (h : KeyLt a b) :
    scopedDefKeyLt a b = true :=
  h.elim
    (fun hlt => bool_or_inl (natBlt_true_of_lt hlt))
    (fun hp => by
      unfold scopedDefKeyLt
      rewrite [hp.1]
      exact bool_or_inr (bool_and_intro (natBeq_refl b.scopeIdx) (natBlt_true_of_lt hp.2)))

theorem keyLt_trans {a b c : ScopedDefKey} (hab : KeyLt a b) (hbc : KeyLt b c) : KeyLt a c :=
  hab.elim
    (fun h1 =>
      hbc.elim
        (fun h2 => Or.inl (Nat.lt_trans h1 h2))
        (fun hp2 => by
          unfold KeyLt
          rewrite [← hp2.1]
          exact Or.inl h1))
    (fun hp1 =>
      hbc.elim
        (fun h2 => by
          unfold KeyLt
          rewrite [hp1.1]
          exact Or.inl h2)
        (fun hp2 => Or.inr ⟨hp1.1.trans hp2.1, Nat.lt_trans hp1.2 hp2.2⟩))

theorem keyLt_irrefl {a : ScopedDefKey} (h : KeyLt a a) : False :=
  h.elim (fun h1 => Nat.lt_irrefl a.scopeIdx h1) (fun hp => Nat.lt_irrefl a.termIdx hp.2)

theorem keyNe_of_keyLt :
    {a b : ScopedDefKey} → KeyLt a b → ¬ (a.scopeIdx = b.scopeIdx ∧ a.termIdx = b.termIdx)
  | ⟨_, _⟩, ⟨_, _⟩, h, ⟨hs, ht⟩ => by
    subst hs
    subst ht
    exact keyLt_irrefl h

theorem key_trichotomy : (a b : ScopedDefKey) → KeyLt a b ∨ a = b ∨ KeyLt b a
  | ⟨sa, ta⟩, ⟨sb, tb⟩ =>
    match nat_trichotomy sa sb with
    | Or.inl hlt => Or.inl (Or.inl hlt)
    | Or.inr (Or.inr hgt) => Or.inr (Or.inr (Or.inl hgt))
    | Or.inr (Or.inl hseq) =>
      match nat_trichotomy ta tb with
      | Or.inl htlt => Or.inl (Or.inr ⟨hseq, htlt⟩)
      | Or.inr (Or.inr htgt) => Or.inr (Or.inr (Or.inr ⟨hseq.symm, htgt⟩))
      | Or.inr (Or.inl hteq) =>
        Or.inr (Or.inl (by
          subst hseq
          subst hteq
          rfl))

theorem keyGt_of_eq_false_lt_false {a b : ScopedDefKey}
    (heq : scopedDefKeyEq a b = false) (hlt : scopedDefKeyLt a b = false) :
    KeyLt b a :=
  match key_trichotomy a b with
  | Or.inl hab => Bool.noConfusion ((scopedDefKeyLt_true_of_keyLt hab).symm.trans hlt)
  | Or.inr (Or.inl hsame) => by
    subst hsame
    exact Bool.noConfusion ((scopedDefKeyEq_refl a).symm.trans heq)
  | Or.inr (Or.inr hba) => hba

def entryQualifier (replaces : Bool) : Qualifier :=
  match replaces with
  | true => .means
  | false => .includes

def refsToDefExpr : List Nat → DefExpr Nat Nat Unit Unit
  | [] => .top
  | r :: rs => .disj (.termRef r none) (refsToDefExpr rs)

theorem hasRef_refsToDefExpr_of_natMem (z : Nat) :
    (refs : List Nat) →
    natMem z refs = true →
    DefExpr.HasRef z (none : Option Nat) (refsToDefExpr refs)
  | [], h => Bool.noConfusion h
  | r :: rs, h => by
    have h' :
        (match Nat.beq z r with
          | true => true
          | false => natMem z rs) = true := h
    revert h'
    cases hbeq : Nat.beq z r with
    | true =>
      intro _
      exact Or.inl ⟨eq_of_natBeq_true hbeq, rfl⟩
    | false =>
      intro htail
      exact Or.inr (hasRef_refsToDefExpr_of_natMem z rs htail)

theorem natMem_of_hasRef_refsToDefExpr (z : Nat) :
    (refs : List Nat) →
    DefExpr.HasRef z (none : Option Nat) (refsToDefExpr refs) →
    natMem z refs = true
  | [], h => False.elim h
  | r :: rs, h => by
    change (match Nat.beq z r with
      | true => true
      | false => natMem z rs) = true
    cases hbeq : Nat.beq z r with
    | true => rfl
    | false =>
      exact h.elim
        (fun hhead => False.elim (ne_of_natBeq_false hbeq hhead.1))
        (fun htail => natMem_of_hasRef_refsToDefExpr z rs htail)

def entryToDefClause (e : ScopedDefEntry) : DefClause Nat Nat Unit Unit where
  id        := 0
  scope     := e.key.scopeIdx
  term      := e.key.termIdx
  qualifier := entryQualifier e.replaces
  body      := refsToDefExpr e.refs

def scopedDefCorpusAux :
    ScopedDefTree → DefCorpus Nat Nat Unit Unit → DefCorpus Nat Nat Unit Unit
  | .leaf, acc => acc
  | .node left entry right, acc =>
    scopedDefCorpusAux left (entryToDefClause entry :: scopedDefCorpusAux right acc)

def scopedDefCorpus (defs : ScopedDefTree) : DefCorpus Nat Nat Unit Unit :=
  scopedDefCorpusAux defs []

theorem matchingClauses_entry_skip
    (entry : ScopedDefEntry) (cs : DefCorpus Nat Nat Unit Unit)
    (s x : Nat) (α : Qualifier)
    (hne : ¬ (entry.key.scopeIdx = s ∧ entry.key.termIdx = x)) :
    matchingClauses (entryToDefClause entry :: cs) s x α = matchingClauses cs s x α :=
  matchingClauses_cons_neg (c := entryToDefClause entry) (cs := cs)
    (fun h => hne ⟨h.1, h.2.1⟩)

theorem matchingClauses_entry_hit
    (entry : ScopedDefEntry) (cs : DefCorpus Nat Nat Unit Unit)
    (s x : Nat) (α : Qualifier)
    (hkey : entry.key.scopeIdx = s ∧ entry.key.termIdx = x) :
    matchingClauses (entryToDefClause entry :: cs) s x α =
      if entryQualifier entry.replaces = α then
        (0, refsToDefExpr entry.refs) :: matchingClauses cs s x α
      else
        matchingClauses cs s x α := by
  cases (inferInstance : Decidable (entryQualifier entry.replaces = α)) with
  | isTrue hq =>
    rewrite [if_pos hq]
    exact matchingClauses_cons_pos (c := entryToDefClause entry) (cs := cs)
      ⟨hkey.1, hkey.2, hq⟩
  | isFalse hq =>
    rewrite [if_neg hq]
    exact matchingClauses_cons_neg (c := entryToDefClause entry) (cs := cs)
      (fun h => hq h.2.2)

theorem keyLt_of_le_hi {a b c : ScopedDefKey} (hab : KeyLt a b) (hbc : b = c ∨ KeyLt b c) :
    KeyLt a c :=
  hbc.elim
    (fun heq => by
      rewrite [← heq]
      exact hab)
    (fun hlt => keyLt_trans hab hlt)

theorem keyLt_of_ge_lo {a b c : ScopedDefKey} (hab : a = b ∨ KeyLt a b) (hbc : KeyLt b c) :
    KeyLt a c :=
  hab.elim
    (fun heq => by
      rewrite [heq]
      exact hbc)
    (fun hlt => keyLt_trans hlt hbc)

def aboveKeyLo (lo : Option ScopedDefKey) (k : ScopedDefKey) : Prop :=
  match lo with
  | none => True
  | some l => KeyLt l k

def belowKeyHi (hi : Option ScopedDefKey) (k : ScopedDefKey) : Prop :=
  match hi with
  | none => True
  | some h => KeyLt k h

theorem checkScopedDefBST_node_elim
    {left : ScopedDefTree} {entry : ScopedDefEntry} {right : ScopedDefTree} :
    {lo hi : Option ScopedDefKey} →
    checkScopedDefBST (.node left entry right) lo hi = true →
    aboveKeyLo lo entry.key ∧
    belowKeyHi hi entry.key ∧
    checkScopedDefBST left lo (some entry.key) = true ∧
    checkScopedDefBST right (some entry.key) hi = true
  | none, none, h =>
    let h4 := and4_elim (a := true) (b := true)
      (c := checkScopedDefBST left none (some entry.key))
      (d := checkScopedDefBST right (some entry.key) none) h
    ⟨trivial, trivial, h4.2.2.1, h4.2.2.2⟩
  | none, some hiKey, h =>
    let h4 := and4_elim (a := true) (b := scopedDefKeyLt entry.key hiKey)
      (c := checkScopedDefBST left none (some entry.key))
      (d := checkScopedDefBST right (some entry.key) (some hiKey)) h
    ⟨trivial, keyLt_of_scopedDefKeyLt_true h4.2.1, h4.2.2.1, h4.2.2.2⟩
  | some loKey, none, h =>
    let h4 := and4_elim (a := scopedDefKeyLt loKey entry.key) (b := true)
      (c := checkScopedDefBST left (some loKey) (some entry.key))
      (d := checkScopedDefBST right (some entry.key) none) h
    ⟨keyLt_of_scopedDefKeyLt_true h4.1, trivial, h4.2.2.1, h4.2.2.2⟩
  | some loKey, some hiKey, h =>
    let h4 := and4_elim (a := scopedDefKeyLt loKey entry.key)
      (b := scopedDefKeyLt entry.key hiKey)
      (c := checkScopedDefBST left (some loKey) (some entry.key))
      (d := checkScopedDefBST right (some entry.key) (some hiKey)) h
    ⟨keyLt_of_scopedDefKeyLt_true h4.1, keyLt_of_scopedDefKeyLt_true h4.2.1,
      h4.2.2.1, h4.2.2.2⟩

theorem matchingClauses_aux_of_hi :
    (t : ScopedDefTree) → (lo : Option ScopedDefKey) → (hiKey : ScopedDefKey) →
    (acc : DefCorpus Nat Nat Unit Unit) → (s x : Nat) → (α : Qualifier) →
    checkScopedDefBST t lo (some hiKey) = true →
    (hiKey = { scopeIdx := s, termIdx := x } ∨ KeyLt hiKey { scopeIdx := s, termIdx := x }) →
    matchingClauses (scopedDefCorpusAux t acc) s x α = matchingClauses acc s x α
  | .leaf, _, _, _, _, _, _, _, _ => rfl
  | .node left entry right, lo, hiKey, acc, s, x, α, hbst, hhi => by
    have h4 := checkScopedDefBST_node_elim hbst
    have hentryLt : KeyLt entry.key { scopeIdx := s, termIdx := x } :=
      keyLt_of_le_hi h4.2.1 hhi
    have hL := matchingClauses_aux_of_hi left lo entry.key
      (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α
      h4.2.2.1 (Or.inr hentryLt)
    have hE := matchingClauses_entry_skip entry (scopedDefCorpusAux right acc) s x α
      (keyNe_of_keyLt hentryLt)
    have hR := matchingClauses_aux_of_hi right (some entry.key) hiKey acc s x α
      h4.2.2.2 hhi
    exact (hL.trans hE).trans hR

theorem matchingClauses_aux_of_lo :
    (t : ScopedDefTree) → (loKey : ScopedDefKey) → (hi : Option ScopedDefKey) →
    (acc : DefCorpus Nat Nat Unit Unit) → (s x : Nat) → (α : Qualifier) →
    checkScopedDefBST t (some loKey) hi = true →
    ({ scopeIdx := s, termIdx := x } = loKey ∨ KeyLt { scopeIdx := s, termIdx := x } loKey) →
    matchingClauses (scopedDefCorpusAux t acc) s x α = matchingClauses acc s x α
  | .leaf, _, _, _, _, _, _, _, _ => rfl
  | .node left entry right, loKey, hi, acc, s, x, α, hbst, hlo => by
    have h4 := checkScopedDefBST_node_elim hbst
    have htargetLt : KeyLt { scopeIdx := s, termIdx := x } entry.key :=
      keyLt_of_ge_lo hlo h4.1
    have hne : ¬ (entry.key.scopeIdx = s ∧ entry.key.termIdx = x) :=
      fun ⟨hs, ht⟩ => keyNe_of_keyLt htargetLt ⟨hs.symm, ht.symm⟩
    have hL := matchingClauses_aux_of_lo left loKey (some entry.key)
      (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α
      h4.2.2.1 hlo
    have hE := matchingClauses_entry_skip entry (scopedDefCorpusAux right acc) s x α hne
    have hR := matchingClauses_aux_of_lo right entry.key hi acc s x α
      h4.2.2.2 (Or.inr htargetLt)
    exact (hL.trans hE).trans hR

def foundClauseList (found : Option ScopedDefEntry) (α : Qualifier)
    (tail : List (ClauseRef Nat Nat Unit Unit)) : List (ClauseRef Nat Nat Unit Unit) :=
  match found with
  | none => tail
  | some e =>
    if entryQualifier e.replaces = α then
      (0, refsToDefExpr e.refs) :: tail
    else
      tail

theorem matchingClauses_scopedDefCorpusAux :
    (t : ScopedDefTree) → (lo hi : Option ScopedDefKey) →
    (acc : DefCorpus Nat Nat Unit Unit) → (s x : Nat) → (α : Qualifier) →
    checkScopedDefBST t lo hi = true →
    matchingClauses (scopedDefCorpusAux t acc) s x α =
      foundClauseList (findScopedDef t { scopeIdx := s, termIdx := x }) α
        (matchingClauses acc s x α)
  | .leaf, _, _, _, _, _, _, _ => rfl
  | .node left entry right, lo, hi, acc, s, x, α, hbst => by
    have h4 := checkScopedDefBST_node_elim hbst
    change matchingClauses
        (scopedDefCorpusAux left (entryToDefClause entry :: scopedDefCorpusAux right acc))
        s x α =
      foundClauseList
        (match scopedDefKeyEq { scopeIdx := s, termIdx := x } entry.key with
          | true => some entry
          | false =>
            match scopedDefKeyLt { scopeIdx := s, termIdx := x } entry.key with
            | true => findScopedDef left { scopeIdx := s, termIdx := x }
            | false => findScopedDef right { scopeIdx := s, termIdx := x })
        α (matchingClauses acc s x α)
    cases heq : scopedDefKeyEq { scopeIdx := s, termIdx := x } entry.key with
    | true =>
      have hkeq : { scopeIdx := s, termIdx := x } = entry.key :=
        eq_of_scopedDefKeyEq_true heq
      have hs : entry.key.scopeIdx = s :=
        (eq_of_natBeq_true (bool_and_left heq)).symm
      have ht : entry.key.termIdx = x :=
        (eq_of_natBeq_true (bool_and_right heq)).symm
      have hL := matchingClauses_aux_of_hi left lo entry.key
        (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α
        h4.2.2.1 (Or.inl hkeq.symm)
      have hE := matchingClauses_entry_hit entry (scopedDefCorpusAux right acc) s x α ⟨hs, ht⟩
      have hR := matchingClauses_aux_of_lo right entry.key hi acc s x α
        h4.2.2.2 (Or.inl hkeq)
      have hER :
          matchingClauses (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α =
            foundClauseList (some entry) α (matchingClauses acc s x α) := by
        rewrite [hE, hR]
        rfl
      exact hL.trans hER
    | false =>
      cases hlt : scopedDefKeyLt { scopeIdx := s, termIdx := x } entry.key with
      | true =>
        have htargetLt : KeyLt { scopeIdx := s, termIdx := x } entry.key :=
          keyLt_of_scopedDefKeyLt_true hlt
        have hne : ¬ (entry.key.scopeIdx = s ∧ entry.key.termIdx = x) :=
          fun ⟨hs, ht⟩ => keyNe_of_keyLt htargetLt ⟨hs.symm, ht.symm⟩
        have hE := matchingClauses_entry_skip entry (scopedDefCorpusAux right acc) s x α hne
        have hR := matchingClauses_aux_of_lo right entry.key hi acc s x α
          h4.2.2.2 (Or.inr htargetLt)
        have ihL := matchingClauses_scopedDefCorpusAux left lo (some entry.key)
          (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α h4.2.2.1
        exact ihL.trans
          (congrArg (foundClauseList (findScopedDef left { scopeIdx := s, termIdx := x }) α)
            (hE.trans hR))
      | false =>
        have hentryLt : KeyLt entry.key { scopeIdx := s, termIdx := x } :=
          keyGt_of_eq_false_lt_false heq hlt
        have hL := matchingClauses_aux_of_hi left lo entry.key
          (entryToDefClause entry :: scopedDefCorpusAux right acc) s x α
          h4.2.2.1 (Or.inr hentryLt)
        have hE := matchingClauses_entry_skip entry (scopedDefCorpusAux right acc) s x α
          (keyNe_of_keyLt hentryLt)
        have ihR := matchingClauses_scopedDefCorpusAux right (some entry.key) hi acc s x α
          h4.2.2.2
        exact (hL.trans hE).trans ihR

theorem matchingClauses_scopedDefCorpus
    (defs : ScopedDefTree) (hDefs : isValidScopedDefTree defs = true)
    (s x : Nat) (α : Qualifier) :
    matchingClauses (scopedDefCorpus defs) s x α =
      foundClauseList (findScopedDef defs { scopeIdx := s, termIdx := x }) α [] :=
  matchingClauses_scopedDefCorpusAux defs none none [] s x α hDefs

theorem hasMeans_scopedDefCorpus
    (defs : ScopedDefTree) (hDefs : isValidScopedDefTree defs = true) (s x : Nat) :
    hasMeans (scopedDefCorpus defs) s x = replacesAt defs s x := by
  unfold hasMeans replacesAt
  rewrite [matchingClauses_scopedDefCorpus defs hDefs s x .means]
  cases findScopedDef defs { scopeIdx := s, termIdx := x } with
  | none => rfl
  | some e =>
    cases e with
    | mk _ rep _ =>
      cases rep with
      | true => rfl
      | false => rfl

theorem usesTermAt_scopedDefCorpus
    (defs : ScopedDefTree) (hDefs : isValidScopedDefTree defs = true)
    (d x z : Nat) (hUses : usesTermAt defs d x z = true) :
    ∃ α : Qualifier, ∃ c : ClauseRef Nat Nat Unit Unit,
      InList c (matchingClauses (scopedDefCorpus defs) d x α) ∧
      DefExpr.HasRef z none c.2 := by
  revert hUses
  unfold usesTermAt
  cases hfd : findScopedDef defs { scopeIdx := d, termIdx := x } with
  | none =>
    intro hfalse
    exact Bool.noConfusion hfalse
  | some e =>
    intro hmem
    refine ⟨entryQualifier e.replaces, (0, refsToDefExpr e.refs), ?_,
      hasRef_refsToDefExpr_of_natMem z e.refs hmem⟩
    rewrite [matchingClauses_scopedDefCorpus defs hDefs d x (entryQualifier e.replaces), hfd]
    change InList (0, refsToDefExpr e.refs)
      (if entryQualifier e.replaces = entryQualifier e.replaces then
        [(0, refsToDefExpr e.refs)]
      else
        [])
    have hq : entryQualifier e.replaces = entryQualifier e.replaces := rfl
    rewrite [if_pos hq]
    exact Or.inl rfl

theorem definesAt_scopedDefCorpus
    (defs : ScopedDefTree) (hDefs : isValidScopedDefTree defs = true)
    (t z : Nat) (hDef : definesAt defs t z = true) :
    HasClause (scopedDefCorpus defs) t z := by
  revert hDef
  unfold definesAt
  cases hfd : findScopedDef defs { scopeIdx := t, termIdx := z } with
  | none =>
    intro hfalse
    exact Bool.noConfusion hfalse
  | some e =>
    intro _
    refine ⟨entryQualifier e.replaces, (0, refsToDefExpr e.refs), ?_⟩
    rewrite [matchingClauses_scopedDefCorpus defs hDefs t z (entryQualifier e.replaces), hfd]
    change InList (0, refsToDefExpr e.refs)
      (if entryQualifier e.replaces = entryQualifier e.replaces then
        [(0, refsToDefExpr e.refs)]
      else
        [])
    have hq : entryQualifier e.replaces = entryQualifier e.replaces := rfl
    rewrite [if_pos hq]
    exact Or.inl rfl

theorem inherits_prepend
    {H : ScopeHierarchy Nat} {corpus : DefCorpus Nat Nat Unit Unit}
    {x cur p s : Nat}
    (hm : hasMeans corpus cur x = false)
    (hp : H.parent cur = some p)
    (h : Inherits H corpus x p s) :
    Inherits H corpus x cur s := by
  induction h with
  | self => exact Inherits.up Inherits.self hm hp
  | up _ hm' hp' ih => exact Inherits.up ih hm' hp'

theorem strictInherits_of_inheritsUpTo
    (scopes : ScopeTree) (defs : ScopedDefTree)
    (hScopes : isValidScopeTree scopes = true)
    (hDefs : isValidScopedDefTree defs = true)
    (d x : Nat) :
    (fuel : Nat) → (cur : Nat) →
    Nat.beq cur d = false →
    inheritsUpTo scopes defs d x fuel cur = true →
    StrictInherits (scopeTreeHierarchy scopes hScopes) (scopedDefCorpus defs) x cur d
  | 0, _, _, h => Bool.noConfusion h
  | fuel + 1, cur, hne, h => by
    have h' :
        (match Nat.beq cur d with
          | true => true
          | false =>
            match replacesAt defs cur x with
            | true => false
            | false =>
              match findScope scopes cur with
              | some entry =>
                match entry.parent with
                | some p => inheritsUpTo scopes defs d x fuel p
                | none => false
              | none => false) = true := h
    revert h'
    rewrite [hne]
    cases hrep : replacesAt defs cur x with
    | true =>
      intro hfalse
      exact Bool.noConfusion hfalse
    | false =>
      change (match findScope scopes cur with
        | some entry =>
          match entry.parent with
          | some p => inheritsUpTo scopes defs d x fuel p
          | none => false
        | none => false) = true →
        StrictInherits (scopeTreeHierarchy scopes hScopes) (scopedDefCorpus defs) x cur d
      cases hfs : findScope scopes cur with
      | none =>
        intro hfalse
        exact Bool.noConfusion hfalse
      | some entry =>
        change (match entry.parent with
          | some p => inheritsUpTo scopes defs d x fuel p
          | none => false) = true →
          StrictInherits (scopeTreeHierarchy scopes hScopes) (scopedDefCorpus defs) x cur d
        cases hpar : entry.parent with
        | none =>
          intro hfalse
          exact Bool.noConfusion hfalse
        | some p =>
          intro hnext
          have hm : hasMeans (scopedDefCorpus defs) cur x = false :=
            (hasMeans_scopedDefCorpus defs hDefs cur x).trans hrep
          have hp : (scopeTreeHierarchy scopes hScopes).parent cur = some p := by
            change scopeTreeParent scopes cur = some p
            unfold scopeTreeParent
            rewrite [hfs]
            exact hpar
          cases hpEq : Nat.beq p d with
          | true =>
            have hpd : p = d := eq_of_natBeq_true hpEq
            rewrite [← hpd]
            exact ⟨cur, Inherits.self, hm, hp⟩
          | false =>
            have ih := strictInherits_of_inheritsUpTo scopes defs hScopes hDefs d x
              fuel p hpEq hnext
            exact Exists.elim ih (fun c hc =>
              ⟨c, inherits_prepend hm hp hc.1, hc.2.1, hc.2.2⟩)

theorem isBindingHazard_sound
    (scopes : ScopeTree) (defs : ScopedDefTree) (fuel : Nat) (site : BindingHazardSite)
    (hScopes : isValidScopeTree scopes = true)
    (hDefs : isValidScopedDefTree defs = true)
    (hHaz : isBindingHazard scopes defs fuel site = true) :
    BindingHazard (scopeTreeHierarchy scopes hScopes) (scopedDefCorpus defs)
      site.definedAt site.redefinedAt site.term site.usedTerm := by
  revert hHaz
  unfold isBindingHazard
  cases hne : Nat.beq site.redefinedAt site.definedAt with
  | true =>
    intro hfalse
    exact Bool.noConfusion hfalse
  | false =>
    intro hconj
    have hconj' :
        (inheritsUpTo scopes defs site.definedAt site.term fuel site.redefinedAt &&
          usesTermAt defs site.definedAt site.term site.usedTerm &&
          definesAt defs site.redefinedAt site.usedTerm) = true := hconj
    have h3 := and3_elim hconj'
    exact ⟨strictInherits_of_inheritsUpTo scopes defs hScopes hDefs
        site.definedAt site.term fuel site.redefinedAt hne h3.1,
      usesTermAt_scopedDefCorpus defs hDefs
        site.definedAt site.term site.usedTerm h3.2.1,
      definesAt_scopedDefCorpus defs hDefs
        site.redefinedAt site.usedTerm h3.2.2⟩

theorem isBindingHazard_coords_sound
    (scopes : ScopeTree) (defs : ScopedDefTree) (fuel : Nat)
    (inheritedScope readingScope x z : Nat)
    (hScopes : isValidScopeTree scopes = true)
    (hDefs : isValidScopedDefTree defs = true)
    (hHaz : isBindingHazard scopes defs fuel
      { definedAt := inheritedScope, redefinedAt := readingScope, term := x, usedTerm := z } = true) :
    BindingHazard (scopeTreeHierarchy scopes hScopes) (scopedDefCorpus defs)
      inheritedScope readingScope x z :=
  isBindingHazard_sound scopes defs fuel
    { definedAt := inheritedScope, redefinedAt := readingScope, term := x, usedTerm := z }
    hScopes hDefs hHaz

theorem isBindingHazard_cert_sound
    {scopes : ScopeTree} {defs : ScopedDefTree} {fuel : Nat} {site : BindingHazardSite}
    (hCert : isValidScopeTree scopes = true ∧
      isValidScopedDefTree defs = true ∧
      isBindingHazard scopes defs fuel site = true) :
    BindingHazard (scopeTreeHierarchy scopes hCert.1) (scopedDefCorpus defs)
      site.definedAt site.redefinedAt site.term site.usedTerm :=
  isBindingHazard_sound scopes defs fuel site hCert.1 hCert.2.1 hCert.2.2

end AusLaw.Theory
