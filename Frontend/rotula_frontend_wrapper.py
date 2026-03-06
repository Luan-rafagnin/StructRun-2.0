#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Wrapper para integrar RotulaAnalyzer ao Frontend StructRun
Converte modelo visual → análise estrutural → resultados
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

# Adicionar path para importar rotula_analysis_complete
sys.path.insert(0, str(Path(__file__).parent))

from rotula_analysis_complete import RotolaAnalyzer, print_results


class FrontendToAnalyzer:
    """Converte modelo do frontend para RotolaAnalyzer"""
    
    @staticmethod
    def convert_model(model_data: Dict[str, Any]) -> RotolaAnalyzer:
        """
        Converte dados do frontend para RotolaAnalyzer
        
        Model data format:
        {
            'nodes': { id: (x, y), ... },
            'elements': { id: {'n1': int, 'n2': int, 'E': float, 'A': float, 'I': float, 
                               'hinge_start': bool, 'hinge_end': bool}, ... },
            'supports': { node_id: {'ux': bool, 'uy': bool, 'rz': bool}, ... },
            'point_loads': { node_id: {'fx': float, 'fy': float, 'mz': float}, ... },
            'distributed_loads': { elem_id: {'q': float}, ... }
        }
        """
        analyzer = RotolaAnalyzer()
        
        # Adicionar nós
        for node_id, (x, y) in model_data.get('nodes', {}).items():
            analyzer.add_node(node_id, x, y)
        
        # Adicionar elementos
        for elem_id, elem_data in model_data.get('elements', {}).items():
            analyzer.add_element(
                elem_id,
                elem_data['n1'],
                elem_data['n2'],
                elem_data.get('E', 2.1e8),
                elem_data.get('A', 0.01),
                elem_data.get('I', 0.0001),
                elem_data.get('hinge_start', False),
                elem_data.get('hinge_end', False)
            )
        
        # Adicionar apoios
        for node_id, support_data in model_data.get('supports', {}).items():
            analyzer.add_support(
                node_id,
                support_data.get('ux', False),
                support_data.get('uy', False),
                support_data.get('rz', False)
            )
        
        # Adicionar cargas concentradas
        for node_id, load_data in model_data.get('point_loads', {}).items():
            analyzer.add_point_load(
                node_id,
                load_data.get('fx', 0),
                load_data.get('fy', 0),
                load_data.get('mz', 0)
            )
        
        # Adicionar cargas distribuídas
        for elem_id, load_data in model_data.get('distributed_loads', {}).items():
            analyzer.add_distributed_load(elem_id, load_data.get('q', 0))
        
        return analyzer
    
    @staticmethod
    def format_results_for_display(analyzer: RotolaAnalyzer) -> str:
        """
        Formata resultados para exibição no frontend
        """
        output = []
        output.append("\n" + "="*70)
        output.append("📊 ANÁLISE ESTRUTURAL COM RÓTULAS - RESULTADOS")
        output.append("="*70)
        
        # Deslocamentos
        output.append("\n🔹 DESLOCAMENTOS NOS NÓS:")
        output.append("-" * 70)
        displacements = analyzer.get_displacements()
        for node_id in sorted(displacements.keys()):
            disp = displacements[node_id]
            output.append(f"  Nó {node_id:2d}: ux={disp['ux']:12.6e} m | uy={disp['uy']:12.6e} m | θz={disp['rz']:12.6e} rad")
        
        # Reações
        output.append("\n🔹 REAÇÕES NOS APOIOS:")
        output.append("-" * 70)
        reactions = analyzer.get_reactions()
        for node_id in sorted(reactions.keys()):
            react = reactions[node_id]
            output.append(f"  Nó {node_id:2d}: Rx={react['Rx']:12.3f} kN | Ry={react['Ry']:12.3f} kN | Mz={react['Mz']:12.3f} kN·m")
        
        # Esforços internos
        output.append("\n🔹 ESFORÇOS INTERNOS (Momento Fletor, Cortante, Normal):")
        output.append("-" * 70)
        internal_forces = analyzer.calculate_internal_forces()
        
        for elem_id in sorted(internal_forces.keys()):
            elem = analyzer.elements[elem_id]
            forces = internal_forces[elem_id]
            
            hinge_str = ""
            if elem.hinge_start and elem.hinge_end:
                hinge_str = " [Bi-articulado]"
            elif elem.hinge_start:
                hinge_str = " [Rótula no início]"
            elif elem.hinge_end:
                hinge_str = " [Rótula no final]"
            
            output.append(f"\n  Elemento {elem_id} (Nó {elem.n1}→{elem.n2}, L={forces['length']:.3f}m){hinge_str}")
            
            # Seção inicial (nó 1)
            output.append(f"    Seção 1 (x=0  m): N={forces['N'][0]:10.3f} kN | V={forces['V'][0]:10.3f} kN | M={forces['M'][0]:10.3f} kN·m")
            
            # Seção final (nó 2)
            output.append(f"    Seção 2 (x=L  m): N={forces['N'][1]:10.3f} kN | V={forces['V'][1]:10.3f} kN | M={forces['M'][1]:10.3f} kN·m")
        
        output.append("\n" + "="*70 + "\n")
        
        return "\n".join(output)
    
    @staticmethod
    def export_to_json(analyzer: RotolaAnalyzer, output_file: str):
        """Exporta resultados para JSON"""
        results = {
            'displacements': analyzer.get_displacements(),
            'reactions': analyzer.get_reactions(),
            'internal_forces': analyzer.calculate_internal_forces()
        }
        
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        return output_file


def run_analysis_from_json(json_file: str) -> Tuple[RotolaAnalyzer, str]:
    """
    Executa análise a partir de arquivo JSON e retorna resultados formatados
    """
    # Carregar dados
    with open(json_file, 'r') as f:
        model_data = json.load(f)
    
    # Converter para analyzer
    analyzer = FrontendToAnalyzer.convert_model(model_data)
    
    # Resolver
    analyzer.solve()
    
    # Formatar resultados
    results_text = FrontendToAnalyzer.format_results_for_display(analyzer)
    
    return analyzer, results_text


if __name__ == "__main__":
    # Exemplo de uso
    if len(sys.argv) > 1:
        json_file = sys.argv[1]
        analyzer, results = run_analysis_from_json(json_file)
        print(results)
        
        # Exportar resultados
        output_file = json_file.replace('.json', '_results.json')
        FrontendToAnalyzer.export_to_json(analyzer, output_file)
        print(f"✅ Resultados exportados para: {output_file}")
    else:
        # Teste com dados simples
        test_data = {
            'nodes': {
                1: (0.0, 0.0),
                2: (5.0, 0.0),
                3: (10.0, 0.0)
            },
            'elements': {
                1: {'n1': 1, 'n2': 2, 'E': 2.1e8, 'A': 0.01, 'I': 0.0001,
                    'hinge_start': False, 'hinge_end': False},
                2: {'n1': 2, 'n2': 3, 'E': 2.1e8, 'A': 0.01, 'I': 0.0001,
                    'hinge_start': True, 'hinge_end': False}
            },
            'supports': {
                1: {'ux': True, 'uy': True, 'rz': True},
                3: {'ux': False, 'uy': True, 'rz': False}
            },
            'point_loads': {
                2: {'fx': 0, 'fy': -50.0, 'mz': 0}
            },
            'distributed_loads': {
                1: {'q': -10.0}
            }
        }
        
        analyzer = FrontendToAnalyzer.convert_model(test_data)
        analyzer.solve()
        results = FrontendToAnalyzer.format_results_for_display(analyzer)
        print(results)
