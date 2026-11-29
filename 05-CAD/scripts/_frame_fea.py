"""3D beam-element frame solver: statics and modes for a welded space frame.

Written 2026-09-10, after the solid-tetrahedron route was tried on the frame
and abandoned. THE REASON IS WORTH KEEPING, because it is a modelling choice
rather than a software one.

The frame is 28 square hollow sections with 5 mm walls on a 1.3 m footprint.
A tetrahedral mesh of that has to resolve a 5 mm wall, so either the element
size is comparable to the wall and the through-thickness bending is
unresolved (the answer is then wrong everywhere, quietly), or the element
size is a fraction of the wall and the mesh runs to millions of elements on a
structure whose behaviour is entirely captured by beam theory. The first
attempt at S4 used an 11 mm minimum element on a 5 mm wall, which is the bad
half of that trade, and it had not finished after several minutes.

A welded space frame is what 3D beam elements are FOR. They also give member
END FORCES directly, and "the worst-loaded member" in `SIMULATION.md`'s S4
description is a member force, not a contour plot.

WHAT THIS IS. Standard 12-degree-of-freedom 3D Euler-Bernoulli frame element,
consistent mass matrix, rigid welded joints. Axial, both bending planes,
torsion.

WHAT IT IS NOT. No shear deformation (Timoshenko), no local buckling of the
tube wall, no weld detail, no joint flexibility. For a frame whose members are
short and stocky the first of those is the one that matters most, and it makes
the frame slightly STIFFER than reality, so reported frequencies are an upper
bound and reported deflections a lower one. Stated rather than assumed.

VALIDATED in `05-CAD/studies/S0b_frame_validation.py` against closed-form
cantilever and portal results before S4 uses it.
"""
import math

import numpy as np


def section_properties(outer, wall):
    """Square hollow section about its own centroid."""
    b = outer
    bi = outer - 2 * wall
    A = b ** 2 - bi ** 2
    I = (b ** 4 - bi ** 4) / 12.0
    # Torsion constant for a thin-walled closed square, Bredt: J = 4 Am^2 t / s
    am = (b - wall) ** 2
    s = 4 * (b - wall)
    J = 4 * am ** 2 * wall / s
    return {"A": A, "Iy": I, "Iz": I, "J": J}


def _element_matrices(L, E, G, sec, rho):
    A, Iy, Iz, J = sec["A"], sec["Iy"], sec["Iz"], sec["J"]
    k = np.zeros((12, 12))
    EA, GJ = E * A / L, G * J / L
    k[0, 0] = k[6, 6] = EA
    k[0, 6] = k[6, 0] = -EA
    k[3, 3] = k[9, 9] = GJ
    k[3, 9] = k[9, 3] = -GJ
    for I, (t1, r1, t2, r2), sign in ((Iz, (1, 5, 7, 11), 1),
                                      (Iy, (2, 4, 8, 10), -1)):
        a = 12 * E * I / L ** 3
        b = 6 * E * I / L ** 2 * sign
        c = 4 * E * I / L
        d = 2 * E * I / L
        idx = [t1, r1, t2, r2]
        sub = np.array([[a, b, -a, b],
                        [b, c, -b, d],
                        [-a, -b, a, -b],
                        [b, d, -b, c]])
        for i in range(4):
            for j in range(4):
                k[idx[i], idx[j]] += sub[i, j]

    # Consistent mass matrix, translational and rotary terms.
    m = np.zeros((12, 12))
    mL = rho * A * L
    m[0, 0] = m[6, 6] = mL / 3
    m[0, 6] = m[6, 0] = mL / 6
    rp = rho * J * L
    m[3, 3] = m[9, 9] = rp / 3
    m[3, 9] = m[9, 3] = rp / 6
    for _, (t1, r1, t2, r2), sign in ((Iz, (1, 5, 7, 11), 1),
                                      (Iy, (2, 4, 8, 10), -1)):
        idx = [t1, r1, t2, r2]
        sub = mL / 420 * np.array(
            [[156, 22 * L * sign, 54, -13 * L * sign],
             [22 * L * sign, 4 * L ** 2, 13 * L * sign, -3 * L ** 2],
             [54, 13 * L * sign, 156, -22 * L * sign],
             [-13 * L * sign, -3 * L ** 2, -22 * L * sign, 4 * L ** 2]])
        for i in range(4):
            for j in range(4):
                m[idx[i], idx[j]] += sub[i, j]
    return k, m


