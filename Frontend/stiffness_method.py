#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
=============================================================================

=============================================================================
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import math


# =============================================================================
# 1. ESTRUTURA DE DADOS DE ENTRADA
# =============================================================================

@dataclass
class Node:
    """
    Nó da estrutura (ponto de conexão entre elementos).
    
    Cada nó possui 3 graus de liberdade:
        - Ux: Deslocamento horizontal [m]
        - Uy: Deslocamento vertical [m]
        - Rz: Rotação em torno do eixo Z [rad]
    
    Atributos:
        id: Identificador único do nó
        x: Coordenada X [m]
        y: Coordenada Y [m]
        restraints: Tupla (Ux, Uy, Rz) onde True = restrito, False = livre
                    Exemplos:
                    - Engaste: (True, True, True)
                    - Apoio Simples: (True, True, False)
                    - Apoio Móvel: (False, True, False)
                    - Livre: (False, False, False)
    """
    id: int
    x: float
    y: float
    restraints: Tuple[bool, bool, bool] = (False, False, False)  # (Ux, Uy, Rz)
    
    def __post_init__(self):
        if len(self.restraints) != 3:
            raise ValueError("restraints deve ter 3 elementos (Ux, Uy, Rz)")
    
    def is_fixed(self) -> bool:
        """Verifica se o nó é um engaste (todos os GDL restritos)"""
        return all(self.restraints)
    
    def is_pinned(self) -> bool:
        """Verifica se o nó é um apoio simples (Ux e Uy fixos, Rz livre)"""
        return self.restraints[0] and self.restraints[1] and not self.restraints[2]
    
    def is_free(self) -> bool:
        """Verifica se o nó é completamente livre"""
        return not any(self.restraints)


@dataclass
class Element:
    """
    Elemento de barra/viga do pórtico.
    
    Atributos:
        id: Identificador único do elemento
        node_i: ID do nó inicial
        node_j: ID do nó final
        E: Módulo de elasticidade [kN/m²] ou [MPa * 1000]
        A: Área da seção transversal [m²]
        I: Momento de inércia [m⁴]
        hinge_i: Rótula no nó inicial (True = rótula, False = rígido)
        hinge_j: Rótula no nó final (True = rótula, False = rígido)
        
    Nota:
        - E em kN/m² (ex: 30000 MPa = 30000000 kN/m²)
        - Rótula significa M = 0 naquela extremidade
    """
    id: int
    node_i: int
    node_j: int
    E: float  # kN/m²
    A: float  # m²
    I: float  # m⁴
    hinge_i: bool = False  # Rótula no nó inicial
    hinge_j: bool = False  # Rótula no nó final
    
    def __post_init__(self):
        if self.E <= 0:
            raise ValueError(f"Elemento {self.id}: E deve ser positivo")
        if self.A <= 0:
            raise ValueError(f"Elemento {self.id}: A deve ser positivo")
        if self.I <= 0:
            raise ValueError(f"Elemento {self.id}: I deve ser positivo")


@dataclass
class NodalLoad:
    """
    Carga aplicada diretamente em um nó.
    
    Atributos:
        node_id: ID do nó onde a carga é aplicada
        Fx: Força horizontal [kN] (positivo = direita)
        Fy: Força vertical [kN] (positivo = cima)
        Mz: Momento [kN·m] (positivo = anti-horário)
    """
    node_id: int
    Fx: float = 0.0  # kN
    Fy: float = 0.0  # kN
    Mz: float = 0.0  # kN·m


@dataclass
class DistributedLoad:
    """
    Carga distribuída ao longo de um elemento.
    
    Atributos:
        element_id: ID do elemento onde a carga é aplicada
        w_start: Intensidade da carga no nó inicial [kN/m]
        w_end: Intensidade da carga no nó final [kN/m]
        direction: 'global_y' (vertical global, usual) ou 'local_y' (perpendicular ao elemento)
        
    Convenção de sinais:
        - w > 0: carga apontando para baixo (gravidade)
        - w < 0: carga apontando para cima
        
    Nota:
        - Para carga uniforme: w_start = w_end
        - Para carga triangular: w_start != w_end
        - Carga trapezoidal é o caso geral
    """
    element_id: int
    w_start: float  # kN/m
    w_end: float    # kN/m
    direction: str = 'global_y'  # 'global_y' ou 'local_y'
    
    def __post_init__(self):
        if self.direction not in ['global_y', 'local_y']:
            raise ValueError("direction deve ser 'global_y' ou 'local_y'")
    
    def is_uniform(self) -> bool:
        """Verifica se a carga é uniforme"""
        return abs(self.w_start - self.w_end) < 1e-9


