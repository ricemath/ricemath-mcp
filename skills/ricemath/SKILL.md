---
name: ricemath
description: Use for units, uncertainty, dimension checks and engineering formulas. Run the ricemath command, do not compute by hand.
---

# ricemath

The command `ricemath` calls exact math libraries. It needs no server.

## The rule

Do not compute it yourself when a function exists. Search first. Only if search finds nothing, compute by hand and say so.

## Steps: find > describe > call

1. Find: `ricemath search <words>` or `ricemath list`.
2. Describe: `ricemath describe <library>.<function>`. It shows the inputs and their types.
3. Call: `ricemath call <library>.<function> name=value ...`.

## Commands

- `ricemath list [--library NAME]`: one line for each function.
- `ricemath search <words>`: functions that match the words.
- `ricemath describe <library>.<function>`: summary, signature, inputs.
- `ricemath call <library>.<function> name=value ... [--variant V]`: one call. Prints the result.
- `ricemath convert <value> <from_unit> <to_unit>`: convert a value between units.
- `ricemath batch <library>.<function> [name=value ...] --csv FILE`: one call for each CSV row. The first line of the file names the inputs. Prints CSV with the columns `result`, `result_unit` and `error`.

Add `--json` to a command to get one JSON object. The libraries are in `reference/`: one file for each library.

## Examples

Find a function:

```
$ ricemath search reynolds number
fluid-particles.packed_bed_reynolds_number: Tells you if the flow between the grains of a packed bed is smooth or turbulent.
fluid-particles.particle_reynolds_number: Tells you if the flow around a moving particle is smooth or turbulent.
fluid-particles.terminal_reynolds_number: Finds the Reynolds number of a particle that falls at its steady speed.
dimensional.reynolds: the Reynolds (from dynamic or kinematic viscosity), Mach, Froude and Euler numbers
dimensional.reynolds_kinematic: the Reynolds (from dynamic or kinematic viscosity), Mach, Froude and Euler numbers
fluid-network.reynolds: Tells you if the flow in a full pipe is smooth or turbulent.
fluid-particles.chitester_minimum_fluidization_reynolds: Tells you at which flow the bed starts to float, with the fit of Chitester and others.
fluid-particles.ergun_minimum_fluidization_reynolds: Tells you at which flow the bed starts to float, when you know the grain shape and the bed voidage.
fluid-particles.grace_minimum_fluidization_reynolds: Tells you at which flow the bed starts to float, with the fit of Grace.
fluid-particles.wen_yu_minimum_fluidization_reynolds: Tells you at which flow the bed starts to float, with the fit of Wen and Yu.
dimensional.stokes_number: Rossby, Ekman, Cauchy, Stokes and Hartmann numbers
cgt.thermograph_of_number: Builds the thermograph of a surreal number.
fluid-channel.froude_number: Tells you how fast the water moves compared with a small surface wave, when you know the depth and the discharge.
fluid-particles.archimedes_number: Tells you how strongly gravity drives a particle through a fluid, compared with the drag of the fluid.
fluid-twophase.two_phase_froude_number: Tells you how strong the push of the flow is compared to gravity, for the mixture.
fluid-twophase.two_phase_weber_number: Tells you how strong the push of the flow is compared to surface tension, for the mixture.
graph-invariants.chromatic_number: Tells you the fewest colours that colour the graph properly.
graph-invariants.clique_number: Tells you the size of the largest clique.
graph-invariants.independence_number: Tells you the size of the largest independent set.
knots.linking_number: Tells you how many times two loops of a link wind around each other.
```

Read the inputs:

```
$ ricemath describe dimensional.reynolds
dimensional.reynolds: the Reynolds (from dynamic or kinematic viscosity), Mach, Froude and Euler numbers
rust signature: pub fn reynolds<T: Float>(rho: T, v: T, l: T, mu: T) -> Result<T, Error>
inputs: rho: float, v: float, l: float, mu: float
```

Call it (water, 2 m/s, 0.05 m pipe, 0.001 Pa*s):

```
$ ricemath call dimensional.reynolds rho=1000 v=2 l=0.05 mu=0.001
100000.0
```

Expanded uncertainty for u_c = 0.5, coverage 0.95, 10 degrees of freedom:

```
$ ricemath call gum.expanded_uncertainty u_c=0.5 p=0.95 nu=10
1.1140694259931374
```

Convert units:

```
$ ricemath convert 30 psi Pa
206842.71879505084 Pa
```

## How to read an error

An error is one line: `<ErrorName>: <message>`. With `--json` it is an object that has the field `error`. The message names the input that is wrong. Fix that input and call again. Do not guess a value.

```
$ ricemath call dimensional.reynolds rho=1000 v=2 l=0.05 mu=0
InvalidInputError: invalid_input: mu: must be finite and greater than 0
```

Exit codes: 0 good, 1 library or input error, 2 usage error, 3 limit error, 4 library not installed.

## What to tell the user

- The library name and the function, for example `dimensional.reynolds`.
- The inputs, each with its unit.
- The uncertainty, when the function gives one. If it gives none, say so.
- The result with its unit.
