#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Conversor de resultados do StructRun C++ para formato Python
Parser para os arquivos de saída do main.cpp
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional


class CppResultsParser:
    """Parse results from StructRun C++ output files"""
    
    def __init__(self, output_file: Path):
        self.output_file = output_file
        self.content = ""
        if output_file.exists():
            with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                self.content = f.read()
    
    def parse_reactions(self) -> Dict[int, Tuple[float, float, float]]:
        """
        Parse reactions from output file
        Returns: {node_id: (Rx, Ry, Rz)}
        """
        reactions = {}
        # O formato do C++ varia, implementar parsing específico aqui
        # Por enquanto retorna vazio
        return reactions
    
    def parse_displacements(self) -> Dict[int, Tuple[float, float, float]]:
        """
        Parse displacements from output file
        Returns: {node_id: (dx, dy, rz)}
        """
        displacements = {}
        
        # Procurar por "Global Displacement Matrix" no arquivo
        pattern = r"Global Displacement Matrix\s+((?:\s*\d+\s*[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?\s*)+)"
        matches = re.finditer(pattern, self.content)
        
        for match in matches:
            lines = match.group(1).strip().split('\n')
            for line in lines:
                txt = line.strip()
                m = re.match(r"^(\d+)\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)$", txt)
                if m:
                    idx = int(m.group(1))
                    value = float(m.group(2))
                    # Agrupar por nós (cada nó tem 3 DOF)
                    node_id = (idx - 1) // 3 + 1
                    dof_local = (idx - 1) % 3
                    
                    if node_id not in displacements:
                        displacements[node_id] = [0.0, 0.0, 0.0]
                    displacements[node_id][dof_local] = value
        
        # Converter listas para tuplas
        return {k: tuple(v) for k, v in displacements.items()}
    
    def parse_element_forces(self, element_id: int) -> Optional[Dict]:
        """
        Parse internal forces for a specific element
        Returns: {'N': values, 'V': values, 'M': values, 'x': positions}
        """
        # Procurar seção do elemento no arquivo (formato real: "ELEMENT     N")
        # Pode haver múltiplos blocos do mesmo elemento; usamos o último que contém "Vector Ed"
        pattern = rf"(?im)^\s*ELEMENT\s+{element_id}\s*$"
        matches = list(re.finditer(pattern, self.content))
        if not matches:
            return None
        
        # Extrair vetores de esforços
        forces = {
            'N': [],
            'V': [],
            'M': [],
            'x': []
        }
        
        for match in reversed(matches):
            start = match.end()
            next_match = re.search(r"(?im)^\s*ELEMENT\s+\d+\s*$", self.content[start:])
            end = start + next_match.start() if next_match else len(self.content)
            element_section = self.content[start:end]

            # Parse Vector Ed para obter esforços nas extremidades
            # O bloco esperado é:
            # Vector Ed - Strength Materials
            #   1 <v>
            #   2 <v>
            #   ...
            ved_header = re.search(r"(?im)^\s*Vector Ed - Strength Materials\s*$", element_section)
            if not ved_header:
                continue

            sub = element_section[ved_header.end():]
            ved_values = []
            for line in sub.splitlines():
                txt = line.strip()
                if not txt:
                    continue
                m = re.match(r"^(\d+)\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*$", txt)
                if not m:
                    # fim do bloco numérico
                    if ved_values:
                        break
                    continue
                ved_values.append(float(m.group(2)))
                if len(ved_values) >= 6:
                    break

            # ved_values contém: [N1, V1, M1, N2, V2, M2]
            if len(ved_values) >= 6:
                forces['N'] = [ved_values[0], ved_values[3]]
                forces['V'] = [ved_values[1], ved_values[4]]
                forces['M'] = [ved_values[2], ved_values[5]]
                forces['x'] = [0.0, 1.0]  # Normalizado
                return forces

        return None
    
    def parse_all_elements_forces(self, num_elements: int) -> Dict[int, Dict]:
        """
        Parse forces for all elements
        Returns: {element_id: {'N': [...], 'V': [...], 'M': [...], 'x': [...]}}
        """
        all_forces = {}
        
        for elem_id in range(1, num_elements + 1):
            forces = self.parse_element_forces(elem_id)
            if forces:
                all_forces[elem_id] = forces
        
        return all_forces

    def _extract_element_block(self, element_id: int) -> Optional[str]:
        pattern = rf"(?im)^\s*ELEMENT\s+{element_id}\s*$"
        matches = list(re.finditer(pattern, self.content))
        if not matches:
            return None

        for match in reversed(matches):
            start = match.end()
            next_match = re.search(r"(?im)^\s*ELEMENT\s+\d+\s*$", self.content[start:])
            end = start + next_match.start() if next_match else len(self.content)
            block = self.content[start:end]
            if "Effort diagram - M" in block:
                return block
        return None

    def _parse_numbered_xy_table(self, block: str, header: str) -> List[Tuple[float, float]]:
        lines = block.splitlines()
        start_idx = None
        for i, line in enumerate(lines):
            if line.strip() == header:
                start_idx = i + 1
                break

        if start_idx is None:
            return []

        points: List[Tuple[float, float]] = []
        row_pat = re.compile(r"^\s*\d+\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*$")
        for line in lines[start_idx:]:
            m = row_pat.match(line)
            if not m:
                if points:
                    break
                continue
            points.append((float(m.group(1)), float(m.group(2))))
        return points

    def _parse_local_diagram_values(self, block: str, kind: str) -> List[Tuple[float, float]]:
        # Ex.: header = "Local - Diagram M"
        return self._parse_numbered_xy_table(block, f"Local - Diagram {kind}")

    def _parse_element_diagram_stations(self, element_id: int, kind: str) -> List[Tuple[float, float, float, float]]:
        block = self._extract_element_block(element_id)
        if not block:
            return []

        # 1) Preferir tabela LOCAL e reconstruir como no DSM frontend
        local_vals = self._parse_local_diagram_values(block, kind)
        if local_vals:
            return [(x, val) for x, val in local_vals]  # placeholder; convertido em convert_to_dsm_format

        # 2) Fallback: usar tabela GLOBAL já pronta
        axis = self._parse_numbered_xy_table(block, f"Global Axis - Diagram {kind}")
        env = self._parse_numbered_xy_table(block, f"Global - Diagram {kind}")

        if not axis or not env:
            return []

        n = min(len(axis), len(env))
        stations: List[Tuple[float, float, float, float]] = []
        for i in range(n):
            ax, ay = axis[i]
            bx, by = env[i]
            stations.append((ax, ay, bx, by))
        return stations
    
    def convert_to_dsm_format(self, nodes: List[Dict], elements: List[Dict]) -> Dict:
        """
        Convert parsed results to DSMSolver compatible format
        
        Args:
            nodes: List of node dictionaries with 'id', 'x', 'y'
            elements: List of element dictionaries with 'id', 'n1', 'n2'
        
        Returns:
            Dictionary with 'diagrams', 'reactions', 'displacements'
        """
        num_elements = len(elements)
        
        # Parse dados do arquivo C++
        displacements = self.parse_displacements()
        reactions = self.parse_reactions()
        element_forces = self.parse_all_elements_forces(num_elements)
        
        # Estrutura exatamente compatível com frontend/_draw_diagram_overlay
        # N/V/M: dict[idx_elem_0_based] = list[(ax, ay, bx, by)]
        diagrams = {
            'moment': {},
            'shear': {},
            'normal': {},
            'deformation': {},
        }

        elems_sorted = sorted(elements, key=lambda e: e['id'])

        node_map = {int(n['id']): (float(n['x']), float(n['y'])) for n in nodes}

        for idx, elem in enumerate(elems_sorted):
            elem_id = int(elem['id'])
            stations_m = self._parse_element_diagram_stations(elem_id, "M")
            stations_v = self._parse_element_diagram_stations(elem_id, "V")
            stations_n = self._parse_element_diagram_stations(elem_id, "N")

            # Se veio da tabela LOCAL, cada item está como (x_local, valor)
            # Converte para (ax, ay, bx, by) usando a mesma convenção do dsm_solver.
            if stations_m and len(stations_m[0]) == 2 and elem.get('n1') in node_map and elem.get('n2') in node_map:
                x1, y1 = node_map[int(elem['n1'])]
                x2, y2 = node_map[int(elem['n2'])]
                dx = x2 - x1
                dy = y2 - y1
                L = (dx * dx + dy * dy) ** 0.5
                if L > 1e-12:
                    c = dx / L
                    s = dy / L
                    # Convenção: momento positivo desenhado no lado tracionado (inferior da barra horizontal)
                    # Portanto, vetor normal voltado para baixo em elemento horizontal (0,1) => cw_nx = -s, cw_ny = c
                    cw_nx, cw_ny = -s, c

                    def axis_point(x_local: float) -> Tuple[float, float]:
                        t = max(0.0, min(1.0, x_local / L))
                        return (x1 + dx * t, y1 + dy * t)

                    loc_m = stations_m
                    loc_v = stations_v if stations_v and len(stations_v[0]) == 2 else []
                    loc_n = stations_n if stations_n and len(stations_n[0]) == 2 else []

                    conv_m: List[Tuple[float, float, float, float]] = []
                    for x_local, m_val in loc_m:
                        ax, ay = axis_point(float(x_local))
                        bx = ax + cw_nx * (-float(m_val))
                        by = ay + cw_ny * (-float(m_val))
                        conv_m.append((ax, ay, bx, by))
                    stations_m = conv_m

                    if loc_v:
                        conv_v: List[Tuple[float, float, float, float]] = []
                        for x_local, v_val in loc_v:
                            ax, ay = axis_point(float(x_local))
                            bx = ax + cw_nx * float(v_val)
                            by = ay + cw_ny * float(v_val)
                            conv_v.append((ax, ay, bx, by))
                        stations_v = conv_v

                    if loc_n:
                        conv_n: List[Tuple[float, float, float, float]] = []
                        for x_local, n_val in loc_n:
                            ax, ay = axis_point(float(x_local))
                            bx = ax + cw_nx * float(n_val)
                            by = ay + cw_ny * float(n_val)
                            conv_n.append((ax, ay, bx, by))
                        stations_n = conv_n

            if stations_m:
                diagrams['moment'][idx] = stations_m
            if stations_v:
                diagrams['shear'][idx] = stations_v
            if stations_n:
                diagrams['normal'][idx] = stations_n

            # Fallback de extremidades (caso não existam tabelas de diagrama no output)
            if (not stations_m or not stations_v or not stations_n) and elem_id in element_forces:
                forces = element_forces[elem_id]
                n1 = next((n for n in nodes if n['id'] == elem.get('n1')), None)
                n2 = next((n for n in nodes if n['id'] == elem.get('n2')), None)
                if n1 and n2:
                    x1, y1 = float(n1['x']), float(n1['y'])
                    x2, y2 = float(n2['x']), float(n2['y'])
                    dx = x2 - x1
                    dy = y2 - y1
                    length = (dx * dx + dy * dy) ** 0.5
                    if length > 1e-12:
                        # Mesmo critério de diagrama: normal para baixo em barra horizontal
                        cw_nx, cw_ny = -dy / length, dx / length
                        m_vals = forces.get('M', [0.0, 0.0])
                        v_vals = forces.get('V', [0.0, 0.0])
                        n_vals = forces.get('N', [0.0, 0.0])

                        if not stations_m:
                            diagrams['moment'][idx] = [
                                (x1, y1, x1 + cw_nx * (-float(m_vals[0])), y1 + cw_ny * (-float(m_vals[0]))),
                                (x2, y2, x2 + cw_nx * (-float(m_vals[-1])), y2 + cw_ny * (-float(m_vals[-1]))),
                            ]
                        if not stations_v:
                            diagrams['shear'][idx] = [
                                (x1, y1, x1 + cw_nx * float(v_vals[0]), y1 + cw_ny * float(v_vals[0])),
                                (x2, y2, x2 + cw_nx * float(v_vals[-1]), y2 + cw_ny * float(v_vals[-1])),
                            ]
                        if not stations_n:
                            diagrams['normal'][idx] = [
                                (x1, y1, x1 + cw_nx * float(n_vals[0]), y1 + cw_ny * float(n_vals[0])),
                                (x2, y2, x2 + cw_nx * float(n_vals[-1]), y2 + cw_ny * float(n_vals[-1])),
                            ]
        
        return {
            'diagrams': diagrams,
            'reactions': reactions,
            'displacements': displacements
        }


def parse_cpp_output(output_file: Path, nodes: List[Dict], elements: List[Dict]) -> Optional[Dict]:
    """
    Função auxiliar para parsing rápido
    
    Args:
        output_file: Path para o arquivo de saída do C++
        nodes: Lista de nós da estrutura
        elements: Lista de elementos da estrutura
    
    Returns:
        Dicionário com resultados parseados ou None se falhar
    """
    if not output_file.exists():
        return None
    
    parser = CppResultsParser(output_file)
    return parser.convert_to_dsm_format(nodes, elements)
