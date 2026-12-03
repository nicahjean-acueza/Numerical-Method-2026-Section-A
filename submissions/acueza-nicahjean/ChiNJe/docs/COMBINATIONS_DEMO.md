# Portal Frame Load Combinations

> Educational demonstration on a controlled benchmark structure. Not a code-compliance check. NSCP items marked in docs/NSCP_BASIS.md.

All results use SI units: displacement m/rad, force N, moment N·m. Positive global X is right, positive global Z is up; downward beam load is negative local q_z. Member axial force is tension positive.

## Combinations

| ID | Description | Factors |
|---|---|---|
| C203-1 | 1.4D | D=1.4 |
| C203-2 | 1.2D + 1.6L | D=1.2, L=1.6 |
| C203-3 | 1.2D + 1.0L | D=1.2, L=1 |
| C203-3W+W | 1.2D + 0.5W (+W) | D=1.2, W=0.5 |
| C203-3W-W | 1.2D + 0.5W (-W) | D=1.2, W=-0.5 |
| C203-4+W | 1.2D + 1.0W + 1.0L (+W) | D=1.2, W=1, L=1 |
| C203-4-W | 1.2D + 1.0W + 1.0L (-W) | D=1.2, W=-1, L=1 |
| C203-5+E | 1.2D + 1.0E + 1.0L (+E) | D=1.2, E=1, L=1 |
| C203-5-E | 1.2D + 1.0E + 1.0L (-E) | D=1.2, E=-1, L=1 |
| C203-6+W | 0.9D + 1.0W (+W) | D=0.9, W=1 |
| C203-6-W | 0.9D + 1.0W (-W) | D=0.9, W=-1 |
| C203-7+E | 0.9D + 1.0E (+E) | D=0.9, E=1 |
| C203-7-E | 0.9D + 1.0E (-E) | D=0.9, E=-1 |

## Selected case results

| Case | Node B ux (m) | Node B uz (m) | Support A fx (N) | Support A fz (N) |
|---|---:|---:|---:|---:|
| D | 7.39515917e-22 | -7.704775e-06 | -6.18362149e-16 | 26966.7125 |
| L | 1.21452178e-06 | -5.76e-06 | 4048.40594 | 14400 |
| W | 0.00533746977 | 2.13302997e-06 | -10003.936 | -5332.57492 |
| E | 0.00266873488 | 1.06651498e-06 | -5001.96798 | -2666.28746 |

## Envelope

| Quantity | Component | Extremum | Value | Combination | Entity | Unit |
|---|---|---|---:|---|---|---|
| nodes | ux | min | -0.00533746977 | C203-6-W | 2 | m or rad |
| nodes | ux | max | 0.00533868429 | C203-4+W | 2 | m or rad |
| nodes | uy | min | 0 | C203-1 | 1 | m or rad |
| nodes | uy | max | 0 | C203-1 | 1 | m or rad |
| nodes | uz | min | -1.846173e-05 | C203-2 | 2 | m or rad |
| nodes | uz | max | 0 | C203-1 | 1 | m or rad |
| nodes | rx | min | 0 | C203-1 | 1 | m or rad |
| nodes | rx | max | 0 | C203-1 | 1 | m or rad |
| nodes | ry | min | -0.00167506697 | C203-4-W | 3 | m or rad |
| nodes | ry | max | 0.00167675381 | C203-4+W | 2 | m or rad |
| nodes | rz | min | 0 | C203-1 | 1 | m or rad |
| nodes | rz | max | 0 | C203-1 | 1 | m or rad |
| reactions | fx | min | -14044.47 | C203-4+W | 4 | N or N·m |
| reactions | fx | max | 14052.3419 | C203-4-W | 1 | N or N·m |
| reactions | fy | min | 0 | C203-1 | 1 | N or N·m |
| reactions | fy | max | 0 | C203-1 | 1 | N or N·m |
| reactions | fz | min | 18937.4663 | C203-6+W | 1 | N or N·m |
| reactions | fz | max | 55400.055 | C203-2 | 1 | N or N·m |
| reactions | mx | min | 0 | C203-1 | 1 | N or N·m |
| reactions | mx | max | 0 | C203-1 | 1 | N or N·m |
| reactions | my | min | -29386.4752 | C203-4+W | 4 | N or N·m |
| reactions | my | max | 29408.9663 | C203-4-W | 1 | N or N·m |
| reactions | mz | min | 0 | C203-1 | 1 | N or N·m |
| reactions | mz | max | 0 | C203-1 | 1 | N or N·m |
| members | axial_i | min | -46154.325 | C203-2 | 1 | N |
| members | axial_i | max | 9996.06405 | C203-6-W | 2 | N |
| members | axial_j | min | -46154.325 | C203-2 | 1 | N |
| members | axial_j | max | 9996.06405 | C203-6-W | 2 | N |
| member_end_actions | i[0] | min | -9996.06405 | C203-6-W | 2 | N or N·m |
| member_end_actions | i[0] | max | 46154.325 | C203-2 | 1 | N or N·m |
| member_end_actions | i[1] | min | -14044.47 | C203-4+W | 3 | N or N·m |
| member_end_actions | i[1] | max | 14052.3419 | C203-4-W | 1 | N or N·m |
| member_end_actions | i[2] | min | -5332.57492 | C203-6+W | 2 | N or N·m |
| member_end_actions | i[2] | max | 23040 | C203-2 | 2 | N or N·m |
| member_end_actions | i[3] | min | 0 | C203-1 | 1 | N or N·m |
| member_end_actions | i[3] | max | 0 | C203-1 | 1 | N or N·m |
| member_end_actions | i[4] | min | -26800.4012 | C203-4-W | 2 | N or N·m |
| member_end_actions | i[4] | max | 16002.223 | C203-6+W | 2 | N or N·m |
| member_end_actions | i[5] | min | -29386.4752 | C203-4+W | 3 | N or N·m |
| member_end_actions | i[5] | max | 29408.9663 | C203-4-W | 1 | N or N·m |
| member_end_actions | j[0] | min | -46154.325 | C203-2 | 1 | N or N·m |
| member_end_actions | j[0] | max | 9996.06405 | C203-6-W | 2 | N or N·m |
| member_end_actions | j[1] | min | -14052.3419 | C203-4-W | 1 | N or N·m |
| member_end_actions | j[1] | max | 14044.47 | C203-4+W | 3 | N or N·m |
| member_end_actions | j[2] | min | -5332.57492 | C203-6-W | 2 | N or N·m |
| member_end_actions | j[2] | max | 23040 | C203-2 | 2 | N or N·m |
| member_end_actions | j[3] | min | 0 | C203-1 | 1 | N or N·m |
| member_end_actions | j[3] | max | 0 | C203-1 | 1 | N or N·m |
| member_end_actions | j[4] | min | -15993.2265 | C203-6-W | 2 | N or N·m |
| member_end_actions | j[4] | max | 26791.4048 | C203-4+W | 2 | N or N·m |
| member_end_actions | j[5] | min | -26791.4048 | C203-4+W | 3 | N or N·m |
| member_end_actions | j[5] | max | 26800.4012 | C203-4-W | 1 | N or N·m |
