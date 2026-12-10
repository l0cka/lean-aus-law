import AusLaw.Theory.StatutoryVerification

namespace AusLaw.Theory

universe u

def DefExpr.bindLexical {S TermId PrimId : Type} {σ : Type u} (d : S) :
    DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ
  | .top                => .top
  | .bot                => .bot
  | .prim p             => .prim p
  | .termRef z none     => .termRef z (some d)
  | .termRef z (some s) => .termRef z (some s)
  | .custom P           => .custom P
  | .neg φ              => .neg (DefExpr.bindLexical d φ)
  | .conj φ ψ           => .conj (DefExpr.bindLexical d φ) (DefExpr.bindLexical d ψ)
  | .disj φ ψ           => .disj (DefExpr.bindLexical d φ) (DefExpr.bindLexical d ψ)

def DefExpr.HasRef {S TermId PrimId : Type} {σ : Type u} (z : TermId) (o : Option S) :
    DefExpr S TermId PrimId σ → Prop
  | .top           => False
  | .bot           => False
  | .prim _        => False
  | .termRef z₀ o₀ => z = z₀ ∧ o = o₀
  | .custom _      => False
  | .neg φ         => DefExpr.HasRef z o φ
  | .conj φ ψ      => DefExpr.HasRef z o φ ∨ DefExpr.HasRef z o ψ
  | .disj φ ψ      => DefExpr.HasRef z o φ ∨ DefExpr.HasRef z o ψ

theorem DefExpr.usesTermAt_of_hasRef_none {S TermId PrimId : Type} {σ : Type u}
    {r : S} {z : TermId} :
    (φ : DefExpr S TermId PrimId σ) → DefExpr.HasRef z none φ → DefExpr.UsesTermAt r r z φ
  | .top, h => False.elim h
  | .bot, h => False.elim h
  | .prim _, h => False.elim h
  | .termRef _ none, h => ⟨rfl, h.1⟩
  | .termRef _ (some _), h => Option.noConfusion h.2
  | .custom _, h => False.elim h
  | .neg φ, h => DefExpr.usesTermAt_of_hasRef_none φ h
  | .conj φ ψ, h =>
    h.elim (fun a => Or.inl (DefExpr.usesTermAt_of_hasRef_none φ a))
      (fun b => Or.inr (DefExpr.usesTermAt_of_hasRef_none ψ b))
  | .disj φ ψ, h =>
    h.elim (fun a => Or.inl (DefExpr.usesTermAt_of_hasRef_none φ a))
      (fun b => Or.inr (DefExpr.usesTermAt_of_hasRef_none ψ b))

theorem DefExpr.usesTermAt_of_hasRef_some {S TermId PrimId : Type} {σ : Type u}
    {r s₀ : S} {z : TermId} :
    (φ : DefExpr S TermId PrimId σ) → DefExpr.HasRef z (some s₀) φ →
    DefExpr.UsesTermAt r s₀ z φ
  | .top, h => False.elim h
  | .bot, h => False.elim h
  | .prim _, h => False.elim h
  | .termRef _ none, h => Option.noConfusion h.2
  | .termRef _ (some _), h => ⟨Option.some.inj h.2, h.1⟩
  | .custom _, h => False.elim h
  | .neg φ, h => DefExpr.usesTermAt_of_hasRef_some φ h
  | .conj φ ψ, h =>
    h.elim (fun a => Or.inl (DefExpr.usesTermAt_of_hasRef_some φ a))
      (fun b => Or.inr (DefExpr.usesTermAt_of_hasRef_some ψ b))
  | .disj φ ψ, h =>
    h.elim (fun a => Or.inl (DefExpr.usesTermAt_of_hasRef_some φ a))
      (fun b => Or.inr (DefExpr.usesTermAt_of_hasRef_some ψ b))

