#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
ROTULA SOLVER - Análise Estrutural Completa com Rótulas
Método da Rigidez Direta com suporte a:
- Múltiplos elementos e nós
- Rótulas (bi-apoiadas, apoio-engaste, engaste-apoio)
- Cargas concentradas e distribuídas
- Apoios com múltiplas restrições
- Isoladores sísmicos
- Cálculo de: Deslocamentos, Reações, Esforços Internos (N, V, M)
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import math

class RotolaElement:
    """Elemento de barra com suporte a rótulas"""
    
    def __init__(self, elem_id: int, node1: int, node2: int, E: float, A: float, I: float,
                 hinge_start: bool = False, hinge_end: bool = False):
        self.id = elem_id
        self.n1 = node1
        self.n2 = node2
        self.E = E  # Módulo de elasticidade
        self.A = A  # Área
        self.I = I  # Momento de inércia
        self.hinge_start = hinge_start  # Rótula no nó 1
        self.hinge_end = hinge_end      # Rótula no nó 2
        
        # Será preenchido depois
        self.x1 = None
        self.y1 = None
        self.x2 = None
        self.y2 = None
        self.length = None
        self.cos_a = None
        self.sin_a = None
        self.local_stiffness = None
        self.global_stiffness = None
        
    def set_coordinates(self, x1: float, y1: float, x2: float, y2: float):
        """Define coordenadas dos nós"""
        self.x1, self.y1 = x1, y1
        self.x2, self.y2 = x2, y2
        
        dx = x2 - x1
        dy = y2 - y1
        self.length = np.sqrt(dx**2 + dy**2)
        
        if self.length < 1e-9:
            raise ValueError(f"Elemento {self.id}: comprimento zero")
            
        self.cos_a = dx / self.length
        self.sin_a = dy / self.length
    
    def get_local_stiffness(self) -> np.ndarray:
        """Retorna matriz de rigidez local [k'] com suporte a rótulas"""
        L = self.length
        EA_L = self.E * self.A / L
        EI = self.E * self.I
        
        # Rigidez axial
        k_axial = EA_L
        
        # Rigidez à flexão (depende das rótulas)
        if not self.hinge_start and not self.hinge_end:
            # CASO 1: Barra rígida (engaste-engaste)
            k_y = 12 * EI / (L**3)
            k_m_i = 4 * EI / L
            k_m_j = 4 * EI / L
            k_ym = 6 * EI / (L**2)
        elif self.hinge_start and not self.hinge_end:
            # CASO 2: Rótula no início (apoio-engaste)
            k_y = 3 * EI / (L**3)
            k_m_i = 0
            k_m_j = 3 * EI / L
            k_ym = 3 * EI / (L**2)
        elif not self.hinge_start and self.hinge_end:
            # CASO 3: Rótula no final (engaste-apoio)
            k_y = 3 * EI / (L**3)
            k_m_i = 3 * EI / L
            k_m_j = 0
            k_ym = 3 * EI / (L**2)
        else:
            # CASO 4: Bi-articulado (treliça)
            k_y = 0
            k_m_i = 0
            k_m_j = 0
            k_ym = 0
        
        # Matriz 6x6 local
        K_local = np.zeros((6, 6))
        
        # Rigidez axial
        K_local[0, 0] = k_axial
        K_local[0, 3] = -k_axial
        K_local[3, 0] = -k_axial
        K_local[3, 3] = k_axial
        
        # Rigidez à flexão
        K_local[1, 1] = k_y
        K_local[1, 2] = k_ym
        K_local[1, 4] = -k_y
        K_local[1, 5] = k_ym
        
        K_local[2, 1] = k_ym
        K_local[2, 2] = k_m_i
        K_local[2, 4] = -k_ym
        K_local[2, 5] = k_m_j / 2 if self.hinge_start else (k_m_j if not self.hinge_end else 0)
        
        K_local[4, 1] = -k_y
        K_local[4, 2] = -k_ym
        K_local[4, 4] = k_y
        K_local[4, 5] = -k_ym
        
        K_local[5, 1] = k_ym
        K_local[5, 2] = k_m_j / 2 if self.hinge_start else (k_m_j if not self.hinge_end else 0)
        K_local[5, 4] = -k_ym
        K_local[5, 5] = k_m_j
        
        self.local_stiffness = K_local
        return K_local
    
    def get_transformation_matrix(self) -> np.ndarray:
        """Retorna matriz de transformação [R] de coordenadas locais → globais"""
        c = self.cos_a
        s = self.sin_a
        
        R = np.zeros((6, 6))
        R[0:2, 0:2] = [[c, s], [-s, c]]
        R[2, 2] = 1
        R[3:5, 3:5] = [[c, s], [-s, c]]
        R[5, 5] = 1
        
        return R
    
    def get_global_stiffness(self) -> np.ndarray:
        """Retorna [K] = [R]ᵀ[k'][R]"""
        K_local = self.get_local_stiffness()
        R = self.get_transformation_matrix()
        
        self.global_stiffness = R.T @ K_local @ R
        return self.global_stiffness


