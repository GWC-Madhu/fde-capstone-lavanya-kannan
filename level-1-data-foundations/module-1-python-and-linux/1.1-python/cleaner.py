import csv
import json
import logging
import os
import re


class DataCleaner:

    REQUIRED_COLUMNS = {"customer_id", "name", "email", "age"}

    def __init__(self, input_file, output_file, log_file):

        self.input_file = input_file
        self.output_file = output_file
        self.log_file = log_file

        # Create output and log directories automatically
        os.makedirs(os.path.dirname(self.output_file), exist_ok=True)
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)

        # Configure logging
        logging.basicConfig(
            filename=self.log_file,
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            force=True
        )

    def validate_record(self, row):

        # Check required fields
        for field in self.REQUIRED_COLUMNS:

            value = row.get(field)

            if value is None or not str(value).strip():
                return False

        # Validate numeric fields
        try:
            int(row["customer_id"])
            int(row["age"])

        except (ValueError, TypeError):
            return False

        # Validate email format
        if not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
            row["email"].strip()
        ):
            return False

        return True

    def clean_file(self):

        valid_records = []

        try:

            with open(self.input_file, "r", newline="", encoding="utf-8") as file:

                reader = csv.DictReader(file)

                # Check CSV headers
                if not reader.fieldnames:
                    logging.error("CSV file is empty or has no headers.")
                    return valid_records

                # Check mandatory columns
                missing = self.REQUIRED_COLUMNS - set(reader.fieldnames)

                if missing:
                    logging.error(
                        "Missing required columns: %s",
                        ", ".join(sorted(missing))
                    )
                    return valid_records

                # Validate each CSV record
                for row_number, row in enumerate(reader, start=2):

                    try:

                        if self.validate_record(row):

                            valid_records.append({
                                "customer_id": int(row["customer_id"]),
                                "name": row["name"].strip(),
                                "email": row["email"].strip(),
                                "age": int(row["age"])
                            })

                        else:

                            logging.warning(
                                "Invalid record at row %s: %s",
                                row_number,
                                row
                            )

                    except Exception:

                        logging.exception(
                            "Error processing row %s",
                            row_number
                        )

        except FileNotFoundError:

            logging.error("Input CSV file not found.")

        except PermissionError:

            logging.error("Permission denied while reading input file.")

        except Exception:

            logging.exception("Unexpected processing error.")

        return valid_records

    def save_json(self, records):

        try:

            with open(
                self.output_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(records, file, indent=4)

            logging.info("JSON output saved successfully.")

            print("Cleaned JSON file saved successfully!")

        except (OSError, TypeError, ValueError):

            logging.exception("Failed to save JSON output.")

            print("Error: Unable to save JSON output.")


# Main execution
if __name__ == "__main__":

    cleaner = DataCleaner(
        input_file="input/customers.csv",
        output_file="output/customers_clean.json",
        log_file="logs/cleaner.log"
    )

    records = cleaner.clean_file()

    cleaner.save_json(records)

    print(f"Total valid records: {len(records)}")
