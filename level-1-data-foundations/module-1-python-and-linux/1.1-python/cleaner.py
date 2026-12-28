"""Clean any CSV file and save the valid rows as JSON.

Run from the project folder:
    python cleaner.py                                  # the sample customer file
    python cleaner.py path/to/file.csv                 # any CSV file
    python cleaner.py file.csv --rules rules/my.json   # with your own rules
"""

import argparse
import csv
import io
import json
import logging
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")  # 007 stays text, so codes keep their zeros
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
RULE_NAMES = ("required", "numbers", "emails")

# Without a rules file, a check is used on a column when at least 80% of its values pass it.
MOST = 0.8


class DataCleaner:

    def __init__(self, input_file, output_file, log_file, rules=None):

        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.log_file = Path(log_file)
        self.rules = rules
        self.total_rows = 0
        self.file_failed = False

        # Create output and log directories automatically
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        self.set_up_logging()

    def set_up_logging(self):
        """Send every problem to two places: the log file and the terminal."""

        to_file = logging.FileHandler(self.log_file, mode="w", encoding="utf-8")
        to_file.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))

        to_terminal = logging.StreamHandler(sys.stdout)
        to_terminal.setLevel(logging.WARNING)
        to_terminal.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

        logging.basicConfig(level=logging.INFO, handlers=[to_file, to_terminal], force=True)

    def read_text(self):
        """Read the file as UTF-8 or, for older Excel exports, as cp1252."""

        data = self.input_file.read_bytes()

        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            return data.decode("utf-16")

        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return data.decode("cp1252", errors="replace")

    def read_rows(self):
        """Return the column names, and each row with its line number."""

        text = self.read_text()
        header_line = text.lstrip().partition("\n")[0]

        # The separator is the one that appears most often in the header
        separator = max(",;\t|", key=header_line.count)
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=separator)

        rows = [
            (reader.line_num, [value.strip() for value in row])
            for row in reader
            if any(value.strip() for value in row)  # skip blank lines
        ]

        if not rows:
            raise ValueError("The CSV file is empty.")

        columns = self.name_columns(rows[0][1])
        return columns, rows[1:]

    @staticmethod
    def name_columns(header):
        """Give every column a unique name, even if the header has blanks or repeats."""

        columns = []

        for position, name in enumerate(header, start=1):
            name = name or f"column_{position}"
            unique_name = name
            copy = 2

            while unique_name in columns:
                unique_name = f"{name}_{copy}"
                copy += 1

            columns.append(unique_name)

        return columns

    @staticmethod
    def detect_rules(columns, rows):
        """Work out the checks from the data, when there is no rules file."""

        rules = {name: [] for name in RULE_NAMES}

        for position, column in enumerate(columns):

            values = [row[position] for _, row in rows if len(row) == len(columns)]
            filled = [value for value in values if value]

            if not filled:
                continue

            if len(filled) / len(values) >= MOST:
                rules["required"].append(column)

            if sum(bool(NUMBER.fullmatch(value)) for value in filled) / len(filled) >= MOST:
                rules["numbers"].append(column)

            elif sum(bool(EMAIL.fullmatch(value)) for value in filled) / len(filled) >= MOST:
                rules["emails"].append(column)

        return rules

    @staticmethod
    def find_problems(record, rules):
        """Return every reason why this row is not valid. An empty list means valid."""

        problems = []

        for column in rules.get("required", []):
            if not record[column]:
                problems.append(f"{column} is empty")

        for column in rules.get("numbers", []):
            if record[column] and not NUMBER.fullmatch(record[column]):
                problems.append(f"{column} is not a number: '{record[column]}'")

        for column in rules.get("emails", []):
            if record[column] and not EMAIL.fullmatch(record[column]):
                problems.append(f"{column} is not a valid email: '{record[column]}'")

        return problems

    @staticmethod
    def convert(record, rules):
        """CSV values are always text, so turn numbers into numbers and blanks into null."""

        clean = {}

        for column, value in record.items():
            if not value:
                clean[column] = None
            elif column in rules.get("numbers", []):
                clean[column] = float(value) if "." in value else int(value)
            else:
                clean[column] = value

        return clean

    def clean_file(self):

        valid_records = []

        try:
            columns, rows = self.read_rows()
            self.total_rows = len(rows)
            rules = self.rules or self.detect_rules(columns, rows)

            # A column named in the rules must exist in the file
            needed = {column for name in RULE_NAMES for column in rules.get(name, [])}
            missing = needed - set(columns)

            if missing:
                raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

            for name in RULE_NAMES:
                logging.info("Check %s: %s", name, ", ".join(rules.get(name, [])) or "none")

            for line_number, row in rows:

                if len(row) != len(columns):
                    problems = [f"has {len(row)} values, but the file has {len(columns)} columns"]
                else:
                    record = dict(zip(columns, row))
                    problems = self.find_problems(record, rules)

                if problems:
                    logging.warning("Line %s rejected: %s", line_number, "; ".join(problems))
                else:
                    valid_records.append(self.convert(record, rules))

        except (OSError, ValueError, csv.Error) as error:

            self.file_failed = True
            logging.error("File rejected: %s", error)

        return valid_records

    def save_json(self, records):

        try:

            with open(self.output_file, "w", encoding="utf-8") as file:
                json.dump(records, file, indent=4, ensure_ascii=False)

            logging.info("JSON output saved successfully.")

        except OSError as error:

            self.file_failed = True
            logging.error("Could not save the JSON output: %s", error)