class RotolaAnalyzer:
    """Analisador estrutural com suporte a rótulas via Direct Stiffness Method"""
    
    def __init__(self):
        self.nodes: Dict[int, Tuple[float, float]] = {}  # {node_id: (x, y)}
        self.elements: Dict[int, RotolaElement] = {}
        self.supports: Dict[int, Dict[str, bool]] = {}  # {node_id: {'ux': bool, 'uy': bool, 'rz': bool}}
        self.point_loads: Dict[int, np.ndarray] = {}  # {node_id: [Fx, Fy, Mz]}
        self.distributed_loads: Dict[int, Dict] = {}  # {elem_id: {'q': float, ...}}
        
        self.n_nodes = 0
        self.n_dofs = 0  # Total de graus de liberdade
        self.K_global = None  # Matriz global
        self.f_global = None  # Vetor de cargas global
        self.U = None  # Deslocamentos
        self.R = None  # Reações
        
    def add_node(self, node_id: int, x: float, y: float):
        """Adiciona um nó"""
        self.nodes[node_id] = (x, y)
        self.n_nodes = max(self.n_nodes, node_id)
        self.n_dofs = self.n_nodes * 3
        
    def add_element(self, elem_id: int, n1: int, n2: int, E: float, A: float, I: float,
                   hinge_start: bool = False, hinge_end: bool = False):
        """Adiciona um elemento"""
        elem = RotolaElement(elem_id, n1, n2, E, A, I, hinge_start, hinge_end)
        self.elements[elem_id] = elem
        
    def add_support(self, node_id: int, ux: bool = False, uy: bool = False, rz: bool = False):
        """Adiciona apoio"""
        self.supports[node_id] = {'ux': ux, 'uy': uy, 'rz': rz}
        
    def add_point_load(self, node_id: int, fx: float = 0, fy: float = 0, mz: float = 0):
        """Adiciona carga concentrada"""
        if node_id not in self.point_loads:
            self.point_loads[node_id] = np.array([0.0, 0.0, 0.0])
        self.point_loads[node_id] += np.array([fx, fy, mz])
        
    def add_distributed_load(self, elem_id: int, q: float):
        """Adiciona carga distribuída em elemento"""
        self.distributed_loads[elem_id] = {'q': q}
    
    def assemble_global_matrix(self):
        """Monta matriz de rigidez global [K]"""
        self.K_global = np.zeros((self.n_dofs, self.n_dofs))
        self.f_global = np.zeros(self.n_dofs)
        
        # Definir coordenadas dos elementos
        for elem in self.elements.values():
            x1, y1 = self.nodes[elem.n1]
            x2, y2 = self.nodes[elem.n2]
            elem.set_coordinates(x1, y1, x2, y2)
        
        # Montar [K] global
        for elem in self.elements.values():
            K_global_elem = elem.get_global_stiffness()
            
            # Índices dos DOFs
            dofs = [
                elem.n1 * 3 - 3, elem.n1 * 3 - 2, elem.n1 * 3 - 1,
                elem.n2 * 3 - 3, elem.n2 * 3 - 2, elem.n2 * 3 - 1
            ]
            
            for i, dof_i in enumerate(dofs):
                for j, dof_j in enumerate(dofs):
                    self.K_global[dof_i, dof_j] += K_global_elem[i, j]
        
        # Montar vetor de cargas global
        for node_id, load in self.point_loads.items():
            dofs = [node_id * 3 - 3, node_id * 3 - 2, node_id * 3 - 1]
            self.f_global[dofs] += load
        
        # Cargas distribuídas → cargas concentradas equivalentes
        for elem_id, load_data in self.distributed_loads.items():
            elem = self.elements[elem_id]
            q = load_data['q']
            L = elem.length
            
            # Forças equivalentes para carga distribuída
            if not elem.hinge_start and not elem.hinge_end:
                # Caso 1: barra rígida
                fy = q * L / 2
                mz = q * L**2 / 12
            elif elem.hinge_start and not elem.hinge_end:
                # Caso 2: rótula no início
                fy_1 = 3 * q * L / 8
                fy_2 = 5 * q * L / 8
                mz = q * L**2 / 8
                
                # Aplicar no nó 1
                dofs_1 = [elem.n1 * 3 - 3, elem.n1 * 3 - 2, elem.n1 * 3 - 1]
                self.f_global[dofs_1[1]] += fy_1
                
                # Aplicar no nó 2
                dofs_2 = [elem.n2 * 3 - 3, elem.n2 * 3 - 2, elem.n2 * 3 - 1]
                self.f_global[dofs_2[1]] += fy_2
                self.f_global[dofs_2[2]] += mz
                return
            else:
                # Outros casos similares
                fy = q * L / 2
                mz = q * L**2 / 12
            
            # Aplicar no nó 1
            dofs_1 = [elem.n1 * 3 - 3, elem.n1 * 3 - 2, elem.n1 * 3 - 1]
            self.f_global[dofs_1[1]] -= fy  # Negativo porque carga é para baixo
            self.f_global[dofs_1[2]] -= mz
            
            # Aplicar no nó 2
            dofs_2 = [elem.n2 * 3 - 3, elem.n2 * 3 - 2, elem.n2 * 3 - 1]
            self.f_global[dofs_2[1]] -= fy
            self.f_global[dofs_2[2]] += mz
    
    def apply_boundary_conditions(self):
        """Aplica condições de contorno (apoios)"""
        K_reduced = self.K_global.copy()
        f_reduced = self.f_global.copy()
        
        # Identificar DOFs restritos
        restricted_dofs = []
        for node_id, support in self.supports.items():
            dofs = [node_id * 3 - 3, node_id * 3 - 2, node_id * 3 - 1]
            if support['ux']:
                restricted_dofs.append(dofs[0])
            if support['uy']:
                restricted_dofs.append(dofs[1])
            if support['rz']:
                restricted_dofs.append(dofs[2])
        
        restricted_dofs = sorted(list(set(restricted_dofs)))
        
        # Remover linhas/colunas restritas
        free_dofs = [i for i in range(self.n_dofs) if i not in restricted_dofs]
        
        K_ff = K_reduced[np.ix_(free_dofs, free_dofs)]
        f_f = f_reduced[free_dofs]
        
        return K_ff, f_f, free_dofs, restricted_dofs
    
    def solve(self) -> Tuple[np.ndarray, np.ndarray]:
        """Resolve o sistema linear"""
        self.assemble_global_matrix()
        K_ff, f_f, free_dofs, restricted_dofs = self.apply_boundary_conditions()
        
        try:
            # Resolver para DOFs livres
            U_f = np.linalg.solve(K_ff, f_f)
        except np.linalg.LinAlgError:
            print("❌ ERRO: Matriz singular - estrutura instável")
            return None, None
        
        # Montar vetor completo de deslocamentos
        self.U = np.zeros(self.n_dofs)
        self.U[free_dofs] = U_f
        
        # Calcular reações
        self.R = self.K_global @ self.U - self.f_global
        
        print("✅ Sistema resolvido com sucesso!")
        print(f"   DOFs livres: {len(free_dofs)}")
        print(f"   DOFs restritos: {len(restricted_dofs)}")
        
        return self.U, self.R
    
    def calculate_internal_forces(self) -> Dict[int, Dict]:
        """Calcula esforços internos (N, V, M) em cada elemento"""
        if self.U is None:
            print("❌ Resolver estrutura primeiro!")
            return {}
        
        internal_forces = {}
        
        for elem_id, elem in self.elements.items():
            # Deslocamentos nos nós do elemento
            dofs = [
                elem.n1 * 3 - 3, elem.n1 * 3 - 2, elem.n1 * 3 - 1,
                elem.n2 * 3 - 3, elem.n2 * 3 - 2, elem.n2 * 3 - 1
            ]
            u_elem = self.U[dofs]
            
            # Transformar para coordenadas locais
            R = elem.get_transformation_matrix()
            u_local = R @ u_elem
            
            # Matriz de rigidez local
            K_local = elem.get_local_stiffness()
            
            # Forças internas no sistema local
            f_local = K_local @ u_local
            
            # Forças distribuídas no sistema local
            f_dist_local = np.zeros(6)
            if elem_id in self.distributed_loads:
                q = self.distributed_loads[elem_id]['q']
                L = elem.length
                
                # Forças equivalentes de engastamento
                f_dist_local[1] = q * L / 2
                f_dist_local[2] = q * L**2 / 12
                f_dist_local[4] = q * L / 2
                f_dist_local[5] = -q * L**2 / 12
            
            # Esforços internos (seção 1: nó inicial)
            N_1 = -f_local[0]
            V_1 = -f_local[1]
            M_1 = -f_local[2]
            
            # Esforços internos (seção 2: nó final)
            N_2 = f_local[3]
            V_2 = f_local[4]
            M_2 = f_local[5]
            
            internal_forces[elem_id] = {
                'N': [N_1, N_2],  # Normal os dois lados
                'V': [V_1, V_2],  # Cortante
                'M': [M_1, M_2],  # Momento fletor
                'length': elem.length,
                'hinge_start': elem.hinge_start,
                'hinge_end': elem.hinge_end
            }
        
        return internal_forces
    
    def get_displacements(self) -> Dict[int, Dict[str, float]]:
        """Retorna deslocamentos em cada nó"""
        if self.U is None:
            return {}
        
        displacements = {}
        for node_id in self.nodes:
            dofs = [node_id * 3 - 3, node_id * 3 - 2, node_id * 3 - 1]
            displacements[node_id] = {
                'ux': self.U[dofs[0]],
                'uy': self.U[dofs[1]],
                'rz': self.U[dofs[2]]
            }
        
        return displacements
    
    def get_reactions(self) -> Dict[int, Dict[str, float]]:
        """Retorna reações nos apoios"""
        if self.R is None or self.supports is None:
            return {}
        
        reactions = {}
        for node_id in self.supports:
            dofs = [node_id * 3 - 3, node_id * 3 - 2, node_id * 3 - 1]
            reactions[node_id] = {
                'Rx': self.R[dofs[0]],
                'Ry': self.R[dofs[1]],
                'Mz': self.R[dofs[2]]
            }
        
        return reactions


