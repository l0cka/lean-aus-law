import AusLaw.Theory.Binding

namespace AusLaw.Theory.Example

inductive ExScope : Type where
  | act   : ExScope
  | part3 : ExScope
  deriving DecidableEq, Repr

def exParent : ExScope → Option ExScope
  | .act   => none
  | .part3 => some .act

def exDepth : ExScope → Nat
  | .act   => 0
  | .part3 => 1

def exHierarchy : ScopeHierarchy ExScope where
  root            := .act
  parent          := exParent
  depth           := exDepth
  root_no_parent  := rfl
  parent_lt_depth := fun {s p} hp =>
    match s, p, hp with
    | .part3, .act, rfl => Nat.le.refl

inductive ExTerm : Type where
  | employee : ExTerm
  | worker   : ExTerm
  deriving DecidableEq, Repr

inductive ExPrim : Type where
  | servant    : ExPrim
  | contractor : ExPrim
  | labourHire : ExPrim
  deriving DecidableEq, Repr

structure ExWorker where
  isCommonLawServant : Bool
  isContractor       : Bool
  isLabourHire       : Bool
  deriving DecidableEq, Repr

def exPrimVal : ExPrim → ExWorker → Prop
  | .servant,    w => w.isCommonLawServant = true
  | .contractor, w => w.isContractor = true
  | .labourHire, w => w.isLabourHire = true

def labourHireContractor : ExWorker :=
  { isCommonLawServant := false, isContractor := true, isLabourHire := true }

def servantContractorLabourHire : ExWorker :=
  { isCommonLawServant := true, isContractor := true, isLabourHire := true }

def contractorOnly : ExWorker :=
  { isCommonLawServant := false, isContractor := true, isLabourHire := false }

def labourHireOnly : ExWorker :=
  { isCommonLawServant := false, isContractor := false, isLabourHire := true }

def inheritedExclusionCorpus : DefCorpus ExScope ExTerm ExPrim ExWorker :=
  [ { id := 1, scope := .act,   term := .employee, qualifier := .means,
      body := .prim .servant },
    { id := 2, scope := .act,   term := .employee, qualifier := .excludes,
      body := .prim .contractor },
    { id := 3, scope := .part3, term := .employee, qualifier := .deemsPos,
      body := .prim .labourHire } ]

def sameScopeCorpus : DefCorpus ExScope ExTerm ExPrim ExWorker :=
  [ { id := 1, scope := .act, term := .employee, qualifier := .excludes,
      body := .prim .contractor },
    { id := 2, scope := .act, term := .employee, qualifier := .deemsPos,
      body := .prim .labourHire } ]

def despiteClause1 : Nat → Nat → Prop := fun p n => p = 2 ∧ n = 1

def aliasCorpus : DefCorpus ExScope ExTerm ExPrim ExWorker :=
  [ { id := 1, scope := .act, term := .employee, qualifier := .means,
      body := .prim .servant },
    { id := 2, scope := .act, term := .worker, qualifier := .means,
      body := .termRef .employee none },
    { id := 3, scope := .part3, term := .employee, qualifier := .deemsPos,
      body := .prim .labourHire } ]

def readInCycleCorpus : DefCorpus ExScope ExTerm ExPrim ExWorker :=
  [ { id := 1, scope := .act, term := .employee, qualifier := .means,
      body := .prim .servant },
    { id := 2, scope := .act, term := .worker, qualifier := .means,
      body := .termRef .employee none },
    { id := 3, scope := .part3, term := .employee, qualifier := .includes,
      body := .termRef .worker none } ]

def scopeRank : ExScope × ExScope × ExTerm → Nat
  | (.act,   _, _) => 0
  | (.part3, _, _) => 1

def aliasRank : ExScope × ExScope × ExTerm → Nat
  | (.act,   _, .employee) => 0
  | (.part3, _, .employee) => 1
  | (.act,   _, .worker)   => 2
  | (.part3, _, .worker)   => 3

