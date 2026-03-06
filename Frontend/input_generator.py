#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Input File Generator for StructRun C++ Backend (main.cpp)
Supports both readMode 1 (Automatic) and readMode 2 (Pre-processing)
"""

import os
from pathlib import Path
from typing import List, Dict, Tuple, Optional


class InputGenerator:
    """Generate input files compatible with main.cpp"""
    
    def __init__(self, output_dir: str = "../InputStructures/"):
        """
        Initialize Input Generator
        
        Args:
            output_dir: Directory to save input files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_mode1_automatic(
        self,
        filename: str,
        n_spans: int,
        n_stories: int,
        height_story: float,
        width_frame: float,
        E: float,  # MPa
        G: float,  # MPa
        areas: List[float],  # [column_area, beam_area]
        inertias: List[float],  # [column_inertia, beam_inertia]
        fixed_nodes: List[int],  # Node numbers that are fixed (1-indexed)
        distributed_loads: Dict[int, float],  # {element_id: load_value}
        nodal_loads: Dict[int, Tuple[float, float, float]],  # {node_id: (Fx, Fy, Mz)}
        zoom_factors: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        isolators: Optional[List[Dict]] = None,
    ) -> str:
        """
        Generate input file for MODE 1 (Automatic Processing)
        
        Args:
            filename: Output filename (e.g., "frame_3x2.txt")
            n_spans: Number of spans
            n_stories: Number of stories
            height_story: Height of each story [m]
            width_frame: Width of frame [m]
            E: Modulus of elasticity [MPa]
            G: Shear modulus [MPa]
            areas: [column_area, beam_area] in [m²]
            inertias: [column_inertia, beam_inertia] in [m⁴]
            fixed_nodes: List of fixed node numbers (1-indexed)
            distributed_loads: {element_id: load_value} [kN/m]
            nodal_loads: {node_id: (Fx, Fy, Mz)} [kN]
            zoom_factors: (zoomD, zoomN, zoomV, zoomM)
            isolators: Optional list of isolator dicts with support_node/k1/k2/Fy
        
        Returns:
            Path to generated file
        """
        lines = []
        isolators_norm = self._normalize_isolators(isolators)
        
        # Header
        lines.append("STRUCTRUN - Automatic Generation (Mode 1)")
        lines.append("Read Mode")
        lines.append("1")  # Mode 1: Automatic
        
        # Geometry
        lines.append("Number of spans")
        lines.append(str(n_spans))
        lines.append("Number of stories")
        lines.append(str(n_stories))
        lines.append("Height of each story [m]")
        lines.append(str(height_story))
        lines.append("Width of frame [m]")
        lines.append(str(width_frame))
        
        # Materials
        lines.append("Elasticity modulus [MPa]")
        lines.append(str(E))
        lines.append("Shear modulus [MPa]")
        lines.append(str(G))
        
        # Areas
        lines.append("Number of different areas")
        lines.append("2")  # columns + beams
        lines.append("Area 1 - Columns [m²]")
        lines.append(str(areas[0]))
        lines.append("Area 2 - Beams [m²]")
        lines.append(str(areas[1]))
        
        # Inertias
        lines.append("Number of different inertias")
        lines.append("2")  # columns + beams
        lines.append("Inertia 1 - Columns [m⁴]")
        lines.append(str(inertias[0]))
        lines.append("Inertia 2 - Beams [m⁴]")
        lines.append(str(inertias[1]))
        
        # Fixities
        lines.append("Number of fixed nodes")
        lines.append(str(len(fixed_nodes)))
        lines.append("Fixed node(s)")
        for node in fixed_nodes:
            lines.append(str(node))
        
        # Distributed loads
        lines.append("Number of elements with distributed load")
        lines.append(str(len(distributed_loads)))
        lines.append("Element and load [kN/m]")
        for elem_id, load in distributed_loads.items():
            lines.append(f"{elem_id} {load}")
        
        # Nodal loads
        lines.append("Number of nodes with nodal load")
        lines.append(str(len(nodal_loads)))
        lines.append("Node Fx [kN] Fy [kN] Mz [kN.m]")
        for node_id, (fx, fy, mz) in nodal_loads.items():
            lines.append(f"{node_id} {fx} {fy} {mz}")

        # Isolators
        lines.append("Number of isolators")
        lines.append(str(len(isolators_norm)))
        lines.append("Isolator data: SupportNode ElementId k1[kN/m] k2[kN/m] Fy[kN] [FPS W R]")
        for iso in isolators_norm:
            base = f"{iso['support_node']} {iso['element_id']} {iso['k1']} {iso['k2']} {iso['fy']}"
            if iso.get("fps", False):
                base += f" FPS {iso.get('w', 0.0)} {iso.get('r', 0.0)}"
            lines.append(base)
        
        # Zoom factors
        lines.append("Zoom Factor - Deformability")
        lines.append(str(zoom_factors[0]))
        lines.append("Zoom Factor - Normal Effort")
        lines.append(str(zoom_factors[1]))
        lines.append("Zoom Factor - Transverse Effort")
        lines.append(str(zoom_factors[2]))
        lines.append("Zoom Factor - Bending Moment")
        lines.append(str(zoom_factors[3]))
        
        return self._write_file(filename, lines)
    
    def generate_mode2_preprocessing(
        self,
        filename: str,
        nodes: Dict[int, Tuple[float, float]],  # {node_id: (X, Y)}
        elements: Dict[int, Tuple[int, int]],  # {elem_id: (node_i, node_j)}
        E: float,  # MPa
        G: float,  # MPa
        areas: Dict[int, float],  # {elem_id: area}
        inertias: Dict[int, float],  # {elem_id: inertia}
        fixities: Dict[int, Tuple[int, int, int]],  # {node_id: (ux, uy, rz)} 0=free, 1=fixed
        distributed_loads: Dict[int, Tuple[float, float]] = None,  # {elem_id: (w1, w2)}
        nodal_loads: Dict[int, Tuple[float, float, float]] = None,  # {node_id: (Fx, Fy, Mz)}
        nodal_masses: Dict[int, float] = None,  # {node_id: mass [kg]}
        element_elasticity: Dict[int, float] = None,  # Optional per-element E
        element_shear: Dict[int, float] = None,  # Optional per-element G
        zoom_factors: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        isolators: Optional[List[Dict]] = None,
    ) -> str:
        """
        Generate input file for MODE 2 (Pre-processing)
        
        Args:
            filename: Output filename
            nodes: {node_id: (X, Y)} coordinates
            elements: {elem_id: (node_i, node_j)} connectivity
            E: Default modulus of elasticity [MPa]
            G: Default shear modulus [MPa]
            areas: {elem_id: area} [m²]
            inertias: {elem_id: inertia} [m⁴]
            fixities: {node_id: (ux, uy, rz)} 0=free, 1=fixed
            distributed_loads: {elem_id: (w1, w2)} [kN/m]
            nodal_loads: {node_id: (Fx, Fy, Mz)} [kN]
            nodal_masses: {node_id: mass} [kg]
            element_elasticity: Optional per-element E [MPa]
            element_shear: Optional per-element G [MPa]
            zoom_factors: (zoomD, zoomN, zoomV, zoomM)
            isolators: Optional list of isolator dicts with support_node/k1/k2/Fy
        
        Returns:
            Path to generated file
        """
        lines = []
        distributed_loads = distributed_loads or {}
        nodal_loads = nodal_loads or {}
        nodal_masses = nodal_masses or {}
        element_elasticity = element_elasticity or {}
        element_shear = element_shear or {}
        isolators_norm = self._normalize_isolators(isolators)
        
        # Header
        lines.append("STRUCTRUN - Pre-processing Mode 2")
        lines.append("Read Mode")
        lines.append("2")  # Mode 2: Pre-processing
        
        # Nodes
        lines.append("Number of nodes")
        lines.append(str(len(nodes)))
        lines.append("List of nodes: ID X Y")
        for node_id in sorted(nodes.keys()):
            x, y = nodes[node_id]
            lines.append(f"{node_id} {x} {y}")
        
        # Elements
        lines.append("Number of elements")
        lines.append(str(len(elements)))
        lines.append("List of elements: ID Node_i Node_j")
        for elem_id in sorted(elements.keys()):
            ni, nj = elements[elem_id]
            lines.append(f"{elem_id} {ni} {nj}")
        
        # Materials (default)
        lines.append("Elasticity modulus [MPa]")
        lines.append(str(E))
        lines.append("Shear modulus [MPa]")
        lines.append(str(G))
        
        # Areas
        lines.append("Elements areas [m²]: ID Area")
        for elem_id in sorted(elements.keys()):
            area = areas.get(elem_id, 0.0)
            lines.append(f"{elem_id} {area}")
        
        # Inertias
        lines.append("Elements inertia [m⁴]: ID Inertia")
        for elem_id in sorted(elements.keys()):
            inertia = inertias.get(elem_id, 0.0)
            lines.append(f"{elem_id} {inertia}")
        
        # Optional per-element materials
        if element_elasticity:
            lines.append("Elements elasticity [MPa]")
            for elem_id in sorted(element_elasticity.keys()):
                lines.append(f"{elem_id} {element_elasticity[elem_id]}")
            
            lines.append("Elements shear modulus [MPa]")
            for elem_id in sorted(element_shear.keys()):
                lines.append(f"{elem_id} {element_shear[elem_id]}")
        
        # Fixities
        lines.append("Fixities (supports): Node Ux Uy Rz")
        for node_id in sorted(fixities.keys()):
            ux, uy, rz = fixities[node_id]
            lines.append(f"{node_id} {ux} {uy} {rz}")

        # Isolators (supports)
        lines.append("Number of isolators")
        lines.append(str(len(isolators_norm)))
        lines.append("Isolator Properties (SupportNode ElementId k1[kN/m] k2[kN/m] Fy[kN] [FPS W R])")
        for iso in isolators_norm:
            base = f"{iso['support_node']} {iso['element_id']} {iso['k1']} {iso['k2']} {iso['fy']}"
            if iso.get("fps", False):
                base += f" FPS {iso.get('w', 0.0)} {iso.get('r', 0.0)}"
            lines.append(base)
        
        # Distributed loads
        lines.append("Distributed loads [kN/m]: Element w1 [w2]")
        for elem_id in sorted(distributed_loads.keys()):
            w1, w2 = distributed_loads[elem_id]
            # If w1 == w2, write only w1 (uniform load)
            if abs(w1 - w2) < 1e-6:
                lines.append(f"{elem_id} {w1}")
            else:
                lines.append(f"{elem_id} {w1} {w2}")
        
        # Nodal loads
        lines.append("Nodal loads [kN]: Node Fx Fy Mz")
        for node_id in sorted(nodal_loads.keys()):
            fx, fy, mz = nodal_loads[node_id]
            lines.append(f"{node_id} {fx} {fy} {mz}")
        
        # Nodal masses
        lines.append("Nodal masses [kg]: Node Mass")
        for node_id in sorted(nodal_masses.keys()):
            mass = nodal_masses[node_id]
            lines.append(f"{node_id} {mass}")
        
        # Zoom factors
        lines.append("Zoom Factor - Deformability")
        lines.append(str(zoom_factors[0]))
        lines.append("Zoom Factor - Normal Effort")
        lines.append(str(zoom_factors[1]))
        lines.append("Zoom Factor - Transverse Effort")
        lines.append(str(zoom_factors[2]))
        lines.append("Zoom Factor - Bending Moment")
        lines.append(str(zoom_factors[3]))
        
        return self._write_file(filename, lines)
    
    def _write_file(self, filename: str, lines: List[str]) -> str:
        """Write lines to file"""
        filepath = self.output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"✓ Input file generated: {filepath}")
        return str(filepath)

    def _normalize_isolators(self, isolators: Optional[List[Dict]]) -> List[Dict]:
        """Return cleaned isolator dicts with consistent keys/types."""
        normalized: List[Dict] = []
        for iso in isolators or []:
            try:
                node = iso.get("support_node") or iso.get("node_id") or iso.get("node") or iso.get("id")
                if node is None:
                    continue
                element_id = iso.get("element_id") or iso.get("element") or 0
                k1 = float(iso.get("k1", 0.0))
                k2 = float(iso.get("k2", 0.0))
                fy = float(iso.get("fy", 0.0))
                fps_flag = bool(iso.get("fps", False) or str(iso.get("type", "")).upper() == "FPS")
                w_val = float(iso.get("w", 0.0))
                r_val = float(iso.get("r", 0.0))

                normalized.append({
                    "support_node": int(node),
                    "element_id": int(element_id) if element_id else 0,
                    "k1": k1,
                    "k2": k2,
                    "fy": fy,
                    "fps": fps_flag,
                    "w": w_val,
                    "r": r_val,
                })
            except Exception:
                continue
        return normalized


