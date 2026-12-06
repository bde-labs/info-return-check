# info-return-check

Offline checker for published 2026 and 2027 federal 1099-NEC, 1099-MISC, and 1099-K reporting thresholds on synthetic CSV rows.

[![Checks](https://github.com/bde-labs/info-return-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/info-return-check/actions/workflows/checks.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.11+, zero dependencies):

```sh
# Run without installing on a synthetic payments CSV
uvx --from git+https://github.com/bde-labs/info-return-check info-return-check --payments payments.csv --tax-year 2026

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/info-return-check
info-return-check k-settlements --rows settlements.csv --tax-year 2026

# Or clone the repository and run on the bundled synthetic samples
git clone https://github.com/bde-labs/info-return-check.git && cd info-return-check
python3 -B -m info_return_check --payments samples/payments_2026.csv --tax-year 2026
python3 -B -m info_return_check k-settlements --rows samples/settlements_2026.csv --tax-year 2026
```

Example output from `samples/settlements_2026.csv` (exits 0):

```text
mode=k-settlements tax_year=2026 network_gross_gt_cents=2000000 ($20,000.00) network_rows_gt=200 source="Instructions for Form 1099-K (Rev. 12/2026)"
summary rows=804 payees=5 filings_required=3
payee K-001
  channel card rows=1 gross_cents=1 ($0.01) verdict=file 1099-K (card) source="Instructions for Form 1099-K (Rev. 12/2026)"
payee K-002
  channel network rows=201 gross_cents=2000000 ($20,000.00) verdict=below-threshold source="Instructions for Form 1099-K (Rev. 12/2026)"
payee K-003
  channel network rows=201 gross_cents=2000001 ($20,000.01) verdict=file 1099-K (network) source="Instructions for Form 1099-K (Rev. 12/2026)"
payee K-004
  channel network rows=200 gross_cents=2000001 ($20,000.01) verdict=below-threshold source="Instructions for Form 1099-K (Rev. 12/2026)"
payee K-005
  channel network rows=201 gross_cents=3000000 ($30,000.00) verdict=file 1099-K (network) source="Instructions for Form 1099-K (Rev. 12/2026)"
```

## Overview

This offline checker applies published federal thresholds to made-up rows only. Do not use real vendors, people, TINs, or payments. It is not tax advice. It does not read the Internal Revenue Code. Sections 6041, 6041A, 6050W, and 3406 were not read. State reporting rules differ and are out of scope.

Python 3.11 or newer is required. No packages or network access are needed. Run `bash check` to execute the offline tests and golden sample checks:

```sh
python3 -B -m info_return_check.cli --payments samples/payments_2026.csv --tax-year 2026
python3 -B -m info_return_check.cli k-settlements --rows samples/settlements_2026.csv --tax-year 2026
bash check
```

The package entry point `python3 -B -m info_return_check` accepts the same arguments. Use `--help` for usage. Years 2026 and 2027 are modeled. Exit status is `0` on valid evaluation and `2` on invalid input, unsupported tax year, or usage errors.

## Input schemas

Payment CSV columns are `payee_id,payee_type,payment_date,amount_cents,method,kind`. Payee types are `individual`, `partnership`, `corporation`, and `exempt`. Dates use `YYYY-MM-DD`. Methods are `check`, `ach`, `cash`, `card`, and `network`. Kinds are `services`, `attorney-fees`, `attorney-gross-proceeds`, `rent`, `royalty`, `other-income`, `medical`, and `merchandise`.

Settlement CSV columns are `payee_id,method,amount_cents`. Methods are `card` and `network`. Both schemas require unquoted UTF-8 CSV with exact headers, ASCII field values, and non-negative integer cents. Payee IDs contain 1 to 64 ASCII letters, digits, dots, underscores, or hyphens.

## Reference documents

| Rule | IRS document |
| --- | --- |
| 2026 payment thresholds, exceptions, and fixed royalty and gross-proceeds thresholds | Instructions for Forms 1099-MISC and 1099-NEC (Rev. 12/2026) |
| 2027 general payment threshold | Rev. Proc. 2026-35 section 3.52 |
| Card and network settlement thresholds | Instructions for Form 1099-K (Rev. 12/2026) |
| General information return guidance and guide to returns | Publication 1099 (2026) (General Instructions for Certain Information Returns / Guide to Information Returns) |
| Background on settlement reporting | Understanding your Form 1099-K |

The 1099-MISC and 1099-NEC instruction pages (Rev. 12/2026) were revised before Rev. Proc. 2026-35. The 2027 $2,100 threshold comes from Rev. Proc. 2026-35 section 3.52 alone. The 2027 instructions have not yet been issued.

Each 1099-MISC box is tested on its own total. Nonqualified deferred compensation (box 15) is not modeled. The Pub 1099 Guide says “All amounts” while the box 15 instructions say “at least $2,000”. Federal executive agency vendor payments are not modeled.

Prior art includes `ubukhari/iris-1099`, `hanzili/irs-1099-iris-cli`, `nahianakhtar/accounting-tax-doc-verifier`, and `virgilrenfroe/1099-readiness-check` for 2025/2026 rules. This project adds the 2027 $2,100 threshold, `k-settlements` mode, exact integer-cent boundary goldens, and an offline standard-library-only core with a `check` script.

## Contributing

Bug reports, edge-case fixtures, and rule feedback are welcome via [Issues](https://github.com/bde-labs/info-return-check/issues) and [Discussions](https://github.com/bde-labs/info-return-check/discussions). Run `bash check` locally before opening a pull request.