def lexicalCycleRank : ExScope × ExScope × ExTerm → Nat
  | (.act,   _, .employee) => 0
  | (.act,   _, .worker)   => 1
  | (.part3, _, .worker)   => 2
  | (.part3, _, .employee) => 3

end AusLaw.Theory.Example

namespace AusLaw.SmokeTest.ScopedDefinitions

open AusLaw.Theory AusLaw.Theory.Example

theorem lt_of_ble {a b : Nat} (h : Nat.ble (a + 1) b = true) : a < b :=
  Nat.le_of_ble_eq_true h

theorem inherited_exclusion_corpus_is_ranked :
    IsRankedDAG (DefDepEdge exHierarchy inheritedExclusionCorpus) := by
  refine ⟨scopeRank, ?_⟩
  intro ⟨du, ru, xu⟩ ⟨dw, rdw, xw⟩ hdep
  cases hdep with
  | inl hbody =>
    rcases hbody with ⟨α, c, hin, hu, _⟩
    cases du <;> cases xu <;> cases α <;>
      first
        | exact False.elim hin
        | exact False.elim (no_uses_in_prim hin hu)
  | inr hinh =>
    cases du with
    | act   => cases hinh.2.1
    | part3 =>
      cases hinh.2.1
      exact lt_of_ble rfl

theorem same_scope_corpus_is_ranked :
    IsRankedDAG (DefDepEdge exHierarchy sameScopeCorpus) := by
  refine ⟨scopeRank, ?_⟩
  intro ⟨du, ru, xu⟩ ⟨dw, rdw, xw⟩ hdep
  cases hdep with
  | inl hbody =>
    rcases hbody with ⟨α, c, hin, hu, _⟩
    cases du <;> cases xu <;> cases α <;>
      first
        | exact False.elim hin
        | exact False.elim (no_uses_in_prim hin hu)
  | inr hinh =>
    cases du with
    | act   => cases hinh.2.1
    | part3 =>
      cases hinh.2.1
      exact lt_of_ble rfl

theorem alias_worker_edge {ru dw rdw : ExScope} {xw : ExTerm}
    {c : ClauseRef ExScope ExTerm ExPrim ExWorker}
    (hin : InList c [(2, DefExpr.termRef ExTerm.employee none)])
    (hu : DefExpr.UsesTermAt ru dw xw c.2) :
    aliasRank (dw, rdw, xw) < aliasRank (.act, ru, .worker) := by
  cases hin with
  | inl hc =>
    subst hc
    have hx : xw = ExTerm.employee := hu.2
    subst hx
    cases dw <;> exact lt_of_ble rfl
  | inr hf => exact False.elim hf

theorem alias_corpus_is_ranked :
    IsRankedDAG (DefDepEdge exHierarchy aliasCorpus) := by
  refine ⟨aliasRank, ?_⟩
  intro ⟨du, ru, xu⟩ ⟨dw, rdw, xw⟩ hdep
  cases hdep with
  | inl hbody =>
    rcases hbody with ⟨α, c, hin, hu, _⟩
    cases du <;> cases xu <;> cases α <;>
      first
        | exact False.elim hin
        | exact False.elim (no_uses_in_prim hin hu)
        | exact alias_worker_edge hin hu
  | inr hinh =>
    cases du with
    | act   => cases hinh.2.1
    | part3 =>
      cases hinh.2.1
      have hx : xw = xu := hinh.2.2.2
      subst hx
      cases xw <;> exact lt_of_ble rfl

theorem part_level_deeming_overrides_inherited_exclusion
    (x0 : ExTerm → ExWorker → Prop) :
    ¬ canonicalInterp exHierarchy inheritedExclusionCorpus noOverride exPrimVal x0 scopeRank
        .employee .act .act servantContractorLabourHire ∧
      canonicalInterp exHierarchy inheritedExclusionCorpus noOverride exPrimVal x0 scopeRank
        .employee .part3 .part3 servantContractorLabourHire :=
  ⟨fun h => h.elim (fun hb => hb.2 (Or.inl (Or.inl rfl))) (fun hp => hp.elim id id),
   Or.inr (Or.inr (Or.inl ⟨rfl, trivial, trivial⟩))⟩

