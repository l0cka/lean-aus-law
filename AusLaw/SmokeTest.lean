import AusLaw.Kernel.Check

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

theorem sample_acts_valid : isValidActTree sampleActs = true := by
  decide

theorem sample_provs_valid : isValidProvTree sampleProvs = true := by
  decide

theorem sample_valid_ref_not_dangling :
    isDanglingInTargetAct sampleProvs
      { refId := 1, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 10 } = false := by
  decide

theorem sample_missing_ref_dangling :
    isDanglingInTargetAct sampleProvs
      { refId := 2, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 99 } = true := by
  decide

theorem sample_repealed_prov_detected :
    isRepealedProvisionInAct sampleProvs
      { refId := 3, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 1, targetPathIdx := 20 } = true := by
  decide

theorem sample_repealed_act_detected :
    isRepealedActTarget sampleActs
      { refId := 4, sourceActIdx := 1, sourcePathIdx := 10, targetActIdx := 2, targetPathIdx := 10 } = true := by
  decide

theorem sample_duplicate_sibling_detected :
    hasDuplicateSibling sampleProvs 30 = true := by
  decide

end AusLaw.SmokeTest