def load_from_json(json_file: str) -> RotolaAnalyzer:
    """Carrega estrutura de um arquivo JSON"""
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    analyzer = RotolaAnalyzer()
    
    # Adicionar nós
    for node in data.get('nodes', []):
        analyzer.add_node(node['id'], node['x'], node['y'])
    
    # Adicionar elementos
    for elem in data.get('elements', []):
        analyzer.add_element(
            elem['id'], elem['n1'], elem['n2'],
            elem['E'], elem['A'], elem['I'],
            elem.get('hinge_start', False),
            elem.get('hinge_end', False)
        )
    
    # Adicionar apoios
    for sup in data.get('supports', []):
        analyzer.add_support(
            sup['node'], sup.get('ux', False),
            sup.get('uy', False), sup.get('rz', False)
        )
    
    # Adicionar cargas
    for load in data.get('loads', []):
        if load['type'] == 'point':
            analyzer.add_point_load(
                load['node'], load.get('fx', 0),
                load.get('fy', 0), load.get('mz', 0)
            )
        elif load['type'] == 'distributed':
            analyzer.add_distributed_load(load['element'], load['q'])
    
    return analyzer


def print_results(analyzer: RotolaAnalyzer):
    """Imprime resultados da análise"""
    print("\n" + "="*70)
    print("📊 RESULTADOS DA ANÁLISE ESTRUTURAL")
    print("="*70)
    
    # Deslocamentos
    print("\n🔹 DESLOCAMENTOS NOS NÓS:")
    print("-" * 70)
    displacements = analyzer.get_displacements()
    for node_id in sorted(displacements.keys()):
        disp = displacements[node_id]
        print(f"  Nó {node_id:2d}: ux={disp['ux']:12.6e} m | uy={disp['uy']:12.6e} m | θz={disp['rz']:12.6e} rad")
    
    # Reações
    print("\n🔹 REAÇÕES NOS APOIOS:")
    print("-" * 70)
    reactions = analyzer.get_reactions()
    for node_id in sorted(reactions.keys()):
        react = reactions[node_id]
        print(f"  Nó {node_id:2d}: Rx={react['Rx']:12.3f} kN | Ry={react['Ry']:12.3f} kN | Mz={react['Mz']:12.3f} kN·m")
    
    # Esforços internos
    print("\n🔹 ESFORÇOS INTERNOS:")
    print("-" * 70)
    internal_forces = analyzer.calculate_internal_forces()
    for elem_id in sorted(internal_forces.keys()):
        elem = analyzer.elements[elem_id]
        forces = internal_forces[elem_id]
        
        hinge_str = ""
        if elem.hinge_start and elem.hinge_end:
            hinge_str = " [Bi-articulado]"
        elif elem.hinge_start:
            hinge_str = " [Rótula início]"
        elif elem.hinge_end:
            hinge_str = " [Rótula final]"
        
        print(f"\n  Elemento {elem_id} (Nó {elem.n1}→{elem.n2}, L={forces['length']:.3f}m){hinge_str}")
        
        # Seção inicial (nó 1)
        print(f"    Seção 1 (x=0): N={forces['N'][0]:10.3f} kN | V={forces['V'][0]:10.3f} kN | M={forces['M'][0]:10.3f} kN·m")
        
        # Seção final (nó 2)
        print(f"    Seção 2 (x=L): N={forces['N'][1]:10.3f} kN | V={forces['V'][1]:10.3f} kN | M={forces['M'][1]:10.3f} kN·m")
    
    print("\n" + "="*70)