# Example usage
if __name__ == '__main__':
    gen = InputGenerator()
    
    # Example 1: Simple 2x1 frame (Mode 1 - Automatic)
    gen.generate_mode1_automatic(
        filename="frame_2x1_auto.txt",
        n_spans=2,
        n_stories=1,
        height_story=3.0,
        width_frame=5.0,
        E=31000,  # Betão
        G=13000,
        areas=[0.20, 0.25],  # m²
        inertias=[0.0015, 0.003],  # m⁴
        fixed_nodes=[1, 2],  # Bottom nodes
        distributed_loads={1: 20.0, 2: 20.0},  # kN/m on beams
        nodal_loads={3: (0, -30, 0), 4: (0, -30, 0)},  # kN
        zoom_factors=(50.0, 100.0, 50.0, 50.0)
    )
    
    # Example 2: Same frame with Mode 2 (Pre-processing)
    gen.generate_mode2_preprocessing(
        filename="frame_2x1_pre.txt",
        nodes={
            1: (0.0, 0.0),
            2: (5.0, 0.0),
            3: (0.0, 3.0),
            4: (5.0, 3.0)
        },
        elements={
            1: (1, 3),  # column left
            2: (2, 4),  # column right
            3: (3, 4)   # beam
        },
        E=31000,
        G=13000,
        areas={1: 0.20, 2: 0.20, 3: 0.25},
        inertias={1: 0.0015, 2: 0.0015, 3: 0.003},
        fixities={
            1: (1, 1, 1),  # Node 1: fixed
            2: (1, 1, 1),  # Node 2: fixed
            3: (0, 0, 0),  # Node 3: free
            4: (0, 0, 0)   # Node 4: free
        },
        distributed_loads={3: (20.0, 20.0)},
        nodal_loads={3: (0, -30, 0), 4: (0, -30, 0)},
        zoom_factors=(50.0, 100.0, 50.0, 50.0)
    )