theorem DefExpr.eval_bindLexical {S TermId PrimId : Type} {σ : Type u}
    (primVal : PrimId → σ → Prop)
    {i₁ i₂ : TermId → S → σ → Prop} {r t s : S} {e : σ} :
    (φ : DefExpr S TermId PrimId σ) →
    (∀ z, DefExpr.HasRef z none φ → (i₁ z r e ↔ i₂ z s e)) →
    (∀ z s₀, DefExpr.HasRef z (some s₀) φ → (i₁ z s₀ e ↔ i₂ z s₀ e)) →
    (DefExpr.eval primVal i₁ r e φ ↔ DefExpr.eval primVal i₂ t e (DefExpr.bindLexical s φ))
  | .top, _, _ => ⟨id, id⟩
  | .bot, _, _ => ⟨id, id⟩
  | .prim _, _, _ => ⟨id, id⟩
  | .termRef z₀ none, hu, _ => hu z₀ ⟨rfl, rfl⟩
  | .termRef z₀ (some s₀), _, hs => hs z₀ s₀ ⟨rfl, rfl⟩
  | .custom _, _, _ => ⟨id, id⟩
  | .neg ψ, hu, hs =>
    let hψ := DefExpr.eval_bindLexical primVal ψ hu hs
    ⟨fun hn h2 => hn (hψ.mpr h2), fun hn h1 => hn (hψ.mp h1)⟩
  | .conj ψ₁ ψ₂, hu, hs =>
    let h1 := DefExpr.eval_bindLexical primVal ψ₁
      (fun z h => hu z (Or.inl h)) (fun z s₀ h => hs z s₀ (Or.inl h))
    let h2 := DefExpr.eval_bindLexical primVal ψ₂
      (fun z h => hu z (Or.inr h)) (fun z s₀ h => hs z s₀ (Or.inr h))
    ⟨fun ⟨a, b⟩ => ⟨h1.mp a, h2.mp b⟩, fun ⟨a, b⟩ => ⟨h1.mpr a, h2.mpr b⟩⟩
  | .disj ψ₁ ψ₂, hu, hs =>
    let h1 := DefExpr.eval_bindLexical primVal ψ₁
      (fun z h => hu z (Or.inl h)) (fun z s₀ h => hs z s₀ (Or.inl h))
    let h2 := DefExpr.eval_bindLexical primVal ψ₂
      (fun z h => hu z (Or.inr h)) (fun z s₀ h => hs z s₀ (Or.inr h))
    ⟨fun h => match h with | Or.inl a => Or.inl (h1.mp a) | Or.inr b => Or.inr (h2.mp b),
     fun h => match h with | Or.inl a => Or.inl (h1.mpr a) | Or.inr b => Or.inr (h2.mpr b)⟩

section MappedLists

variable {S TermId PrimId : Type} {σ : Type u}

theorem evalDisjList_map (primVal : PrimId → σ → Prop)
    {i₁ i₂ : TermId → S → σ → Prop} {r t : S} {e : σ}
    (g : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ) :
    (cs : List (ClauseRef S TermId PrimId σ)) →
    (∀ c, InList c cs →
      (DefExpr.eval primVal i₁ r e c.2 ↔ DefExpr.eval primVal i₂ t e (g c.2))) →
    (evalDisjList primVal i₁ r e cs ↔
     evalDisjList primVal i₂ t e (cs.map (fun c => (c.1, g c.2))))
  | [], _ => ⟨id, id⟩
  | c :: rest, hagree =>
    let hhead := hagree c (Or.inl rfl)
    let htail := evalDisjList_map primVal g rest (fun d hin => hagree d (Or.inr hin))
    ⟨fun h => match h with | Or.inl a => Or.inl (hhead.mp a) | Or.inr b => Or.inr (htail.mp b),
     fun h => match h with | Or.inl a => Or.inl (hhead.mpr a) | Or.inr b => Or.inr (htail.mpr b)⟩