theorem same_scope_exclusion_wins_without_override
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl : SatisfiesClosure exHierarchy sameScopeCorpus noOverride exPrimVal x0 I) :
    ¬ diag I .employee .act labourHireContractor := by
  intro hx
  have h : (x0 .employee labourHireContractor ∧ ¬ ((true = true ∨ False) ∨ False)) ∨ False ∨
      ((true = true ∧ ((true = true → False) ∧ True) ∧ True) ∨ False) :=
    (hcl .employee .act .act labourHireContractor).mp hx
  exact h.elim (fun hb => hb.2 (Or.inl (Or.inl rfl)))
    (fun hp => hp.elim id (fun hq => hq.elim (fun a => a.2.1.1 rfl) id))

theorem same_scope_deeming_wins_with_override
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl : SatisfiesClosure exHierarchy sameScopeCorpus despiteClause1 exPrimVal x0 I) :
    diag I .employee .act labourHireContractor := by
  have h : (x0 .employee labourHireContractor ∧ ¬ ((true = true ∨ False) ∨ False)) ∨ False ∨
      ((true = true ∧ ((true = true → (2 = 2 ∧ 1 = 1)) ∧ True) ∧ True) ∨ False) :=
    Or.inr (Or.inr (Or.inl ⟨rfl, ⟨fun _ => ⟨rfl, rfl⟩, trivial⟩, trivial⟩))
  exact (hcl .employee .act .act labourHireContractor).mpr h

theorem override_is_targeted
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl : SatisfiesClosure exHierarchy sameScopeCorpus despiteClause1 exPrimVal x0 I) :
    ¬ diag I .employee .act contractorOnly := by
  intro hx
  have h : (x0 .employee contractorOnly ∧ ¬ ((true = true ∨ False) ∨ False)) ∨ False ∨
      ((false = true ∧ ((true = true → (2 = 2 ∧ 1 = 1)) ∧ True) ∧ True) ∨ False) :=
    (hcl .employee .act .act contractorOnly).mp hx
  exact h.elim (fun hb => hb.2 (Or.inl (Or.inl rfl)))
    (fun hp => hp.elim id (fun hq => hq.elim (fun a => absurd a.1 (by decide)) id))

