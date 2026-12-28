# RiceMath MCP Server

This server lets an AI assistant calculate with tested math libraries, so that it does not guess numbers. Ask a question in plain words. The assistant finds the correct function, runs it, and gives you the result.

It has 73 libraries with 2626 functions. An assistant can call 2020 of them. It can search and describe the other 606, which you can use in Python.

## What you can ask

- "Water flows at 2 m/s in a 5 cm pipe. What is the Reynolds number?"
- "The mass is 25.0 ± 0.1 g and the volume is 10.0 ± 0.05 mL. What is the density and its uncertainty?"
- "Convert 100 psi to Pa."

## Subjects

- **Engineering:** beams, frames, pipe flow, heat transfer, steam, acoustics
- **Science:** orbits, astronomy, optics, seawater, combustion, quantum information
- **Mathematics:** special functions, integration, root finding, number sequences
- **Data:** statistics, sampling, measurement uncertainty, units
- **Money:** loans, savings, interest, cash flows

## Connect

Your MCP client must support Streamable HTTP. You need an Apify API token.

- **URL:** the Standby URL of this Actor, with `/mcp` at the end
- **Header:** `Authorization: Bearer YOUR_APIFY_TOKEN`

The first request can take longer, because the server must start.

## Limits

- A calculation stops after 20 seconds.
- A batch can have a maximum of 1000 rows.
- If a unit gives an error, use an SI unit such as m, kg, Pa or J.
- Examine important results before you use them.

## Your data

Your numbers go to this server. It does not store them or write them to a log.

## Help

The libraries are also free Python packages: https://ricemath.com

Questions: requests@ricemath.com

License: MIT or Apache-2.0
