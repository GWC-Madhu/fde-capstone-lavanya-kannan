# 1.1-python

Capstone work for **fde-capstone-lavanya-kannan** - 1.1-python

## Tasks

- [x] Complete assignment
- [x] Add notes
- [x] Submit for review

## What it does

Cleans **any CSV file**. It checks every row, saves the valid rows as JSON, and shows each rejected row in the terminal with its line number and the reason. The same messages are saved in a log file.

## How this is used on the job

Client data often arrives as a CSV export with missing names, wrong emails or text in number columns, and every client uses different columns. Loading it directly can break the next system. A team puts a cleaning step like this in front of the database or API: good rows go through, and the list of rejected rows goes back to the client to correct. The checks for each client are kept in a small rules file, so nobody has to change the code for a new client.

## Run it

Needs Python 3.8 or later, with no packages to install.

```bash
git clone https://github.com/GWC-Madhu/fde-capstone-lavanya-kannan
cd fde-capstone-lavanya-kannan/level-1-data-foundations/module-1-python-and-linux/1.1-python
python cleaner.py                          # the sample customer file
python cleaner.py input/products.csv       # a file with different columns
python cleaner.py "path/to/your file.csv"  # your own file
python -m unittest discover tests          # 11 tests
```

Output for the sample customer file, followed by the paths of the JSON and log files:

```text
WARNING: Line 4 rejected: name is empty
WARNING: Line 5 rejected: email is not a valid email: 'invalid-email'

Total rows read: 5
Total valid records: 3
Total rejected rows: 2
```

## How it checks a file

**Without a rules file**, it works out the checks from the data. If at least 80% of the values in a column are filled in, are numbers, or are emails, the other rows must match. The checks it chose are written at the top of the log file.

**With a rules file**, it uses exactly the checks you list, and rejects the file if one of those columns is missing. Use this for real client data and for very small files:

```bash
python cleaner.py input/bad_inputs/missing_columns.csv --rules rules/customers.json
```

```json
{
    "required": ["customer_id", "name", "email", "age"],
    "numbers": ["customer_id", "age"],
    "emails": ["email"]
}
```

It also handles comma, semicolon, tab and `|` separators, Excel encodings, and blank or repeated column names. Numbers with leading zeros, such as `007`, stay as text so that codes are not changed.

## Test results

The three bad files were run with `--rules rules/customers.json`.

| Input file | What is wrong | Result |
|---|---|---|
| `customers.csv` | A missing name and an invalid email | 3 of 5 rows saved |
| `products.csv` | Different columns and separator, a text price, a missing name | 4 of 6 rows saved |
| `bad_inputs/missing_values.csv` | Empty name | Row rejected |
| `bad_inputs/invalid_types.csv` | Text in `customer_id` and `age` | Row rejected, both reasons shown |
| `bad_inputs/missing_columns.csv` | No `age` column | File rejected |

The program finishes without crashing in all cases.

## Files

| Path | Job |
|---|---|
| `cleaner.py` | The `DataCleaner` class and the main program |
| `rules/customers.json` | The checks for the customer file |
| `input/` | Two sample files, and three bad files for testing |
| `output/` | The JSON results |
| `logs/` | The messages from the latest run of each file |
| `tests/` | Automatic tests |

## Syllabus topics

| Topic | Where |
|---|---|
| Classes | `DataCleaner` keeps the file paths, the rules and the cleaning steps together |
| File handling | `read_text()` and `read_rows()` to read, `save_json()` to write |
| Input validation | `detect_rules()` chooses the checks, `find_problems()` applies them |
| Exception handling | `clean_file()`, `save_json()` and `main()` |
| Logging | `set_up_logging()` sends messages to the log file and the terminal |

## Limits

- Without a rules file, the checks are a best guess from the data. A column that is more than 20% wrong is treated as normal text.
- It checks the format of a value, not whether it makes sense. An age of 999 is accepted.
- The whole file is read into memory, so it is not meant for files of several gigabytes.

## Notes: what I learned

- **Keep rules outside the code.** The same program can clean any client's file, because the column names are not written in it.
- **One logger can write to two places.** One handler writes to the file and another to the terminal, so the messages always match.
- **Check the columns before the rows.** If a column is missing, every row would fail, so one clear error is better.
- **One bad row should not stop the file.** A bad row is logged and skipped, and the others are still processed.
- **Logs are better than print for errors.** They have a time and a level, and they stay after the program ends.
- **CSV values are always text.** `age` must be converted before it is saved as a number.

## References

- [csv module](https://docs.python.org/3/library/csv.html)
- [json module](https://docs.python.org/3/library/json.html)
- [logging module](https://docs.python.org/3/library/logging.html)
- [argparse module](https://docs.python.org/3/library/argparse.html)
- [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html)
