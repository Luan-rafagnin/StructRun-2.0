"""
Ferramenta avançada de análise com gráficos comparativos
Cria visualizações agregadas e comparativas entre nós
"""

import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from matplotlib.gridspec import GridSpec
from pathlib import Path
import json
from datetime import datetime

class AdvancedAnalyzer:
    """Análises avançadas dos dados dinâmicos"""
    
    def __init__(self, output_dir, dof_map_path):
        self.output_dir = Path(output_dir)
        self.dof_map = pd.read_csv(dof_map_path)
        self.data_cache = {}
    
    def load_data(self, filepath):
        """Carrega arquivo se não estiver em cache"""
        if filepath not in self.data_cache:
            try:
                self.data_cache[filepath] = pd.read_csv(filepath)
            except:
                return None
        return self.data_cache[filepath]

    def _normalize_data_type(self, data_type):
        return str(data_type).replace('.txt', '').strip().lower()

    def _find_time_column(self, data):
        if 'Time[s]' in data.columns:
            return 'Time[s]'
        for col in data.columns:
            if col.lower().startswith('time'):
                return col
        return None

    def _find_gdl_column(self, data, gdl_idx):
        exact_name = f'GDL_{gdl_idx}'
        if exact_name in data.columns:
            return exact_name

        pattern = re.compile(rf'^GDL_{gdl_idx}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col
        return None

    def _find_node_component_column(self, data, node_id, component):
        pattern = re.compile(rf'^N{node_id}_{component}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col
        return None
    
    def extract_node_component(self, data, node_id, component, data_type):
        """Extrai um componente específico de um nó"""
        try:
            node_row = self.dof_map[self.dof_map['NodeId'] == node_id]
            if node_row.empty:
                return None

            time_col = self._find_time_column(data)
            if time_col is None:
                return None
            
            gdl_map = {'Ux': 'GDL_Ux', 'Uy': 'GDL_Uy', 'Rz': 'GDL_Rz'}
            gdl = int(node_row[gdl_map[component]].values[0])

            col_name = None
            if gdl >= 0:
                col_name = self._find_gdl_column(data, gdl)

            # Fallback para arquivos no formato N{node}_{comp}[unit]
            if col_name is None:
                col_name = self._find_node_component_column(data, node_id, component)

            if col_name is None:
                return None
            
            return pd.Series({
                'Time': data[time_col],
                'Value': data[col_name]
            })
        except:
            return None
    
    def create_comparative_plot(self, data_filepath, component, data_type, output_subdir):
        """Cria gráfico comparativo de todos os nós para um componente"""
        try:
            data = self.load_data(data_filepath)
            if data is None:
                return False
            
            fig, ax = plt.subplots(figsize=(14, 8))
            colors = plt.cm.tab20(np.linspace(0, 1, 15))
            
            units = {
                'displacements': 'm',
                'velocities': 'm/s',
                'accelerations': 'm/s2',
                'node_displacements': 'm'
            }
            normalized_type = self._normalize_data_type(data_type)
            unit = units.get(normalized_type, '')
            
            # Plota cada nó
            for idx, (_, node_row) in enumerate(self.dof_map.iterrows()):
                node_id = int(node_row['NodeId'])
                series = self.extract_node_component(data, node_id, component, data_type)
                
                if series is not None and not series['Value'].isna().all():
                    ax.plot(series['Time'], series['Value'], 
                           label=f'Nó {node_id}', linewidth=1.5, 
                           color=colors[idx % len(colors)])
            
            ax.set_xlabel('Tempo (s)', fontsize=11)
            ax.set_ylabel(f'{component} ({unit})', fontsize=11)
            ax.set_title(f'Comparativo - {component} em {normalized_type.capitalize()}',
                        fontsize=13, fontweight='bold')
            ax.grid(True, alpha=0.3)
            ax.legend(loc='best', fontsize=9, ncol=2)
            
            filename = output_subdir / f'comparativo_{component}_{normalized_type}.png'
            plt.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"✓ Gráfico comparativo {component} salvo")
            return True
        except Exception as e:
            print(f"Erro ao criar gráfico comparativo: {e}")
            return False
    
    def create_heatmap_maxima(self, data_filepath, component, data_type, output_subdir):
        """Cria heatmap com valores máximos por nó ao longo do tempo"""
        try:
            data = self.load_data(data_filepath)
            if data is None:
                return False
            
            # Coleta máximos absolutos para cada nó
            max_values = []
            node_ids = []
            
            for _, node_row in self.dof_map.iterrows():
                node_id = int(node_row['NodeId'])
                series = self.extract_node_component(data, node_id, component, data_type)
                
                if series is not None and not series['Value'].isna().all():
                    max_val = np.abs(series['Value']).max()
                    max_values.append(max_val)
                    node_ids.append(f'Nó {node_id}')
            
            if not max_values:
                return False
            
            # Cria gráfico de barras
            fig, ax = plt.subplots(figsize=(12, 6))
            bars = ax.barh(node_ids, max_values, color='steelblue')
            
            # Adiciona valores nas barras
            for i, (node, val) in enumerate(zip(node_ids, max_values)):
                ax.text(val, i, f' {val:.3e}', va='center', fontsize=9)
            
            ax.set_xlabel(f'Valor máximo absoluto', fontsize=11)
            ax.set_title(f'Máximos absolutos - {component} em {data_type.capitalize()}',
                        fontsize=13, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='x')
            
            filename = output_subdir / f'maximos_{component}_{data_type}.png'
            plt.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"✓ Heatmap de máximos {component} salvo")
            return True
        except Exception as e:
            print(f"Erro ao criar heatmap: {e}")
            return False
    
    def create_energy_plot(self, displac_filepath, velocity_filepath, output_subdir):
        """Cria gráfico de energia cinética e potencial (estimado)"""
        try:
            displac_data = self.load_data(displac_filepath)
            velocity_data = self.load_data(velocity_filepath)
            
            if displac_data is None or velocity_data is None:
                return False
            
            # Calcula energias (simplificado)
            time_col = self._find_time_column(displac_data)
            if time_col is None:
                return False
            time = displac_data[time_col]
            
            # Energia potencial (proporcional ao deslocamento²)
            potential_energy = 0
            kinetic_energy = 0
            
            for _, node_row in self.dof_map.iterrows():
                node_id = int(node_row['NodeId'])
                
                # Componente Ux
                displac_ux = self.extract_node_component(displac_data, node_id, 'Ux', 'displacements')
                vel_ux = self.extract_node_component(velocity_data, node_id, 'Ux', 'velocities')
                
                if displac_ux is not None and vel_ux is not None:
                    potential_energy += displac_ux['Value']**2
                    kinetic_energy += vel_ux['Value']**2
            
            # Normaliza
            potential_energy = np.sqrt(potential_energy)
            kinetic_energy = np.sqrt(kinetic_energy)
            total_energy = potential_energy + kinetic_energy
            
            fig, ax = plt.subplots(figsize=(14, 6))
            
            ax.fill_between(time, 0, potential_energy, alpha=0.5, 
                           label='Energia Potencial (est)', color='red')
            ax.fill_between(time, potential_energy, total_energy, alpha=0.5,
                           label='Energia Cinética (est)', color='blue')
            ax.plot(time, total_energy, 'k--', linewidth=2, label='Energia Total')
            
            ax.set_xlabel('Tempo (s)', fontsize=11)
            ax.set_ylabel('Energia (unidades relativas)', fontsize=11)
            ax.set_title('Distribuição de Energia ao Longo do Tempo', 
                        fontsize=13, fontweight='bold')
            ax.legend(fontsize=10)
            ax.grid(True, alpha=0.3)
            
            filename = output_subdir / 'energia_distribuicao.png'
            plt.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close()
            
            print("✓ Gráfico de energia salvo")
            return True
        except Exception as e:
            print(f"Erro ao criar gráfico de energia: {e}")
            return False
    
    def create_detailed_statistics(self, files_dict, output_subdir):
        """Cria arquivo de estatísticas detalhadas"""
        try:
            stats = {
                'timestamp': datetime.now().isoformat(),
                'analyzed_nodes': int(len(self.dof_map)),
                'data_types': {}
            }
            
            for data_type, filepath in files_dict.items():
                data = self.load_data(filepath)
                if data is None:
                    continue
                
                node_stats = {}
                
                for _, node_row in self.dof_map.iterrows():
                    node_id = int(node_row['NodeId'])
                    node_key = f'Node_{node_id}'
                    node_stats[node_key] = {}
                    
                    for component in ['Ux', 'Uy', 'Rz']:
                        series = self.extract_node_component(data, node_id, 
                                                            component, data_type)
                        
                        if series is not None and not series['Value'].isna().all():
                            values = series['Value']
                            node_stats[node_key][component] = {
                                'max': float(values.max()),
                                'min': float(values.min()),
                                'mean': float(values.mean()),
                                'std': float(values.std()),
                                'rms': float(np.sqrt((values**2).mean()))
                            }
                
                stats['data_types'][data_type] = node_stats
            
            # Salva estatísticas
            stats_path = output_subdir / 'statistical_analysis.json'
            with open(stats_path, 'w', encoding='utf-8') as f:
                json.dump(stats, f, indent=2, ensure_ascii=False)
            
            print(f"✓ Análise estatística salva")
            return True
        except Exception as e:
            print(f"Erro ao criar estatísticas: {e}")
            return False


