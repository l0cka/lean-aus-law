import Lean

open Lean

def hasPrefix (n : Name) (pref : Name) : Bool :=
  pref.isPrefixOf n

unsafe def runAudit (moduleName : Name) (outPath : System.FilePath) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := moduleName }] {} 0
  let mut verified : Array String := #[]
  let mut failures : Array String := #[]
  for (cname, cinfo) in env.constants.map₁.toList do
    let isTarget :=
      hasPrefix cname `AusLaw.Proofs ||
      hasPrefix cname `AusLaw.Index ||
      hasPrefix cname `AusLaw.Acts ||
      hasPrefix cname `AusLaw.Hazards ||
      hasPrefix cname `AusLaw.SmokeTest
    let isTheory :=
      hasPrefix cname `AusLaw.Theory && (declRangeExt.find? env cname).isSome
    if isTarget || isTheory then
      match cinfo with
      | ConstantInfo.thmInfo _ =>
        let (_, s) := (CollectAxioms.collect cname).run env |>.run {}
        if s.axioms.isEmpty then
          verified := verified.push cname.toString
        else
          let axList := s.axioms.toList.map Name.toString
          failures := failures.push s!"{cname}: {axList}"
      | _ => pure ()
  let sorted := verified.qsort (· < ·)
  let jsonItems := sorted.toList.map (fun s => "\"" ++ s ++ "\"")
  let payload := "{\n  \"module\": \"" ++ moduleName.toString ++ "\",\n  \"count\": " ++
    toString sorted.size ++ ",\n  \"verified_theorems\": [\n    " ++
    String.intercalate ",\n    " jsonItems ++ "\n  ]\n}\n"
  IO.FS.writeFile outPath payload
  if !failures.isEmpty then
    for f in failures do
      IO.eprintln s!"AXIOM_AUDIT_FAIL {f}"
    return 1
  IO.println s!"auslaw-audit: verified {sorted.size} zero-axiom theorems in {moduleName}"
  return 0

unsafe def main (args : List String) : IO UInt32 := do
  match args with
  | [modStr, outStr] =>
    let modName := modStr.splitOn "." |>.foldl Name.str Name.anonymous
    runAudit modName (System.FilePath.mk outStr)
  | _ =>
    IO.eprintln "usage: auslaw-audit <ModuleName> <output.json>"
    return 2
