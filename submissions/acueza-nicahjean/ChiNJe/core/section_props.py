import math

def chs_from_area(area, d_over_t=20.0):
    D = math.sqrt(area * d_over_t**2 / (math.pi * (d_over_t - 1.0)))
    t = D / d_over_t
    d = D - 2.0 * t
    I = math.pi * (D**4 - d**4) / 64.0
    return {"D": D, "t": t, "A": math.pi * (D**2 - d**2) / 4.0,
            "Iy": I, "Iz": I, "J": 2.0 * I}


def scale_a0_to_mass(group_ratios, group_lengths, target_mass, density=7850.0):
    weighted = sum(group_ratios[g] * L for g, L in group_lengths.items())
    return target_mass / (density * weighted)