# =============================================================================
# 2. MATRIZ DE RIGIDEZ LOCAL DA BARRA [k']
# =============================================================================

def local_stiffness_matrix(E: float, A: float, I: float, L: float,
                          hinge_i: bool = False, hinge_j: bool = False) -> np.ndarray:
    """
    Calcula a matriz de rigidez local [k'] de uma barra prismática (6x6).
    
    Baseada na teoria de vigas de Euler-Bernoulli (Navier), acoplando
    comportamento axial e de flexão.
    
    Ordem dos graus de liberdade locais:
        [u1, v1, θ1, u2, v2, θ2]
    
    Onde:
        u = deslocamento axial (ao longo do eixo da barra)
        v = deslocamento transversal (perpendicular ao eixo)
        θ = rotação
        
    Args:
        E: Módulo de elasticidade [kN/m²]
        A: Área da seção [m²]
        I: Momento de inércia [m⁴]
        L: Comprimento da barra [m]
        hinge_i: Rótula no nó inicial (M1 = 0)
        hinge_j: Rótula no nó final (M2 = 0)
        
    Returns:
        Matriz de rigidez local 6x6 [kN, kN·m, rad]
        
    Referência:
        McGuire et al. (2000), Cap. 5 - "Member Stiffness Relations"
    """
    # Coeficientes de rigidez
    EA_L = E * A / L           # Rigidez axial
    EI = E * I                 # Rigidez à flexão
    L2 = L * L
    L3 = L2 * L
    
    # Caso 1: Barra biarticulada (rótulas em AMBAS as extremidades)
    # Comportamento: apenas tração/compressão, sem rigidez à flexão
    if hinge_i and hinge_j:
        k = np.array([
            [ EA_L,  0.0,  0.0, -EA_L,  0.0,  0.0],
            [  0.0,  0.0,  0.0,   0.0,  0.0,  0.0],
            [  0.0,  0.0,  0.0,   0.0,  0.0,  0.0],
            [-EA_L,  0.0,  0.0,  EA_L,  0.0,  0.0],
            [  0.0,  0.0,  0.0,   0.0,  0.0,  0.0],
            [  0.0,  0.0,  0.0,   0.0,  0.0,  0.0]
        ], dtype=float)
        return k
    
    # Caso 2: Rótula no nó inicial (M1 = 0)
    # A barra se comporta como viga engastada-rotulada
    if hinge_i and not hinge_j:
        k = np.array([
            [ EA_L,         0.0,         0.0, -EA_L,         0.0,         0.0],
            [  0.0,  3*EI/L3,         0.0,   0.0, -3*EI/L3,         0.0],
            [  0.0,         0.0,         0.0,   0.0,         0.0,         0.0],
            [-EA_L,         0.0,         0.0,  EA_L,         0.0,         0.0],
            [  0.0, -3*EI/L3,         0.0,   0.0,  3*EI/L3,   3*EI/L2],
            [  0.0,         0.0,         0.0,   0.0,  3*EI/L2,    3*EI/L]
        ], dtype=float)
        return k
    
    # Caso 3: Rótula no nó final (M2 = 0)
    # A barra se comporta como viga engastada-rotulada (invertida)
    if not hinge_i and hinge_j:
        k = np.array([
            [ EA_L,         0.0,         0.0, -EA_L,         0.0,         0.0],
            [  0.0,  3*EI/L3,   3*EI/L2,   0.0, -3*EI/L3,         0.0],
            [  0.0,  3*EI/L2,    3*EI/L,   0.0, -3*EI/L2,         0.0],
            [-EA_L,         0.0,         0.0,  EA_L,         0.0,         0.0],
            [  0.0, -3*EI/L3,  -3*EI/L2,   0.0,  3*EI/L3,         0.0],
            [  0.0,         0.0,         0.0,   0.0,         0.0,         0.0]
        ], dtype=float)
        return k
    
    # Caso 4: Barra biengastada (sem rótulas) - CASO GERAL
    # Matriz de rigidez clássica de viga de Euler-Bernoulli
    k = np.array([
        [ EA_L,         0.0,         0.0, -EA_L,          0.0,         0.0],
        [  0.0,  12*EI/L3,   6*EI/L2,   0.0,  -12*EI/L3,   6*EI/L2],
        [  0.0,   6*EI/L2,    4*EI/L,   0.0,   -6*EI/L2,   2*EI/L],
        [-EA_L,         0.0,         0.0,  EA_L,          0.0,         0.0],
        [  0.0, -12*EI/L3,  -6*EI/L2,   0.0,   12*EI/L3,  -6*EI/L2],
        [  0.0,   6*EI/L2,   2*EI/L,   0.0,   -6*EI/L2,   4*EI/L]
    ], dtype=float)
    
    return k


