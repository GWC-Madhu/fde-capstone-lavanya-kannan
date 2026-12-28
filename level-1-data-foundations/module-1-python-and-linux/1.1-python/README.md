# 1.1-python

Capstone work for **fde-capstone-lavanya-kannan** - 1.1-python

## Tasks

- [x] Complete assignment
- [x] Add notes
- [x] Submit for review

## What it does

Reads customer records from a CSV file, checks every row, and saves the valid rows as JSON. Rejected rows are written to a log with the row number, so nothing disappears silently.

## How this is used on the job

Client data often arrives as a CSV export with missing names, wrong emails or text in number columns. Loading it directly can break the next system. A team puts a cleaning step like this in front of the database or API: good rows go through, and the log goes back to the client so they can correct the rest.

## Run it

Needs Python 3 only, with no packages to install.

```bash
git clone https://github.com/GWC-Madhu/fde-capstone-lavanya-kannan
cd fde-capstone-lavanya-kannan/level-1-data-foundations/module-1-python-and-linux/1.1-python
python cleaner.py
```

Expected output:

```text
Cleaned JSON file saved successfully!
Total valid records: 3
```

To try a bad input file, for example the one with a missing column:

```bash
python -c "from cleaner import DataCleaner as D; c = D('input/bad_inputs/missing_columns.csv', 'output/missing_columns.csv.json', 'logs/missing_columns.csv.log'); c.save_json(c.clean_file())"
```

## Test results

| Input file | What is wrong | Result |
|---|---|---|
| `customers.csv` | 2 of 5 rows are bad: a missing name and an invalid email | 3 rows saved, 2 logged |
| `bad_inputs/missing_values.csv` | Empty name | Row rejected and logged |
| `bad_inputs/invalid_types.csv` | Text in `customer_id` and `age` | Row rejected and logged |
| `bad_inputs/missing_columns.csv` | No `age` column | File rejected and logged |

The program finishes without crashing in all four cases.

## Files

| Path | Job |
|---|---|
| `cleaner.py` | The `DataCleaner` class and the main program |
| `input/` | Sample customer file, and three bad files for testing |
| `output/` | The JSON results |
| `logs/` | Rejected rows and errors |

## Syllabus topics

| Topic | Where |
|---|---|
| Classes | `DataCleaner` keeps the file paths and the cleaning steps together |
| File handling | `csv.DictReader` to read, `json.dump` to write |
| Input validation | `validate_record()` checks required fields, numbers and email format |
| Exception handling | `clean_file()` and `save_json()` |
| Logging | Rejected rows are warnings, file problems are errors |

## Notes: what I learned

- **Check the columns before the rows.** If a column is missing, every row would fail, so one clear error is better.
- **One bad row should not stop the file.** Each row has its own `try` block, so the others are still processed.
- **Logs are better than print for errors.** They have a time and a level, and they stay after the program ends.
- **CSV values are always text.** `age` must be converted with `int()` before it is saved as a number.

## References

- [csv module](https://docs.python.org/3/library/csv.html)
- [json module](https://docs.python.org/3/library/json.html)
- [logging module](https://docs.python.org/3/library/logging.html)
- [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html)
