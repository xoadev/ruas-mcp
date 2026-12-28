#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["openpyxl"]
# ///
"""Validate the addresses in Spain of a CSV or Excel file with rúas (https://ruas.xoa.dev)."""

import argparse
import csv
import http.client
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://ruas.xoa.dev/v1:validateAddress"
RETRIES = 3
RETRY_WAIT = 60  # seconds: the limit of queries is per minute
COLUMNS = [
    "ruas_status",
    "ruas_address",
    "ruas_postal_code",
    "ruas_latitude",
    "ruas_longitude",
    "ruas_notes",
    "ruas_attribution",
]


class CsvFile:
    sheets = None

    def __init__(self, path, _sheet):
        data = path.read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252")
        first = text.partition("\n")[0]
        self.delimiter = max(",;\t|", key=first.count)
        # Without any in the first line there is a single column, and its commas are of the addresses.
        read_with = self.delimiter if self.delimiter in first else "\t"
        self.rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=read_with))

    def write(self, first_column, results, path):
        for row, values in zip(self.rows, results):
            if values:
                row += [""] * (first_column + len(values) - len(row))
                row[first_column : first_column + len(values)] = values
        # With its mark, Excel reads it as UTF-8.
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            csv.writer(file, delimiter=self.delimiter).writerows(self.rows)


class ExcelFile:
    def __init__(self, path, sheet):
        try:
            import openpyxl
        except ImportError:
            sys.exit("Excel files need the Python package openpyxl, which is not installed.")
        # Once with the formulas, to keep them in the copy, and once with their values.
        self.book = openpyxl.load_workbook(path)
        self.sheets = [s.title for s in self.book.worksheets]
        if sheet and sheet not in self.sheets:
            sys.exit(f"There is no sheet «{sheet}». Sheets: {', '.join(self.sheets)}")
        self.sheet = self.book[sheet or self.sheets[0]]
        values = openpyxl.load_workbook(path, data_only=True)[self.sheet.title]
        self.rows = [list(row) for row in values.iter_rows(values_only=True)]
        # A sheet can have a format far below its last row.
        while self.rows and not any(text(value) for value in self.rows[-1]):
            self.rows.pop()

    def check_formulas(self, first_row, column):
        """Stop if the column has formulas and the file, not saved by Excel, has none of their values."""
        formulas = [
            number
            for number in range(first_row, len(self.rows))
            if self.sheet.cell(number + 1, column + 1).data_type == "f"
        ]
        if formulas and not any(text(self.rows[number][column]) for number in formulas):
            sys.exit("The address has formulas without their values: open the file in Excel, save it and try again.")

    def write(self, first_column, results, path):
        for number, values in enumerate(results, 1):
            for column, value in enumerate(values or [], first_column + 1):
                self.sheet.cell(number, column).value = value
        self.book.save(path)


