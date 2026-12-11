namespace AusLaw.Theory

universe u

def InList {α : Type u} (x : α) : List α → Prop
  | []      => False
  | y :: ys => x = y ∨ InList x ys

inductive PlusPath {V : Type} (edge : V → V → Prop) : V → V → Prop where
  | single {u w : V} : edge u w → PlusPath edge u w
  | tail   {u v w : V} : edge u v → PlusPath edge v w → PlusPath edge u w

def IsRankedDAG {V : Type} (edge : V → V → Prop) : Prop :=
  ∃ ρ : V → Nat, ∀ u w : V, edge u w → ρ w < ρ u

theorem plusPath_rank_lt {V : Type} {edge : V → V → Prop} {ρ : V → Nat}
    (hρ : ∀ u w, edge u w → ρ w < ρ u) {u w : V}
    (h : PlusPath edge u w) : ρ w < ρ u := by
  induction h with
  | single he => exact hρ _ _ he
  | tail he _ ih => exact Nat.lt_trans ih (hρ _ _ he)

theorem isRankedDAG_acyclic {V : Type} {edge : V → V → Prop}
    (hdag : IsRankedDAG edge) : ∀ v : V, ¬ PlusPath edge v v := by
  intro v hpath
  cases hdag with
  | intro ρ hρ =>
    exact Nat.lt_irrefl (ρ v) (plusPath_rank_lt hρ hpath)

structure ScopeHierarchy (S : Type) where
  root            : S
  parent          : S → Option S
  depth           : S → Nat
  root_no_parent  : parent root = none
  parent_lt_depth : ∀ {s p : S}, parent s = some p → depth p < depth s

inductive Qualifier : Type where
  | means    : Qualifier
  | includes : Qualifier
  | excludes : Qualifier
  | deemsPos : Qualifier
  | deemsNeg : Qualifier
  deriving DecidableEq, Repr

inductive DefExpr (S : Type) (TermId : Type) (PrimId : Type) (σ : Type u) : Type u where
  | top     : DefExpr S TermId PrimId σ
  | bot     : DefExpr S TermId PrimId σ
  | prim    : PrimId → DefExpr S TermId PrimId σ
  | termRef : TermId → Option S → DefExpr S TermId PrimId σ
  | custom  : (σ → Prop) → DefExpr S TermId PrimId σ
  | neg     : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ
  | conj    : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ
  | disj    : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ

