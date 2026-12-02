# Simply supported beam

This independent mechanics module uses linear Euler-Bernoulli theory:
constant EI, small displacements, no shear deformation, and end pin/roller
supports. It is not a CFD solver. Units are meters, newtons and pascals.
Point forces and a full-span uniform load can be superposed. Downward loads
and displacement are positive; sagging moment is positive. Rotation is the
derivative of downward displacement, returned in radians.

For length L, uniform load q and point forces Pj at aj:
RB = qL/2 + sum(Pj aj/L), RA = qL + sum(Pj) - RB.
V(x) = RA - qx - sum(Pj H(x-aj)).
M(x) = RA x - q x^2/2 - sum(Pj max(x-aj,0)).
With downward displacement w, EI w'' = -M. Integrating twice and imposing
w(0)=w(L)=0 gives the exact piecewise cubic/quartic expressions in code.
Rotation is w'. Diagrams use sampled exact expressions, not finite differences.
Reported maxima are sampled, so arbitrary load cases may need finer sampling.
Shear is discontinuous at point forces and uses its right-hand value; at the
right support the value is taken inside the span before the support jump.

The demo uses a 2 m steel tube (height 60 mm, width 40 mm, wall 3 mm),
E=200 GPa, density 7850 kg/m^3 and a centered mass of 100 kg with g=9.81.
Self weight is included. I=(b h^3-(b-2t)(h-2t)^3)/12, W=I/(h/2),
and bending stress is M/W. Ideal sharp corners are assumed; actual rolled
profiles require manufacturer section properties. This is an elastic bending
calculation, not a check of connections, local buckling or allowable loads.
The plot separates uniform-load and point-force units and shows V, M,
rotation in degrees and downward deflection in millimeters.

Run `python -m examples.beam1d_demo` or add `--save beam_diagrams.png`.
The previous heat and mesh demonstrations remain available.

## End restraints

Short launch: `.\.venv\Scripts\python.exe beam.py --left fixed --right free`.
Choose `pin`, `roller`, `fixed` or `free` independently at each end.
Pin and roller both constrain transverse displacement only in this bending
model; axial motion is not modeled. Fixed restrains displacement and rotation.
Free has no support force or moment. Unstable arrangements are rejected.
Defaults remain pin/roller. End reaction moments are reported, positive
clockwise (consistent with positive downward-displacement rotation).
Four integration constants are solved from end displacement, rotation,
moment or shear conditions. The previous simply supported restriction is
superseded; all other Euler-Bernoulli assumptions still apply.