theorem negOverridden_map (ovr : Nat → Nat → Prop) (primVal : PrimId → σ → Prop)
    {i₁ i₂ : TermId → S → σ → Prop} {r t : S} {e : σ}
    (g : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ) (i : Nat) :
    (ns : List (ClauseRef S TermId PrimId σ)) →
    (∀ c, InList c ns →
      (DefExpr.eval primVal i₁ r e c.2 ↔ DefExpr.eval primVal i₂ t e (g c.2))) →
    (negOverridden ovr primVal i₁ r e i ns ↔
     negOverridden ovr primVal i₂ t e i (ns.map (fun c => (c.1, g c.2))))
  | [], _ => ⟨id, id⟩
  | n :: rest, hagree =>
    let hhead := hagree n (Or.inl rfl)
    let htail := negOverridden_map ovr primVal g i rest (fun d hin => hagree d (Or.inr hin))
    ⟨fun h => ⟨fun hev => h.1 (hhead.mpr hev), htail.mp h.2⟩,
     fun h => ⟨fun hev => h.1 (hhead.mp hev), htail.mpr h.2⟩⟩

theorem evalPosList_map (ovr : Nat → Nat → Prop) (primVal : PrimId → σ → Prop)
    {i₁ i₂ : TermId → S → σ → Prop} {r t : S} {e : σ}
    (g : DefExpr S TermId PrimId σ → DefExpr S TermId PrimId σ)
    (negs₁ negs₂ : List (ClauseRef S TermId PrimId σ))
    (hn₁ : ∀ c, InList c negs₁ →
      (DefExpr.eval primVal i₁ r e c.2 ↔ DefExpr.eval primVal i₂ t e (g c.2)))
    (hn₂ : ∀ c, InList c negs₂ →
      (DefExpr.eval primVal i₁ r e c.2 ↔ DefExpr.eval primVal i₂ t e (g c.2))) :
    (ps : List (ClauseRef S TermId PrimId σ)) →
    (∀ c, InList c ps →
      (DefExpr.eval primVal i₁ r e c.2 ↔ DefExpr.eval primVal i₂ t e (g c.2))) →
    (evalPosList ovr primVal i₁ r e negs₁ negs₂ ps ↔
     evalPosList ovr primVal i₂ t e
       (negs₁.map (fun c => (c.1, g c.2))) (negs₂.map (fun c => (c.1, g c.2)))
       (ps.map (fun c => (c.1, g c.2))))
  | [], _ => ⟨id, id⟩
  | p :: rest, hagree =>
    let hhead := hagree p (Or.inl rfl)
    let h₁ := negOverridden_map ovr primVal g p.1 negs₁ hn₁
    let h₂ := negOverridden_map ovr primVal g p.1 negs₂ hn₂
    let htail := evalPosList_map ovr primVal g negs₁ negs₂ hn₁ hn₂ rest
      (fun d hin => hagree d (Or.inr hin))
    ⟨fun h => match h with
        | Or.inl a => Or.inl ⟨hhead.mp a.1, h₁.mp a.2.1, h₂.mp a.2.2⟩
        | Or.inr b => Or.inr (htail.mp b),
     fun h => match h with
        | Or.inl a => Or.inl ⟨hhead.mpr a.1, h₁.mpr a.2.1, h₂.mpr a.2.2⟩
        | Or.inr b => Or.inr (htail.mpr b)⟩

end MappedLists

theorem filterMap_cons_of_some {α β : Type _} {f : α → Option β} {a : α} {l : List α} {b : β}
    (h : f a = some b) : List.filterMap f (a :: l) = b :: List.filterMap f l := by
  have key : ∀ o : Option β, o = some b →
      (match o with
        | none => List.filterMap f l
        | some b' => b' :: List.filterMap f l) = b :: List.filterMap f l := by
    intro o ho
    subst ho
    rfl
  exact key (f a) h

theorem filterMap_cons_of_none {α β : Type _} {f : α → Option β} {a : α} {l : List α}
    (h : f a = none) : List.filterMap f (a :: l) = List.filterMap f l := by
  have key : ∀ o : Option β, o = none →
      (match o with
        | none => List.filterMap f l
        | some b' => b' :: List.filterMap f l) = List.filterMap f l := by
    intro o ho
    subst ho
    rfl
  exact key (f a) h

section Binding

variable {S TermId PrimId : Type} {σ : Type u} [DecidableEq S] [DecidableEq TermId]

def lexicalClause (c : DefClause S TermId PrimId σ) : DefClause S TermId PrimId σ :=
  { c with body := DefExpr.bindLexical c.scope c.body }

