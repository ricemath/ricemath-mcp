# Units

The unit tools read a unit text such as `kg*m/s^2`, `W/(m^2*K)` or `mi/h`. The signs are `*`, `/`, `^` with a whole
number, and parentheses. `·`, `²`, `³`, `Ω`, `°C` and `°F` also work.

The library `units-glue` reads each text first. The units below are an addition for the texts that it does not know. An
addition never changes a unit of the library. The definitions come from NIST Special Publication 811, Appendix B.8, the
SI Brochure (9th edition) and IAU 2015 Resolution B2; `python/ricemath_core/units.py` gives the source of each one.

| Units | Definition |
|---|---|
| `yd`, `nmi` | 0.9144 m, 1852 m |
| `au` or `AU`, `ly`, `pc` | 149597870700 m, light in 365.25 days, 648000/pi au |
| `acre`, `ha` | 43560 ft^2 (4046.8564224 m^2), 10000 m^2 |
| `oz`, `t` or `tonne`, `short_ton`, `long_ton` | 1/16 lb, 1000 kg, 2000 lb, 2240 lb |
| `qt`, `pt`, `fl_oz` or `fl oz` | 1/4, 1/8 and 1/128 of `gal`, the US liquid gallon |
| `sec`, `hr`, `day`, `week`, `julian_year` | 1 s, 3600 s, 86400 s, 7 days, 365.25 days |
| `mph`, `kph`, `kn` or `knot` | 1 mi/h, 1 km/h, 1 nmi/h |
| `rpm` | see below |
| `arcmin`, `arcsec` | 1/60 and 1/3600 of a degree |
| `kgf`, `ozf`, `kip` | 9.80665 N, 1/16 lbf, 1000 lbf |
| `ksi`, `psf`, `inHg` | 1000 psi, 1 lbf/ft^2, 25.4 mmHg |
| `BTU` | the same as `Btu` (IT), 1055.05585262 J |
| `cal` or `cal_th`, `eV`, `Wh` | 4.184 J, 1.602176634e-19 J, 3600 J |
| `Ah` | 3600 C |
| `gpm`, `cfm` | 1 US gal/min, 1 ft^3/min |

`cal`, `eV`, `Wh`, `Ah`, `pc` and `ly` take the usual prefixes, for example `kcal`, `MeV` and `mAh`.

## Units with more than one meaning

When a unit has more than one meaning, the answer has the key `note`, which says what was used. `oz` is a mass, `cal` is
the thermochemical calorie (the IT calorie is `cal_IT`), and `acre` uses the foot of 0.3048 m.

These texts are refused, and the error says what to write: `ton`, `year`, `yr`, `cup`, `Cal`, `kt`, `inH2O`.

## Turns and radians

One turn is 2 pi radians, so `rpm` has two meanings:

- To `rad/s`, `deg/s` or another unit with an angle, 1 `rpm` is 2 pi/60 rad/s.
- To `Hz`, `1/s` or `1/min`, 1 `rpm` is one turn in a minute, 1/60 Hz.

The answer has a note that gives both. Other mixtures, such as `N*m*rpm` to `W`, are refused: write `rad/s`.
A radian counts as 1, so `rad/s` to `Hz` keeps its number. The answer has a note, because the frequency of a turning
body is that number divided by 2 pi.

## Temperatures

`degC` and `degF` convert with their offset. They cannot be a part of a larger unit. For a temperature difference write
`K`, `delta_degC` or `delta_degF`.
