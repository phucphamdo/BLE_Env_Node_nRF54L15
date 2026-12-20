#!/usr/bin/env python3
"""
2.4 GHz Coplanar Waveguide with Ground (CPWG) Impedance Verification Suite
===========================================================================
Cross-verifies characteristic impedance Z0 and effective permittivity eps_eff
of the BLE_Env_Node_nRF54L15 2-layer FR-4 antenna feedline (W=0.77 mm, S=0.20 mm)
using TWO independent electromagnetic formulations:
  1. Conformal Mapping Elliptic-Integral Analytical Model (Simons / Hilberg / Gupta)
  2. 2D Finite-Difference Method (FDM) Electrostatic Laplace Solver (SciPy Sparse)

Supports --tolerance-sweep to evaluate worst-case FR-4 thickness & dielectric
manufacturing corners.
"""

import argparse
import math
import sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

EPS0 = 8.8541878128e-12
C0 = 299792458.0


def hilberg_k_over_kp(k: float) -> float:
    """Hilberg closed-form ratio K(k)/K'(k) with relative error < 3e-6."""
    if k >= 1.0 / math.sqrt(2.0):
        return (1.0 / math.pi) * math.log(2.0 * (1.0 + math.sqrt(k)) / (1.0 - math.sqrt(k)))
    kp = math.sqrt(1.0 - k * k)
    return math.pi / math.log(2.0 * (1.0 + math.sqrt(kp)) / (1.0 - math.sqrt(kp)))


def analytical_cpwg(w_mm: float, s_mm: float, h_mm: float = 1.53, er: float = 4.5, t_mm: float = 0.03556):
    """Returns (Z0_zero_thickness, Z0_gupta_thickness, eps_eff)."""
    results = []
    for use_thickness in (False, True):
        delta = (1.25 * t_mm / math.pi) * (1.0 + math.log(4.0 * math.pi * w_mm / t_mm)) if use_thickness else 0.0
        a = 0.5 * (w_mm + delta)
        b = a + s_mm - delta
        k = a / b
        k1 = math.tanh(math.pi * a / (2.0 * h_mm)) / math.tanh(math.pi * b / (2.0 * h_mm))
        r0 = hilberg_k_over_kp(k)
        r1 = hilberg_k_over_kp(k1)
        q = r1 / r0
        eeff = (1.0 + er * q) / (1.0 + q)
        z0 = (60.0 * math.pi / math.sqrt(eeff)) / (r0 + r1)
        results.append((z0, eeff))
    return results[0][0], results[1][0], results[1][1]


def fdm_laplace_cpwg(
    w_mm: float = 0.77,
    s_mm: float = 0.20,
    h_mm: float = 1.53,
    t_mm: float = 0.03556,
    er: float = 4.5,
    mask: bool = True,
    m_mm: float = 0.02,
    er_m: float = 3.8,
    domain_x: float = 4.0,
    domain_y: float = 4.0,
):
    """Solves 2D Laplace equation div(eps * grad(phi)) = 0 on half-symmetry cross-section."""
    def solve_capacitance(eps_sub: float, eps_mask: float) -> float:
        dx = t_mm / 3.0
        jh = round(h_mm / dx)
        jt = 3
        jm = max(1, round(m_mm / dx))
        iw = round((w_mm / 2.0) / dx)
        isg = round(s_mm / dx)
        nx = round(domain_x / dx)
        ny = jh + jt + jm + round(domain_y / dx)

        eps_grid = np.ones((nx, ny))
        eps_grid[:, :jh] = eps_sub
        if mask:
            eps_grid[:, jh : jh + jt + jm] = eps_mask

        nodes = (nx + 1) * (ny + 1)
        idx = lambda i, j: i * (ny + 1) + j
        ii, jj = np.meshgrid(np.arange(nx + 1), np.arange(ny + 1), indexing="ij")

        ep = np.pad(eps_grid, ((0, 0), (1, 1)), mode="edge")
        eh = 0.5 * (ep[:, :-1] + ep[:, 1:])
        eq = np.pad(eps_grid, ((1, 1), (0, 0)), mode="edge")
        ev = 0.5 * (eq[:-1, :] + eq[1:, :])
        ev[0, :] *= 0.5  # Neumann symmetry boundary at x = 0

        a1 = idx(ii[:-1, :], jj[:-1, :]).ravel()
        b1 = idx(ii[1:, :], jj[1:, :]).ravel()
        w1 = eh.ravel()
        a2 = idx(ii[:, :-1], jj[:, :-1]).ravel()
        b2 = idx(ii[:, 1:], jj[:, 1:]).ravel()
        w2 = ev.ravel()

        r = np.concatenate([a1, b1, a2, b2])
        c = np.concatenate([b1, a1, b2, a2])
        v = np.concatenate([w1, w1, w2, w2])
        a_off = sp.coo_matrix((-v, (r, c)), shape=(nodes, nodes)).tocsr()
        deg = -np.asarray(a_off.sum(axis=1)).ravel()
        mat = a_off + sp.diags(deg)

        phi = np.zeros(nodes)
        known = np.zeros(nodes, dtype=bool)
        known[idx(ii[:, 0], jj[:, 0])] = True
        known[idx(ii[nx, :], jj[nx, :])] = True
        known[idx(ii[:, ny], jj[:, ny])] = True

        cu = (jj >= jh) & (jj <= jh + jt)
        sig = cu & (ii <= iw)
        gnd = cu & (ii >= iw + isg)
        known[idx(ii[sig], jj[sig])] = True
        phi[idx(ii[sig], jj[sig])] = 1.0
        known[idx(ii[gnd], jj[gnd])] = True

        u_idx = np.where(~known)[0]
        k_idx = np.where(known)[0]
        rhs = -mat[u_idx][:, k_idx] @ phi[k_idx]
        phi[u_idx] = spl.spsolve(mat[u_idx][:, u_idx].tocsc(), rhs)

        dh = phi[idx(ii[1:, :], jj[1:, :])] - phi[idx(ii[:-1, :], jj[:-1, :])]
        dv = phi[idx(ii[:, 1:], jj[:, :-1] + 1)] - phi[idx(ii[:, :-1], jj[:, :-1])]
        return 2.0 * EPS0 * float(np.sum(eh * dh.reshape(eh.shape) ** 2) + np.sum(ev * dv.reshape(ev.shape) ** 2))

    c_diel = solve_capacitance(er, er_m)
    c_air = solve_capacitance(1.0, 1.0)
    z0 = 1.0 / (C0 * math.sqrt(c_diel * c_air))
    eeff = c_diel / c_air
    return z0, eeff