def lexicalCorpus (corpus : DefCorpus S TermId PrimId σ) : DefCorpus S TermId PrimId σ :=
  corpus.map lexicalClause

theorem matchingClauses_cons_pos
    {c : DefClause S TermId PrimId σ} {cs : DefCorpus S TermId PrimId σ}
    {s : S} {x : TermId} {α : Qualifier}
    (h : c.scope = s ∧ c.term = x ∧ c.qualifier = α) :
    matchingClauses (c :: cs) s x α = (c.id, c.body) :: matchingClauses cs s x α := by
  unfold matchingClauses
  exact filterMap_cons_of_some (if_pos h)

theorem matchingClauses_cons_neg
    {c : DefClause S TermId PrimId σ} {cs : DefCorpus S TermId PrimId σ}
    {s : S} {x : TermId} {α : Qualifier}
    (h : ¬ (c.scope = s ∧ c.term = x ∧ c.qualifier = α)) :
    matchingClauses (c :: cs) s x α = matchingClauses cs s x α := by
  unfold matchingClauses
  exact filterMap_cons_of_none (if_neg h)

theorem matchingClauses_lexical (s : S) (x : TermId) (α : Qualifier) :
    (corpus : DefCorpus S TermId PrimId σ) →
    matchingClauses (lexicalCorpus corpus) s x α =
      (matchingClauses corpus s x α).map (fun c => (c.1, DefExpr.bindLexical s c.2))
  | [] => rfl
  | c :: cs => by
    have ih := matchingClauses_lexical s x α cs
    by_cases h : c.scope = s ∧ c.term = x ∧ c.qualifier = α
    · have h2 : matchingClauses (lexicalCorpus (c :: cs)) s x α =
          (c.id, DefExpr.bindLexical c.scope c.body) ::
            matchingClauses (lexicalCorpus cs) s x α :=
        matchingClauses_cons_pos (c := lexicalClause c) (cs := lexicalCorpus cs) h
      have h1 : matchingClauses (c :: cs) s x α = (c.id, c.body) :: matchingClauses cs s x α :=
        matchingClauses_cons_pos h
      have hs : c.scope = s := h.1
      rewrite [h2, h1, ih, hs]
      rfl
    · have h2 : matchingClauses (lexicalCorpus (c :: cs)) s x α =
          matchingClauses (lexicalCorpus cs) s x α :=
        matchingClauses_cons_neg (c := lexicalClause c) (cs := lexicalCorpus cs) h
      have h1 : matchingClauses (c :: cs) s x α = matchingClauses cs s x α :=
        matchingClauses_cons_neg h
      rewrite [h2, h1, ih]
      rfl

theorem hasMeans_lexical (s : S) (x : TermId) (corpus : DefCorpus S TermId PrimId σ) :
    hasMeans (lexicalCorpus corpus) s x = hasMeans corpus s x := by
  unfold hasMeans
  rewrite [matchingClauses_lexical s x .means corpus]
  cases matchingClauses corpus s x .means with
  | nil => rfl
  | cons _ _ => rfl

inductive Inherits (H : ScopeHierarchy S) (corpus : DefCorpus S TermId PrimId σ)
    (x : TermId) (r : S) : S → Prop where
  | self : Inherits H corpus x r r
  | up {s p : S} : Inherits H corpus x r s → hasMeans corpus s x = false →
      H.parent s = some p → Inherits H corpus x r p

abbrev StrictInherits (H : ScopeHierarchy S) (corpus : DefCorpus S TermId PrimId σ)
    (x : TermId) (t d : S) : Prop :=
  ∃ c : S, Inherits H corpus x t c ∧ hasMeans corpus c x = false ∧ H.parent c = some d

abbrev HasClause (corpus : DefCorpus S TermId PrimId σ) (t : S) (z : TermId) : Prop :=
  ∃ α : Qualifier, ∃ c : ClauseRef S TermId PrimId σ, InList c (matchingClauses corpus t z α)