theorem override_corpus_has_unique_meaning (x0 : ExTerm → ExWorker → Prop) :
    ∃ I : ExTerm → ExScope → ExScope → ExWorker → Prop,
      SatisfiesClosure exHierarchy sameScopeCorpus despiteClause1 exPrimVal x0 I ∧
      (∀ I', SatisfiesClosure exHierarchy sameScopeCorpus despiteClause1 exPrimVal x0 I' →
        ∀ x d r e, I' x d r e ↔ I x d r e) ∧
      diag I .employee .act labourHireContractor ∧
      ¬ diag I .employee .act contractorOnly :=
  (unique_stratified_model_extension exHierarchy sameScopeCorpus despiteClause1 exPrimVal x0
    same_scope_corpus_is_ranked).elim
    (fun I h => ⟨I, h.1, h.2,
      same_scope_deeming_wins_with_override x0 I h.1,
      override_is_targeted x0 I h.1⟩)

theorem read_in_reaches_inherited_definition
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl : SatisfiesClosure exHierarchy aliasCorpus noOverride exPrimVal x0 I) :
    diag I .employee .part3 labourHireOnly ∧
    diag I .worker .part3 labourHireOnly ∧
    ¬ diag I .worker .act labourHireOnly := by
  have hemp : I .employee .part3 .part3 labourHireOnly :=
    (hcl .employee .part3 .part3 labourHireOnly).mpr
      (Or.inr (Or.inr (Or.inl ⟨rfl, trivial, trivial⟩)))
  have hwa3rhs : ((I .employee .part3 .part3 labourHireOnly ∨ False) ∧ ¬ (False ∨ False)) ∨
      False ∨ False :=
    Or.inl ⟨Or.inl hemp, fun h => h.elim id id⟩
  have hwa3 : I .worker .act .part3 labourHireOnly :=
    (hcl .worker .act .part3 labourHireOnly).mpr hwa3rhs
  have hwrhs : (I .worker .act .part3 labourHireOnly ∧ ¬ (False ∨ False)) ∨ False ∨ False :=
    Or.inl ⟨hwa3, fun h => h.elim id id⟩
  have hw : I .worker .part3 .part3 labourHireOnly :=
    (hcl .worker .part3 .part3 labourHireOnly).mpr hwrhs
  refine ⟨hemp, hw, ?_⟩
  intro hwa
  have h1 : ((I .employee .act .act labourHireOnly ∨ False) ∧ ¬ (False ∨ False)) ∨
      False ∨ False :=
    (hcl .worker .act .act labourHireOnly).mp hwa
  have h2 : I .employee .act .act labourHireOnly :=
    h1.elim (fun hb => hb.1.elim id False.elim) (fun hp => hp.elim False.elim False.elim)
  have h3 : ((false = true ∨ False) ∧ ¬ (False ∨ False)) ∨ False ∨ False :=
    (hcl .employee .act .act labourHireOnly).mp h2
  exact h3.elim
    (fun hb => hb.1.elim (fun hs => absurd hs (by decide)) False.elim)
    (fun hp => hp.elim False.elim False.elim)

