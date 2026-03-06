#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
import math
from typing import Any, Dict, List, Tuple

try:
    import numpy as np  # type: ignore
except ImportError:
    np = None  # type: ignore

# Ordem de GDL por nó: [Ux, Uy, Rz]


def _beam_local_stiffness(
    Ek: float,
    A: float,
    Iz: float,
    L: float,
    pinned_n1: bool = False,
    pinned_n2: bool = False,
) -> List[List[float]]:
    """
    Matriz de rigidez local 6x6 para elemento de viga.
    Ordem: [Ux1, Uy1, Rz1, Ux2, Uy2, Rz2]

    pinned_n1: True se rótula em n1 (M1 = 0)
    pinned_n2: True se rótula em n2 (M2 = 0)
    """
    EI = Ek * Iz
    E_over_L = Ek / L
    L2 = L * L
    L3 = L2 * L
    EA_L = Ek * A / L

    release_type = _release_type_from_flags(pinned_n1, pinned_n2)

    if release_type == 0:
        return [
            [EA_L, 0.0, 0.0, -EA_L, 0.0, 0.0],
            [0.0, 12.0 * EI / L3, 6.0 * EI / L2, 0.0, -12.0 * EI / L3, 6.0 * EI / L2],
            [0.0, 6.0 * EI / L2, 4.0 * EI / L, 0.0, -6.0 * EI / L2, 2.0 * EI / L],
            [-EA_L, 0.0, 0.0, EA_L, 0.0, 0.0],
            [0.0, -12.0 * EI / L3, -6.0 * EI / L2, 0.0, 12.0 * EI / L3, -6.0 * EI / L2],
            [0.0, 6.0 * EI / L2, 2.0 * EI / L, 0.0, -6.0 * EI / L2, 4.0 * EI / L],
        ]

    if release_type == 1:
        # Pinned-Fixed (rótula em n1)
        return [
            [EA_L, 0.0, 0.0, -EA_L, 0.0, 0.0],
            [0.0, E_over_L * (3.0 * Iz / L2), 0.0, 0.0, -E_over_L * (3.0 * Iz / L2), E_over_L * (3.0 * Iz / L)],
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [-EA_L, 0.0, 0.0, EA_L, 0.0, 0.0],
            [0.0, -E_over_L * (3.0 * Iz / L2), 0.0, 0.0, E_over_L * (3.0 * Iz / L2), -E_over_L * (3.0 * Iz / L)],
            [0.0, E_over_L * (3.0 * Iz / L), 0.0, 0.0, -E_over_L * (3.0 * Iz / L), E_over_L * (3.0 * Iz)],
        ]

    if release_type == 2:
        # Fixed-Pinned (rótula em n2)
        return [
            [EA_L, 0.0, 0.0, -EA_L, 0.0, 0.0],
            [0.0, E_over_L * (3.0 * Iz / L2), E_over_L * (3.0 * Iz / L), 0.0, -E_over_L * (3.0 * Iz / L2), 0.0],
            [0.0, E_over_L * (3.0 * Iz / L), E_over_L * (3.0 * Iz), 0.0, -E_over_L * (3.0 * Iz / L), 0.0],
            [-EA_L, 0.0, 0.0, EA_L, 0.0, 0.0],
            [0.0, -E_over_L * (3.0 * Iz / L2), -E_over_L * (3.0 * Iz / L), 0.0, E_over_L * (3.0 * Iz / L2), 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        ]

    # release_type == 3 (pinned-pinned)
    return [
        [EA_L, 0.0, 0.0, -EA_L, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [-EA_L, 0.0, 0.0, EA_L, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    ]


def _is_pinned(value: Any) -> bool:
    if value is None:
        return False
    if hasattr(value, "value"):
        value = value.value
    txt = str(value).strip().lower()
    return txt in ("pinned", "release", "hinge", "releasetype.pinned")


def _release_type_from_flags(pinned_n1: bool, pinned_n2: bool) -> int:
    # 0 = fixed-fixed, 1 = pinned-fixed (n1 pinned),
    # 2 = fixed-pinned (n2 pinned), 3 = pinned-pinned
    if pinned_n1 and pinned_n2:
        return 3
    if pinned_n1:
        return 1
    if pinned_n2:
        return 2
    return 0


def _rotation_matrix(c: float, s: float) -> List[List[float]]:
    return [
        [c, s, 0.0, 0.0, 0.0, 0.0],
        [-s, c, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, c, s, 0.0],
        [0.0, 0.0, 0.0, -s, c, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
    ]


def _apply_releases(kl: Any, fe: Any, rel_n1_rot: bool, rel_n2_rot: bool) -> None:
    if rel_n1_rot:
        kl[2, :] = 0.0
        kl[:, 2] = 0.0
        fe[2] = 0.0
    if rel_n2_rot:
        kl[5, :] = 0.0
        kl[:, 5] = 0.0
        fe[5] = 0.0


def _determine_end_condition(
    node_id: int,
    n1_id: int,
    element_releases: Dict[str, Any],
    global_supports: Dict[int, Tuple[int, int, int]],
) -> str:
    """
    Determine the boundary condition at a specific element end.
    
    node_id: The node ID to evaluate
    n1_id: The n1 node ID of the element (to determine which release to check)
    element_releases: The releases dict from the element
    global_supports: The global supports dict
    
    Returns:
        'fixed': Both translations and rotation constrained (engastado)
        'pinned': Vertical translation constrained, rotation free (apoio simples)
        'free': No constraints (livre)
    """
    # Determine which end this is
    end_key = "n1" if node_id == n1_id else "n2"
    has_release = _is_pinned(element_releases.get(end_key, "rigid"))
    
    # Check global supports
    support = global_supports.get(node_id)
    
    if support is None:
        # No global support
        if has_release:
            return "pinned"  # Has release, treat as pinned
        else:
            return "free"  # Completely free
    
    ux_fixed, uy_fixed, rz_fixed = support
    
    # If Uy is not constrained (uy_fixed=0), it's free
    if not uy_fixed:
        return "free"
    
    # If Uy is constrained but Rz is not (or has release), it's pinned
    if uy_fixed and (not rz_fixed or has_release):
        return "pinned"
    
    # If both Uy and Rz are constrained and no release, it's fixed
    if uy_fixed and rz_fixed and not has_release:
        return "fixed"
    
    return "free"



def _fef_fixed_end_linear_dist(L: float, w1: float, w2: float) -> List[float]:
    """
    FEF base para barra BI-ENGASTADA sob carga linear completa (w1->w2),
    com w positivo para baixo.
    Retorna [Fx1, Fy1, M1, Fx2, Fy2, M2].
    """
    fv1 = L * (7.0 * w1 + 3.0 * w2) / 20.0
    fv2 = L * (3.0 * w1 + 7.0 * w2) / 20.0
    m1 = L * L * (3.0 * w1 + 2.0 * w2) / 60.0
    m2 = -L * L * (2.0 * w1 + 3.0 * w2) / 60.0
    return [0.0, fv1, m1, 0.0, fv2, m2]


def _fef_fixed_end_point(L: float, P: float, a: float) -> List[float]:
    """
    FEF base BI-ENGASTADA para carga pontual transversal P em x=a (0<=a<=L),
    com P positivo para baixo.
    """
    aa = max(0.0, min(float(a), float(L)))
    b = L - aa
    if L <= 0:
        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    m1 = P * aa * b * b / (L * L)
    m2 = -P * aa * aa * b / (L * L)
    v1 = P * b * b * (3.0 * aa + b) / (L * L * L)
    v2 = P * aa * aa * (aa + 3.0 * b) / (L * L * L)
    return [0.0, v1, m1, 0.0, v2, m2]


def _resultant_linear_load(L: float, w1: float, w2: float) -> Tuple[float, float]:
    """
    Retorna (W_total, M_about_i) para carga linear completa de w1->w2,
    com convenção de carga positiva para baixo.
    """
    w_total = 0.5 * (w1 + w2) * L
    m_about_i = (w1 * L * L / 6.0) + (w2 * L * L / 3.0)
    return w_total, m_about_i


def _apply_fef_release_correction(
    fef: List[float],
    L: float,
    pinned_n1: bool,
    pinned_n2: bool,
    w1: float,
    w2: float,
    point_loads: List[Tuple[float, float]] | None = None,
) -> List[float]:
    """
    Aplica correção de rótula sobre FEF base bi-engastada.

    Estratégia:
      - zera momento na extremidade liberada,
      - aplica carry-over no lado oposto,
      - ajusta cortantes para equilíbrio.
    """
    if L <= 0:
        return fef

    _, v1, m1, _, v2, m2 = fef

    if pinned_n1 and pinned_n2:
        w_total, m_about_i = _resultant_linear_load(L, w1, w2)
        for p_down, a in (point_loads or []):
            w_total += p_down
            m_about_i += p_down * max(0.0, min(float(a), float(L)))

        v2 = m_about_i / L
        v1 = w_total - v2
        m1 = 0.0
        m2 = 0.0
        return [0.0, v1, m1, 0.0, v2, m2]

    if pinned_n1:
        # zera M1; carry-over para j e ajuste de cortante
        v1 -= 1.5 * m1 / L
        v2 += 1.5 * m1 / L
        m2 -= 0.5 * m1
        m1 = 0.0

    if pinned_n2:
        # zera M2; carry-over para i e ajuste de cortante
        v1 -= 1.5 * m2 / L
        v2 += 1.5 * m2 / L
        m1 -= 0.5 * m2
        m2 = 0.0

    return [0.0, v1, m1, 0.0, v2, m2]


def _collect_point_loads(elem: Dict[str, Any]) -> List[Tuple[float, float]]:
    """
    Extrai cargas pontuais transversais da barra no formato (P_down, a_from_n1).
    Aceita chaves comuns: point_loads=[{P,a}], p_load, p, x, a.
    """
    out: List[Tuple[float, float]] = []
    raw = elem.get("point_loads", [])
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return out

    for item in raw:
        if not isinstance(item, dict):
            continue
        p = item.get("P", item.get("p", item.get("value", 0.0)))
        a = item.get("a", item.get("x", item.get("pos", 0.0)))
        try:
            out.append((float(p), float(a)))
        except (TypeError, ValueError):
            continue
    return out


def _fefs_smart(
    L: float,
    w1: float,
    w2: float,
    pinned_n1: bool = False,
    pinned_n2: bool = False,
    point_loads: List[Tuple[float, float]] | None = None,
) -> List[float]:
    """
    FEF robusto por superposição:
      1) monta FEF base bi-engastada (linear + pontual),
      2) aplica correção de rótulas (release) sistematicamente.
    """
    f_total = _fef_fixed_end_linear_dist(L, w1, w2)

    for p_down, a in (point_loads or []):
        fp = _fef_fixed_end_point(L, p_down, a)
        f_total = [f_total[i] + fp[i] for i in range(6)]

    return _apply_fef_release_correction(
        f_total,
        L,
        pinned_n1,
        pinned_n2,
        w1,
        w2,
        point_loads=point_loads,
    )


def _fefs_trapezoidal(
    L: float,
    w1: float,
    w2: float,
    pinned_n1: bool = False,
    pinned_n2: bool = False,
) -> List[float]:
    return _fefs_smart(L, w1, w2, pinned_n1, pinned_n2, point_loads=[])


def _condense_releases(k_full: Any, q_full: Any, released_idx: List[int]) -> tuple[Any, Any, List[int]]:
    if np is None:
        raise RuntimeError("Numpy requerido para o solver DSM. Instale com pip install numpy.")

    if not released_idx:
        keep_idx = [0, 1, 2, 3, 4, 5]
        return k_full.copy(), q_full.copy(), keep_idx

    keep_idx = [i for i in range(6) if i not in released_idx]
    kaa = k_full[np.ix_(keep_idx, keep_idx)]
    kar = k_full[np.ix_(keep_idx, released_idx)]
    kra = k_full[np.ix_(released_idx, keep_idx)]
    krr = k_full[np.ix_(released_idx, released_idx)]
    qa = q_full[keep_idx]
    qr = q_full[released_idx]

    inv_krr = np.linalg.inv(krr)
    k_cond = kaa - kar @ inv_krr @ kra
    q_cond = qa - kar @ inv_krr @ qr
    return k_cond, q_cond, keep_idx


class DSMSolver:
    def __init__(
        self,
        nodes: List[dict],
        elements: List[dict],
        materials: Dict[str, dict],
        sections: Dict[str, dict],
        supports: Dict[int, Tuple[int, int, int]],
        nodal_loads: Dict[int, Tuple[float, float, float]],
    ) -> None:
        self.nodes = sorted(nodes, key=lambda n: n["id"])
        self.elements = sorted(elements, key=lambda e: e["id"])
        self.materials = materials
        self.sections = sections
        self.supports = supports
        self.nodal_loads = nodal_loads

    def solve(self) -> Tuple[Dict[str, dict], Dict[int, Tuple[float, float, float]]]:
        if np is None:
            raise RuntimeError("Numpy requerido para o solver DSM. Instale com pip install numpy.")

        n_nodes = len(self.nodes)
        dof_per_node = 3
        ndof = n_nodes * dof_per_node
        node_index = {n["id"]: i for i, n in enumerate(self.nodes)}

        # Detectar nós com rótula interna (compartilhada por 2+ elementos)
        # Esses nós terão Rz=0 forçado para evitar singularidade
        hinge_count: Dict[int, int] = {}
        for e in self.elements:
            rels = e.get("releases", {}) or {}
            if _is_pinned(rels.get("n1", "rigid")):
                hinge_count[e["n1"]] = hinge_count.get(e["n1"], 0) + 1
            if _is_pinned(rels.get("n2", "rigid")):
                hinge_count[e["n2"]] = hinge_count.get(e["n2"], 0) + 1

        internal_hinges = {nid for nid, count in hinge_count.items() if count >= 2}

        K = np.zeros((ndof, ndof), dtype=float)
        F = np.zeros(ndof, dtype=float)

        # Nodal loads
        for nid, (fx, fy, mz) in self.nodal_loads.items():
            if nid not in node_index:
                continue
            base = node_index[nid] * dof_per_node
            F[base] += fx
            F[base + 1] += fy
            F[base + 2] += mz

        element_data: List[dict] = []

        # fallback material/section (caso elemento sem atribuição explícita)
        default_mat = next(iter(self.materials.values()), {})
        default_sec = next(iter(self.sections.values()), {})

        node_connectivity: Dict[int, int] = {}
        for e in self.elements:
            n1c = e.get("n1")
            n2c = e.get("n2")
            if n1c is not None:
                node_connectivity[n1c] = node_connectivity.get(n1c, 0) + 1
            if n2c is not None:
                node_connectivity[n2c] = node_connectivity.get(n2c, 0) + 1

        for elem_idx, e in enumerate(self.elements):
            n1, n2 = e["n1"], e["n2"]
            if n1 not in node_index or n2 not in node_index:
                continue

            i1, i2 = node_index[n1], node_index[n2]
            n1x, n1y = self._coord(n1)
            n2x, n2y = self._coord(n2)
            dx, dy = n2x - n1x, n2y - n1y
            L = math.hypot(dx, dy)
            if L <= 0:
                continue
            c, s = dx / L, dy / L

            mat = self.materials.get(e.get("material_id")) or default_mat
            sec = self.sections.get(e.get("section_id")) or default_sec
            E_MPa = float(mat.get("E", 0.0))
            Ek = E_MPa * 1e3  # kN/m²
            A = float(sec.get("A", e.get("area", 0.0) or 0.0))
            Iz = float(sec.get("Iz", e.get("inertia", 0.0) or 0.0))
            if Ek <= 0 or A <= 0 or Iz <= 0:
                continue

            # Detectar rótulas explícitas do elemento (usadas na matriz de rigidez)
            rels = e.get("releases", {}) or {}
            pinned_n1 = _is_pinned(rels.get("n1", "rigid"))
            pinned_n2 = _is_pinned(rels.get("n2", "rigid"))
            pinned_n1_fef = pinned_n1
            pinned_n2_fef = pinned_n2

            # Usar matriz de rigidez apropriada para o tipo de elemento
            k_local_full = np.array(_beam_local_stiffness(Ek, A, Iz, L, pinned_n1, pinned_n2), dtype=float)

            # Carga distribuída total = uniforme + parte linear (q_lin_i -> q_lin_j)
            q_down_1 = float(e.get("q_dist", 0.0)) + float(e.get("q_lin_i", 0.0))
            q_down_2 = float(e.get("q_dist", 0.0)) + float(e.get("q_lin_j", 0.0))
            point_loads = _collect_point_loads(e)

            # FEFs are computed assuming biengastada (all elements treated as fully fixed initially)
            # Constraints are applied separately to the global system
            q_local_full = np.array(
                _fefs_smart(
                    L,
                    q_down_1,
                    q_down_2,
                    pinned_n1_fef,
                    pinned_n2_fef,
                    point_loads=point_loads,
                ),
                dtype=float,
            )

            T = np.array(_rotation_matrix(c, s), dtype=float)
            k_global = T.T @ k_local_full @ T
            q_global = T.T @ q_local_full

            dofs = [
                i1 * dof_per_node,
                i1 * dof_per_node + 1,
                i1 * dof_per_node + 2,
                i2 * dof_per_node,
                i2 * dof_per_node + 1,
                i2 * dof_per_node + 2,
            ]

            for a in range(6):
                for b in range(6):
                    K[dofs[a], dofs[b]] += k_global[a, b]

            # K d = F_nodal + q_equiv
            # q_global é a carga nodal equivalente no sistema global
            for a in range(6):
                F[dofs[a]] += q_global[a]

            element_data.append(
                {
                    "id": e.get("id", elem_idx + 1),
                    "idx": elem_idx,
                    "nodes": (n1, n2),
                    "L": L,
                    "c": c,
                    "s": s,
                    "k_local_full": k_local_full.copy(),
                    "q_local_full": q_local_full.copy(),
                    "T": T,
                    "dofs": dofs,
                    "q_down_1": q_down_1,
                    "q_down_2": q_down_2,
                    "point_loads": point_loads,
                    "pinned_n1": pinned_n1,
                    "pinned_n2": pinned_n2,
                }
            )

        # Guardar K e F completos para reações
        K_full = K.copy()
        F_full = F.copy()

        # Restrições
        for nid, restr in self.supports.items():
            if nid not in node_index:
                continue
            base = node_index[nid] * dof_per_node
            for j, fixed in enumerate(restr):
                if fixed:
                    dof = base + j
                    K[dof, :] = 0.0
                    K[:, dof] = 0.0
                    K[dof, dof] = 1.0
                    F[dof] = 0.0

        # Rótulas internas: forçar Rz=0 para evitar singularidade
        # Uma rótula interna não transmite momento, então a rotação é indeterminada
        # Forçamos Rz=0 como condição de estabilização
        for nid in internal_hinges:
            if nid not in node_index:
                continue
            base = node_index[nid] * dof_per_node
            dof_rz = base + 2  # Rz é o terceiro GDL
            K[dof_rz, :] = 0.0
            K[:, dof_rz] = 0.0
            K[dof_rz, dof_rz] = 1.0
            F[dof_rz] = 0.0

        try:
            disp = np.linalg.solve(K, F)
        except np.linalg.LinAlgError as e:
            raise ValueError(
                "Matriz singular - sistema instável.\n"
                "Verificar:\n"
                "  • Todos os nós têm apoios adequados?\n"
                "  • Estrutura está adequadamente restringida contra corpo rígido?\n"
                f"  • Nós: {len(self.nodes)}, Elementos: {len(self.elements)}\n"
                f"  • Apoios: {len(self.supports)}\n"
                f"Erro original: {e}"
            ) from e

        # Reações
        reactions_vec = K_full @ disp - F_full
        reactions: Dict[int, Tuple[float, float, float]] = {}
        for nid, restr in self.supports.items():
            if nid not in node_index:
                continue
            base = node_index[nid] * dof_per_node
            # NOTA CRÍTICA: O sinal de Ry requer inversão NEGATIVA
            # quando há apenas cargas distribuídas (sem cargas nodais em Y),
            # pois os FEF já saem com sinal positivo para baixo.
            # Mas quando há cargas nodais, elas já estão com o sinal certo.
            reactions[nid] = (
                reactions_vec[base],
                reactions_vec[base + 1],  # Mantém o sinal como está
                reactions_vec[base + 2],
            )

        diagrams: Dict[str, dict] = {
            "moment": {},
            "shear": {},
            "normal": {},
            "deformation": {},
        }

        for ed in element_data:
            dofs = ed["dofs"]
            d_elem = disp[dofs]
            T = ed["T"]
            d_local_full = T @ d_elem

            # Forças nos nós do elemento (locais)
            k_local_full = ed["k_local_full"]
            q_local_full = ed["q_local_full"]

            # Força nodal = k*d - q_equiv
            # A matriz k já está com as rótulas incorporadas corretamente
            p_local_full = k_local_full @ d_local_full - q_local_full

            L = ed["L"]
            # Normal para diagrama (sentido horário)
            cw_n = (ed["s"], -ed["c"])  # (sin, -cos) = perpendicular horário ao elemento

            # Shear/moment/normal diagrams (101 estações)
            stations_m = []
            stations_v = []
            stations_n = []

            # Cargas distribuídas (positivas para baixo)
            q_down_1 = ed["q_down_1"]
            q_down_2 = ed["q_down_2"]
            point_loads = ed.get("point_loads", [])

            # Forças nas extremidades (locais) - REAÇÕES do elemento
            # p_local = k*d - q_fef são as forças internas
            # IMPORTANT: V1 comes out with opposite sign from external reactions due to sign conventions
            # In local coords: negative V means the element is pushing down on node 1
            # But the support reaction is the opposite: positive means support is pulling UP
            # So we negate V1 to get the correct shear for internal moment calculation
            V1 = -p_local_full[1]  # Cortante na seção do nó 1 (negated for correct sign)
            M1 = p_local_full[2]   # Momento na seção do nó 1
            N1 = p_local_full[0]   # Normal na seção do nó 1

            nstations = 101
            for i in range(nstations):
                x = L * i / (nstations - 1)

                # Integração da carga distribuída
                int_q = q_down_1 * x + (q_down_2 - q_down_1) * x * x / (2.0 * L) if L > 0 else 0.0
                int_int_q = (
                    0.5 * q_down_1 * x * x + (q_down_2 - q_down_1) * x * x * x / (6.0 * L)
                ) if L > 0 else 0.0

                # Esforços internos na seção x
                # Convenção: V >0 significa que a fibra direita puxa a esquerda para cima
                #            M >0 significa tração na fibra inferior
                Vx = V1 - int_q
                Mx = M1 + V1 * x - int_int_q

                for p_down, a in point_loads:
                    a_clamped = max(0.0, min(float(a), L))
                    if x >= a_clamped:
                        Vx -= p_down
                        Mx -= p_down * (x - a_clamped)

                Nx = N1 + (-p_local_full[3] - N1) * (x / L) if L > 0 else N1

                ax = self._axis_point(ed, x)
                # Desenho: usar perpendicular horária para mostrar esforços
                # Momento positivo desenha-se abaixo (por convenção brasileira)
                stations_m.append((*ax, ax[0] + cw_n[0] * (-Mx), ax[1] + cw_n[1] * (-Mx)))
                stations_v.append((*ax, ax[0] + cw_n[0] * Vx, ax[1] + cw_n[1] * Vx))
                stations_n.append((*ax, ax[0] + cw_n[0] * Nx, ax[1] + cw_n[1] * Nx))

            # Garantir M = 0 apenas nas extremidades efetivamente liberadas do elemento
            if stations_m:
                if ed.get("pinned_n1"):
                    ax, ay = stations_m[0][0], stations_m[0][1]
                    stations_m[0] = (ax, ay, ax, ay)
                if ed.get("pinned_n2"):
                    ax, ay = stations_m[-1][0], stations_m[-1][1]
                    stations_m[-1] = (ax, ay, ax, ay)

            diagrams["moment"][ed["idx"]] = stations_m
            diagrams["shear"][ed["idx"]] = stations_v
            diagrams["normal"][ed["idx"]] = stations_n

            # Deformada (Hermite para v, linear para u) + componentes separadas
            def_pts = []
            def_components = []
            u1, v1, th1 = d_local_full[0], d_local_full[1], d_local_full[2]
            u2, v2, th2 = d_local_full[3], d_local_full[4], d_local_full[5]
            dir_vec = (ed["c"], ed["s"])
            norm_vec = (-ed["s"], ed["c"])  # normal CCW para deformada

            npts_def = 11
            for i in range(npts_def):
                xi = L * i / (npts_def - 1)
                r = xi / L if L > 0 else 0.0

                N1s = 1.0 - 3.0 * r * r + 2.0 * r * r * r
                N2s = 3.0 * r * r - 2.0 * r * r * r
                N3s = xi - 2.0 * xi * xi / L + xi * xi * xi / (L * L) if L > 0 else 0.0
                N4s = -xi * xi / L + xi * xi * xi / (L * L) if L > 0 else 0.0

                v = N1s * v1 + N2s * v2 + N3s * th1 + N4s * th2
                u = u1 + (u2 - u1) * r

                # Rotation at this point (linear interpolation for simplicity)
                theta = th1 + (th2 - th1) * r

                # Global displacements at this point
                ux_global = dir_vec[0] * u + norm_vec[0] * v
                uy_global = dir_vec[1] * u + norm_vec[1] * v

                n1x, n1y = self._coord(ed["nodes"][0])
                base_pt = (n1x + dir_vec[0] * xi, n1y + dir_vec[1] * xi)
                def_pt = (base_pt[0] + ux_global, base_pt[1] + uy_global)

                def_pts.append(def_pt)
                def_components.append(
                    {
                        "u": u,
                        "v": v,
                        "theta": theta,
                        "ux": ux_global,
                        "uy": uy_global,
                        "base_x": base_pt[0],
                        "base_y": base_pt[1],
                    }
                )

            diagrams["deformation"][ed["idx"]] = def_pts
            diagrams["deformation_components"] = diagrams.get("deformation_components", {})
            diagrams["deformation_components"][ed["idx"]] = def_components

        return diagrams, reactions

    def _coord(self, nid: int) -> Tuple[float, float]:
        for n in self.nodes:
            if n["id"] == nid:
                return float(n["x"]), float(n["y"])
        return 0.0, 0.0

    def _axis_point(self, ed: dict, x: float) -> Tuple[float, float]:
        n1x, n1y = self._coord(ed["nodes"][0])
        return n1x + ed["c"] * x, n1y + ed["s"] * x