def match_metrics(z0_ohm: float):
    gamma = abs((z0_ohm - 50.0) / (z0_ohm + 50.0))
    s11_db = 20.0 * math.log10(max(gamma, 1e-9))
    vswr = (1.0 + gamma) / (1.0 - gamma)
    return gamma, s11_db, vswr


def run_tolerance_sweep(verify: bool = False) -> int:
    corners = [
        ("Nominal (Typ Fab)",  0.77, 0.20, 1.53, 4.50),
        ("Low-Z Corner (+tol)", 0.79, 0.18, 1.38, 4.73),
        ("High-Z Corner (-tol)", 0.75, 0.22, 1.68, 4.28),
    ]
    print("\n=== FR-4 Manufacturing Tolerance Corner Sweep (2D FDM Laplace, w/ Solder Mask) ===")
    print(f"{'Corner Case':<22} | {'W (mm)':>6} | {'S (mm)':>6} | {'h (mm)':>6} | {'er':>4} | {'Z0 (Ohm)':>8} | {'eps_eff':>7} | {'S11 (dB)':>8} | {'VSWR':>7}")
    print("-" * 101)
    worst_vswr = 1.0
    for label, w, s, h, er in corners:
        z0, eeff = fdm_laplace_cpwg(w_mm=w, s_mm=s, h_mm=h, er=er, mask=True)
        _, s11_db, vswr = match_metrics(z0)
        worst_vswr = max(worst_vswr, vswr)
        print(f"{label:<22} | {w:>6.2f} | {s:>6.2f} | {h:>6.2f} | {er:>4.2f} | {z0:>8.2f} | {eeff:>7.3f} | {s11_db:>8.1f} | {vswr:>5.3f}:1")

    if verify:
        if worst_vswr >= 1.35:
            print(f"FAIL: Worst-case corner VSWR {worst_vswr:.3f}:1 >= 1.35:1!", file=sys.stderr)
            return 1
        print(f"PASS: Worst-case manufacturing corner VSWR = {worst_vswr:.3f}:1 (< 1.35:1 target).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="2.4 GHz CPWG RF Transmission Line Verification")
    parser.add_argument("--width", type=float, default=0.77, help="Signal trace width W in mm (default: 0.77)")
    parser.add_argument("--gap", type=float, default=0.20, help="Coplanar ground gap S in mm (default: 0.20)")
    parser.add_argument("--verify", action="store_true", help="Assert target 50-Ohm impedance compliance for CI")
    parser.add_argument("--tolerance-sweep", action="store_true", help="Run 2D FDM FR-4 manufacturing corner sweep")
    args = parser.parse_args()

    z0_thin, z0_thick, _ = analytical_cpwg(args.width, args.gap)
    z0_fdm, eeff_fdm = fdm_laplace_cpwg(w_mm=args.width, s_mm=args.gap, mask=True)
    gamma, s11_db, vswr = match_metrics(z0_fdm)

    print("=== 2.4 GHz CPWG RF Feedline Impedance Report ===")
    print(f"Geometry          : W = {args.width:.2f} mm, S = {args.gap:.2f} mm, h = 1.53 mm (FR-4 er=4.5, 1 oz Cu)")
    print(f"Analytical Bounds : [{z0_thick:.2f}, {z0_thin:.2f}] Ohm (Conformal Mapping w/ Gupta thickness)")
    print(f"2D FDM Laplace    : Z0 = {z0_fdm:.2f} Ohm | eps_eff = {eeff_fdm:.3f} (with 20 um solder mask er=3.8)")
    print(f"50-Ohm Match      : |Gamma| = {gamma:.4f} | Return Loss S11 = {s11_db:.1f} dB | VSWR = {vswr:.3f}:1")

    if args.verify:
        if abs(z0_fdm - 50.0) > 2.5:
            print(f"FAIL: Z0 = {z0_fdm:.2f} Ohm deviates > 2.5 Ohm from 50.0 Ohm target!", file=sys.stderr)
            return 1
        print("PASS: RF CPWG feedline meets 50-Ohm characteristic impedance specification (VSWR < 1.10).")

    if args.tolerance_sweep:
        rc = run_tolerance_sweep(verify=args.verify)
        if rc != 0:
            return rc

    return 0


if __name__ == "__main__":
    sys.exit(main())
