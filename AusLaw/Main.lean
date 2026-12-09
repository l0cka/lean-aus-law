import AusLaw

def main (args : List String) : IO UInt32 := do
  match args with
  | ["--smoke"] =>
    IO.println "auslaw-verify: kernel smoke theorems compiled"
    return 0
  | _ =>
    IO.println "auslaw-verify: ready"
    return 0
