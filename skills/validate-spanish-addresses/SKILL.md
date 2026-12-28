---
name: validate-spanish-addresses
description: Validates a list of postal addresses in Spain from a CSV or Excel file and writes a copy with the status, official address, postal code, coordinates and reasons of each row, so that the doubtful ones can be reviewed. Use when the user wants to validate, check, clean, normalize or geocode the addresses of a spreadsheet, a customer list or a delivery list in Spain («valida las direcciones de este Excel»). Not for a single address.
license: Apache-2.0
compatibility: Needs Python 3.9 or later and access to ruas.xoa.dev. Excel files also need the Python package openpyxl.
---

# Validate a list of addresses in Spain

`scripts/validate.py`, in this skill's folder, checks each row with [rúas](https://ruas.xoa.dev), a
hosted service that works from official sources, and writes a new file. It never changes the
original. Do not check the rows one by one with rúas's MCP server: it is slow and gains nothing.

## Steps

1. **See the columns.** `python3 scripts/validate.py FILE` prints the columns and their first
   values, without sending anything. If a row above the header hides them, add `--header-row N`. If
   they are split in the wrong place, look at the separator it prints. For an Excel file, if
   `openpyxl` is missing, use `uv run scripts/validate.py`, or install it in a virtual environment.
2. **Choose the columns**, by name or by number:

   - `--address`: the street and the number, or the whole address. Repeat it, in order, if they are
     in several columns.
   - `--postal-code`, `--town` and `--province`, when they have a column of their own.
   - `--sheet` for another sheet, `--header-row N` if the header is not in the first row, or `0` if
     there is none.

   The columns sent must hold no names, telephones or other personal data: if an address column has
   them, tell the user before going on. If it is not clear which columns hold the address, ask.
3. **Tell the user the cost, and wait for their answer.** Run it with those options: it says how
   many queries it will make and how long it takes. Tell them both, and that the addresses are sent
   to rúas, which keeps each query for 30 days, under its
   [terms](https://ruas.xoa.dev/condiciones/) (in Spanish).
4. **Run it** with the same options and `--run`. If it takes longer than a command may last, run it
   in the background. If it stops, the same command continues where it was, from the `.progress`
   file it keeps next to the result until it ends. That file holds the addresses: if the user gives
   up the run, offer to delete it.
5. **Report** how many rows there are of each status, and the rows to review, with their reasons. The
   script prints the first ones when it ends.

## The result

The copy has the same rows, in the same order, and these columns:

- `ruas_status`: `ACCEPT`, found as written; `CONFIRM`, found, but something differs, so it has to
  be read back to the person; `FIX`, something is missing or was not found, so it has to be asked
  for again. Empty if the row has no address.
- `ruas_address`, `ruas_postal_code`, `ruas_latitude` and `ruas_longitude`: the official address and
  its point. A `FIX` has no coordinates.
- `ruas_notes`: the reasons.
- `ruas_attribution`: the sources, to be cited wherever the address is shown.

Do not correct a `CONFIRM` or a `FIX` on your own: the user decides.

## The key

It works without a key, to try it with a few rows. For a longer list, a
[free key](https://ruas.xoa.dev/api/) (in Spanish) is faster. The script reads it from the
`RUAS_API_KEY` environment variable: the user sets it, outside the conversation. Never ask for it,
print it or write it to a file. A very long list can use up the key's queries of the
month. If their limit is not the default one, use `--per-minute`.