def _transform(p0, p1):
    d = np.array(p1) - np.array(p0)
    L = float(np.linalg.norm(d))
    x = d / L
    up = np.array([0.0, 0.0, 1.0])
    if abs(float(np.dot(x, up))) > 0.999:
        up = np.array([0.0, 1.0, 0.0])
    z = np.cross(x, up)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    R = np.vstack([x, y, z])
    T = np.zeros((12, 12))
    for b in range(4):
        T[3 * b:3 * b + 3, 3 * b:3 * b + 3] = R
    return L, T


class Frame:
    """Nodes are deduplicated by position to a 1 mm tolerance."""

    def __init__(self, E=200_000.0, nu=0.3, rho=7.85e-6):
        self.E, self.nu, self.rho = E, nu, rho
        self.G = E / (2 * (1 + nu))
        self.nodes = []
        self.elements = []

    def node(self, p, tol=1.0):
        for i, q in enumerate(self.nodes):
            if math.dist(p, q) < tol:
                return i
        self.nodes.append(tuple(float(v) for v in p))
        return len(self.nodes) - 1

    def member(self, p0, p1, outer, wall, tag="main"):
        a, b = self.node(p0), self.node(p1)
        if a == b:
            raise ValueError("zero length member after node merging")
        self.elements.append({"a": a, "b": b, "tag": tag,
                              "sec": section_properties(outer, wall),
                              "outer": outer, "wall": wall,
                              "L": math.dist(self.nodes[a], self.nodes[b])})

    # ── assembly ───────────────────────────────────────────────────────────
    def _assemble(self):
        from scipy.sparse import coo_matrix
        n = len(self.nodes) * 6
        rows, cols, kv, mv = [], [], [], []
        for e in self.elements:
            p0, p1 = self.nodes[e["a"]], self.nodes[e["b"]]
            L, T = _transform(p0, p1)
            e["L"], e["T"] = L, T
            k, m = _element_matrices(L, self.E, self.G, e["sec"], self.rho)
            ke = T.T @ k @ T
            me = T.T @ m @ T
            dofs = np.array([6 * e["a"] + i for i in range(6)]
                            + [6 * e["b"] + i for i in range(6)])
            rows.append(np.repeat(dofs, 12))
            cols.append(np.tile(dofs, 12))
            kv.append(ke.ravel())
            mv.append(me.ravel())
        K = coo_matrix((np.concatenate(kv),
                        (np.concatenate(rows), np.concatenate(cols))),
                       shape=(n, n)).tocsr()
        M = coo_matrix((np.concatenate(mv),
                        (np.concatenate(rows), np.concatenate(cols))),
                       shape=(n, n)).tocsr()
        return K, M

    def solve(self, fixed_nodes, loads):
        """loads: {node_index: (Fx, Fy, Fz)} in N. Returns displacements."""
        from scipy.sparse.linalg import spsolve
        K, _ = self._assemble()
        n = len(self.nodes) * 6
        f = np.zeros(n)
        for i, F in loads.items():
            for c in range(3):
                f[6 * i + c] += F[c]
        free = np.ones(n, dtype=bool)
        for i in fixed_nodes:
            free[6 * i:6 * i + 6] = False
        u = np.zeros(n)
        u[free] = spsolve(K[free][:, free], f[free])
        self.u = u
        return u

    def member_stresses(self):
        """Peak axial + bending stress in each member, from its end forces."""
        out = []
        for e in self.elements:
            dofs = np.array([6 * e["a"] + i for i in range(6)]
                            + [6 * e["b"] + i for i in range(6)])
            ue = e["T"] @ self.u[dofs]
            k, _ = _element_matrices(e["L"], self.E, self.G, e["sec"],
                                     self.rho)
            fe = k @ ue
            A = e["sec"]["A"]
            Z = e["sec"]["Iy"] / (e["outer"] / 2)
            axial = abs(fe[0]) / A
            # Worst end moment in either bending plane.
            m_end = max(abs(fe[4]), abs(fe[5]), abs(fe[10]), abs(fe[11]))
            bend = m_end / Z
            tors = abs(fe[3]) / (2 * (e["outer"] - e["wall"]) ** 2 * e["wall"])
            sigma = axial + bend
            vm = math.sqrt(sigma ** 2 + 3 * tors ** 2)
            out.append({"tag": e["tag"], "a": e["a"], "b": e["b"],
                        "L": e["L"], "axial_N": float(fe[0]),
                        "M_max_Nmm": float(m_end), "sigma_axial": axial,
                        "sigma_bend": bend, "tau_torsion": tors,
                        "von_mises": vm})
        return out

    def modes(self, fixed_nodes, n_modes=6, extra_mass=None,
              return_shapes=False):
        from scipy.sparse.linalg import eigsh
        K, M = self._assemble()
        if extra_mass:
            M = M.tolil()
            for i, kg in extra_mass.items():
                for c in range(3):
                    M[6 * i + c, 6 * i + c] += kg
            M = M.tocsr()
        n = len(self.nodes) * 6
        free = np.ones(n, dtype=bool)
        for i in fixed_nodes:
            free[6 * i:6 * i + 6] = False
        idx = np.where(free)[0]
        out = eigsh(K[idx][:, idx].tocsc(), k=n_modes,
                    M=M[idx][:, idx].tocsc(), sigma=0.0, which="LM",
                    return_eigenvectors=return_shapes)
        if return_shapes:
            vals, vecs = out
            order = np.argsort(vals)
            freqs = np.sqrt(1000.0 * np.abs(vals[order])) / (2 * math.pi)
            shapes = []
            for j in order:
                full = np.zeros(n)
                full[idx] = vecs[:, j]
                shapes.append(full.reshape(-1, 6))
            return freqs, shapes
        vals = out
        # UNITS. K is assembled in N/mm and M in kg, so K/M is
        # N/(mm.kg) = (kg.m/s^2)/(mm.kg) = m/(mm.s^2) = 1000 / s^2.
        # omega^2 is therefore 1000x the raw eigenvalue. Omitting this
        # factor makes every frequency low by sqrt(1000) = 31.6x, and it
        # is the kind of error that hides: the frame's first mode came out
        # at 1.5 Hz, which is only obviously wrong if you happen to know
        # what a 220 kg steel frame should ring at. S0b did NOT catch it,
        # because the closed-form cantilever formula it checked against was
        # written in the same mixed units and was low by exactly the same
        # factor. Two wrongs agreeing to four decimal places.
        return np.sqrt(1000.0 * np.abs(np.sort(vals))) / (2 * math.pi)


