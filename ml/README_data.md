# Data: sources, versions and reproduction

> Fields marked **TODO** are filled in once the step that produces them has run
> (the Git commit and DVC hash exist only after `dvc add` and `git commit`).

## 1. Dataset source

| Item | Value |
|---|---|
| Dataset | Car Price Prediction Challenge |
| URL | https://www.kaggle.com/datasets/deepcontractor/car-price-prediction-challenge |
| Publisher / owner | Kaggle user `deepcontractor` (Deep Contractor) |
| Date accessed | On or before 2026-12-03 (the zip was first committed to the repository on that date); license re-checked on the Kaggle page on 2026-12-04 |
| License / usage terms | CC0: Public Domain (as shown in the "License" field of the Kaggle dataset page) |
| Source version | No version number shown on the Kaggle page; the page reports the dataset was last updated about 4 years ago. The exact snapshot is identified by the original file MD5 below. |

## 2. Snapshot details

| Item | Value |
|---|---|
| Downloaded file | `car-price-prediction-challenge.zip` (439,363 bytes), containing `car_price_prediction.csv` |
| Format | CSV, comma-separated, header row, UTF-8 |
| Original dimensions | 19,237 rows × 18 columns (2,201,879 bytes) |
| Original file MD5 | `695c54f1b2f8c33fc911f3127f6255aa` |
| Target column | `Price` |

**Columns:** `ID`, `Price`, `Levy`, `Manufacturer`, `Model`, `Prod. year`,
`Category`, `Leather interior`, `Fuel type`, `Engine volume`, `Mileage`,
`Cylinders`, `Gear box type`, `Drive wheels`, `Doors`, `Wheel`, `Color`,
`Airbags`.

Format notes for the model developer: `Levy` uses `-` for "no levy recorded";
`Engine volume` is text such as `2.0` or `2.0 Turbo`; `Mileage` is text such as
`186005 km`; `Doors` uses the values `04-May`, `02-Mar` and `>5` (spreadsheet
date-conversion artefacts of "4-5" and "2-3").

## 3. Where the versioned data lives

| Path | Tracked by | Purpose |
|---|---|---|
| `data/raw/car-price-prediction-challenge.zip` | Not in Git (raw data stays out of the repository) | Original download from Kaggle, the source both versions are built from. Download it from the Kaggle page to rebuild a version without Azure. |
| `data/versioned/car_price_prediction.csv` | **DVC** (stored in Azure Blob Storage) | The dataset version used for training |
| `data/versioned/car_price_prediction.csv.dvc` | Git | Pointer holding the MD5 hash of the version checked out |
| `ml/data/make_dataset.py` | Git | Builds v1 or v2 from the zip |
| `ml/data/validate_dataset.py` | Git | Checks a snapshot against the data contract |

Each version is identified by a Git tag. Checking out the tag gives the matching
`.dvc` pointer, and `dvc pull` downloads the matching data from Azure.

## 4. Versions

### v1 (baseline)

The original Kaggle CSV, byte-for-byte unchanged (extracted from the zip; its
MD5 matches the original file above).

| Item | Value |
|---|---|
| Rows × columns | 19,237 × 18 |
| Build command | `python ml/data/make_dataset.py --version v1` |
| DVC hash (MD5) | `695c54f1b2f8c33fc911f3127f6255aa` |
| Git tag | `data-v1` |
| Git commit | `4e8d8ddacb1d9cb3b79a3c715d63cb3a57fc27fd` |

### v2 (cleaned release)

| Item | Value |
|---|---|
| Change | Removed exact duplicate rows, and rows whose `Price` is 10 or less |
| Rows before → after | 19,237 → 18,900 (313 duplicates and 24 invalid prices removed) |
| Build command | `python ml/data/make_dataset.py --version v2` |
| DVC hash (MD5) | `48dfd3b3873098f75c009b95216c8478` |
| Git tag | `data-v2` |
| Git commit | `d64e2e419c130cf9d6b89576cffb6d69e34f4f32` |