abbrev BindingHazard (H : ScopeHierarchy S) (corpus : DefCorpus S TermId PrimId σ)
    (d t : S) (x z : TermId) : Prop :=
  StrictInherits H corpus x t d ∧
  (∃ α : Qualifier, ∃ c : ClauseRef S TermId PrimId σ,
    InList c (matchingClauses corpus d x α) ∧ DefExpr.HasRef z none c.2) ∧
  HasClause corpus t z

theorem matchingClauses_nil_of_no_clause
    {corpus : DefCorpus S TermId PrimId σ} {t : S} {z : TermId}
    (hnc : ¬ HasClause corpus t z) (α : Qualifier) :
    matchingClauses corpus t z α = [] := by
  cases hl : matchingClauses corpus t z α with
  | nil => rfl
  | cons a l =>
    have hin : InList a (matchingClauses corpus t z α) := by
      rewrite [hl]
      exact Or.inl rfl
    exact False.elim (hnc (Exists.intro α (Exists.intro a hin)))

theorem hasMeans_false_of_no_clause
    {corpus : DefCorpus S TermId PrimId σ} {t : S} {z : TermId}
    (hnc : ¬ HasClause corpus t z) : hasMeans corpus t z = false := by
  unfold hasMeans
  rewrite [matchingClauses_nil_of_no_clause hnc .means]
  rfl

theorem closureRHS_of_no_clause
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    {d r : S} {z : TermId} {e : σ}
    (hnc : ¬ HasClause corpus d z) :
    closureRHS H corpus ovr primVal x0 I d r z e ↔
    effectiveBase H corpus primVal x0 I d r z e := by
  unfold closureRHS
  rewrite [matchingClauses_nil_of_no_clause hnc .excludes,
    matchingClauses_nil_of_no_clause hnc .deemsNeg,
    matchingClauses_nil_of_no_clause hnc .includes,
    matchingClauses_nil_of_no_clause hnc .deemsPos]
  exact ⟨fun h => h.elim (fun hb => hb.1) (fun hp => hp.elim False.elim False.elim),
         fun hb => Or.inl ⟨hb, fun hde => hde.elim id id⟩⟩

theorem effectiveBase_of_parent
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (I       : TermId → S → S → σ → Prop)
    {d p r : S} {x : TermId} {e : σ}
    (hm : hasMeans corpus d x = false) (hp : H.parent d = some p) :
    effectiveBase H corpus primVal x0 I d r x e ↔ I x p r e := by
  unfold effectiveBase
  rewrite [hm, hp]
  exact ⟨id, id⟩

theorem effectiveBase_lexical
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {I₁ I₂ : TermId → S → S → σ → Prop}
    {s r t : S} {x : TermId} {e : σ}
    (hmeans : ∀ c, InList c (matchingClauses corpus s x .means) →
      (DefExpr.eval primVal (diag I₁) r e c.2 ↔
       DefExpr.eval primVal (diag I₂) t e (DefExpr.bindLexical s c.2)))
    (hpar : ∀ p, hasMeans corpus s x = false → H.parent s = some p →
      (I₁ x p r e ↔ I₂ x p t e)) :
    effectiveBase H corpus primVal x0 I₁ s r x e ↔
    effectiveBase H (lexicalCorpus corpus) primVal x0 I₂ s t x e := by
  unfold effectiveBase
  rewrite [hasMeans_lexical s x corpus, matchingClauses_lexical s x .means corpus]
  cases hm : hasMeans corpus s x with
  | true => exact evalDisjList_map primVal (DefExpr.bindLexical s) _ hmeans
  | false =>
    cases hp : H.parent s with
    | some p => exact hpar p hm hp
    | none => exact ⟨id, id⟩