def split_at_joints(members, seg_max=None, tol=1.0):
    """Split every member wherever another member's END lands on it.

    WITHOUT THIS THE FRAME IS NOT A FRAME. A bearing cross rail runs from one
    long rail to the other and its ends land MID-SPAN on them; a bearing
    pedestal stands at the middle of a cross rail; the intermediate legs meet
    the top rails between their ends. Merging nodes by position alone connects
    none of those, because the point exists on only one of the two members.
    The first run of S4 did exactly that and produced a singular stiffness
    matrix: the cross rails were floating free, and the symptom was NaN
    displacements and 'Factor is exactly singular' out of the eigensolver.

    A singular matrix is the good failure here. The bad one is a model that
    solves and is quietly wrong because two members pass through each other
    without being joined.

    members: list of {p0, p1, outer_mm, wall_mm, tag}
    Returns the same list, split, and optionally subdivided to seg_max.
    """
    import numpy as np

    joints = []
    for m in members:
        for p in (m["p0"], m["p1"]):
            q = np.array(p, float)
            if not any(np.linalg.norm(q - j) < tol for j in joints):
                joints.append(q)

    out = []
    for m in members:
        p0 = np.array(m["p0"], float)
        p1 = np.array(m["p1"], float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        u = d / L
        ts = {0.0, 1.0}
        for j in joints:
            t = float(np.dot(j - p0, u)) / L
            if -1e-9 < t < 1 + 1e-9:
                # on the line, and actually ON the member rather than
                # merely on its infinite extension
                if np.linalg.norm(p0 + d * t - j) < tol:
                    ts.add(min(max(t, 0.0), 1.0))
        ts = sorted(ts)
        for a, b in zip(ts[:-1], ts[1:]):
            if (b - a) * L < tol:
                continue
            qa, qb = p0 + d * a, p0 + d * b
            n = 1
            if seg_max:
                n = max(1, int(math.ceil((b - a) * L / seg_max)))
            for i in range(n):
                out.append({
                    "tag": m["tag"], "outer_mm": m["outer_mm"],
                    "wall_mm": m["wall_mm"],
                    "p0": list(qa + (qb - qa) * i / n),
                    "p1": list(qa + (qb - qa) * (i + 1) / n)})
    return out


def check_connected(frame):
    """Every node must reach every other node through members."""
    adj = {}
    for e in frame.elements:
        adj.setdefault(e["a"], set()).add(e["b"])
        adj.setdefault(e["b"], set()).add(e["a"])
    seen, stack = {0}, [0]
    while stack:
        for nb in adj.get(stack.pop(), ()):
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    if len(seen) != len(frame.nodes):
        raise RuntimeError(
            f"the frame is in more than one piece: {len(seen)} of "
            f"{len(frame.nodes)} nodes reachable. Members are crossing "
            f"without being joined.")


def _closest_points(p0, p1, q0, q1):
    """Closest points on two segments. Standard clamped-parameter solution."""
    import numpy as np
    u, v, w = p1 - p0, q1 - q0, p0 - q0
    a, b, c = float(u @ u), float(u @ v), float(v @ v)
    d, e = float(u @ w), float(v @ w)
    den = a * c - b * b
    if den < 1e-12:
        sN, tN = 0.0, (e / c if c > 1e-12 else 0.0)
    else:
        sN = (b * e - c * d) / den
        tN = (a * e - b * d) / den
    sN = min(max(sN, 0.0), 1.0)
    tN = min(max(tN, 0.0), 1.0)
    return p0 + u * sN, q0 + v * tN


def add_lap_welds(members, tol=1.5):
    """Join members that lie FACE TO FACE rather than centreline to centreline.

    A beam model works on centrelines. Where one square section is welded on
    TOP of another, as the motor bedplate rails are welded onto their cross
    members, the two centrelines never meet: they are offset by exactly half
    of one depth plus half of the other. Merging by position finds nothing,
    and the sub-frame floats free. That is what the first connected run of S4
    reported, six orphan nodes, all of them on the motor rails.

    The joint is real, so it is modelled as what it is: a short link between
    the two centrelines at the crossing point, carrying the weld. The link
    inherits the smaller of the two sections, which is stiff over a 50 mm
    length and is not the flexibility that governs anything.

    Returns the extra link members to be appended before splitting.
    """
    import numpy as np

    links = []
    for i, m in enumerate(members):
        p0, p1 = np.array(m["p0"], float), np.array(m["p1"], float)
        for n in members[i + 1:]:
            q0, q1 = np.array(n["p0"], float), np.array(n["p1"], float)
            a, b = _closest_points(p0, p1, q0, q1)
            gap = float(np.linalg.norm(a - b))
            expected = (m["outer_mm"] + n["outer_mm"]) / 2.0
            if abs(gap - expected) > tol:
                continue
            # Ignore contacts at a shared end: those are already joints.
            if min(np.linalg.norm(a - p0), np.linalg.norm(a - p1)) < tol and \
               min(np.linalg.norm(b - q0), np.linalg.norm(b - q1)) < tol:
                continue
            if any(np.linalg.norm(np.array(l["p0"]) - a) < tol
                   and np.linalg.norm(np.array(l["p1"]) - b) < tol
                   for l in links):
                continue
            small = m if m["outer_mm"] <= n["outer_mm"] else n
            links.append({"tag": "lap_weld", "p0": list(a), "p1": list(b),
                          "outer_mm": small["outer_mm"],
                          "wall_mm": small["wall_mm"]})
    return links
