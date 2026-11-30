# Round 2 dashboard validation

## Automated checks completed

- Built `companyscope_round2_performance.twbx` using only retained repository snapshots, sanitized CSVs and the existing local Tableau Hyper API package.
- Verified the `.twbx` ZIP archive is readable and contains exactly one workbook, one embedded Hyper extract and one copy of the normalized dashboard CSV.
- Parsed the Tableau workbook XML and verified six worksheet definitions, one executive dashboard, six corresponding chart zones and the required data-field references.
- Verified that dashboard caveats are present, including `NOT MEASURED`, synthetic evaluation labeling, semantic-entailment limitations and the distinction between calculated estimates and invoice spend.
- The builder verified 20 normalized observations in the Hyper extract against the source chart rows and checked the package's actual/synthetic/assumption classifications.
- Confirmed that the original Round 1 workbook and its source template match their committed `HEAD` SHA-256 hashes. No Round 1 dashboard file was modified.
- No provider, database or Tableau rendering requests were made.

Round 2 package SHA-256: `c64a656e89288aeb875747d22e4dfdfd00167d5f5f98641054101bddef2c5475`.

## Manual Tableau check still required

Tableau Desktop/Public was not opened during this build. XML and Hyper validation do not prove that Tableau renders the layout or charts correctly. Before submission, open `companyscope_round2_performance.twbx` in Tableau and check:

1. The dashboard opens without a workbook or extract warning.
2. All six charts render with readable labels, values and series.
3. The layout fits the dashboard canvas and the dark Obsidian colors maintain contrast.
4. The notes clearly distinguish saved measurements, deterministic synthetic evaluations, calculated model estimates and ROI assumptions.
5. No chart implies measured semantic accuracy, typical latency, realized savings or actual billed model cost.
6. The `NOT MEASURED` disclosure for manual comparison and reviewer effort remains legible.

Record the date, Tableau version, pass/fail result and any correction here after the manual check. Until then, rendering status is **not manually verified**.