def load_rules(path):
    """Read a rules file, and stop early if it has a mistake in it."""

    rules = json.loads(Path(path).read_text(encoding="utf-8-sig"))

    if not isinstance(rules, dict) or not rules:
        raise ValueError("the rules file must have at least one of: " + ", ".join(RULE_NAMES))

    for name, columns in rules.items():
        if name not in RULE_NAMES:
            raise ValueError(f"unknown rule '{name}', use: {', '.join(RULE_NAMES)}")
        if not isinstance(columns, list) or not all(isinstance(column, str) for column in columns):
            raise ValueError(f"'{name}' must be a list of column names")

    return rules


def main(arguments=None):

    parser = argparse.ArgumentParser(description="Clean any CSV file and save the valid rows as JSON.")
    parser.add_argument("csv_file", nargs="?", help="the CSV file to clean (default: the sample customers)")
    parser.add_argument("--rules", help="a JSON file that says how to check the columns")
    options = parser.parse_args(arguments)

    # Do not crash on a terminal that cannot show every character
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    if options.csv_file:
        input_file = Path(options.csv_file)
        output_file = PROJECT_ROOT / "output" / f"{input_file.name}.json"
        log_file = PROJECT_ROOT / "logs" / f"{input_file.name}.log"
        rules_file = options.rules
    else:
        input_file = PROJECT_ROOT / "input" / "customers.csv"
        output_file = PROJECT_ROOT / "output" / "customers_clean.json"
        log_file = PROJECT_ROOT / "logs" / "cleaner.log"
        rules_file = options.rules or PROJECT_ROOT / "rules" / "customers.json"

    if not input_file.is_file():
        print(f"ERROR: CSV file not found: {input_file}")
        return 2

    try:
        rules = load_rules(rules_file) if rules_file else None
    except (OSError, ValueError) as error:
        print(f"ERROR: Cannot use the rules file: {error}")
        return 2

    cleaner = DataCleaner(input_file, output_file, log_file, rules)
    records = cleaner.clean_file()
    cleaner.save_json(records)

    print(f"\nTotal rows read: {cleaner.total_rows}")
    print(f"Total valid records: {len(records)}")
    print(f"Total rejected rows: {cleaner.total_rows - len(records)}")
    print(f"JSON file: {output_file}")
    print(f"Log file: {log_file}")

    return 1 if cleaner.file_failed else 0


if __name__ == "__main__":
    sys.exit(main())