theorem inherits_transfer
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {ρ       : S × S × TermId → Nat}
    (hρ      : ∀ u w, DefDepEdge H corpus u w → ρ w < ρ u)
    {I       : TermId → S → S → σ → Prop}
    (hcl     : SatisfiesClosure H corpus ovr primVal x0 I)
    (x z : TermId) (r : S) (e : σ) {s : S}
    (hinh : Inherits H corpus x r s) :
    (∀ t, Inherits H corpus x r t → StrictInherits H corpus x t s → ¬ HasClause corpus t z) →
    (I z r r e ↔ I z s r e) ∧ ρ (s, r, z) ≤ ρ (r, r, z) ∧ Inherits H corpus z r s := by
  induction hinh with
  | self =>
    intro _
    exact ⟨⟨id, id⟩, Nat.le_refl _, Inherits.self⟩
  | @up q p hprev hm hp ih =>
    intro hno
    have hbelow := ih (fun t ht hst => hno t ht
      (Exists.elim hst (fun c hc =>
        Exists.intro q ⟨Inherits.up hc.1 hc.2.1 hc.2.2, hm, hp⟩)))
    have hnc : ¬ HasClause corpus q z :=
      hno q hprev (Exists.intro q ⟨Inherits.self, hm, hp⟩)
    have hmz : hasMeans corpus q z = false := hasMeans_false_of_no_clause hnc
    have hstep : I z q r e ↔ I z p r e :=
      ((hcl z q r e).trans (closureRHS_of_no_clause H corpus ovr primVal x0 I hnc)).trans
        (effectiveBase_of_parent H corpus primVal x0 I hmz hp)
    have hrank : ρ (p, r, z) < ρ (q, r, z) :=
      hρ (q, r, z) (p, r, z) (Or.inr ⟨hmz, hp, rfl, rfl⟩)
    exact ⟨hbelow.1.trans hstep, Nat.le_trans (Nat.le_of_lt hrank) hbelow.2.1,
      Inherits.up hbelow.2.2 hmz hp⟩

theorem readings_agree_aux
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    {ρ       : S × S × TermId → Nat}
    (hρ      : ∀ u w, DefDepEdge H corpus u w → ρ w < ρ u)
    {I₁ I₂ : TermId → S → S → σ → Prop}
    (hcl₁    : SatisfiesClosure H corpus ovr primVal x0 I₁)
    (hcl₂    : SatisfiesClosure H (lexicalCorpus corpus) ovr primVal x0 I₂)
    (G       : S → Prop)
    (hhaz    : ∀ r, G r → ∀ d t x z, Inherits H corpus x r t →
      ¬ BindingHazard H corpus d t x z)
    (hscoped : ∀ r, G r → ∀ s x α (c : ClauseRef S TermId PrimId σ) z s₀,
      Inherits H corpus x r s → InList c (matchingClauses corpus s x α) →
      DefExpr.HasRef z (some s₀) c.2 → G s₀) :
    ∀ (bound : Nat) (s r t : S) (x : TermId) (e : σ),
      ρ (s, r, x) < bound → G r → Inherits H corpus x r s →
      (I₁ x s r e ↔ I₂ x s t e)
  | 0, _, _, _, _, _, hlt, _, _ => False.elim (Nat.not_lt_zero _ hlt)
  | k + 1, s, r, t, x, e, hlt, hg, hinh =>
    have hk : ∀ u, DefDepEdge H corpus (s, r, x) u → ρ u < k :=
      fun u hd => Nat.le_trans (hρ (s, r, x) u hd) (Nat.le_of_succ_le_succ hlt)
    have hclause : ∀ (α : Qualifier) (c : ClauseRef S TermId PrimId σ),
        InList c (matchingClauses corpus s x α) →
        (DefExpr.eval primVal (diag I₁) r e c.2 ↔
         DefExpr.eval primVal (diag I₂) t e (DefExpr.bindLexical s c.2)) :=
      fun α c hin => DefExpr.eval_bindLexical primVal c.2
        (fun z href =>
          have hdesc := inherits_transfer H corpus ovr primVal x0 hρ hcl₁ x z r e hinh
            (fun t' ht' hst hc => hhaz r hg s t' x z ht'
              ⟨hst, Exists.intro α (Exists.intro c ⟨hin, href⟩), hc⟩)
          have hedge : ρ (r, r, z) < k :=
            hk (r, r, z)
              (Or.inl ⟨α, c, hin, DefExpr.usesTermAt_of_hasRef_none c.2 href, rfl⟩)
          have ih : I₁ z s r e ↔ I₂ z s s e :=
            readings_agree_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂ G hhaz hscoped
              k s r s z e (Nat.lt_of_le_of_lt hdesc.2.1 hedge) hg hdesc.2.2
          ⟨fun h => ih.mp (hdesc.1.mp h), fun h => hdesc.1.mpr (ih.mpr h)⟩)
        (fun z s₀ href =>
          readings_agree_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂ G hhaz hscoped
            k s₀ s₀ s₀ z e
            (hk (s₀, s₀, z)
              (Or.inl ⟨α, c, hin, DefExpr.usesTermAt_of_hasRef_some c.2 href, rfl⟩))
            (hscoped r hg s x α c z s₀ hinh hin href) Inherits.self)
    have hA : effectiveBase H corpus primVal x0 I₁ s r x e ↔
        effectiveBase H (lexicalCorpus corpus) primVal x0 I₂ s t x e :=
      effectiveBase_lexical H corpus primVal x0 (hclause .means)
        (fun p hm hp =>
          readings_agree_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂ G hhaz hscoped
            k p r t x e (hk (p, r, x) (Or.inr ⟨hm, hp, rfl, rfl⟩)) hg
            (Inherits.up hinh hm hp))
    have hmid : closureRHS H corpus ovr primVal x0 I₁ s r x e ↔
        closureRHS H (lexicalCorpus corpus) ovr primVal x0 I₂ s t x e := by
      unfold closureRHS
      rewrite [matchingClauses_lexical s x .excludes corpus,
        matchingClauses_lexical s x .deemsNeg corpus,
        matchingClauses_lexical s x .includes corpus,
        matchingClauses_lexical s x .deemsPos corpus]
      exact closure_iff_congr hA
        (evalDisjList_map primVal (DefExpr.bindLexical s) _ (hclause .excludes))
        (evalDisjList_map primVal (DefExpr.bindLexical s) _ (hclause .deemsNeg))
        (evalPosList_map ovr primVal (DefExpr.bindLexical s) _ _
          (hclause .excludes) (hclause .deemsNeg) _ (hclause .includes))
        (evalPosList_map ovr primVal (DefExpr.bindLexical s) _ _
          (hclause .excludes) (hclause .deemsNeg) _ (hclause .deemsPos))
    ⟨fun h => (hcl₂ x s t e).mpr (hmid.mp ((hcl₁ x s r e).mp h)),
     fun h => (hcl₁ x s r e).mpr (hmid.mpr ((hcl₂ x s t e).mp h))⟩

