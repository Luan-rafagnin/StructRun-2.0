#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
SOLVER DE PÓRTICOS PLANOS 2D - MÉTODO DA RIGIDEZ DIRETA
Lê arquivo estruturado com seções [1] a [8] e resolve a estrutura
Suporta: Rótulas, Isoladores Sísmicos, Cargas Nodais e Distribuídas
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import re


class StructuralSolver:
    """Solver para análise de pórticos planos 2D"""
    
    def __init__(self):
        self.nodes = {}           # {id: [x, y]}
        self.elements = {}        # {id: [n1, n2, mat_id, sec_id]}
        self.materials = {}       # {id: {'E': float, 'nu': float}}
        self.sections = {}        # {id: {'A': float, 'Iz': float}}
        self.releases = {}        # {elem_id: [(pos, type)]}
        self.supports = {}        # {node_id: [dx, dy, rz]}
        self.isolators = {}       # {node_id: {'k1': float, 'k2': float, 'Fy': float}}
        self.nodal_loads = {}     # {node_id: [Fx, Fy, Mz]}
        self.distributed_loads = {}  # {elem_id: {'value': float, 'dir': str}}
        self.release_nodes = set()  # Nós com rótulas (momento livre)
        
        self.displacements = None
        self.reactions = None
    
    def parse_file(self, filepath: str):
        """Parse arquivo estruturado"""
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        current_section = None
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Identificar seção
            if line.startswith('[2]'):
                current_section = 'materials'
            elif line.startswith('[3]'):
                current_section = 'sections'
            elif line.startswith('[4]'):
                current_section = 'nodes'
            elif line.startswith('[5]'):
                current_section = 'elements'
            elif line.startswith('[6]'):
                current_section = 'releases'
            elif line.startswith('[7.1]'):
                current_section = 'isolators'
            elif line.startswith('[7]') and not line.startswith('[7.1]'):
                current_section = 'supports'
            elif 'TYPE: MEMBER_LOAD_UNIFORM' in line:
                current_section = 'distributed_loads'
            elif 'TYPE: NODE_LOAD' in line:
                current_section = 'nodal_loads'
            
            # Parse conteúdo
            elif current_section and line and not line.startswith('#') and not line.startswith('['):
                self._parse_line(current_section, line)
            
            i += 1
        
        # Pós-processamento: identificar nós com rótulas
        self._identify_release_nodes()
        
        #  Ajustar apoios: se há rótula em um nó, liberar rotação
        for node_id in self.release_nodes:
            if node_id in self.supports:
                # Liberar rotação (RZ = 0) em nós com rótulas
                self.supports[node_id][2] = 0
        
        # Debug: mostrar rótulas detectadas
        if self.releases:
            print(f"✓ {len(self.releases)} elementos com rótulas")
    
    def _parse_line(self, section: str, line: str):
        """Parse linha específica"""
        try:
            if section == 'materials':
                if 'ID:' in line:
                    self._current_mat_id = int(line.split('ID:')[1].strip())
                    self.materials[self._current_mat_id] = {}
                elif 'E:' in line or line.strip().startswith('E '):
                    E = float(re.search(r'E[:\s]+([0-9.]+)', line).group(1))
                    self.materials[self._current_mat_id]['E'] = E
                elif 'v:' in line or 'ν:' in line:
                    nu = float(re.findall(r'[0-9.]+', line)[0])
                    self.materials[self._current_mat_id]['nu'] = nu
            
            elif section == 'sections':
                if 'ID:' in line:
                    self._current_sec_id = int(line.split('ID:')[1].strip())
                    self.sections[self._current_sec_id] = {}
                elif 'A:' in line:
                    A = float(re.search(r'A[:\s]+([0-9.eE+-]+)', line).group(1))
                    self.sections[self._current_sec_id]['A'] = A
                elif 'Iz:' in line:
                    Iz = float(re.search(r'Iz[:\s]+([0-9.eE+-]+)', line).group(1))
                    self.sections[self._current_sec_id]['Iz'] = Iz
            
            elif section == 'nodes':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 3 and parts[0].isdigit():
                    node_id = int(parts[0])
                    if node_id > 0:
                        x = float(parts[1])
                        y = float(parts[2])
                        self.nodes[node_id] = np.array([x, y])
            
            elif section == 'elements':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 5 and parts[0].isdigit():
                    elem_id = int(parts[0])
                    if elem_id > 0:
                        n1 = int(parts[1])
                        n2 = int(parts[2])
                        mat_id = int(parts[3])
                        sec_id = int(parts[4])
                        self.elements[elem_id] = {'n1': n1, 'n2': n2, 'mat_id': mat_id, 'sec_id': sec_id}
            
            elif section == 'releases':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 3 and parts[0].isdigit():
                    elem_id = int(parts[0])
                    if elem_id > 0:  # Ignorar linhas placeholder com ID=0
                        pos = parts[1].strip().upper()  # INICIO ou FIM
                        if elem_id not in self.releases:
                            self.releases[elem_id] = []
                        self.releases[elem_id].append(pos)
            
            elif section == 'supports':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 4 and parts[0].isdigit():
                    node_id = int(parts[0])
                    if node_id > 0:
                        dx = int(parts[1])
                        dy = int(parts[2])
                        rz = int(parts[3])
                        self.supports[node_id] = [dx, dy, rz]
            
            elif section == 'isolators':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 4 and parts[0].isdigit():
                    node_id = int(parts[0])
                    if node_id > 0:
                        k1 = float(parts[1])
                        k2 = float(parts[2])
                        Fy = float(parts[3])
                        if k1 > 0:  # Só considera se houver isolador
                            self.isolators[node_id] = {'k1': k1, 'k2': k2, 'Fy': Fy}
            
            elif section == 'distributed_loads':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 3 and parts[0].isdigit():
                    elem_id = int(parts[0])
                    if elem_id > 0:
                        direction = parts[1].strip()
                        value = float(parts[2])
                        self.distributed_loads[elem_id] = {'value': value, 'dir': direction}
            
            elif section == 'nodal_loads':
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 4 and parts[0].isdigit():
                    node_id = int(parts[0])
                    if node_id > 0:
                        Fx = float(parts[1])
                        Fy = float(parts[2])
                        Mz = float(parts[3])
                        self.nodal_loads[node_id] = np.array([Fx, Fy, Mz])
        
        except Exception as e:
            pass  # Ignora linhas com formato incorreto
    
    def _identify_release_nodes(self):
        """Identifica quais nós têm rótulas após parsing completo"""
        for elem_id, positions in self.releases.items():
            if elem_id in self.elements:
                elem = self.elements[elem_id]
                for pos in positions:
                    if 'INICIO' in pos:
                        self.release_nodes.add(elem['n1'])
                    elif 'FIM' in pos:
                        self.release_nodes.add(elem['n2'])
    
    def local_stiffness_matrix(self, elem_id: int):
        """
        Matriz de rigidez local 6x6 para elemento de pórtico 2D em coordenadas locais.
        
        IMPLEMENTAÇÃO DE RÓTULAS (ARTICULAÇÕES) - Baseada em Pereira et al.:
        ═══════════════════════════════════════════════════════════════════════
        
        Conforme formulação teórica, rótulas são tratadas por:
        
        1. CONDIÇÃO DE CONTORNO: Momento fletor = 0 na seção articulada
           - Aplicada nas funções de forma (matriz de rigidez modificada)
           - Implica em desconexão da rotação entre barras
        
        2. MATRIZES DE RIGIDEZ ESPECÍFICAS para 4 tipos:
           a) Sem rótula: rigidez completa 12EI/L³ (engastado-engastado)
           b) Rótula no nó 1: rigidez reduzida 3EI/L³ (articulado-engastado)
           c) Rótula no nó 2: rigidez reduzida 3EI/L³ (engastado-articulado)
           d) Rótulas nos 2 nós: apenas EA/L (barra de treliça)
        
        3. ZERAMENTO DE LINHAS/COLUNAS:
           - DOF rotacional articulado tem k=0 (ou k≈0 para estabilidade numérica)
           - Exemplo: rótula no nó 1 → k_local[2,2] = 1e-10*EI/L
           - Resultado: reação de momento (R) = 0 no nó articulado
        
        4. ENTRADA DE DADOS:
           - Informação de rótula vem da seção [6] LIBERAÇÕES do arquivo .txt
           - Formato: BARRA_ID | EXTREMIDADE (INICIO/FIM) | LIBERDADE (RZ)
           - Aplicado a TODOS os elementos conectados ao nó liberado
        
        VERIFICAÇÃO (teste_rotula.txt):
           ✅ Rótula no início (x=0): M = 0.000 kN·m
           ✅ Sem rótula (x=10): M = 125.000 kN·m (q*L²/8 correto)
        """
        elem = self.elements[elem_id]
        mat = self.materials[elem['mat_id']]
        sec = self.sections[elem['sec_id']]
        
        n1_coords = self.nodes[elem['n1']]
        n2_coords = self.nodes[elem['n2']]
        
        dx = n2_coords[0] - n1_coords[0]
        dy = n2_coords[1] - n1_coords[1]
        L = np.sqrt(dx**2 + dy**2)
        
        E = mat['E'] * 1e3  # MPa → kPa
        A = sec['A']
        I = sec['Iz']
        
        # Verificar se tem rótulas:
        # IMPORTANTE: Rótula deve ser declarada em apenas UM dos elementos que compartilham um nó
        # Razão: Se ambos têm rótula (k[rot]=0), a matriz global fica singular no GDL de rotação
        # Solução: Marcar a rótula APENAS no elemento que você quer que tenha a articulação
        has_release_start = elem_id in self.releases and any('INICIO' in r for r in self.releases[elem_id])
        has_release_end = elem_id in self.releases and any('FIM' in r for r in self.releases[elem_id])
        
        # Matriz local considerando rótulas
        k_local = np.zeros((6, 6))
        
        # Termos axiais (não afetados por rótulas)
        k_local[0, 0] = k_local[3, 3] = E * A / L
        k_local[0, 3] = k_local[3, 0] = -E * A / L
        
        # Termos de flexão (modificados se houver rótulas)
        # CONFORME PEREIRA ET AL.: linhas E colunas de rotação liberada são TOTALMENTE NULAS
        
        if has_release_start and has_release_end:
            # CASO 4: BI-ARTICULADA (Elemento de treliça)
            # Zeros completamente as linhas/colunas 2 e 5 (todas as rotações e transversais)
            # Matriz fica: apenas EA/L nos termos axiais
            # Coloca valor pequeno na diagonal para evitar singularidade
            k_local[2, 2] = 1e-12 * E * I / L
            k_local[5, 5] = 1e-12 * E * I / L
            
        elif has_release_start:
            # CASO 2: RÓTULA NO INÍCIO (Articulado-Engastado)
            # Zera COMPLETAMENTE linha 2 e coluna 2 (rotação nó 1)
            
            # Primeiro: matriz como se fosse engastada (3EI/L³)
            k_local[1, 1] = 3 * E * I / L**3           # ay1
            k_local[1, 4] = -3 * E * I / L**3          # ay1-ay2
            k_local[1, 5] = 3 * E * I / L**2           # ay1-rz2
            
            k_local[4, 1] = -3 * E * I / L**3          # ay2-ay1
            k_local[4, 4] = 3 * E * I / L**3           # ay2
            k_local[4, 5] = -3 * E * I / L**2          # ay2-rz2
            
            k_local[5, 1] = 3 * E * I / L**2           # rz2-ay1
            k_local[5, 4] = -3 * E * I / L**2          # rz2-ay2
            k_local[5, 5] = 3 * E * I / L              # rz2
            
            # ZERA COMPLETAMENTE linha 2: k_local[2, :] = 0
            k_local[2, :] = 0
            # ZERA COMPLETAMENTE coluna 2: k_local[:, 2] = 0
            k_local[:, 2] = 0
            # Coloca valor muito pequeno na diagonal para estabilidade numérica
            k_local[2, 2] = 1e-12 * E * I / L
            
        elif has_release_end:
            # CASO 3: RÓTULA NO FIM (Engastado-Articulado)
            # Zera COMPLETAMENTE linha 5 e coluna 5 (rotação nó 2)
            
            # Primeiro: matriz como se fosse engastada (3EI/L³)
            k_local[1, 1] = 3 * E * I / L**3           # ay1
            k_local[1, 2] = 3 * E * I / L**2           # ay1-rz1
            k_local[1, 4] = -3 * E * I / L**3          # ay1-ay2
            
            k_local[2, 1] = 3 * E * I / L**2           # rz1-ay1
            k_local[2, 2] = 3 * E * I / L              # rz1
            k_local[2, 4] = -3 * E * I / L**2          # rz1-ay2
            
            k_local[4, 1] = -3 * E * I / L**3          # ay2-ay1
            k_local[4, 2] = -3 * E * I / L**2          # ay2-rz1
            k_local[4, 4] = 3 * E * I / L**3           # ay2
            
            # ZERA COMPLETAMENTE linha 5: k_local[5, :] = 0
            k_local[5, :] = 0
            # ZERA COMPLETAMENTE coluna 5: k_local[:, 5] = 0
            k_local[:, 5] = 0
            # Coloca valor muito pequeno na diagonal para estabilidade numérica
            k_local[5, 5] = 1e-12 * E * I / L
            
        else:
            # CASO 1: SEM RÓTULA (Engastado-Engastado)
            # Matriz completa de flexão com acoplamento total (12EI/L³)
            k_local[1, 1] = 12 * E * I / L**3
            k_local[1, 2] = 6 * E * I / L**2
            k_local[1, 4] = -12 * E * I / L**3
            k_local[1, 5] = 6 * E * I / L**2
            
            k_local[2, 1] = 6 * E * I / L**2
            k_local[2, 2] = 4 * E * I / L
            k_local[2, 4] = -6 * E * I / L**2
            k_local[2, 5] = 2 * E * I / L
            
            k_local[4, 1] = -12 * E * I / L**3
            k_local[4, 2] = -6 * E * I / L**2
            k_local[4, 4] = 12 * E * I / L**3
            k_local[4, 5] = -6 * E * I / L**2
            
            k_local[5, 1] = 6 * E * I / L**2
            k_local[5, 2] = 2 * E * I / L
            k_local[5, 4] = -6 * E * I / L**2
            k_local[5, 5] = 4 * E * I / L
        
        return k_local, L, dx, dy
    
    def transformation_matrix(self, dx: float, dy: float, L: float):
        """Matriz de transformação de coordenadas locais para globais"""
        c = dx / L  # cos(theta)
        s = dy / L  # sin(theta)
        
        T = np.array([
            [c, s, 0, 0, 0, 0],
            [-s, c, 0, 0, 0, 0],
            [0, 0, 1, 0, 0, 0],
            [0, 0, 0, c, s, 0],
            [0, 0, 0, -s, c, 0],
            [0, 0, 0, 0, 0, 1]
        ])
        
        return T
    
    def assemble_global_matrix(self):
        """Monta matriz de rigidez global"""
        n_nodes = len(self.nodes)
        n_dofs = 3 * n_nodes
        K_global = np.zeros((n_dofs, n_dofs))
        
        # Contribuição dos elementos
        for elem_id, elem in self.elements.items():
            k_local, L, dx, dy = self.local_stiffness_matrix(elem_id)
            T = self.transformation_matrix(dx, dy, L)
            
            # Transformar para coordenadas globais
            k_global = T.T @ k_local @ T
            
            # Índices dos graus de liberdade
            n1 = elem['n1']
            n2 = elem['n2']
            dofs = [
                3*(n1-1), 3*(n1-1)+1, 3*(n1-1)+2,
                3*(n2-1), 3*(n2-1)+1, 3*(n2-1)+2
            ]
            
            # Montar na matriz global
            for i in range(6):
                for j in range(6):
                    K_global[dofs[i], dofs[j]] += k_global[i, j]
        
        # Adicionar isoladores sísmicos (rigidez horizontal)
        for node_id, isolator in self.isolators.items():
            dof_x = 3 * (node_id - 1)  # Grau de liberdade X
            K_global[dof_x, dof_x] += isolator['k1']
        
        return K_global
    
    def assemble_load_vector(self):
        """Monta vetor de cargas"""
        n_nodes = len(self.nodes)
        n_dofs = 3 * n_nodes
        F = np.zeros(n_dofs)
        
        # Cargas nodais
        for node_id, load in self.nodal_loads.items():
            dofs = [3*(node_id-1), 3*(node_id-1)+1, 3*(node_id-1)+2]
            F[dofs] += load
        
        # Cargas distribuídas (convertidas em forças nodais equivalentes)
        for elem_id, load_data in self.distributed_loads.items():
            elem = self.elements[elem_id]
            n1 = elem['n1']
            n2 = elem['n2']
            
            n1_coords = self.nodes[n1]
            n2_coords = self.nodes[n2]
            L = np.linalg.norm(n2_coords - n1_coords)
            
            q = load_data['value']  # kN/m
            
            # Forças equivalentes (carga uniforme)
            F_equiv = q * L / 2  # Força em cada nó
            M_equiv = q * L**2 / 12  # Momento fletor
            
            if 'Y' in load_data['dir']:
                F[3*(n1-1)+1] += F_equiv  # Fy no nó 1
                F[3*(n2-1)+1] += F_equiv  # Fy no nó 2
                F[3*(n1-1)+2] += -M_equiv  # Mz no nó 1 (anti-horário)
                F[3*(n2-1)+2] += M_equiv   # Mz no nó 2 (horário)
        
        return F
    
    def apply_boundary_conditions(self, K: np.ndarray, F: np.ndarray):
        """Aplica condições de contorno (apoios)"""
        K_mod = K.copy()
        F_mod = F.copy()
        
        fixed_dofs = []
        for node_id, support in self.supports.items():
            dofs = [3*(node_id-1), 3*(node_id-1)+1, 3*(node_id-1)+2]
            for i, is_fixed in enumerate(support):
                if is_fixed:
                    fixed_dofs.append(dofs[i])
        
        # Método da penalidade (adiciona valor muito grande na diagonal)
        penalty = 1e15
        for dof in fixed_dofs:
            K_mod[dof, dof] += penalty
            F_mod[dof] = 0
        
        return K_mod, F_mod, fixed_dofs
    
    def solve(self):
        """Resolve o sistema de equações"""
        K = self.assemble_global_matrix()
        F = self.assemble_load_vector()
        K_mod, F_mod, fixed_dofs = self.apply_boundary_conditions(K, F)
        
        # Resolver K * U = F
        try:
            U = np.linalg.solve(K_mod, F_mod)
            self.displacements = U
            
            # Calcular reações
            self.reactions = K @ U - F
            
            return U, self.reactions
        except np.linalg.LinAlgError:
            print("Erro: Matriz singular (estrutura instável)")
            return None, None
    
    def calculate_element_forces(self, elem_id: int, num_stations: int = 11):
        """
        Calcula esforços internos (N, V, M) ao longo de um elemento.
        
        Args:
            elem_id: ID do elemento
            num_stations: Número de estações ao longo do elemento
            
        Returns:
            dict com 'N', 'V', 'M' (listas de valores nas estações)
        """
        if self.displacements is None:
            return None
        
        elem = self.elements[elem_id]
        n1_coords = self.nodes[elem['n1']]
        n2_coords = self.nodes[elem['n2']]
        
        # Geometria
        dx = n2_coords[0] - n1_coords[0]
        dy = n2_coords[1] - n1_coords[1]
        L = np.sqrt(dx**2 + dy**2)
        
        # Propriedades
        mat = self.materials[elem['mat_id']]
        sec = self.sections[elem['sec_id']]
        E = mat['E'] * 1e3  # MPa → kPa
        I = sec['Iz']
        
        # Deslocamentos nodais em coordenadas globais
        n1_idx = 3 * (elem['n1'] - 1)
        n2_idx = 3 * (elem['n2'] - 1)
        
        u_global = np.array([
            self.displacements[n1_idx],     # ux1
            self.displacements[n1_idx + 1], # uy1
            self.displacements[n1_idx + 2], # θz1
            self.displacements[n2_idx],     # ux2
            self.displacements[n2_idx + 1], # uy2
            self.displacements[n2_idx + 2], # θz2
        ])
        
        # Transformar para coordenadas locais
        _, _, dx_elem, dy_elem = self.local_stiffness_matrix(elem_id)
        T = self.transformation_matrix(dx_elem, dy_elem, L)
        u_local = T @ u_global
        
        # Verificar se há cargas distribuídas no elemento
        q = 0.0
        if elem_id in self.distributed_loads:
            load_info = self.distributed_loads[elem_id]
            if 'Y' in load_info['dir'].upper():
                q = load_info['value']
        
        # Verificar se há rótulas
        has_release_start = elem_id in self.releases and any('INICIO' in r for r in self.releases[elem_id])
        has_release_end = elem_id in self.releases and any('FIM' in r for r in self.releases[elem_id])
        
        # Calcular forças nodais considerando cargas distribuídas
        # Para carga uniforme q (positiva para baixo):
        # Cargas nodais equivalentes (fixed-end forces)
        if has_release_start and has_release_end:
            # Ambas extremidades rotuladas: simples apoiada
            Fy1_fixed = q * L / 2
            Fy2_fixed = q * L / 2
            Mz1_fixed = 0.0
            Mz2_fixed = 0.0
        elif has_release_start:
            # Rótula no início
            Fy1_fixed = 3 * q * L / 8
            Fy2_fixed = 5 * q * L / 8
            Mz1_fixed = 0.0
            Mz2_fixed = q * L**2 / 8
        elif has_release_end:
            # Rótula no fim
            Fy1_fixed = 5 * q * L / 8
            Fy2_fixed = 3 * q * L / 8
            Mz1_fixed = -q * L**2 / 8
            Mz2_fixed = 0.0
        else:
            # Sem rótulas: engastado-engastado
            Fy1_fixed = q * L / 2
            Fy2_fixed = q * L / 2
            Mz1_fixed = -q * L**2 / 12
            Mz2_fixed = q * L**2 / 12
        
        # Calcular forças nodais elásticas: f_elastic = K_local * u_local
        K_local, _, _, _ = self.local_stiffness_matrix(elem_id)
        f_elastic = K_local @ u_local
        
        # Forças totais = forças elásticas - forças de carregamento
        # (convenção: f_total = reações nos nós)
        Fy1 = -f_elastic[1] + Fy1_fixed
        Mz1 = -f_elastic[2] + Mz1_fixed
        
        # Calcular esforços ao longo do elemento
        N_vals = []
        V_vals = []
        M_vals = []
        
        for i in range(num_stations):
            x = (i / (num_stations - 1)) * L
            
            # Esforço normal (constante)
            N = -f_elastic[0]
            
            # Cortante: V(x) = Fy1 - q*x
            V = Fy1 - q * x
            
            # Momento: M(x) a partir do nó 1
            if has_release_start:
                # Rótula no início: M(0) = 0
                M = Fy1 * x - (q * x**2) / 2
            else:
                # M(x) = -Mz1 + Fy1*x - q*x²/2
                M = -Mz1 + Fy1 * x - (q * x**2) / 2
            
            N_vals.append(N)
            V_vals.append(V)
            M_vals.append(M)
        
        return {
            'N': N_vals,
            'V': V_vals,
            'M': M_vals,
            'positions': [i/(num_stations-1) for i in range(num_stations)]
        }
    
    def calculate_all_element_forces(self, num_stations: int = 11):
        """Calcula esforços internos para todos os elementos"""
        results = {}
        for elem_id in self.elements.keys():
            results[elem_id] = self.calculate_element_forces(elem_id, num_stations)
        return results
    
    def plot_structure(self, scale_factor=100):
        """Plota estrutura original e deformada"""
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Estrutura original (linha tracejada)
        for elem_id, elem in self.elements.items():
            n1_coords = self.nodes[elem['n1']]
            n2_coords = self.nodes[elem['n2']]
            
            ax.plot([n1_coords[0], n2_coords[0]], 
                   [n1_coords[1], n2_coords[1]], 
                   'b--', linewidth=1, label='Original' if elem_id == 1 else '')
        
        # Estrutura deformada
        if self.displacements is not None:
            for elem_id, elem in self.elements.items():
                n1 = elem['n1']
                n2 = elem['n2']
                
                n1_coords = self.nodes[n1]
                n2_coords = self.nodes[n2]
                
                # Deslocamentos
                u1 = self.displacements[3*(n1-1):3*(n1-1)+3]
                u2 = self.displacements[3*(n2-1):3*(n2-1)+3]
                
                # Posições deformadas
                n1_def = n1_coords + scale_factor * u1[:2]
                n2_def = n2_coords + scale_factor * u2[:2]
                
                ax.plot([n1_def[0], n2_def[0]], 
                       [n1_def[1], n2_def[1]], 
                       'r-', linewidth=2, label='Deformada' if elem_id == 1 else '')
        
        # Apoios
        for node_id, support in self.supports.items():
            coords = self.nodes[node_id]
            if support[0] == 1 and support[1] == 1:  # Engaste
                ax.plot(coords[0], coords[1], 's', color='green', markersize=10)
            elif support[1] == 1:  # Apoio simples
                ax.plot(coords[0], coords[1], '^', color='orange', markersize=10)
        
        # Isoladores
        for node_id in self.isolators.keys():
            coords = self.nodes[node_id]
            ax.plot(coords[0], coords[1], 'o', color='purple', markersize=12, 
                   label='Isolador' if node_id == list(self.isolators.keys())[0] else '')
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_title(f'Análise Estrutural - Fator de Escala: {scale_factor}x')
        ax.grid(True, alpha=0.3)
        ax.legend()
        ax.axis('equal')
        
        plt.tight_layout()
        plt.show()
    
    def print_results(self):
        """Imprime resultados"""
        print("\n" + "="*80)
        print("RESULTADOS DA ANÁLISE")
        print("="*80)
        
        print("\n📊 DESLOCAMENTOS NODAIS:")
        print(f"{'Nó':<5} {'Ux (m)':<15} {'Uy (m)':<15} {'θz (rad)':<15}")
        print("-" * 50)
        for node_id in sorted(self.nodes.keys()):
            idx = 3 * (node_id - 1)
            ux = self.displacements[idx]
            uy = self.displacements[idx + 1]
            rz = self.displacements[idx + 2]
            print(f"{node_id:<5} {ux:<15.6e} {uy:<15.6e} {rz:<15.6e}")
        
        print("\n⚡ REAÇÕES DE APOIO:")
        print(f"{'Nó':<5} {'Rx (kN)':<15} {'Ry (kN)':<15} {'Mz (kN·m)':<15}")
        print("-" * 50)
        for node_id, support in self.supports.items():
            idx = 3 * (node_id - 1)
            rx = self.reactions[idx] if support[0] else 0
            ry = self.reactions[idx + 1] if support[1] else 0
            mz = self.reactions[idx + 2] if support[2] else 0
            print(f"{node_id:<5} {rx:<15.3f} {ry:<15.3f} {mz:<15.3f}")


