# units-glue

Made by tools/gen_skill.py. Do not edit.

- `units-glue.arguments`: the stated units of the arguments of the functions of other ricemath crates (generated from their spec files), and the exact map from a caller unit to a stated unit. Inputs: krate, function, variant.
- `units-glue.check_argument`: the stated units of the arguments of the functions of other ricemath crates (generated from their spec files), and the exact map from a caller unit to a stated unit. Inputs: argument, unit.
- `units-glue.conversion`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: from_, to.
- `units-glue.convert`: the value of a quantity in another unit of the same dimension, for f32 and f64 (stable form (value - zero) * ratio) and exactly for a rational value. Inputs: value, from_, to.
- `units-glue.convert_exact`: the value of a quantity in another unit of the same dimension, for f32 and f64 (stable form (value - zero) * ratio) and exactly for a rational value. Inputs: value, from_, to.
- `units-glue.convert_slice`: a conversion object with the rounded ratio and zero point for many values, and the conversion of a slice in place (all or nothing). Inputs: see describe.
- `units-glue.convert_text`: the unit of a unit text (kg*m/s^2, W/(m^2*K), lbf/in^2, BTU_IT/(h*ft^2*delta_degF)) with typed errors at byte positions, and the conversion of a value between two unit texts. Inputs: value, from_, to.
- `units-glue.converter`: a conversion object with the rounded ratio and zero point for many values, and the conversion of a slice in place (all or nothing). Inputs: see describe.
- `units-glue.factor_value`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: u.
- `units-glue.find_argument`: the stated units of the arguments of the functions of other ricemath crates (generated from their spec files), and the exact map from a caller unit to a stated unit. Inputs: krate, function, variant, name.
- `units-glue.find_prefix`: the unit of one symbol: an exact symbol of the unit table, or an SI prefix and a symbol that takes a prefix; the prefix of a symbol. Inputs: symbol.
- `units-glue.find_unit`: the unit of one symbol: an exact symbol of the unit table, or an SI prefix and a symbol that takes a prefix; the prefix of a symbol. Inputs: symbol.
- `units-glue.format_base`: the SI base form of a dimension (kg*m^-1*s^-2) into a caller buffer, and the symbol of the first table row equal to a unit. Inputs: d, buf.
- `units-glue.parse_unit`: the unit of a unit text (kg*m/s^2, W/(m^2*K), lbf/in^2, BTU_IT/(h*ft^2*delta_degF)) with typed errors at byte positions, and the conversion of a value between two unit texts. Inputs: text.
- `units-glue.power`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: u, k.
- `units-glue.product`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: a, b.
- `units-glue.quotient`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: a, b.
- `units-glue.raise_sample`: no summary in the catalog. Inputs: kind, position, index.
- `units-glue.root`: products, quotients, integer powers and exact roots of units; the factor of a unit as f32 or f64; the exact map between two units of one dimension. Inputs: u, n.
- `units-glue.symbol_of`: the SI base form of a dimension (kg*m^-1*s^-2) into a caller buffer, and the symbol of the first table row equal to a unit. Inputs: u.