def run_advanced_analysis(dof_map_path, files_dict, output_dir):
    """Executa análise avançada"""
    
    output_subdir = output_dir / "advanced_analysis"
    output_subdir.mkdir(parents=True, exist_ok=True)
    
    analyzer = AdvancedAnalyzer(output_dir, dof_map_path)
    
    # Gráficos comparativos
    for data_type, filepath in files_dict.items():
        for component in ['Ux', 'Uy', 'Rz']:
            analyzer.create_comparative_plot(filepath, component, data_type, 
                                            output_subdir)
            analyzer.create_heatmap_maxima(filepath, component, data_type,
                                          output_subdir)
    
    # Gráfico de energia
    if 'displacements.txt' in files_dict and 'velocities.txt' in files_dict:
        analyzer.create_energy_plot(files_dict['displacements.txt'],
                                   files_dict['velocities.txt'],
                                   output_subdir)
    
    # Estatísticas detalhadas
    analyzer.create_detailed_statistics(files_dict, output_subdir)
    
    print(f"\n✓ Análise avançada concluída em {output_subdir}")


if __name__ == "__main__":
    # Exemplo de uso
    dof_map = Path("dof_map.txt")
    output = Path("outputs")
    
    files = {
        'displacements.txt': Path("displacements.txt"),
        'velocities.txt': Path("velocities.txt")
    }
    
    run_advanced_analysis(str(dof_map), files, output)