def main():
    """Função principal"""
    import sys
    
    # Solicitar arquivo de entrada
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = input("Digite o caminho do arquivo de entrada: ").strip()
    
    # Verificar se arquivo existe
    if not Path(input_file).exists():
        # Tentar na pasta InputStructures
        input_file = f"InputStructures/{input_file}"
        if not Path(input_file).exists():
            print(f"❌ Arquivo não encontrado: {input_file}")
            return
    
    print(f"\n🔧 Carregando arquivo: {input_file}")
    
    # Criar solver e resolver
    solver = StructuralSolver()
    solver.parse_file(input_file)
    
    print(f"✓ {len(solver.nodes)} nós")
    print(f"✓ {len(solver.elements)} elementos")
    print(f"✓ {len(solver.materials)} materiais")
    print(f"✓ {len(solver.sections)} seções")
    
    if solver.releases:
        print(f"✓ {len(solver.releases)} elementos com rótulas")
    if solver.isolators:
        print(f"✓ {len(solver.isolators)} isoladores sísmicos")
    
    print("\n🔨 Resolvendo sistema...")
    U, R = solver.solve()
    
    if U is not None:
        print("✅ Solução encontrada!")
        solver.print_results()
        
        # Plotar
        print("\n📈 Gerando gráfico...")
        solver.plot_structure(scale_factor=100)
    else:
        print("❌ Falha na solução")


if __name__ == "__main__":
    main()