theorem read_in_corpus_has_unique_meaning (x0 : ExTerm → ExWorker → Prop) :
    ∃ I : ExTerm → ExScope → ExScope → ExWorker → Prop,
      SatisfiesClosure exHierarchy aliasCorpus noOverride exPrimVal x0 I ∧
      (∀ I', SatisfiesClosure exHierarchy aliasCorpus noOverride exPrimVal x0 I' →
        ∀ x d r e, I' x d r e ↔ I x d r e) ∧
      diag I .worker .part3 labourHireOnly ∧
      ¬ diag I .worker .act labourHireOnly :=
  (unique_stratified_model_extension exHierarchy aliasCorpus noOverride exPrimVal x0
    alias_corpus_is_ranked).elim
    (fun I h =>
      have hv := read_in_reaches_inherited_definition x0 I h.1
      ⟨I, h.1, h.2, hv.2.1, hv.2.2⟩)

theorem read_in_cycle_is_rejected :
    ¬ IsRankedDAG (DefDepEdge exHierarchy readInCycleCorpus) := by
  intro hdag
  cases hdag with
  | intro ρ hρ =>
    have e1 : DefDepEdge exHierarchy readInCycleCorpus
        (.part3, .part3, .employee) (.part3, .part3, .worker) :=
      Or.inl ⟨.includes, (3, DefExpr.termRef ExTerm.worker none), Or.inl rfl, ⟨rfl, rfl⟩, rfl⟩
    have e2 : DefDepEdge exHierarchy readInCycleCorpus
        (.part3, .part3, .worker) (.act, .part3, .worker) :=
      Or.inr ⟨rfl, rfl, rfl, rfl⟩
    have e3 : DefDepEdge exHierarchy readInCycleCorpus
        (.act, .part3, .worker) (.part3, .part3, .employee) :=
      Or.inl ⟨.means, (2, DefExpr.termRef ExTerm.employee none), Or.inl rfl, ⟨rfl, rfl⟩, rfl⟩
    exact Nat.lt_irrefl _
      (Nat.lt_trans (Nat.lt_trans (hρ _ _ e3) (hρ _ _ e2)) (hρ _ _ e1))

theorem no_override_closure_matches_original_formula
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (d r : ExScope) (x : ExTerm) (e : ExWorker) :
    closureRHS exHierarchy inheritedExclusionCorpus noOverride exPrimVal x0 I d r x e ↔
      ((effectiveBase exHierarchy inheritedExclusionCorpus exPrimVal x0 I d r x e ∨
        evalDisjList exPrimVal (diag I) r e
          (matchingClauses inheritedExclusionCorpus d x .includes) ∨
        evalDisjList exPrimVal (diag I) r e
          (matchingClauses inheritedExclusionCorpus d x .deemsPos)) ∧
       ¬ (evalDisjList exPrimVal (diag I) r e
            (matchingClauses inheritedExclusionCorpus d x .excludes) ∨
          evalDisjList exPrimVal (diag I) r e
            (matchingClauses inheritedExclusionCorpus d x .deemsNeg))) :=
  closureRHS_noOverride_iff exHierarchy inheritedExclusionCorpus exPrimVal x0 I d r x e

theorem excluded_subset_has_no_meaning {σ : Type} (base p : σ → Prop) (e : σ)
    (hb : base e) (hp : p e) :
    ¬ ∃ a b : σ → Prop, (∀ x, a x ↔ (base x ∧ ¬ b x)) ∧ (∀ x, b x ↔ (a x ∧ p x)) :=
  fun ⟨a, _, ha, hab⟩ =>
    have hna : ¬ a e := fun hae => ((ha e).mp hae).2 ((hab e).mpr ⟨hae, hp⟩)
    hna ((ha e).mpr ⟨hb, fun hbe => hna ((hab e).mp hbe).1⟩)

theorem mutual_exclusion_has_two_meanings {σ : Type} (baseA baseB : σ → Prop) (e : σ)
    (ha : baseA e) (hb : baseB e) :
    ∃ a b a' b' : σ → Prop,
      (∀ x, a x ↔ (baseA x ∧ ¬ b x)) ∧ (∀ x, b x ↔ (baseB x ∧ ¬ a x)) ∧
      (∀ x, a' x ↔ (baseA x ∧ ¬ b' x)) ∧ (∀ x, b' x ↔ (baseB x ∧ ¬ a' x)) ∧
      a e ∧ ¬ a' e :=
  ⟨baseA, fun x => baseB x ∧ ¬ baseA x, fun x => baseA x ∧ ¬ baseB x, baseB,
    fun _ => ⟨fun h => ⟨h, fun hbx => hbx.2 h⟩, fun h => h.1⟩,
    fun _ => Iff.rfl,
    fun _ => Iff.rfl,
    fun _ => ⟨fun h => ⟨h, fun hax => hax.2 h⟩, fun h => h.1⟩,
    ha, fun h => h.2 hb⟩