**Why:**

- **Exact duplicates (313 rows).** Identical rows, ID included, add no
  information. If one copy falls in the training split and the other in the
  evaluation split, the evaluation score is inflated.
- **Price ≤ 10 (24 rows).** No used car sells for 1–10 units of currency.
  These are placeholder or data-entry errors, so the label is invalid.
- **Not removed:** expensive vehicles. A high price is a valid observation,
  not a data-quality error, so no upper price cut-off is applied.

Kept rows are written back with their original text values (all columns are
read as text), so only the removed rows differ from v1.

**Known remaining issue:** 3,199 rows in v2 are identical to another row in
everything except `ID` (most likely the same listing posted twice). They are
kept in v2 but handled by the split design below.

## 5. Split design

**TODO: agree with the model developer.** Proposal:

- Hold out 20% of rows as the evaluation set, chosen by hashing every column
  except `ID`. Rows whose content hash modulo 100 is below 20 go to evaluation.
- Because the hash ignores `ID`, repeated listings always land on the same side
  of the split, so none of them can leak from training into evaluation.
- The split does not depend on a random seed or on row order, and v2 is a
  subset of v1, so every v2 evaluation row is also a v1 evaluation row. The
  champion and the candidate are always scored on the same held-out rows.
- Hyperparameter tuning uses a validation split taken from the training rows
  only. The evaluation rows are never used for fitting or tuning.
- The data has no listing date, so the split does not need to preserve
  chronology.

## 6. Validation

`python ml/data/validate_dataset.py` checks the following and exits with
code 1 if any check fails:

- the file exists and is readable as CSV
- columns exactly match the 18-column contract
- at least 1,000 rows, with no empty values
- `Price` is numeric and ≥ 1; `Prod. year` is in 1900–2026; `Cylinders` is in 1–16; `Airbags` is in 0–16
- `Levy`, `Engine volume` and `Mileage` follow their text formats
- `Leather interior`, `Fuel type`, `Gear box type`, `Drive wheels`, `Doors` and `Wheel` contain only known values

It also reports duplicates and prices ≤ 10, for information only.

| Version | Result | Exact duplicates | Duplicates apart from ID | Price ≤ 10 |
|---|---|---|---|---|
| v1 | All checks pass | 313 | 3,512 | 24 |
| v2 | All checks pass | 0 | 3,199 | 0 |

**Reproduction check (2026-12-04):** a fresh `git clone` of the repository, with only the Azure credential configured, retrieved both versions with `git checkout data-v1` / `data-v2` followed by `dvc pull`, and both passed `validate_dataset.py` (v1: 19,237 rows; v2: 18,900 rows).

## 7. Reproduction

### Prerequisites

- Python 3.10+ with `pandas`
- DVC with Azure support: `pip install "dvc[azure]"`
- Read access to the team's Azure Blob Storage container. Ask the team for
  the connection string; never commit it.

### Configure Azure access (once per machine)

Store the credential in DVC's local config, which Git ignores:

```powershell
dvc remote modify --local azure connection_string "<connection string from the team>"
```

Or set it as an environment variable for the current session (this is also
how GitHub Actions authenticates):

```powershell
$env:AZURE_STORAGE_CONNECTION_STRING = "<connection string from the team>"
```

### Retrieve a version

```powershell
git checkout data-v1 -- data/versioned/car_price_prediction.csv.dvc
dvc pull data/versioned/car_price_prediction.csv.dvc
python ml/data/validate_dataset.py
```

Replace `data-v1` with `data-v2` for the second version.

### Rebuild a version without Azure

The raw download is not stored in Git. Download `car-price-prediction-challenge.zip`
from the Kaggle page (section 1) into `data/raw/`, then:

```powershell
python ml/data/make_dataset.py --version v2
```

The output's MD5 matches the DVC hash in the table above.