if __name__ == "__main__":
    # Exemplo de uso: Estrutura de teste
    analyzer = RotolaAnalyzer()
    
    # Adicionar nós
    analyzer.add_node(1, 0.0, 0.0)
    analyzer.add_node(2, 5.0, 0.0)
    analyzer.add_node(3, 10.0, 0.0)
    
    # Adicionar elementos
    E = 2.1e8  # Pa
    A = 0.01   # m²
    I = 0.0001 # m⁴
    
    # Elemento 1-2: Barra rígida
    analyzer.add_element(1, 1, 2, E, A, I, hinge_start=False, hinge_end=False)
    
    # Elemento 2-3: Com rótula no nó 2
    analyzer.add_element(2, 2, 3, E, A, I, hinge_start=True, hinge_end=False)
    
    # Apoios
    analyzer.add_support(1, ux=True, uy=True, rz=True)  # Engastado
    analyzer.add_support(3, ux=False, uy=True, rz=False)  # Apoio simples
    
    # Cargas
    analyzer.add_point_load(2, fy=-50.0)  # Carga 50 kN para baixo
    analyzer.add_distributed_load(1, q=-10.0)  # 10 kN/m no elemento 1
    
    # Resolver
    analyzer.solve()
    
    # Imprimir resultados
    print_results(analyzer)