def text(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return "" if value is None else " ".join(str(value).split())


def find_column(name, header):
    matches = [i for i, title in enumerate(header) if text(title) == text(name)]
    if len(matches) == 1:
        return matches[0]
    if not matches and name.isdigit() and 1 <= int(name) <= len(header):
        return int(name) - 1
    problem = "Several columns are" if matches else "No column is"
    sys.exit(f"{problem} called «{name}». Use its number, from 1 to {len(header)}.")


def read_address(row, columns):
    """The address of a row, as the API takes it, or None if it has none."""

    def read(names):
        return " ".join(filter(None, (text(row[i]) if i < len(row) else "" for i in names)))

    line = read(columns["address"])
    if not line:
        return None
    address = {"regionCode": "ES", "addressLines": [line]}
    postal_code = read(columns["postal_code"])
    if postal_code:
        # Excel drops the zero of 08001.
        address["postalCode"] = postal_code.zfill(5) if postal_code.isdigit() else postal_code
    for field, name in (("locality", "town"), ("administrativeArea", "province")):
        if read(columns[name]):
            address[field] = read(columns[name])
    return address


def parse(body):
    try:
        answer = json.loads(body)
    except ValueError:
        return {}
    return answer if isinstance(answer, dict) else {}


def ask(address, key):
    """The API's answer: with `result`, or with `error` if it refuses this address."""
    headers = {"Content-Type": "application/json", "User-Agent": "ruas-validate-spanish-addresses"}
    if key:
        headers["X-Api-Key"] = key
    request = urllib.request.Request(URL, json.dumps({"address": address}).encode(), headers)
    for attempt in range(RETRIES + 1):
        if attempt:
            print(f"{problem}. Trying again in {RETRY_WAIT} s.", file=sys.stderr, flush=True)
            time.sleep(RETRY_WAIT)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                answer = parse(response.read())
            if "result" in answer:
                return answer
            problem = "rúas gave an answer that is not valid"
        except urllib.error.HTTPError as error:
            details = parse(error.read()).get("error")
            message = details.get("message") if isinstance(details, dict) else "no details"
            if error.code in (400, 413):
                return {"error": message or "address refused"}
            problem = f"rúas answered {error.code}: {message}".rstrip(".")
            if error.code != 429 and error.code < 500:
                break
        except (OSError, http.client.HTTPException) as error:
            problem = f"rúas cannot be reached: {error}"
    sys.exit(f"{problem}. What is done is saved: run the same command to continue.")


def summarize(answer):
    """The values of COLUMNS for an answer of the API."""
    result = answer.get("result", {})
    verdict = result.get("verdict", {})
    status = verdict.get("possibleNextAction", "FIX")
    address = result.get("address", {})
    official = address.get("formattedAddress", "")
    notes = []
    if "error" in answer:
        notes.append(answer["error"])
    elif not official:
        notes.append("address not found")
    elif verdict.get("validationGranularity") == "LOCALITY":
        notes.append("only the town was found")
    for reason in result.get("ruas", {}).get("diagnostics", []):
        said = ", ".join(reason.get("inputs", []))
        change = " → ".join(filter(None, (said, reason.get("output"))))
        notes.append(f"{reason['component']}: {reason['reason']}" + (f" ({change})" if change else ""))
    if not notes and status != "ACCEPT":
        notes.append("not confirmed as written")
    # The point of an address to fix may be that of its street or its town.
    point = {} if status == "FIX" else result.get("geocode", {}).get("location", {})
    return [
        status,
        official,
        address.get("postalAddress", {}).get("postalCode") or "",
        point.get("latitude", ""),
        point.get("longitude", ""),
        "; ".join(notes),
        answer.get("attribution", ""),
    ]


def read_progress(path):
    done = {}
    if path.exists():
        for line in path.read_text("utf-8").split("\n"):
            try:
                address, values = json.loads(line)
            except ValueError:
                continue  # The line that was being written when it stopped.
            done[address] = values
    return done


def describe(table, header, first_row):
    if table.sheets:
        print("Sheets:", ", ".join(table.sheets))
    print(f"Rows: {len(table.rows) - first_row}\nColumns, with their first values:")
    for i, title in enumerate(header):
        values = [text(row[i]) for row in table.rows[first_row : first_row + 3] if i < len(row)]
        print(f"  {i + 1}. {text(title)}: {' | '.join(values)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="a .csv, .tsv or .xlsx file")
    parser.add_argument("--address", action="append", default=[], metavar="COLUMN", help="repeat it if the address is in several, in order")
    parser.add_argument("--postal-code", action="append", default=[], metavar="COLUMN")
    parser.add_argument("--town", action="append", default=[], metavar="COLUMN")
    parser.add_argument("--province", action="append", default=[], metavar="COLUMN")
    parser.add_argument("--sheet", help="of an Excel file; the first one by default")
    parser.add_argument("--header-row", type=int, default=1, help="0 if the file has no header")
    parser.add_argument("--output", type=Path, help="<file>-validated by default")
    parser.add_argument("--per-minute", type=int, help="queries per minute; 50 with a key and 10 without one by default")
    parser.add_argument("--run", action="store_true", help="send the addresses; without it, only say what would be done")
    args = parser.parse_args()

    readers = {".csv": CsvFile, ".tsv": CsvFile, ".xlsx": ExcelFile}
    suffix = args.file.suffix.lower()
    if suffix not in readers:
        sys.exit("Only .csv, .tsv and .xlsx files: save it as one of them.")
    if not args.file.is_file():
        sys.exit(f"There is no file {args.file}")
    if args.header_row < 0 or (args.per_minute is not None and args.per_minute < 1):
        sys.exit("--header-row cannot be negative, and --per-minute has to be at least 1.")
    table = readers[suffix](args.file, args.sheet)
    first_row = args.header_row
    width = max((i for row in table.rows for i, value in enumerate(row, 1) if text(value)), default=0)
    header = list(table.rows[first_row - 1]) if 0 < first_row <= len(table.rows) else []
    header = (header + [""] * width)[:width]
    if not args.address:
        describe(table, header, first_row)
        return

    output = args.output or args.file.with_name(f"{args.file.stem}-validated{args.file.suffix}")
    if output.exists():
        sys.exit(f"{output} already exists: choose another name with --output.")
    if output.suffix.lower() != suffix:
        sys.exit(f"The output has to be a {suffix} file too.")
    columns = {
        name: [find_column(column, header) for column in getattr(args, name)]
        for name in ("address", "postal_code", "town", "province")
    }
    if suffix == ".xlsx":
        for column in sum(columns.values(), []):
            table.check_formulas(first_row, column)
    addresses = [read_address(row, columns) for row in table.rows[first_row:]]
    # The same address is asked once, whatever its rows.
    pending = {json.dumps(a, ensure_ascii=False): a for a in addresses if a}
    progress = output.with_name(output.name + ".progress")
    done = read_progress(progress)
    queries = [(name, a) for name, a in pending.items() if name not in done]

    key = os.environ.get("RUAS_API_KEY", "").strip()
    interval = 60 / (args.per_minute or (50 if key else 10)) * 1.05
    print(f"Rows: {len(addresses)}, {addresses.count(None)} of them without an address")
    if done:
        print(f"Already checked in an earlier run: {len(pending) - len(queries)}")
    print(f"Queries to rúas: {len(queries)}, {'with the key in RUAS_API_KEY' if key else 'without a key'}")
    print(f"Time: about {len(queries) * interval / 60:.0f} min")
    print(f"Result: {output}")
    if not args.run:
        print("Nothing has been sent. With --run, these addresses are sent to rúas (https://ruas.xoa.dev/condiciones/).")
        return

    with open(progress, "a", encoding="utf-8") as file:
        file.write("\n")
        for number, (name, address) in enumerate(queries, 1):
            started = time.monotonic()
            done[name] = summarize(ask(address, key))
            file.write(json.dumps([name, done[name]], ensure_ascii=False) + "\n")
            file.flush()
            if number % 25 == 0:
                print(f"{number} of {len(queries)}", flush=True)
            if number < len(queries):
                time.sleep(max(0, interval - (time.monotonic() - started)))

    results = [None] * first_row
    if first_row:
        results[-1] = COLUMNS
    for address in addresses:
        if address:
            results.append(done[json.dumps(address, ensure_ascii=False)])
        else:
            results.append(["", "", "", "", "", "no address", ""])
    # A file validated before already has the columns: they are written again.
    titles = [text(title) for title in header]
    first_column = titles.index(COLUMNS[0]) if COLUMNS[0] in titles else width
    partial = output.with_name(f"{output.stem}.partial{output.suffix}")
    table.write(first_column, results, partial)
    partial.replace(output)
    progress.unlink()

    statuses = [values[0] or "no address" for values in results[first_row:]]
    print("Done:", ", ".join(f"{statuses.count(s)} {s}" for s in sorted(set(statuses))))
    review = [i for i, status in enumerate(statuses) if status in ("CONFIRM", "FIX")]
    for i in review[:20]:
        values = results[first_row + i]
        print(f"  Row {first_row + i + 1}, {values[0]}: {addresses[i]['addressLines'][0]} ({values[5]})")
    if len(review) > 20:
        print(f"  and {len(review) - 20} more to review, in the file")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Stopped. What is done is saved: run the same command to continue.")
