# rúas

rúas turns an address in Spain, as someone wrote or dictated it, into its official form, with its
postal code and its point on the map, and says what to check in it. It works from official sources,
in the languages of Spain. With this connector, a flow or an agent decides which addresses to
accept, which to confirm with the person and which to fix.

## Publisher: XOA Desarrollo

## Prerequisites

A rúas key. The free one allows 50 requests per minute and 5,000 per month.

## Supported Operations

### Validate an address

Finds the official form of an address and says what to do with it, in **Next Action**:

- `ACCEPT`: the street, the number and the town are there, as said.
- `CONFIRM`: an address, but something is not as said or could be read otherwise. Read it back to the
  person.
- `FIX`: a part is missing, not found, or could be several streets. Ask for it.

**Diagnostics** says which part to check and why. When the street or the town is ambiguous,
**Alternatives** has the other addresses that fit.

The address goes in **Address Lines**, whole or in part. If the postal code, the town or the province
are apart, as in the columns of a spreadsheet, each has its own field.

### Geocode an address

Finds the point on the map of an address, with its official form and its postal code. It gives up to
five addresses, the best one first, and the outcome in **Status**.

## Obtaining Credentials

Ask for a free key at <hello@xoa.dev>. When you create the connection, paste it in **API key**. The
connector sends it in the `X-Api-Key` header.

## Known Issues and Limitations

- Only addresses in Spain.
- An address has up to 300 bytes and 25 words.
- The floor and the door are kept as said, and never checked.
- **Geocode an address** always answers with HTTP 200, also when the key is not valid
  (`REQUEST_DENIED`) or past the limit (`OVER_QUERY_LIMIT`): check **Status** before using the
  results. **Validate an address** answers those with HTTP 403 and 429.
- Past the requests of a minute, wait for the next one. To validate many rows, add a delay between
  them or ask for a higher limit.
- The sources ask to be cited: where you show an address to someone, show its **Attribution** too.
- The [terms of use and the privacy policy](https://ruas.xoa.dev/condiciones/) are in Spanish.

## Deployment Instructions

To use these files as a custom connector, install
[paconn](https://learn.microsoft.com/en-us/connectors/custom-connectors/paconn-cli), Microsoft's
command line, and run in this folder:

```bash
paconn login
paconn create --api-def apiDefinition.swagger.json --api-prop apiProperties.json --icon icon.png
```
