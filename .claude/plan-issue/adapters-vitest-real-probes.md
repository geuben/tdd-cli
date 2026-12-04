- Real vitest can be probed here: node and npm are on `PATH` with registry access, so
  `npm i -D vitest@<major>` in a scratch directory outside the repo answers "what does vitest N
  do" instead of guessing. Probed 2026-12-02 (#278), 4.1.12 vs 5.1.2: without
  `--outputFile.json`, 4 prints the json report on stdout and 5 prints none (it writes
  `.vitest/json/output.json` under the project root). With `--outputFile.json=<path>`, both write
  only the file. vitest 5's `-t` matches titles joined with ` > `, while the report's `fullName`
  stays space-joined, so a space-joined `-t` runs nothing on 5. Neither report has a top-level
  `duration`.
- `tests/fake_vitest.py` takes every argument it does not recognise as a file filter, so a new
  flag the adapter appends silently filters out every case. Teach the fake the flag in the same
  plan.