def DefExpr.eval {S TermId PrimId : Type} {σ : Type u}
    (primVal : PrimId → σ → Prop)
    (interp  : TermId → S → σ → Prop)
    (s : S) (e : σ) : DefExpr S TermId PrimId σ → Prop
  | .top                 => True
  | .bot                 => False
  | .prim p              => primVal p e
  | .termRef z none      => interp z s e
  | .termRef z (some s') => interp z s' e
  | .custom P            => P e
  | .neg φ               => ¬ DefExpr.eval primVal interp s e φ
  | .conj φ ψ            => DefExpr.eval primVal interp s e φ ∧ DefExpr.eval primVal interp s e ψ
  | .disj φ ψ            => DefExpr.eval primVal interp s e φ ∨ DefExpr.eval primVal interp s e ψ

def DefExpr.UsesTermAt {S TermId PrimId : Type} {σ : Type u}
    (s s' : S) (z : TermId) : DefExpr S TermId PrimId σ → Prop
  | .top                  => False
  | .bot                  => False
  | .prim _               => False
  | .termRef z₀ none      => s' = s ∧ z = z₀
  | .termRef z₀ (some s₀) => s' = s₀ ∧ z = z₀
  | .custom _             => False
  | .neg φ                => DefExpr.UsesTermAt s s' z φ
  | .conj φ ψ             => DefExpr.UsesTermAt s s' z φ ∨ DefExpr.UsesTermAt s s' z ψ
  | .disj φ ψ             => DefExpr.UsesTermAt s s' z φ ∨ DefExpr.UsesTermAt s s' z ψ

theorem DefExpr.eval_congr {S TermId PrimId : Type} {σ : Type u}
    (primVal : PrimId → σ → Prop)
    {interp₁ interp₂ : TermId → S → σ → Prop}
    {s : S} {e : σ} :
    (φ : DefExpr S TermId PrimId σ) →
    (∀ s' z, DefExpr.UsesTermAt s s' z φ → (interp₁ z s' e ↔ interp₂ z s' e)) →
    (DefExpr.eval primVal interp₁ s e φ ↔ DefExpr.eval primVal interp₂ s e φ)
  | .top, _ => ⟨id, id⟩
  | .bot, _ => ⟨id, id⟩
  | .prim _, _ => ⟨id, id⟩
  | .termRef z₀ none, hagree => hagree s z₀ ⟨rfl, rfl⟩
  | .termRef z₀ (some s₀), hagree => hagree s₀ z₀ ⟨rfl, rfl⟩
  | .custom _, _ => ⟨id, id⟩
  | .neg ψ, hagree =>
    let hψ := DefExpr.eval_congr primVal ψ hagree
    ⟨fun hn h2 => hn (hψ.mpr h2), fun hn h1 => hn (hψ.mp h1)⟩
  | .conj ψ₁ ψ₂, hagree =>
    let h1 := DefExpr.eval_congr primVal ψ₁ (fun s' z hu => hagree s' z (Or.inl hu))
    let h2 := DefExpr.eval_congr primVal ψ₂ (fun s' z hu => hagree s' z (Or.inr hu))
    ⟨fun ⟨a, b⟩ => ⟨h1.mp a, h2.mp b⟩, fun ⟨a, b⟩ => ⟨h1.mpr a, h2.mpr b⟩⟩
  | .disj ψ₁ ψ₂, hagree =>
    let h1 := DefExpr.eval_congr primVal ψ₁ (fun s' z hu => hagree s' z (Or.inl hu))
    let h2 := DefExpr.eval_congr primVal ψ₂ (fun s' z hu => hagree s' z (Or.inr hu))
    ⟨fun h => match h with | Or.inl a => Or.inl (h1.mp a) | Or.inr b => Or.inr (h2.mp b),
     fun h => match h with | Or.inl a => Or.inl (h1.mpr a) | Or.inr b => Or.inr (h2.mpr b)⟩

structure DefClause (S TermId PrimId : Type) (σ : Type u) where
  id        : Nat
  scope     : S
  term      : TermId
  qualifier : Qualifier
  body      : DefExpr S TermId PrimId σ

abbrev DefCorpus (S TermId PrimId : Type) (σ : Type u) : Type u :=
  List (DefClause S TermId PrimId σ)

abbrev ClauseRef (S TermId PrimId : Type) (σ : Type u) : Type u :=
  Nat × DefExpr S TermId PrimId σ

section Lists

variable {S TermId PrimId : Type} {σ : Type u}

def diag (I : TermId → S → S → σ → Prop) : TermId → S → σ → Prop :=
  fun x s e => I x s s e

def evalDisjList (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) : List (ClauseRef S TermId PrimId σ) → Prop
  | []      => False
  | c :: cs => DefExpr.eval primVal interp s e c.2 ∨ evalDisjList primVal interp s e cs

theorem inList_evalDisjList (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (c : ClauseRef S TermId PrimId σ) :
    (cs : List (ClauseRef S TermId PrimId σ)) →
    InList c cs →
    DefExpr.eval primVal interp s e c.2 →
    evalDisjList primVal interp s e cs
  | [], hnil, _ => False.elim hnil
  | _ :: _, Or.inl rfl, hφ => Or.inl hφ
  | _ :: rest, Or.inr htail, hφ =>
    Or.inr (inList_evalDisjList primVal interp s e c rest htail hφ)

theorem evalDisjList_congr (primVal : PrimId → σ → Prop)
    {interp₁ interp₂ : TermId → S → σ → Prop} {s : S} {e : σ} :
    (cs : List (ClauseRef S TermId PrimId σ)) →
    (∀ c s' z, InList c cs → DefExpr.UsesTermAt s s' z c.2 →
      (interp₁ z s' e ↔ interp₂ z s' e)) →
    (evalDisjList primVal interp₁ s e cs ↔ evalDisjList primVal interp₂ s e cs)
  | [], _ => ⟨id, id⟩
  | c :: rest, hagree =>
    let hhead := DefExpr.eval_congr primVal c.2 (fun s' z hu => hagree c s' z (Or.inl rfl) hu)
    let htail := evalDisjList_congr primVal rest
      (fun d s' z hin hu => hagree d s' z (Or.inr hin) hu)
    ⟨fun h => match h with | Or.inl a => Or.inl (hhead.mp a) | Or.inr b => Or.inr (htail.mp b),
     fun h => match h with | Or.inl a => Or.inl (hhead.mpr a) | Or.inr b => Or.inr (htail.mpr b)⟩

def negOverridden (ovr : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (i : Nat) : List (ClauseRef S TermId PrimId σ) → Prop
  | []      => True
  | n :: ns =>
    (DefExpr.eval primVal interp s e n.2 → ovr i n.1) ∧
    negOverridden ovr primVal interp s e i ns

theorem negOverridden_congr (ovr : Nat → Nat → Prop) (primVal : PrimId → σ → Prop)
    {interp₁ interp₂ : TermId → S → σ → Prop} {s : S} {e : σ} (i : Nat) :
    (ns : List (ClauseRef S TermId PrimId σ)) →
    (∀ c s' z, InList c ns → DefExpr.UsesTermAt s s' z c.2 →
      (interp₁ z s' e ↔ interp₂ z s' e)) →
    (negOverridden ovr primVal interp₁ s e i ns ↔ negOverridden ovr primVal interp₂ s e i ns)
  | [], _ => ⟨id, id⟩
  | n :: rest, hagree =>
    let hhead := DefExpr.eval_congr primVal n.2 (fun s' z hu => hagree n s' z (Or.inl rfl) hu)
    let htail := negOverridden_congr ovr primVal i rest
      (fun d s' z hin hu => hagree d s' z (Or.inr hin) hu)
    ⟨fun h => ⟨fun hev => h.1 (hhead.mpr hev), htail.mp h.2⟩,
     fun h => ⟨fun hev => h.1 (hhead.mp hev), htail.mpr h.2⟩⟩

theorem negOverridden_mem (ovr : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (i : Nat) (n : ClauseRef S TermId PrimId σ) :
    (ns : List (ClauseRef S TermId PrimId σ)) →
    InList n ns →
    negOverridden ovr primVal interp s e i ns →
    DefExpr.eval primVal interp s e n.2 →
    ovr i n.1
  | [], hnil, _, _ => False.elim hnil
  | _ :: _, Or.inl rfl, h, hev => h.1 hev
  | _ :: rest, Or.inr htail, h, hev =>
    negOverridden_mem ovr primVal interp s e i n rest htail h.2 hev

def evalPosList (ovr : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ)) :
    List (ClauseRef S TermId PrimId σ) → Prop
  | []      => False
  | p :: ps =>
    (DefExpr.eval primVal interp s e p.2 ∧
      negOverridden ovr primVal interp s e p.1 negs₁ ∧
      negOverridden ovr primVal interp s e p.1 negs₂) ∨
    evalPosList ovr primVal interp s e negs₁ negs₂ ps

theorem inList_evalPosList (ovr : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ))
    (c : ClauseRef S TermId PrimId σ) :
    (ps : List (ClauseRef S TermId PrimId σ)) →
    InList c ps →
    DefExpr.eval primVal interp s e c.2 →
    negOverridden ovr primVal interp s e c.1 negs₁ →
    negOverridden ovr primVal interp s e c.1 negs₂ →
    evalPosList ovr primVal interp s e negs₁ negs₂ ps
  | [], hnil, _, _, _ => False.elim hnil
  | _ :: _, Or.inl rfl, hφ, h₁, h₂ => Or.inl ⟨hφ, h₁, h₂⟩
  | _ :: rest, Or.inr htail, hφ, h₁, h₂ =>
    Or.inr (inList_evalPosList ovr primVal interp s e negs₁ negs₂ c rest htail hφ h₁ h₂)

theorem evalPosList_overrider (ovr : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ)) :
    (ps : List (ClauseRef S TermId PrimId σ)) →
    evalPosList ovr primVal interp s e negs₁ negs₂ ps →
    ∃ i, negOverridden ovr primVal interp s e i negs₁ ∧
         negOverridden ovr primVal interp s e i negs₂
  | [], h => False.elim h
  | p :: rest, h =>
    match h with
    | Or.inl a => ⟨p.1, a.2.1, a.2.2⟩
    | Or.inr b => evalPosList_overrider ovr primVal interp s e negs₁ negs₂ rest b

theorem evalPosList_congr (ovr : Nat → Nat → Prop) (primVal : PrimId → σ → Prop)
    {interp₁ interp₂ : TermId → S → σ → Prop} {s : S} {e : σ}
    (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ))
    (hn₁ : ∀ c s' z, InList c negs₁ → DefExpr.UsesTermAt s s' z c.2 →
      (interp₁ z s' e ↔ interp₂ z s' e))
    (hn₂ : ∀ c s' z, InList c negs₂ → DefExpr.UsesTermAt s s' z c.2 →
      (interp₁ z s' e ↔ interp₂ z s' e)) :
    (ps : List (ClauseRef S TermId PrimId σ)) →
    (∀ c s' z, InList c ps → DefExpr.UsesTermAt s s' z c.2 →
      (interp₁ z s' e ↔ interp₂ z s' e)) →
    (evalPosList ovr primVal interp₁ s e negs₁ negs₂ ps ↔
     evalPosList ovr primVal interp₂ s e negs₁ negs₂ ps)
  | [], _ => ⟨id, id⟩
  | p :: rest, hagree =>
    let hhead := DefExpr.eval_congr primVal p.2 (fun s' z hu => hagree p s' z (Or.inl rfl) hu)
    let h₁ := negOverridden_congr ovr primVal p.1 negs₁ hn₁
    let h₂ := negOverridden_congr ovr primVal p.1 negs₂ hn₂
    let htail := evalPosList_congr ovr primVal negs₁ negs₂ hn₁ hn₂ rest
      (fun d s' z hin hu => hagree d s' z (Or.inr hin) hu)
    ⟨fun h => match h with
        | Or.inl a => Or.inl ⟨hhead.mp a.1, h₁.mp a.2.1, h₂.mp a.2.2⟩
        | Or.inr b => Or.inr (htail.mp b),
     fun h => match h with
        | Or.inl a => Or.inl ⟨hhead.mpr a.1, h₁.mpr a.2.1, h₂.mpr a.2.2⟩
        | Or.inr b => Or.inr (htail.mpr b)⟩

theorem closure_iff_congr {A₁ A₂ D₁ D₂ E₁ E₂ P₁ P₂ Q₁ Q₂ : Prop}
    (hA : A₁ ↔ A₂) (hD : D₁ ↔ D₂) (hE : E₁ ↔ E₂) (hP : P₁ ↔ P₂) (hQ : Q₁ ↔ Q₂) :
    ((A₁ ∧ ¬ (D₁ ∨ E₁)) ∨ P₁ ∨ Q₁) ↔ ((A₂ ∧ ¬ (D₂ ∨ E₂)) ∨ P₂ ∨ Q₂) := by
  constructor
  · intro h
    cases h with
    | inl hb =>
      exact Or.inl ⟨hA.mp hb.1, fun hde =>
        hb.2 (hde.elim (fun hd => Or.inl (hD.mpr hd)) (fun he => Or.inr (hE.mpr he)))⟩
    | inr hpq =>
      cases hpq with
      | inl hp => exact Or.inr (Or.inl (hP.mp hp))
      | inr hq => exact Or.inr (Or.inr (hQ.mp hq))
  · intro h
    cases h with
    | inl hb =>
      exact Or.inl ⟨hA.mpr hb.1, fun hde =>
        hb.2 (hde.elim (fun hd => Or.inl (hD.mp hd)) (fun he => Or.inr (hE.mp he)))⟩
    | inr hpq =>
      cases hpq with
      | inl hp => exact Or.inr (Or.inl (hP.mpr hp))
      | inr hq => exact Or.inr (Or.inr (hQ.mpr hq))

end Lists

section Closure

variable {S TermId PrimId : Type} {σ : Type u} [DecidableEq S] [DecidableEq TermId]

def matchingClauses (corpus : DefCorpus S TermId PrimId σ)
    (s : S) (x : TermId) (α : Qualifier) : List (ClauseRef S TermId PrimId σ) :=
  corpus.filterMap fun c =>
    if c.scope = s ∧ c.term = x ∧ c.qualifier = α then some (c.id, c.body) else none

def hasMeans (corpus : DefCorpus S TermId PrimId σ) (s : S) (x : TermId) : Bool :=
  match matchingClauses corpus s x .means with
  | []     => false
  | _ :: _ => true

def effectiveBase
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    (d r : S) (x : TermId) (e : σ) : Prop :=
  match hasMeans corpus d x with
  | true  => evalDisjList primVal (diag I) r e (matchingClauses corpus d x .means)
  | false =>
    match H.parent d with
    | some p => I x p r e
    | none   => x0 x e

def closureRHS
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    (d r : S) (x : TermId) (e : σ) : Prop :=
  (effectiveBase H corpus primVal x0 I d r x e ∧
    ¬ (evalDisjList primVal (diag I) r e (matchingClauses corpus d x .excludes) ∨
       evalDisjList primVal (diag I) r e (matchingClauses corpus d x .deemsNeg))) ∨
  evalPosList ovr primVal (diag I) r e
    (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
    (matchingClauses corpus d x .includes) ∨
  evalPosList ovr primVal (diag I) r e
    (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
    (matchingClauses corpus d x .deemsPos)

def SatisfiesClosure
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop) : Prop :=
  ∀ (x : TermId) (d r : S) (e : σ),
    I x d r e ↔ closureRHS H corpus ovr primVal x0 I d r x e

def DefDepEdge
    (H      : ScopeHierarchy S)
    (corpus : DefCorpus S TermId PrimId σ)
    (u w    : S × S × TermId) : Prop :=
  (∃ α : Qualifier, ∃ c : ClauseRef S TermId PrimId σ,
      InList c (matchingClauses corpus u.1 u.2.2 α) ∧
      DefExpr.UsesTermAt u.2.1 w.1 w.2.2 c.2 ∧
      w.2.1 = w.1) ∨
  (hasMeans corpus u.1 u.2.2 = false ∧ H.parent u.1 = some w.1 ∧
    w.2.1 = u.2.1 ∧ w.2.2 = u.2.2)

theorem effectiveBase_congr
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {I₁ I₂ : TermId → S → S → σ → Prop}
    {d r : S} {x : TermId} {e : σ}
    (hdep : ∀ d' r' z, DefDepEdge H corpus (d, r, x) (d', r', z) →
      (I₁ z d' r' e ↔ I₂ z d' r' e)) :
    effectiveBase H corpus primVal x0 I₁ d r x e ↔
    effectiveBase H corpus primVal x0 I₂ d r x e := by
  unfold effectiveBase
  cases hm : hasMeans corpus d x with
  | true =>
    exact evalDisjList_congr primVal (matchingClauses corpus d x .means)
      (fun c s' z hin hu => hdep s' s' z (Or.inl ⟨.means, c, hin, hu, rfl⟩))
  | false =>
    cases hp : H.parent d with
    | some p => exact hdep p r x (Or.inr ⟨hm, hp, rfl, rfl⟩)
    | none   => exact ⟨id, id⟩

theorem closureRHS_congr
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {I₁ I₂ : TermId → S → S → σ → Prop}
    {d r : S} {x : TermId} {e : σ}
    (hdep : ∀ d' r' z, DefDepEdge H corpus (d, r, x) (d', r', z) →
      (I₁ z d' r' e ↔ I₂ z d' r' e)) :
    closureRHS H corpus ovr primVal x0 I₁ d r x e ↔
    closureRHS H corpus ovr primVal x0 I₂ d r x e :=
  have hq : ∀ (α : Qualifier) (c : ClauseRef S TermId PrimId σ) (s' : S) (z : TermId),
      InList c (matchingClauses corpus d x α) → DefExpr.UsesTermAt r s' z c.2 →
      (diag I₁ z s' e ↔ diag I₂ z s' e) :=
    fun α c s' z hin hu => hdep s' s' z (Or.inl ⟨α, c, hin, hu, rfl⟩)
  closure_iff_congr
    (effectiveBase_congr H corpus primVal x0 hdep)
    (evalDisjList_congr primVal (matchingClauses corpus d x .excludes) (hq .excludes))
    (evalDisjList_congr primVal (matchingClauses corpus d x .deemsNeg) (hq .deemsNeg))
    (evalPosList_congr ovr primVal
      (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
      (hq .excludes) (hq .deemsNeg) (matchingClauses corpus d x .includes) (hq .includes))
    (evalPosList_congr ovr primVal
      (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
      (hq .excludes) (hq .deemsNeg) (matchingClauses corpus d x .deemsPos) (hq .deemsPos))

def approxInterp
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop) :
    Nat → TermId → S → S → σ → Prop
  | 0,     x, _, _, e => x0 x e
  | k + 1, x, d, r, e =>
    closureRHS H corpus ovr primVal x0 (approxInterp H corpus ovr primVal x0 k) d r x e

theorem approxInterp_stabilize
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {ρ       : S × S × TermId → Nat}
    (hρ      : ∀ u w, DefDepEdge H corpus u w → ρ w < ρ u) :
    ∀ (k₁ k₂ : Nat) (d r : S) (x : TermId) (e : σ),
      ρ (d, r, x) < k₁ → ρ (d, r, x) < k₂ →
      (approxInterp H corpus ovr primVal x0 k₁ x d r e ↔
       approxInterp H corpus ovr primVal x0 k₂ x d r e)
  | 0, _, _, _, _, _, h1, _ => False.elim (Nat.not_lt_zero _ h1)
  | _ + 1, 0, _, _, _, _, _, h2 => False.elim (Nat.not_lt_zero _ h2)
  | m₁ + 1, m₂ + 1, d, r, x, e, h1, h2 =>
    closureRHS_congr H corpus ovr primVal x0 (fun d' r' z hd =>
      let hlt := hρ (d, r, x) (d', r', z) hd
      let hm₁ : ρ (d', r', z) < m₁ := Nat.le_trans hlt (Nat.le_of_succ_le_succ h1)
      let hm₂ : ρ (d', r', z) < m₂ := Nat.le_trans hlt (Nat.le_of_succ_le_succ h2)
      approxInterp_stabilize H corpus ovr primVal x0 hρ m₁ m₂ d' r' z e hm₁ hm₂)

def canonicalInterp
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (ρ       : S × S × TermId → Nat) :
    TermId → S → S → σ → Prop :=
  fun x d r e => approxInterp H corpus ovr primVal x0 (ρ (d, r, x) + 1) x d r e

theorem canonicalInterp_satisfiesClosure
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {ρ       : S × S × TermId → Nat}
    (hρ      : ∀ u w, DefDepEdge H corpus u w → ρ w < ρ u) :
    SatisfiesClosure H corpus ovr primVal x0 (canonicalInterp H corpus ovr primVal x0 ρ) := by
  intro x d r e
  exact closureRHS_congr H corpus ovr primVal x0 (fun d' r' z hd =>
    approxInterp_stabilize H corpus ovr primVal x0 hρ
      (ρ (d, r, x)) (ρ (d', r', z) + 1) d' r' z e (hρ (d, r, x) (d', r', z) hd) Nat.le.refl)

theorem closure_unique_aux
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {ρ       : S × S × TermId → Nat}
    (hρ      : ∀ u w, DefDepEdge H corpus u w → ρ w < ρ u)
    {I₁ I₂ : TermId → S → S → σ → Prop}
    (hcl₁    : SatisfiesClosure H corpus ovr primVal x0 I₁)
    (hcl₂    : SatisfiesClosure H corpus ovr primVal x0 I₂) :
    ∀ (bound : Nat) (d r : S) (x : TermId) (e : σ),
      ρ (d, r, x) < bound → (I₁ x d r e ↔ I₂ x d r e)
  | 0, _, _, _, _, hlt => False.elim (Nat.not_lt_zero _ hlt)
  | k + 1, d, r, x, e, hlt =>
    let hrhs := closureRHS_congr H corpus ovr primVal x0 (fun d' r' z hd =>
      let hk : ρ (d', r', z) < k :=
        Nat.le_trans (hρ (d, r, x) (d', r', z) hd) (Nat.le_of_succ_le_succ hlt)
      closure_unique_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂ k d' r' z e hk)
    let h1 := hcl₁ x d r e
    let h2 := hcl₂ x d r e
    ⟨fun ha => h2.mpr (hrhs.mp (h1.mp ha)), fun hb => h1.mpr (hrhs.mpr (h2.mp hb))⟩

theorem stratified_extension_unique
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (hdag    : IsRankedDAG (DefDepEdge H corpus))
    {I₁ I₂ : TermId → S → S → σ → Prop}
    (hcl₁    : SatisfiesClosure H corpus ovr primVal x0 I₁)
    (hcl₂    : SatisfiesClosure H corpus ovr primVal x0 I₂) :
    ∀ (x : TermId) (d r : S) (e : σ), I₁ x d r e ↔ I₂ x d r e := by
  intro x d r e
  cases hdag with
  | intro ρ hρ =>
    exact closure_unique_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂
      (ρ (d, r, x) + 1) d r x e Nat.le.refl

theorem unique_stratified_model_extension
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (hdag    : IsRankedDAG (DefDepEdge H corpus)) :
    ∃ I : TermId → S → S → σ → Prop,
      SatisfiesClosure H corpus ovr primVal x0 I ∧
      ∀ I' : TermId → S → S → σ → Prop,
        SatisfiesClosure H corpus ovr primVal x0 I' →
        ∀ x d r e, I' x d r e ↔ I x d r e := by
  cases hdag with
  | intro ρ hρ =>
    refine ⟨canonicalInterp H corpus ovr primVal x0 ρ,
            canonicalInterp_satisfiesClosure H corpus ovr primVal x0 hρ, ?_⟩
    intro I' hcl' x d r e
    exact stratified_extension_unique H corpus ovr primVal x0 ⟨ρ, hρ⟩
      hcl' (canonicalInterp_satisfiesClosure H corpus ovr primVal x0 hρ) x d r e

theorem deemsPos_fidelity
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    (hcl     : SatisfiesClosure H corpus ovr primVal x0 I)
    (s : S) (x : TermId)
    (c : ClauseRef S TermId PrimId σ)
    (hin : InList c (matchingClauses corpus s x .deemsPos))
    (e : σ)
    (hfire : DefExpr.eval primVal (diag I) s e c.2)
    (h₁ : negOverridden ovr primVal (diag I) s e c.1 (matchingClauses corpus s x .excludes))
    (h₂ : negOverridden ovr primVal (diag I) s e c.1 (matchingClauses corpus s x .deemsNeg)) :
    diag I x s e :=
  (hcl x s s e).mpr (Or.inr (Or.inr
    (inList_evalPosList ovr primVal (diag I) s e
      (matchingClauses corpus s x .excludes) (matchingClauses corpus s x .deemsNeg)
      c (matchingClauses corpus s x .deemsPos) hin hfire h₁ h₂)))

theorem excludes_fidelity
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    (hcl     : SatisfiesClosure H corpus ovr primVal x0 I)
    (s : S) (x : TermId)
    (n : ClauseRef S TermId PrimId σ)
    (hin : InList n (matchingClauses corpus s x .excludes))
    (hno : ∀ i, ¬ ovr i n.1)
    (e : σ)
    (hfire : DefExpr.eval primVal (diag I) s e n.2) :
    ¬ diag I x s e := by
  intro hx
  have hexc := inList_evalDisjList primVal (diag I) s e n
    (matchingClauses corpus s x .excludes) hin hfire
  cases (hcl x s s e).mp hx with
  | inl hb => exact hb.2 (Or.inl hexc)
  | inr hp =>
    cases hp with
    | inl hi =>
      cases evalPosList_overrider ovr primVal (diag I) s e
        (matchingClauses corpus s x .excludes) (matchingClauses corpus s x .deemsNeg)
        (matchingClauses corpus s x .includes) hi with
      | intro i hov =>
        exact hno i (negOverridden_mem ovr primVal (diag I) s e i n
          (matchingClauses corpus s x .excludes) hin hov.1 hfire)
    | inr hd =>
      cases evalPosList_overrider ovr primVal (diag I) s e
        (matchingClauses corpus s x .excludes) (matchingClauses corpus s x .deemsNeg)
        (matchingClauses corpus s x .deemsPos) hd with
      | intro i hov =>
        exact hno i (negOverridden_mem ovr primVal (diag I) s e i n
          (matchingClauses corpus s x .excludes) hin hov.1 hfire)

end Closure

def noOverride : Nat → Nat → Prop := fun _ _ => False

section NoOverride

variable {S TermId PrimId : Type} {σ : Type u}

theorem negOverridden_noOverride_iff
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (i : Nat) :
    (ns : List (ClauseRef S TermId PrimId σ)) →
    (negOverridden noOverride primVal interp s e i ns ↔ ¬ evalDisjList primVal interp s e ns)
  | [] => ⟨fun _ h => h, fun _ => trivial⟩
  | _ :: rest =>
    let ih := negOverridden_noOverride_iff primVal interp s e i rest
    ⟨fun h hd => match hd with
        | Or.inl a => h.1 a
        | Or.inr b => ih.mp h.2 b,
     fun h => ⟨fun a => h (Or.inl a), ih.mpr (fun b => h (Or.inr b))⟩⟩

theorem evalPosList_noOverride_iff
    (primVal : PrimId → σ → Prop) (interp : TermId → S → σ → Prop)
    (s : S) (e : σ) (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ)) :
    (ps : List (ClauseRef S TermId PrimId σ)) →
    (evalPosList noOverride primVal interp s e negs₁ negs₂ ps ↔
      evalDisjList primVal interp s e ps ∧
      ¬ (evalDisjList primVal interp s e negs₁ ∨ evalDisjList primVal interp s e negs₂))
  | [] => ⟨fun h => False.elim h, fun h => h.1⟩
  | p :: rest =>
    let ih := evalPosList_noOverride_iff primVal interp s e negs₁ negs₂ rest
    let h₁ := negOverridden_noOverride_iff primVal interp s e p.1 negs₁
    let h₂ := negOverridden_noOverride_iff primVal interp s e p.1 negs₂
    ⟨fun h => match h with
        | Or.inl a => ⟨Or.inl a.1, fun hn => match hn with
            | Or.inl y => h₁.mp a.2.1 y
            | Or.inr y => h₂.mp a.2.2 y⟩
        | Or.inr b => ⟨Or.inr (ih.mp b).1, (ih.mp b).2⟩,
     fun h => match h.1 with
        | Or.inl a =>
          Or.inl ⟨a, h₁.mpr (fun y => h.2 (Or.inl y)), h₂.mpr (fun y => h.2 (Or.inr y))⟩
        | Or.inr b => Or.inr (ih.mpr ⟨b, h.2⟩)⟩

theorem closureRHS_noOverride_iff
    [DecidableEq S] [DecidableEq TermId]
    (H : ScopeHierarchy S) (corpus : DefCorpus S TermId PrimId σ)
    (primVal : PrimId → σ → Prop) (x0 : TermId → σ → Prop)
    (I : TermId → S → S → σ → Prop) (d r : S) (x : TermId) (e : σ) :
    closureRHS H corpus noOverride primVal x0 I d r x e ↔
      ((effectiveBase H corpus primVal x0 I d r x e ∨
        evalDisjList primVal (diag I) r e (matchingClauses corpus d x .includes) ∨
        evalDisjList primVal (diag I) r e (matchingClauses corpus d x .deemsPos)) ∧
       ¬ (evalDisjList primVal (diag I) r e (matchingClauses corpus d x .excludes) ∨
          evalDisjList primVal (diag I) r e (matchingClauses corpus d x .deemsNeg))) := by
  have hi := evalPosList_noOverride_iff primVal (diag I) r e
    (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
    (matchingClauses corpus d x .includes)
  have hd := evalPosList_noOverride_iff primVal (diag I) r e
    (matchingClauses corpus d x .excludes) (matchingClauses corpus d x .deemsNeg)
    (matchingClauses corpus d x .deemsPos)
  constructor
  · intro h
    cases h with
    | inl hb => exact ⟨Or.inl hb.1, hb.2⟩
    | inr h2 =>
      cases h2 with
      | inl hp => exact ⟨Or.inr (Or.inl (hi.mp hp).1), (hi.mp hp).2⟩
      | inr hq => exact ⟨Or.inr (Or.inr (hd.mp hq).1), (hd.mp hq).2⟩
  · intro h
    cases h.1 with
    | inl hb => exact Or.inl ⟨hb, h.2⟩
    | inr h2 =>
      cases h2 with
      | inl hp => exact Or.inr (Or.inl (hi.mpr ⟨hp, h.2⟩))
      | inr hq => exact Or.inr (Or.inr (hd.mpr ⟨hq, h.2⟩))

end NoOverride

theorem no_uses_in_prim {S TermId PrimId : Type} {σ : Type u}
    {s sw : S} {z : TermId} {i : Nat} {p : PrimId} :
    ∀ {c : ClauseRef S TermId PrimId σ},
      InList c [(i, DefExpr.prim p)] → DefExpr.UsesTermAt s sw z c.2 → False
  | _, Or.inl rfl, hu   => hu
  | _, Or.inr hnil, _   => hnil

end AusLaw.Theory