theorem ordinary_sense_reference_has_one_meaning {σ : Type} (base p a0 : σ → Prop) :
    ∃ a b : σ → Prop,
      (∀ x, a x ↔ (base x ∧ ¬ b x)) ∧ (∀ x, b x ↔ (a0 x ∧ p x)) ∧
      ∀ a' b' : σ → Prop,
        (∀ x, a' x ↔ (base x ∧ ¬ b' x)) → (∀ x, b' x ↔ (a0 x ∧ p x)) →
        ∀ x, (a' x ↔ a x) ∧ (b' x ↔ b x) :=
  ⟨fun x => base x ∧ ¬ (a0 x ∧ p x), fun x => a0 x ∧ p x,
    fun _ => Iff.rfl,
    fun _ => Iff.rfl,
    fun _ _ ha hb x =>
      ⟨⟨fun h => ⟨((ha x).mp h).1, fun hq => ((ha x).mp h).2 ((hb x).mpr hq)⟩,
        fun h => (ha x).mpr ⟨h.1, fun hbx => h.2 ((hb x).mp hbx)⟩⟩,
       hb x⟩⟩

theorem alias_corpus_has_binding_hazard :
    BindingHazard exHierarchy aliasCorpus .act .part3 .worker .employee :=
  ⟨Exists.intro ExScope.part3 ⟨Inherits.self, rfl, rfl⟩,
   Exists.intro Qualifier.means
     (Exists.intro (2, DefExpr.termRef ExTerm.employee none) ⟨Or.inl rfl, ⟨rfl, rfl⟩⟩),
   Exists.intro Qualifier.deemsPos
     (Exists.intro (3, DefExpr.prim ExPrim.labourHire) (Or.inl rfl))⟩

theorem lexical_reading_stops_at_printed_scope
    (x0 : ExTerm → ExWorker → Prop) (I : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl : SatisfiesClosure exHierarchy (lexicalCorpus aliasCorpus) noOverride exPrimVal x0 I) :
    ¬ diag I .worker .part3 labourHireOnly := by
  intro hw
  have h0 : (I .worker .act .part3 labourHireOnly ∧ ¬ (False ∨ False)) ∨ False ∨ False :=
    (hcl .worker .part3 .part3 labourHireOnly).mp hw
  have hwa : I .worker .act .part3 labourHireOnly :=
    h0.elim (fun hb => hb.1) (fun hp => hp.elim False.elim False.elim)
  have h1 : ((I .employee .act .act labourHireOnly ∨ False) ∧ ¬ (False ∨ False)) ∨
      False ∨ False :=
    (hcl .worker .act .part3 labourHireOnly).mp hwa
  have h2 : I .employee .act .act labourHireOnly :=
    h1.elim (fun hb => hb.1.elim id False.elim) (fun hp => hp.elim False.elim False.elim)
  have h3 : ((false = true ∨ False) ∧ ¬ (False ∨ False)) ∨ False ∨ False :=
    (hcl .employee .act .act labourHireOnly).mp h2
  exact h3.elim
    (fun hb => hb.1.elim (fun hs => absurd hs (by decide)) False.elim)
    (fun hp => hp.elim False.elim False.elim)

theorem binding_hazard_changes_meaning
    (x0 : ExTerm → ExWorker → Prop) (I₁ I₂ : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl₁ : SatisfiesClosure exHierarchy aliasCorpus noOverride exPrimVal x0 I₁)
    (hcl₂ : SatisfiesClosure exHierarchy (lexicalCorpus aliasCorpus) noOverride exPrimVal x0 I₂) :
    diag I₁ .worker .part3 labourHireOnly ∧ ¬ diag I₂ .worker .part3 labourHireOnly :=
  ⟨(read_in_reaches_inherited_definition x0 I₁ hcl₁).2.1,
   lexical_reading_stops_at_printed_scope x0 I₂ hcl₂⟩

theorem inherits_from_act_stays
    {corpus : DefCorpus ExScope ExTerm ExPrim ExWorker} {x : ExTerm} {t : ExScope}
    (h : Inherits exHierarchy corpus x .act t) : t = .act := by
  induction h with
  | self => rfl
  | @up q p _ _ hp ih =>
    subst ih
    cases hp

theorem no_scoped_ref_in_prim {z : ExTerm} {s₀ : ExScope} {i : Nat} {p : ExPrim} :
    ∀ {c : ClauseRef ExScope ExTerm ExPrim ExWorker},
      InList c [(i, DefExpr.prim p)] → DefExpr.HasRef z (some s₀) c.2 → False
  | _, Or.inl rfl, h    => h
  | _, Or.inr hnil, _   => hnil

theorem no_scoped_ref_in_unscoped {z z₀ : ExTerm} {s₀ : ExScope} {i : Nat} :
    ∀ {c : ClauseRef ExScope ExTerm ExPrim ExWorker},
      InList c [(i, DefExpr.termRef z₀ none)] → DefExpr.HasRef z (some s₀) c.2 → False
  | _, Or.inl rfl, h    => Option.noConfusion h.2
  | _, Or.inr hnil, _   => hnil

theorem readings_agree_above_the_hazard
    (x0 : ExTerm → ExWorker → Prop) (I₁ I₂ : ExTerm → ExScope → ExScope → ExWorker → Prop)
    (hcl₁ : SatisfiesClosure exHierarchy aliasCorpus noOverride exPrimVal x0 I₁)
    (hcl₂ : SatisfiesClosure exHierarchy (lexicalCorpus aliasCorpus) noOverride exPrimVal x0 I₂)
    (y : ExTerm) (e : ExWorker) :
    diag I₁ y .act e ↔ diag I₂ y .act e :=
  readings_agree_where_hazard_free exHierarchy aliasCorpus noOverride exPrimVal x0
    alias_corpus_is_ranked hcl₁ hcl₂ (fun r => r = ExScope.act)
    (fun r hr d t x z hinh hhaz => by
      subst hr
      have ht := inherits_from_act_stays hinh
      subst ht
      exact Exists.elim hhaz.1 (fun c hc => by
        have hcact := inherits_from_act_stays hc.1
        subst hcact
        cases hc.2.2))
    (fun r hr s x α c z s₀ hinh hin href => by
      subst hr
      have hs := inherits_from_act_stays hinh
      subst hs
      cases x <;> cases α <;>
        first
          | exact False.elim hin
          | exact False.elim (no_scoped_ref_in_prim hin href)
          | exact False.elim (no_scoped_ref_in_unscoped hin href))
    .act y e rfl

theorem lexical_cycle_worker_edge {ru dw rdw : ExScope} {xw : ExTerm}
    {c : ClauseRef ExScope ExTerm ExPrim ExWorker}
    (hin : InList c [(2, DefExpr.termRef ExTerm.employee (some ExScope.act))])
    (hu : DefExpr.UsesTermAt ru dw xw c.2) :
    lexicalCycleRank (dw, rdw, xw) < lexicalCycleRank (.act, ru, .worker) := by
  cases hin with
  | inl hc =>
    subst hc
    have hd : dw = ExScope.act := hu.1
    have hx : xw = ExTerm.employee := hu.2
    subst hd
    subst hx
    exact lt_of_ble rfl
  | inr hf => exact False.elim hf

theorem lexical_cycle_employee_edge {ru dw rdw : ExScope} {xw : ExTerm}
    {c : ClauseRef ExScope ExTerm ExPrim ExWorker}
    (hin : InList c [(3, DefExpr.termRef ExTerm.worker (some ExScope.part3))])
    (hu : DefExpr.UsesTermAt ru dw xw c.2) :
    lexicalCycleRank (dw, rdw, xw) < lexicalCycleRank (.part3, ru, .employee) := by
  cases hin with
  | inl hc =>
    subst hc
    have hd : dw = ExScope.part3 := hu.1
    have hx : xw = ExTerm.worker := hu.2
    subst hd
    subst hx
    exact lt_of_ble rfl
  | inr hf => exact False.elim hf

theorem lexical_reading_breaks_read_in_cycle :
    IsRankedDAG (DefDepEdge exHierarchy (lexicalCorpus readInCycleCorpus)) := by
  refine ⟨lexicalCycleRank, ?_⟩
  intro ⟨du, ru, xu⟩ ⟨dw, rdw, xw⟩ hdep
  cases hdep with
  | inl hbody =>
    rcases hbody with ⟨α, c, hin, hu, _⟩
    cases du <;> cases xu <;> cases α <;>
      first
        | exact False.elim hin
        | exact False.elim (no_uses_in_prim hin hu)
        | exact lexical_cycle_worker_edge hin hu
        | exact lexical_cycle_employee_edge hin hu
  | inr hinh =>
    cases du with
    | act   => cases hinh.2.1
    | part3 =>
      cases hinh.2.1
      have hx : xw = xu := hinh.2.2.2
      subst hx
      cases xw <;> exact lt_of_ble rfl

end AusLaw.SmokeTest.ScopedDefinitions
