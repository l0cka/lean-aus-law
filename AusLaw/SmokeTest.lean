import AusLaw.Kernel.Check
import AusLaw.Kernel.Scoped

namespace AusLaw.SmokeTest

open AusLaw.Kernel

def sampleActs : ActTree :=
  .node
    (.node .leaf { actIdx := 1, status := .inForce } .leaf)
    { actIdx := 2, status := .repealed }
    (.node .leaf { actIdx := 3, status := .inForce } .leaf)

def sampleProvs : ProvTree :=
  .node
    (.node .leaf { pathIdx := 10, status := .active, siblingCount := 1 } .leaf)
    { pathIdx := 20, status := .repealed, siblingCount := 1 }
    (.node .leaf { pathIdx := 30, status := .active, siblingCount := 2 } .leaf)

theorem sample_acts_valid : isValidActTree sampleActs = true :=
  rfl

theorem sample_provs_valid : isValidProvTree sampleProvs = true :=
  rfl

theorem sample_valid_ref_not_dangling :
    isDanglingInTargetAct sampleProvs
      { refId := 1, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 10 } = false :=
  rfl

theorem sample_missing_ref_dangling :
    isDanglingInTargetAct sampleProvs
      { refId := 2, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 99 } = true :=
  rfl

theorem sample_repealed_prov_detected :
    isRepealedProvisionInAct sampleProvs
      { refId := 3, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 20 } = true :=
  rfl

theorem sample_repealed_act_detected :
    isRepealedActTarget sampleActs
      { refId := 4, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 2, targetPathIdx := 10 } = true :=
  rfl

theorem sample_duplicate_sibling_detected :
    hasDuplicateSibling sampleProvs 30 = true :=
  rfl

def sampleDefs : DefTree :=
  .node
    (.node .leaf { key := { actIdx := 1, termIdx := 1 }, target := some { actIdx := 2, termIdx := 1 } } .leaf)
    { key := { actIdx := 1, termIdx := 2 }, target := some { actIdx := 3, termIdx := 9 } }
    (.node .leaf { key := { actIdx := 2, termIdx := 1 }, target := some { actIdx := 1, termIdx := 1 } } .leaf)

theorem sample_defs_valid : isValidDefTree sampleDefs = true :=
  rfl

theorem sample_circular_def_detected :
    isCircularDefCycle sampleDefs [{ actIdx := 1, termIdx := 1 }, { actIdx := 2, termIdx := 1 }] = true :=
  rfl

theorem sample_phantom_import_detected :
    isPhantomImportedDef sampleDefs { actIdx := 1, termIdx := 2 } { actIdx := 3, termIdx := 9 } = true :=
  rfl

theorem sample_unsat_interval_detected :
    isUnsatisfiableInterval
      { lo := some { value := 21, inclusive := true }, hi := some { value := 14, inclusive := true } } = true :=
  rfl

theorem sample_boundary_gap_detected :
    isBoundaryGapWitness
      { lo := none, hi := some { value := 10000, inclusive := false } }
      { lo := some { value := 10000, inclusive := false }, hi := none }
      10000 = true :=
  rfl

theorem sample_boundary_overlap_detected :
    isBoundaryOverlapWitness
      { lo := none, hi := some { value := 10000, inclusive := true } }
      { lo := some { value := 10000, inclusive := true }, hi := none }
      10000 = true :=
  rfl

def sampleScopes : ScopeTree :=
  .node
    (.node .leaf { scopeIdx := 1, depth := 0, parent := none } .leaf)
    { scopeIdx := 2, depth := 1, parent := some 1 }
    (.node .leaf { scopeIdx := 3, depth := 2, parent := some 2 } .leaf)

def sampleCyclicScopes : ScopeTree :=
  .node
    (.node .leaf { scopeIdx := 1, depth := 0, parent := some 2 } .leaf)
    { scopeIdx := 2, depth := 1, parent := some 1 }
    .leaf

def sampleOrphanScopes : ScopeTree :=
  .node .leaf { scopeIdx := 2, depth := 1, parent := some 1 } .leaf

def sampleScopedDefs : ScopedDefTree :=
  .node
    (.node
      (.node .leaf { key := { scopeIdx := 1, termIdx := 1 }, replaces := true, refs := [] } .leaf)
      { key := { scopeIdx := 1, termIdx := 2 }, replaces := true, refs := [1] }
      (.node .leaf { key := { scopeIdx := 1, termIdx := 3 }, replaces := true, refs := [1] } .leaf))
    { key := { scopeIdx := 2, termIdx := 3 }, replaces := true, refs := [] }
    (.node .leaf { key := { scopeIdx := 3, termIdx := 1 }, replaces := false, refs := [] } .leaf)

theorem sample_scopes_valid : isValidScopeTree sampleScopes = true :=
  rfl

theorem sample_scope_parent_cycle_rejected : isValidScopeTree sampleCyclicScopes = false :=
  rfl

theorem sample_scope_missing_parent_rejected : isValidScopeTree sampleOrphanScopes = false :=
  rfl

theorem sample_scoped_defs_valid : isValidScopedDefTree sampleScopedDefs = true :=
  rfl

theorem sample_binding_hazard_detected :
    isBindingHazard sampleScopes sampleScopedDefs 4
      { definedAt := 1, redefinedAt := 3, term := 2, usedTerm := 1 } = true :=
  rfl

theorem sample_binding_hazard_needs_redefinition :
    isBindingHazard sampleScopes sampleScopedDefs 4
      { definedAt := 1, redefinedAt := 2, term := 2, usedTerm := 1 } = false :=
  rfl

theorem sample_binding_hazard_stops_at_replacing_definition :
    isBindingHazard sampleScopes sampleScopedDefs 4
      { definedAt := 1, redefinedAt := 3, term := 3, usedTerm := 1 } = false :=
  rfl

theorem sample_binding_hazard_needs_strict_descent :
    isBindingHazard sampleScopes sampleScopedDefs 4
      { definedAt := 3, redefinedAt := 3, term := 2, usedTerm := 1 } = false :=
  rfl

end AusLaw.SmokeTest