theorem readings_agree_where_hazard_free
    (H       : ScopeHierarchy S)
    (corpus  : DefCorpus S TermId PrimId σ)
    (ovr     : Nat → Nat → Prop)
    (primVal : PrimId → σ → Prop)
    (x0      : TermId → σ → Prop)
    (hdag    : IsRankedDAG (DefDepEdge H corpus))
    {I₁ I₂ : TermId → S → S → σ → Prop}
    (hcl₁    : SatisfiesClosure H corpus ovr primVal x0 I₁)
    (hcl₂    : SatisfiesClosure H (lexicalCorpus corpus) ovr primVal x0 I₂)
    (G       : S → Prop)
    (hhaz    : ∀ r, G r → ∀ d t x z, Inherits H corpus x r t →
      ¬ BindingHazard H corpus d t x z)
    (hscoped : ∀ r, G r → ∀ s x α (c : ClauseRef S TermId PrimId σ) z s₀,
      Inherits H corpus x r s → InList c (matchingClauses corpus s x α) →
      DefExpr.HasRef z (some s₀) c.2 → G s₀) :
    ∀ (r : S) (x : TermId) (e : σ), G r → (diag I₁ x r e ↔ diag I₂ x r e) := by
  intro r x e hg
  cases hdag with
  | intro ρ hρ =>
    exact readings_agree_aux H corpus ovr primVal x0 hρ hcl₁ hcl₂ G hhaz hscoped
      (ρ (r, r, x) + 1) r r r x e Nat.le.refl hg Inherits.self

end Binding

end AusLaw.Theory