# =============================================================================
# 3. MATRIZ DE TRANSFORMAÇÃO DE COORDENADAS [R]
# =============================================================================

def transformation_matrix(xi: float, yi: float, xj: float, yj: float) -> Tuple[np.ndarray, float, float, float]:
    """
    Calcula a matriz de transformação rotacional [R] (6x6) para orientar
    a barra do sistema local para o sistema global.
    
    Sistema Local:
        x': ao longo do eixo da barra (de i para j)
        y': perpendicular ao eixo (anti-horário em relação a x')
        
    Sistema Global:
        X: horizontal (direita positivo)
        Y: vertical (cima positivo)
        
    A transformação é dada por:
        {F_global} = [R]^T · {F_local}
        [K_global] = [R]^T · [K_local] · [R]
        
    Args:
        xi, yi: Coordenadas do nó inicial (sistema global)
        xj, yj: Coordenadas do nó final (sistema global)
        
    Returns:
        R: Matriz de transformação 6x6
        L: Comprimento da barra [m]
        cos_beta: Cosseno do ângulo de inclinação
        sin_beta: Seno do ângulo de inclinação
        
    Referência:
        McGuire et al. (2000), Cap. 5.4 - "Coordinate Transformations"
    """
    # Comprimento da barra
    dx = xj - xi
    dy = yj - yi
    L = math.sqrt(dx**2 + dy**2)
    
    if L < 1e-10:
        raise ValueError(f"Comprimento de barra inválido: L = {L} m")
    
    # Cossenos diretores (ângulo β entre eixo local x' e eixo global X)
    cos_beta = dx / L
    sin_beta = dy / L
    
    # Matriz de rotação para um vetor (2x2) estendida para 6x6
    # Estrutura em blocos: diag([r, r]) onde r é a rotação 2D
    c = cos_beta
    s = sin_beta
    
    R = np.array([
        [c,  s,  0.0,  0.0,  0.0,  0.0],
        [-s, c,  0.0,  0.0,  0.0,  0.0],
        [0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0,  c,   s,  0.0],
        [0.0, 0.0, 0.0, -s,   c,  0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    ], dtype=float)
    
    return R, L, cos_beta, sin_beta


# =============================================================================
# 4. CARGAS EQUIVALENTES NODAIS (Princípio da Superposição)
# =============================================================================

def fixed_end_forces(L: float, w_start: float, w_end: float,
                    hinge_i: bool = False, hinge_j: bool = False) -> np.ndarray:
    """
    Calcula as reações de engastamento perfeito para cargas distribuídas.
    
    Este é o ESTÁGIO I da análise:
        - Considera a barra completamente engastada nas duas extremidades
        - Calcula as reações locais devido às cargas distribuídas
        - Estas reações serão invertidas e aplicadas como cargas nodais equivalentes
        
    Cargas distribuídas trapezoidais: w(x) = w_start + (w_end - w_start) · x/L
    
    Convenção de sinais:
        - w > 0: carga apontando para baixo (direção -y local)
        - Reações: forças/momentos que a barra engastada exerce sobre os apoios
        
    Args:
        L: Comprimento da barra [m]
        w_start: Intensidade da carga no início [kN/m]
        w_end: Intensidade da carga no final [kN/m]
        hinge_i: Rótula no nó inicial
        hinge_j: Rótula no nó final
        
    Returns:
        Vetor de forças de engastamento perfeito 6x1: [Fx1, Fy1, Mz1, Fx2, Fy2, Mz2]
        (no sistema LOCAL da barra)
        
    Referência:
        Gere & Weaver (1990), "Analysis of Framed Structures"
        Fórmulas clássicas de vigas engastadas com cargas uniformes/trapezoidais
        
    Casos especiais:
        1. Viga biengastada (sem rótulas): fórmulas clássicas
        2. Viga com rótula em uma extremidade: viga engastada-apoiada
        3. Viga biarticulada: apenas reações verticais, sem momentos
    """
    # Carga média e total
    w_avg = (w_start + w_end) / 2.0
    W_total = w_avg * L  # Carga total aplicada
    
    # Vetor de forças [Fx1, Fy1, Mz1, Fx2, Fy2, Mz2]
    f = np.zeros(6, dtype=float)
    
    # Caso 1: Barra biarticulada (apenas reações verticais)
    if hinge_i and hinge_j:
        f[1] = W_total / 2.0  # Reação vertical em i
        f[4] = W_total / 2.0  # Reação vertical em j
        return f
    
    # Caso 2: Rótula em i, engaste em j (viga projetando)
    if hinge_i and not hinge_j:
        # Para carga uniforme: fórmulas exatas
        if abs(w_start - w_end) < 1e-9:
            w = w_start
            f[1] = 3 * w * L / 8.0          # Fy1
            f[2] = 0.0                       # Mz1 = 0 (rótula)
            f[4] = 5 * w * L / 8.0          # Fy2
            f[5] = -w * L**2 / 8.0          # Mz2 (engaste)
        else:
            # Carga trapezoidal: aproximação conservadora
            f[1] = (3 * w_start + 2 * w_end) * L / 8.0
            f[2] = 0.0
            f[4] = W_total - f[1]
            f[5] = -w_avg * L**2 / 8.0
        return f
    
    # Caso 3: Engaste em i, rótula em j (viga projetando invertida)
    if not hinge_i and hinge_j:
        if abs(w_start - w_end) < 1e-9:
            w = w_start
            f[1] = 5 * w * L / 8.0          # Fy1
            f[2] = w * L**2 / 8.0           # Mz1 (engaste)
            f[4] = 3 * w * L / 8.0          # Fy2
            f[5] = 0.0                       # Mz2 = 0 (rótula)
        else:
            f[1] = (5 * w_start + 3 * w_end) * L / 8.0
            f[2] = w_avg * L**2 / 8.0
            f[4] = W_total - f[1]
            f[5] = 0.0
        return f
    
    # Caso 4: Viga biengastada (CASO GERAL)
    # Fórmulas exatas para carga trapezoidal em viga biengastada
    # Fonte: Timoshenko & Young, "Theory of Structures"
    
    # Para carga uniforme (w_start = w_end = w):
    # Fy1 = wL/2,  Mz1 = wL²/12,  Fy2 = wL/2,  Mz2 = -wL²/12
    
    # Para carga trapezoidal geral:
    f[1] = L * (7*w_start + 3*w_end) / 20.0       # Fy1
    f[2] = L**2 * (3*w_start + 2*w_end) / 60.0    # Mz1
    f[4] = L * (3*w_start + 7*w_end) / 20.0       # Fy2
    f[5] = -L**2 * (2*w_start + 3*w_end) / 60.0   # Mz2
    
    return f


def equivalent_nodal_loads(elements: List[Element], nodes_dict: Dict[int, Node],
                          dist_loads: List[DistributedLoad]) -> np.ndarray:
    """
    Converte cargas distribuídas em cargas nodais equivalentes (ESTÁGIO II).
    
    Processo:
        1. Para cada carga distribuída, calcular as reações de engastamento perfeito
           no sistema LOCAL da barra
        2. Transformar essas reações para o sistema GLOBAL usando [R]^T
        3. INVERTER o sinal (reações → cargas equivalentes)
        4. Somar às cargas nodais reais para formar o vetor {F} global
        
    Este é o princípio fundamental da superposição de efeitos:
        - Estágio I: Efeito local (reações de engastamento)
        - Estágio II: Efeito global (liberar os engastes virtuais aplicando
          as cargas equivalentes invertidas)
          
    Args:
        elements: Lista de elementos da estrutura
        nodes_dict: Dicionário de nós {node_id: Node}
        dist_loads: Lista de cargas distribuídas
        
    Returns:
        Vetor de cargas equivalentes nodais (sistema global)
        Dimensão: 3 * n_nodes
        
    Referência:
        Martha, L.F. (2010), Cap. 4 - "Cargas em Elementos de Barra"
    """
    # Criar dicionário de elementos para acesso rápido
    elem_dict = {elem.id: elem for elem in elements}
    
    # Determinar número total de nós
    all_node_ids = set()
    for elem in elements:
        all_node_ids.add(elem.node_i)
        all_node_ids.add(elem.node_j)
    
    n_nodes = len(all_node_ids)
    node_id_to_index = {nid: i for i, nid in enumerate(sorted(all_node_ids))}
    
    # Vetor de cargas equivalentes (inicialmente zero)
    F_equiv = np.zeros(3 * n_nodes, dtype=float)
    
    # Processar cada carga distribuída
    for dload in dist_loads:
        elem = elem_dict.get(dload.element_id)
        if elem is None:
            continue
        
        # Obter nós do elemento
        node_i = nodes_dict[elem.node_i]
        node_j = nodes_dict[elem.node_j]
        
        # Calcular matriz de transformação
        R, L, cos_b, sin_b = transformation_matrix(node_i.x, node_i.y, node_j.x, node_j.y)
        
        # Converter carga para sistema local se necessário
        if dload.direction == 'global_y':
            # Carga vertical global → componente perpendicular à barra
            # w_local = w_global · cos(β) onde β é o ângulo da barra
            # Para simplificação, usamos projeção direta
            w_start_local = dload.w_start
            w_end_local = dload.w_end
        else:  # 'local_y'
            w_start_local = dload.w_start
            w_end_local = dload.w_end
        
        # Calcular reações de engastamento perfeito (LOCAL)
        f_fixed = fixed_end_forces(L, w_start_local, w_end_local,
                                  elem.hinge_i, elem.hinge_j)
        
        # Transformar para sistema GLOBAL
        f_global = R.T @ f_fixed
        
        # INVERTER o sinal (reações → cargas equivalentes)
        # e somar ao vetor global
        idx_i = node_id_to_index[elem.node_i]
        idx_j = node_id_to_index[elem.node_j]
        
        base_i = idx_i * 3
        base_j = idx_j * 3
        
        # Cargas equivalentes = -reações de engastamento
        F_equiv[base_i:base_i+3] -= f_global[0:3]
        F_equiv[base_j:base_j+3] -= f_global[3:6]
    
    return F_equiv


# =============================================================================
# 5. MONTAGEM DO SISTEMA GLOBAL
# =============================================================================

class StiffnessMethodSolver:
    """
    Solver completo do Método da Rigidez Direta.
    
    Este solver implementa o algoritmo completo de análise matricial:
        1. Montagem da matriz de rigidez global [K]
        2. Montagem do vetor de cargas global {F}
        3. Aplicação de condições de contorno (apoios)
        4. Resolução do sistema [K]{D} = {F}
        5. Cálculo de esforços internos nas barras
        6. Cálculo de reações de apoio
        
    Uso:
        solver = StiffnessMethodSolver(nodes, elements)
        solver.add_nodal_loads(nodal_loads)
        solver.add_distributed_loads(dist_loads)
        results = solver.solve()
    """
    
    def __init__(self, nodes: List[Node], elements: List[Element]):
        """
        Inicializa o solver com nós e elementos.
        
        Args:
            nodes: Lista de nós da estrutura
            elements: Lista de elementos (barras/vigas) da estrutura
        """
        self.nodes = sorted(nodes, key=lambda n: n.id)
        self.elements = sorted(elements, key=lambda e: e.id)
        
        # Criar dicionários para acesso rápido
        self.nodes_dict = {n.id: n for n in self.nodes}
        self.elements_dict = {e.id: e for e in self.elements}
        
        # Mapeamento de node_id para índice
        self.node_id_to_index = {n.id: i for i, n in enumerate(self.nodes)}
        
        # Dimensões do sistema
        self.n_nodes = len(self.nodes)
        self.n_elements = len(self.elements)
        self.n_dof = 3 * self.n_nodes  # 3 GDL por nó
        
        # Vetores de carga
        self.nodal_loads_list: List[NodalLoad] = []
        self.dist_loads_list: List[DistributedLoad] = []
        
        # Resultados (após resolver)
        self.displacements: Optional[np.ndarray] = None
        self.reactions: Optional[Dict[int, Tuple[float, float, float]]] = None
        self.element_forces: Optional[Dict[int, Dict[str, Any]]] = None
        
    def add_nodal_load(self, load: NodalLoad):
        """Adiciona uma carga nodal ao sistema"""
        self.nodal_loads_list.append(load)
        
    def add_nodal_loads(self, loads: List[NodalLoad]):
        """Adiciona múltiplas cargas nodais ao sistema"""
        self.nodal_loads_list.extend(loads)
        
    def add_distributed_load(self, load: DistributedLoad):
        """Adiciona uma carga distribuída ao sistema"""
        self.dist_loads_list.append(load)
        
    def add_distributed_loads(self, loads: List[DistributedLoad]):
        """Adiciona múltiplas cargas distribuídas ao sistema"""
        self.dist_loads_list.extend(loads)
        
    def assemble_global_stiffness(self) -> np.ndarray:
        """
        Monta a matriz de rigidez global [K] da estrutura.
        
        Processo:
            1. Para cada elemento:
                a. Calcular [k'] (rigidez local)
                b. Calcular [R] (transformação)
                c. Calcular [k] = [R]^T · [k'] · [R] (rigidez global)
                d. Alocar [k] nas posições corretas de [K] (usando incidência nodal)
                
        Returns:
            Matriz de rigidez global [K] (n_dof × n_dof)
            
        Referência:
            McGuire et al. (2000), Cap. 6 - "Assembly of Structure Stiffness Matrix"
        """
        K = np.zeros((self.n_dof, self.n_dof), dtype=float)
        
        for elem in self.elements:
            # Obter nós
            node_i = self.nodes_dict[elem.node_i]
            node_j = self.nodes_dict[elem.node_j]
            
            # Calcular matriz de transformação e comprimento
            R, L, _, _ = transformation_matrix(node_i.x, node_i.y, node_j.x, node_j.y)
            
            # Matriz de rigidez local
            k_local = local_stiffness_matrix(elem.E, elem.A, elem.I, L,
                                            elem.hinge_i, elem.hinge_j)
            
            # Matriz de rigidez global do elemento
            k_global = R.T @ k_local @ R
            
            # Índices dos graus de liberdade deste elemento
            idx_i = self.node_id_to_index[elem.node_i]
            idx_j = self.node_id_to_index[elem.node_j]
            
            dofs = [
                idx_i * 3,      # Ux do nó i
                idx_i * 3 + 1,  # Uy do nó i
                idx_i * 3 + 2,  # Rz do nó i
                idx_j * 3,      # Ux do nó j
                idx_j * 3 + 1,  # Uy do nó j
                idx_j * 3 + 2   # Rz do nó j
            ]
            
            # Alocar (somar) k_global nas posições correspondentes de K
            for a in range(6):
                for b in range(6):
                    K[dofs[a], dofs[b]] += k_global[a, b]
        
        return K
    
    def assemble_load_vector(self) -> np.ndarray:
        """
        Monta o vetor de cargas global {F}.
        
        Inclui:
            1. Cargas nodais diretas
            2. Cargas equivalentes nodais (de cargas distribuídas)
            
        Returns:
            Vetor de cargas global {F} (n_dof × 1)
        """
        F = np.zeros(self.n_dof, dtype=float)
        
        # 1. Cargas nodais diretas
        for load in self.nodal_loads_list:
            if load.node_id not in self.node_id_to_index:
                continue
            
            idx = self.node_id_to_index[load.node_id]
            base = idx * 3
            
            F[base] += load.Fx
            F[base + 1] += load.Fy
            F[base + 2] += load.Mz
        
        # 2. Cargas equivalentes nodais (de cargas distribuídas)
        if self.dist_loads_list:
            F_equiv = equivalent_nodal_loads(self.elements, self.nodes_dict,
                                            self.dist_loads_list)
            F += F_equiv
        
        return F
    
    def apply_boundary_conditions(self, K: np.ndarray, F: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Aplica as condições de contorno (apoios) ao sistema.
        
        Método: Penalidade (rigidez elevada)
            - Para cada GDL restrito, multiplica-se a diagonal por 10^10
            - Força-se o deslocamento = 0 naquele GDL
            
        Alternativa: Particionamento de matrizes (mais preciso, mais complexo)
        
        Args:
            K: Matriz de rigidez global original
            F: Vetor de cargas global original
            
        Returns:
            K_mod: Matriz de rigidez modificada
            F_mod: Vetor de cargas modificado
        """
        K_mod = K.copy()
        F_mod = F.copy()
        
        penalty = 1e10  # Valor de rigidez elevada
        
        for node in self.nodes:
            idx = self.node_id_to_index[node.id]
            base = idx * 3
            
            # Para cada GDL restrito
            for i, is_restrained in enumerate(node.restraints):
                if is_restrained:
                    dof = base + i
                    
                    # Método da penalidade
                    K_mod[dof, :] = 0.0
                    K_mod[:, dof] = 0.0
                    K_mod[dof, dof] = penalty
                    F_mod[dof] = 0.0
        
        return K_mod, F_mod
    
    def solve(self) -> Dict[str, Any]:
        """
        Resolve o sistema estrutural completo.
        
        Etapas:
            1. Montar [K] e {F}
            2. Aplicar condições de contorno
            3. Resolver [K]{D} = {F}
            4. Calcular reações de apoio
            5. Calcular esforços internos nos elementos
            
        Returns:
            Dicionário com resultados:
                - 'displacements': {node_id: (Ux, Uy, Rz)}
                - 'reactions': {node_id: (Rx, Ry, Mz)}
                - 'element_forces': {element_id: {start: (N, V, M), end: (N, V, M)}}
                
        Raises:
            ValueError: Se a matriz for singular (estrutura instável)
        """
        print("=" * 70)
        print("MÉTODO DA RIGIDEZ DIRETA - Análise Matricial de Estruturas")
        print("=" * 70)
        print(f"Nós: {self.n_nodes}")
        print(f"Elementos: {self.n_elements}")
        print(f"Graus de liberdade: {self.n_dof}")
        print(f"Cargas nodais: {len(self.nodal_loads_list)}")
        print(f"Cargas distribuídas: {len(self.dist_loads_list)}")
        print("-" * 70)
        
        # Etapa 1: Montar matriz de rigidez global
        print("1. Montando matriz de rigidez global [K]...")
        K = self.assemble_global_stiffness()
        
        # Etapa 2: Montar vetor de cargas global
        print("2. Montando vetor de cargas global {F}...")
        F = self.assemble_load_vector()
        
        # Guardar K e F originais para cálculo de reações
        K_original = K.copy()
        F_original = F.copy()
        
        # Etapa 3: Aplicar condições de contorno
        print("3. Aplicando condições de contorno (apoios)...")
        K_mod, F_mod = self.apply_boundary_conditions(K, F)
        
        # Etapa 4: Resolver sistema linear
        print("4. Resolvendo sistema [K]{D} = {F}...")
        try:
            D = np.linalg.solve(K_mod, F_mod)
            print("   ✓ Sistema resolvido com sucesso!")
        except np.linalg.LinAlgError as e:
            print("   ✗ ERRO: Matriz singular - estrutura instável!")
            print("   Verifique:")
            print("     • Todos os nós têm apoios adequados?")
            print("     • Estrutura está restringida contra movimento de corpo rígido?")
            print("     • Elementos têm propriedades válidas (E, A, I > 0)?")
            raise ValueError("Sistema estrutural instável ou mal condicionado") from e
        
        # Armazenar deslocamentos
        self.displacements = D
        
        # Etapa 5: Calcular reações de apoio
        print("5. Calculando reações de apoio...")
        self.reactions = self._calculate_reactions(K_original, F_original, D)
        
        # Etapa 6: Calcular esforços internos nos elementos
        print("6. Calculando esforços internos (N, V, M)...")
        self.element_forces = self._calculate_element_forces(D)
        
        print("=" * 70)
        print("ANÁLISE CONCLUÍDA COM SUCESSO!")
        print("=" * 70)
        
        # Montar dicionário de resultados
        results = {
            'displacements': self._format_displacements(),
            'reactions': self.reactions,
            'element_forces': self.element_forces,
            'raw_displacements': D,
            'stiffness_matrix': K_original,
            'load_vector': F_original
        }
        
        return results
    
    def _calculate_reactions(self, K: np.ndarray, F: np.ndarray, D: np.ndarray) -> Dict[int, Tuple[float, float, float]]:
        """
        Calcula as reações de apoio.
        
        Fórmula:
            {R} = [K]{D} - {F}
            
        Onde {R} são as forças de reação necessárias para manter os
        deslocamentos impostos nas restrições.
        
        Returns:
            Dicionário {node_id: (Rx, Ry, Mz)}
        """
        # Vetor de reações: R = K·D - F
        R = K @ D - F
        
        reactions = {}
        
        for node in self.nodes:
            # Apenas calcular reações para nós com restrições
            if any(node.restraints):
                idx = self.node_id_to_index[node.id]
                base = idx * 3
                
                reactions[node.id] = (
                    R[base] if node.restraints[0] else 0.0,      # Rx
                    R[base + 1] if node.restraints[1] else 0.0,  # Ry
                    R[base + 2] if node.restraints[2] else 0.0   # Mz
                )
        
        return reactions
    
    def _calculate_element_forces(self, D: np.ndarray) -> Dict[int, Dict[str, Any]]:
        """
        Calcula os esforços internos em cada elemento.
        
        Para cada elemento:
            1. Extrair deslocamentos nodais globais {d_global}
            2. Transformar para sistema local: {d_local} = [R] · {d_global}
            3. Calcular forças locais: {f_local} = [k_local] · {d_local} - {f_fixed}
            4. Interpretar esforços: N (normal), V (cortante), M (momento)
            
        Returns:
            Dicionário {element_id: {'start': (N, V, M), 'end': (N, V, M), ...}}
        """
        forces = {}
        
        for elem in self.elements:
            # Obter nós
            node_i = self.nodes_dict[elem.node_i]
            node_j = self.nodes_dict[elem.node_j]
            
            # Matriz de transformação
            R, L, _, _ = transformation_matrix(node_i.x, node_i.y, node_j.x, node_j.y)
            
            # Matriz de rigidez local
            k_local = local_stiffness_matrix(elem.E, elem.A, elem.I, L,
                                            elem.hinge_i, elem.hinge_j)
            
            # Extrair deslocamentos nodais globais
            idx_i = self.node_id_to_index[elem.node_i]
            idx_j = self.node_id_to_index[elem.node_j]
            
            d_global = np.array([
                D[idx_i * 3],      # Ux_i
                D[idx_i * 3 + 1],  # Uy_i
                D[idx_i * 3 + 2],  # Rz_i
                D[idx_j * 3],      # Ux_j
                D[idx_j * 3 + 1],  # Uy_j
                D[idx_j * 3 + 2]   # Rz_j
            ], dtype=float)
            
            # Transformar para sistema local
            d_local = R @ d_global
            
            # Calcular forças de engastamento perfeito (se houver cargas distribuídas)
            f_fixed = np.zeros(6, dtype=float)
            for dload in self.dist_loads_list:
                if dload.element_id == elem.id:
                    f_fixed = fixed_end_forces(L, dload.w_start, dload.w_end,
                                              elem.hinge_i, elem.hinge_j)
                    break
            
            # Forças locais: f = k·d - f_fixed
            f_local = k_local @ d_local - f_fixed
            
            # Interpretar esforços (convenção de sinais)
            # f_local = [Fx1, Fy1, Mz1, Fx2, Fy2, Mz2]
            forces[elem.id] = {
                'start': {
                    'N': f_local[0],   # Normal (tração positiva)
                    'V': f_local[1],   # Cortante
                    'M': f_local[2]    # Momento (tração na fibra inferior)
                },
                'end': {
                    'N': -f_local[3],  # Normal (invertido por equilíbrio)
                    'V': -f_local[4],  # Cortante (invertido)
                    'M': f_local[5]    # Momento
                },
                'length': L,
                'local_displacements': d_local,
                'global_displacements': d_global
            }
        
        return forces
    
    def _format_displacements(self) -> Dict[int, Tuple[float, float, float]]:
        """Formata deslocamentos para saída"""
        if self.displacements is None:
            return {}
        
        disp_dict = {}
        for node in self.nodes:
            idx = self.node_id_to_index[node.id]
            base = idx * 3
            
            disp_dict[node.id] = (
                self.displacements[base],      # Ux
                self.displacements[base + 1],  # Uy
                self.displacements[base + 2]   # Rz
            )
        
        return disp_dict
    
    def print_results(self):
        """Imprime resultados formatados"""
        if self.displacements is None:
            print("Nenhum resultado disponível. Execute solve() primeiro.")
            return
        
        print("\n" + "="*70)
        print("RESULTADOS DA ANÁLISE")
        print("="*70)
        
        # Deslocamentos
        print("\nDESLOCAMENTOS NODAIS:")
        print("-"*70)
        print(f"{'Nó':<8} {'Ux [m]':>15} {'Uy [m]':>15} {'Rz [rad]':>15}")
        print("-"*70)
        
        disp_dict = self._format_displacements()
        for node_id in sorted(disp_dict.keys()):
            ux, uy, rz = disp_dict[node_id]
            print(f"{node_id:<8} {ux:>15.6e} {uy:>15.6e} {rz:>15.6e}")
        
        # Reações
        if self.reactions:
            print("\nREAÇÕES DE APOIO:")
            print("-"*70)
            print(f"{'Nó':<8} {'Rx [kN]':>15} {'Ry [kN]':>15} {'Mz [kN·m]':>15}")
            print("-"*70)
            
            for node_id in sorted(self.reactions.keys()):
                rx, ry, mz = self.reactions[node_id]
                print(f"{node_id:<8} {rx:>15.3f} {ry:>15.3f} {mz:>15.3f}")
        
        # Esforços nos elementos
        if self.element_forces:
            print("\nESFORÇOS INTERNOS NOS ELEMENTOS:")
            print("-"*70)
            print(f"{'Elem':<6} {'Extremidade':<12} {'N [kN]':>12} {'V [kN]':>12} {'M [kN·m]':>12}")
            print("-"*70)
            
            for elem_id in sorted(self.element_forces.keys()):
                forces = self.element_forces[elem_id]
                
                # Início do elemento
                n_start = forces['start']['N']
                v_start = forces['start']['V']
                m_start = forces['start']['M']
                print(f"{elem_id:<6} {'Início':<12} {n_start:>12.3f} {v_start:>12.3f} {m_start:>12.3f}")
                
                # Final do elemento
                n_end = forces['end']['N']
                v_end = forces['end']['V']
                m_end = forces['end']['M']
                print(f"{elem_id:<6} {'Final':<12} {n_end:>12.3f} {v_end:>12.3f} {m_end:>12.3f}")
                print()
        
        print("="*70)


# =============================================================================
# FIM DO MÓDULO
# =============================================================================

if __name__ == "__main__":
    print(__doc__)
    print("\nMódulo importado com sucesso!")
    print("\nPara usar, importe as classes:")
    print("  from stiffness_method import Node, Element, NodalLoad, DistributedLoad")
    print("  from stiffness_method import StiffnessMethodSolver")
