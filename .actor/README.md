# RiceMath MCP Server

This server lets an AI assistant calculate with tested math libraries, so that it does not guess numbers. Ask a question in plain words. The assistant finds the correct function, runs it, and gives you the result.

The server has 83 libraries with 2804 functions. An assistant can call 2122 of them. It can search and describe the other 682, which you can use in Python.

## What you can ask

- "Water flows at 2 m/s in a 5 cm pipe. What is the Reynolds number?"
- "The mass is 25.0 ± 0.1 g and the volume is 10.0 ± 0.05 mL. What is the density, and what is its uncertainty?"
- "Convert 100 psi to Pa."
- "Do N*m and J have the same dimension?"
- "Which functions calculate the deflection of a beam?"

## Subjects

- **Engineering:** beams, frames, plates, buckling, pipe flow, open channels, heat transfer, steam, moist air, acoustics
- **Science:** orbits, astronomy, cosmology, optics, seawater, chemical properties, combustion, quantum information
- **Mathematics:** special functions, integration, interpolation, root finding, number sequences, finite fields, knots
- **Data and measurement:** statistics, rare events, sampling, measurement uncertainty, units and dimensions
- **Money:** loans, savings, interest, depreciation, cash flows

## Connect your assistant

You need an Apify account and an Apify API token. Your MCP client must support Streamable HTTP.

- **URL:** `https://YOUR-USERNAME--ricemath-mcp.apify.actor/mcp`
- **Header:** `Authorization: Bearer YOUR_APIFY_TOKEN`

For Claude Code, use this command:

```bash
claude mcp add --transport http ricemath \
  https://YOUR-USERNAME--ricemath-mcp.apify.actor/mcp \
  --header "Authorization: Bearer YOUR_APIFY_TOKEN"
```

Keep your token secret. The first request can take longer, because the server must start.

## Tools

| Tool | What it does |
|---|---|
| `search_functions` | Finds functions from plain words |
| `list_groups` | Lists the libraries, or the groups in one library |
| `describe_function` | Gives the inputs and details of a function |
| `call_function` | Runs one function |
| `batch_call` | Runs one function for each row, for a maximum of 1000 rows |
| `convert_units` | Converts a number to a different unit |
| `parse_unit` | Reads a unit and gives its dimension |
| `check_dimensions` | Tells you if two units have the same dimension |
| `dimensionless_number` | Calculates or explains a number such as Reynolds |
| `pi_groups` | Finds dimensionless groups (Buckingham pi) |
| `uncertainty_budget` | Combines the uncertainties of a measurement |
| `uncertainty_propagate` | Finds the uncertainty of the result of your formula |
| `propagate_uncertainty` | Runs five fixed test cases. For your own formula, use `uncertainty_propagate` |

## Example

Call `call_function` with this input:

```json
{
  "library": "dimensional",
  "function": "reynolds",
  "inputs": { "rho": 998, "v": 2, "l": 0.05, "mu": 0.001 }
}
```

The result is approximately 99800.

## Limits

- A calculation stops after 20 seconds.
- A calculation can use about 150 MB of memory above the server's own use. If it needs more, the answer is a `LimitError` with the limit name `memory` and asks for a smaller size. The server keeps running.
- A request can contain a maximum of 100,000 numbers.
- An answer can have a maximum size of 1 MiB.
- The server knows SI units, their prefixes and many everyday units, for example kPa, mph, yd, oz, acre, kcal and °F. The answer has a note when a unit has more than one meaning. A unit such as `ton` or `year` gives an error that says what to write instead.
- Make sure that the inputs use the units that the function expects. Examine important results before you use them.

## Your data

Your numbers go to the server that runs this service. The server does not store them, and it does not write your inputs to a log.

## Use it on your own computer

The libraries are also free Python packages. The search result gives the install command for each one, for example `pip install pyrmathdimensional`.

## Help

- Website: https://ricemath.com
- Questions, or a function that you need: requests@ricemath.com
- License: MIT or Apache-2.0, as you prefer
