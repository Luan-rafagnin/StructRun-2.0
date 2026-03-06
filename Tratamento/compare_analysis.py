"""
Ferramenta de Comparação entre Estruturas
Compara outputs de estruturas com e sem isoladores
Gera gráficos comparativos de deslocamentos, velocidades e acelerações
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from matplotlib.gridspec import GridSpec
from pathlib import Path
from tkinter import Tk, filedialog, messagebox
import tkinter as tk
from tkinter import ttk
from datetime import datetime
import json
import re


class StructureComparator:
    """Compara dois conjuntos de outputs estruturais"""
    
    def __init__(self, baseline_dir, comparison_dir, baseline_label="Sem Isoladores", comparison_label="Com Isoladores"):
        self.baseline_dir = Path(baseline_dir)
        self.comparison_dir = Path(comparison_dir)
        self.baseline_label = baseline_label
        self.comparison_label = comparison_label
        
        self.baseline_data = {}
        self.comparison_data = {}
        self.dof_map = None
        
    def load_data(self, filepath):
        """Carrega arquivo CSV"""
        try:
            return pd.read_csv(filepath)
        except Exception as e:
            print(f"Erro ao carregar {filepath}: {e}")
            return None
    
    def load_all_data(self):
        """Carrega todos os arquivos de ambos os diretórios"""
        file_types = ['displacements.txt', 'velocities.txt', 'accelerations.txt', 
                      'node_displacements.txt']
        
        print("Carregando dados do baseline...")
        for file_type in file_types:
            filepath = self.baseline_dir / file_type
            if filepath.exists():
                data = self.load_data(filepath)
                if data is not None:
                    self.baseline_data[file_type] = data
        
        print("Carregando dados de comparação...")
        for file_type in file_types:
            filepath = self.comparison_dir / file_type
            if filepath.exists():
                data = self.load_data(filepath)
                if data is not None:
                    self.comparison_data[file_type] = data
        
        # Carrega DOF map (tenta primeiro do baseline, depois da comparação)
        dof_map_path = self.baseline_dir / 'dof_map.txt'
        if not dof_map_path.exists():
            dof_map_path = self.comparison_dir / 'dof_map.txt'
        
        if dof_map_path.exists():
            self.dof_map = self.load_data(dof_map_path)
            print(f"DOF map carregado: {len(self.dof_map)} nós")
        
        return len(self.baseline_data) > 0 and len(self.comparison_data) > 0
    
    def _find_time_column(self, data):
        """Encontra coluna de tempo"""
        if 'Time[s]' in data.columns:
            return 'Time[s]'
        for col in data.columns:
            if col.lower().startswith('time'):
                return col
        return None
    
    def _find_gdl_column(self, data, gdl_idx):
        """Encontra coluna de GDL"""
        exact_name = f'GDL_{gdl_idx}'
        if exact_name in data.columns:
            return exact_name
        
        pattern = re.compile(rf'^GDL_{gdl_idx}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col
        return None
    
    def _find_node_component_column(self, data, node_id, component):
        """Encontra coluna no formato N{node}_{comp}"""
        pattern = re.compile(rf'^N{node_id}_{component}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col
        return None
    
    def extract_node_component(self, data, node_id, component):
        """Extrai componente específico de um nó"""
        if self.dof_map is None:
            return None
        
        try:
            node_row = self.dof_map[self.dof_map['NodeId'] == node_id]
            if node_row.empty:
                return None
            
            gdl_map = {'Ux': 'GDL_Ux', 'Uy': 'GDL_Uy', 'Rz': 'GDL_Rz'}
            gdl = int(node_row[gdl_map[component]].values[0])
            
            time_col = self._find_time_column(data)
            if time_col is None:
                return None
            
            # Tenta encontrar coluna GDL
            col_name = None
            if gdl >= 0:
                col_name = self._find_gdl_column(data, gdl)
            
            # Fallback para formato N{node}_{comp}
            if col_name is None:
                col_name = self._find_node_component_column(data, node_id, component)
            
            if col_name is None:
                return None
            
            return pd.DataFrame({
                'Time': data[time_col],
                'Value': data[col_name]
            })
        except Exception as e:
            print(f"Erro ao extrair nó {node_id}, componente {component}: {e}")
            return None
    
    def create_comparison_plots(self, output_dir):
        """Cria todos os gráficos comparativos"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print("\n=== GERANDO GRÁFICOS COMPARATIVOS ===\n")
        
        # 1. Comparação por tipo de dado
        self._create_data_type_comparison(output_dir)
        
        # 2. Comparação nó por nó
        self._create_node_by_node_comparison(output_dir)
        
        # 3. Gráficos de redução percentual
        self._create_reduction_plots(output_dir)
        
        # 4. Gráficos de envelope (máximos)
        self._create_envelope_comparison(output_dir)
        
        # 5. Resumo estatístico
        self._create_statistical_summary(output_dir)
        
        print(f"\n✓ Gráficos salvos em: {output_dir}")
        return True
    
    def _create_data_type_comparison(self, output_dir):
        """Cria gráficos comparativos por tipo de dado"""
        print("Gerando comparações por tipo de dado...")
        
        data_types = {
            'displacements.txt': ('Deslocamentos', 'm'),
            'velocities.txt': ('Velocidades', 'm/s'),
            'accelerations.txt': ('Acelerações', 'm/s²')
        }
        
        for file_type, (title, unit) in data_types.items():
            if file_type not in self.baseline_data or file_type not in self.comparison_data:
                continue
            
            baseline = self.baseline_data[file_type]
            comparison = self.comparison_data[file_type]
            
            # Pega algumas colunas representativas para plotar
            time_col = self._find_time_column(baseline)
            if time_col is None:
                continue
            
            # Filtra colunas GDL
            gdl_cols_base = [col for col in baseline.columns if col.startswith('GDL_') and col != time_col]
            gdl_cols_comp = [col for col in comparison.columns if col.startswith('GDL_') and col != time_col]
            
            # Plota até 6 GDLs representativos
            n_plots = min(6, len(gdl_cols_base), len(gdl_cols_comp))
            if n_plots == 0:
                continue
            
            fig = plt.figure(figsize=(16, 3*n_plots))
            
            for i in range(n_plots):
                ax = plt.subplot(n_plots, 1, i+1)
                
                ax.plot(baseline[time_col], baseline[gdl_cols_base[i]], 
                       label=self.baseline_label, alpha=0.7, linewidth=1.5)
                ax.plot(comparison[time_col], comparison[gdl_cols_comp[i]], 
                       label=self.comparison_label, alpha=0.7, linewidth=1.5)
                
                ax.set_xlabel('Tempo [s]')
                ax.set_ylabel(f'{title} [{unit}]')
                ax.set_title(f'{title} - {gdl_cols_base[i]}')
                ax.legend()
                ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            output_file = output_dir / f'comparison_{file_type.replace(".txt", "")}.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            print(f"  ✓ {output_file.name}")
    
    def _create_node_by_node_comparison(self, output_dir):
        """Cria gráficos comparativos nó por nó"""
        print("\nGerando comparações nó por nó...")
        
        if self.dof_map is None:
            print("  ⚠ DOF map não disponível, pulando...")
            return
        
        nodes_dir = output_dir / 'nodes'
        nodes_dir.mkdir(exist_ok=True)
        
        data_types = {
            'displacements.txt': ('Deslocamentos', 'm'),
            'velocities.txt': ('Velocidades', 'm/s'),
            'accelerations.txt': ('Acelerações', 'm/s²')
        }
        
        for idx, row in self.dof_map.iterrows():
            node_id = int(row['NodeId'])
            
            for file_type, (title, unit) in data_types.items():
                if file_type not in self.baseline_data or file_type not in self.comparison_data:
                    continue
                
                baseline = self.baseline_data[file_type]
                comparison = self.comparison_data[file_type]
                
                fig, axes = plt.subplots(3, 1, figsize=(14, 10))
                fig.suptitle(f'Nó {node_id} - {title}', fontsize=14, fontweight='bold')
                
                components = ['Ux', 'Uy', 'Rz']
                component_labels = ['Deslocamento X', 'Deslocamento Y', 'Rotação Z']
                
                for i, (comp, comp_label) in enumerate(zip(components, component_labels)):
                    base_data = self.extract_node_component(baseline, node_id, comp)
                    comp_data = self.extract_node_component(comparison, node_id, comp)
                    
                    if base_data is not None and comp_data is not None:
                        axes[i].plot(base_data['Time'], base_data['Value'], 
                                   label=self.baseline_label, alpha=0.7, linewidth=1.5)
                        axes[i].plot(comp_data['Time'], comp_data['Value'], 
                                   label=self.comparison_label, alpha=0.7, linewidth=1.5)
                        
                        axes[i].set_ylabel(f'{comp_label} [{unit}]')
                        axes[i].legend()
                        axes[i].grid(True, alpha=0.3)
                        
                        if i == 2:
                            axes[i].set_xlabel('Tempo [s]')
                
                plt.tight_layout()
                output_file = nodes_dir / f'node_{node_id}_{file_type.replace(".txt", "")}.png'
                plt.savefig(output_file, dpi=120, bbox_inches='tight')
                plt.close()
            
            print(f"  ✓ Nó {node_id} completo")
    
    def _create_reduction_plots(self, output_dir):
        """Cria gráficos de redução percentual"""
        print("\nGerando gráficos de redução...")
        
        if self.dof_map is None:
            return
        
        reduction_dir = output_dir / 'reduction'
        reduction_dir.mkdir(exist_ok=True)
        
        data_types = {
            'displacements.txt': ('Deslocamentos', 'm'),
            'velocities.txt': ('Velocidades', 'm/s'),
            'accelerations.txt': ('Acelerações', 'm/s²')
        }
        
        for file_type, (title, unit) in data_types.items():
            if file_type not in self.baseline_data or file_type not in self.comparison_data:
                continue
            
            baseline = self.baseline_data[file_type]
            comparison = self.comparison_data[file_type]
            
            # Calcula reduções para cada nó
            nodes = []
            reductions_ux = []
            reductions_uy = []
            reductions_rz = []
            
            for idx, row in self.dof_map.iterrows():
                node_id = int(row['NodeId'])
                nodes.append(node_id)
                
                for comp, red_list in [('Ux', reductions_ux), ('Uy', reductions_uy), ('Rz', reductions_rz)]:
                    base_data = self.extract_node_component(baseline, node_id, comp)
                    comp_data = self.extract_node_component(comparison, node_id, comp)
                    
                    if base_data is not None and comp_data is not None:
                        base_max = np.max(np.abs(base_data['Value']))
                        comp_max = np.max(np.abs(comp_data['Value']))
                        
                        if base_max > 1e-10:
                            reduction = ((base_max - comp_max) / base_max) * 100
                            red_list.append(reduction)
                        else:
                            red_list.append(0)
                    else:
                        red_list.append(0)
            
            # Cria gráfico de barras
            fig, axes = plt.subplots(3, 1, figsize=(14, 10))
            fig.suptitle(f'Redução Percentual - {title}', fontsize=14, fontweight='bold')
            
            x = np.arange(len(nodes))
            width = 0.35
            
            data_sets = [
                (reductions_ux, 'Ux', axes[0]),
                (reductions_uy, 'Uy', axes[1]),
                (reductions_rz, 'Rz', axes[2])
            ]
            
            for reductions, comp, ax in data_sets:
                colors = ['green' if r > 0 else 'red' for r in reductions]
                bars = ax.bar(x, reductions, color=colors, alpha=0.7)
                
                ax.set_ylabel(f'Redução % - {comp}')
                ax.set_xticks(x)
                ax.set_xticklabels([f'N{n}' for n in nodes])
                ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                ax.grid(True, alpha=0.3, axis='y')
                
                # Adiciona valores nas barras
                for i, (bar, val) in enumerate(zip(bars, reductions)):
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{val:.1f}%', ha='center', va='bottom' if height > 0 else 'top',
                           fontsize=8)
            
            axes[2].set_xlabel('Nó')
            plt.tight_layout()
            
            output_file = reduction_dir / f'reduction_{file_type.replace(".txt", "")}.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            print(f"  ✓ {output_file.name}")
    
    def _create_envelope_comparison(self, output_dir):
        """Cria gráficos de envelope (valores máximos)"""
        print("\nGerando gráficos de envelope...")
        
        if self.dof_map is None:
            return
        
        envelope_dir = output_dir / 'envelope'
        envelope_dir.mkdir(exist_ok=True)
        
        data_types = {
            'displacements.txt': ('Deslocamentos Máximos', 'm'),
            'velocities.txt': ('Velocidades Máximas', 'm/s'),
            'accelerations.txt': ('Acelerações Máximas', 'm/s²')
        }
        
        for file_type, (title, unit) in data_types.items():
            if file_type not in self.baseline_data or file_type not in self.comparison_data:
                continue
            
            baseline = self.baseline_data[file_type]
            comparison = self.comparison_data[file_type]
            
            # Coleta valores máximos
            nodes = []
            base_ux, base_uy, base_rz = [], [], []
            comp_ux, comp_uy, comp_rz = [], [], []
            
            for idx, row in self.dof_map.iterrows():
                node_id = int(row['NodeId'])
                nodes.append(node_id)
                
                for comp, base_list, comp_list in [
                    ('Ux', base_ux, comp_ux),
                    ('Uy', base_uy, comp_uy),
                    ('Rz', base_rz, comp_rz)
                ]:
                    base_data = self.extract_node_component(baseline, node_id, comp)
                    comp_data = self.extract_node_component(comparison, node_id, comp)
                    
                    base_max = np.max(np.abs(base_data['Value'])) if base_data is not None else 0
                    comp_max = np.max(np.abs(comp_data['Value'])) if comp_data is not None else 0
                    
                    base_list.append(base_max)
                    comp_list.append(comp_max)
            
            # Cria gráfico
            fig, axes = plt.subplots(3, 1, figsize=(14, 10))
            fig.suptitle(f'Envelope - {title}', fontsize=14, fontweight='bold')
            
            x = np.arange(len(nodes))
            width = 0.35
            
            data_sets = [
                (base_ux, comp_ux, 'Ux', axes[0]),
                (base_uy, comp_uy, 'Uy', axes[1]),
                (base_rz, comp_rz, 'Rz', axes[2])
            ]
            
            for base_vals, comp_vals, comp, ax in data_sets:
                ax.bar(x - width/2, base_vals, width, label=self.baseline_label, alpha=0.7)
                ax.bar(x + width/2, comp_vals, width, label=self.comparison_label, alpha=0.7)
                
                ax.set_ylabel(f'{comp} [{unit}]')
                ax.set_xticks(x)
                ax.set_xticklabels([f'N{n}' for n in nodes])
                ax.legend()
                ax.grid(True, alpha=0.3, axis='y')
            
            axes[2].set_xlabel('Nó')
            plt.tight_layout()
            
            output_file = envelope_dir / f'envelope_{file_type.replace(".txt", "")}.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            print(f"  ✓ {output_file.name}")
    
    def _create_statistical_summary(self, output_dir):
        """Cria resumo estatístico da comparação"""
        print("\nGerando resumo estatístico...")
        
        if self.dof_map is None:
            return
        
        summary_file = output_dir / 'comparison_summary.txt'
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("RESUMO ESTATÍSTICO DA COMPARAÇÃO\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Baseline: {self.baseline_label} ({self.baseline_dir})\n")
            f.write(f"Comparação: {self.comparison_label} ({self.comparison_dir})\n")
            f.write(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            data_types = {
                'displacements.txt': ('Deslocamentos', 'm'),
                'velocities.txt': ('Velocidades', 'm/s'),
                'accelerations.txt': ('Acelerações', 'm/s²')
            }
            
            for file_type, (title, unit) in data_types.items():
                if file_type not in self.baseline_data or file_type not in self.comparison_data:
                    continue
                
                f.write("-" * 80 + "\n")
                f.write(f"{title.upper()}\n")
                f.write("-" * 80 + "\n\n")
                
                baseline = self.baseline_data[file_type]
                comparison = self.comparison_data[file_type]
                
                f.write(f"{'Nó':<6} {'Comp':<6} {self.baseline_label:<20} {self.comparison_label:<20} {'Redução %':<15}\n")
                f.write("-" * 80 + "\n")
                
                for idx, row in self.dof_map.iterrows():
                    node_id = int(row['NodeId'])
                    
                    for comp in ['Ux', 'Uy', 'Rz']:
                        base_data = self.extract_node_component(baseline, node_id, comp)
                        comp_data = self.extract_node_component(comparison, node_id, comp)
                        
                        if base_data is not None and comp_data is not None:
                            base_max = np.max(np.abs(base_data['Value']))
                            comp_max = np.max(np.abs(comp_data['Value']))
                            
                            if base_max > 1e-10:
                                reduction = ((base_max - comp_max) / base_max) * 100
                            else:
                                reduction = 0
                            
                            f.write(f"{node_id:<6} {comp:<6} {base_max:<20.6e} {comp_max:<20.6e} {reduction:<15.2f}\n")
                
                f.write("\n")
        
        print(f"  ✓ {summary_file.name}")


class ComparatorGUI:
    """Interface gráfica para seleção de diretórios e configuração"""
    
    def __init__(self):
        self.root = Tk()
        self.root.title("Comparador de Estruturas - StructRun")
        self.root.geometry("700x500")
        
        self.baseline_dir = None
        self.comparison_dir = None
        self.output_dir = None
        
        self.baseline_label_var = tk.StringVar(value="Sem Isoladores")
        self.comparison_label_var = tk.StringVar(value="Com Isoladores")
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Cria interface gráfica"""
        # Título
        title_frame = ttk.Frame(self.root, padding="10")
        title_frame.pack(fill=tk.X)
        
        ttk.Label(title_frame, text="Comparador de Estruturas", 
                 font=('Arial', 16, 'bold')).pack()
        ttk.Label(title_frame, text="Compare outputs de estruturas com e sem isoladores",
                 font=('Arial', 10)).pack()
        
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Selecionar diretório baseline
        ttk.Label(main_frame, text="1. Selecione o diretório BASELINE (referência):").pack(anchor=tk.W, pady=(10,5))
        
        baseline_frame = ttk.Frame(main_frame)
        baseline_frame.pack(fill=tk.X, pady=5)
        
        self.baseline_entry = ttk.Entry(baseline_frame, width=60)
        self.baseline_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(baseline_frame, text="Procurar...", 
                  command=self._select_baseline).pack(side=tk.LEFT)
        
        label_frame1 = ttk.Frame(main_frame)
        label_frame1.pack(fill=tk.X, pady=5)
        ttk.Label(label_frame1, text="Rótulo:").pack(side=tk.LEFT, padx=(20, 5))
        ttk.Entry(label_frame1, textvariable=self.baseline_label_var, width=30).pack(side=tk.LEFT)
        
        # Selecionar diretório de comparação
        ttk.Label(main_frame, text="2. Selecione o diretório de COMPARAÇÃO:").pack(anchor=tk.W, pady=(20,5))
        
        comparison_frame = ttk.Frame(main_frame)
        comparison_frame.pack(fill=tk.X, pady=5)
        
        self.comparison_entry = ttk.Entry(comparison_frame, width=60)
        self.comparison_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(comparison_frame, text="Procurar...", 
                  command=self._select_comparison).pack(side=tk.LEFT)
        
        label_frame2 = ttk.Frame(main_frame)
        label_frame2.pack(fill=tk.X, pady=5)
        ttk.Label(label_frame2, text="Rótulo:").pack(side=tk.LEFT, padx=(20, 5))
        ttk.Entry(label_frame2, textvariable=self.comparison_label_var, width=30).pack(side=tk.LEFT)
        
        # Selecionar diretório de saída
        ttk.Label(main_frame, text="3. Selecione o diretório de SAÍDA:").pack(anchor=tk.W, pady=(20,5))
        
        output_frame = ttk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=5)
        
        self.output_entry = ttk.Entry(output_frame, width=60)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(output_frame, text="Procurar...", 
                  command=self._select_output).pack(side=tk.LEFT)
        
        # Botões de ação
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="INICIAR COMPARAÇÃO", 
                  command=self._start_comparison, 
                  width=25).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Cancelar", 
                  command=self.root.quit,
                  width=15).pack(side=tk.LEFT, padx=5)
        
        # Status
        self.status_label = ttk.Label(main_frame, text="", foreground="blue")
        self.status_label.pack(pady=10)
    
    def _select_baseline(self):
        """Seleciona diretório baseline"""
        directory = filedialog.askdirectory(title="Selecione o diretório baseline")
        if directory:
            self.baseline_dir = directory
            self.baseline_entry.delete(0, tk.END)
            self.baseline_entry.insert(0, directory)
    
    def _select_comparison(self):
        """Seleciona diretório de comparação"""
        directory = filedialog.askdirectory(title="Selecione o diretório de comparação")
        if directory:
            self.comparison_dir = directory
            self.comparison_entry.delete(0, tk.END)
            self.comparison_entry.insert(0, directory)
    
    def _select_output(self):
        """Seleciona diretório de saída"""
        directory = filedialog.askdirectory(title="Selecione o diretório de saída")
        if directory:
            self.output_dir = directory
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, directory)
    
    def _start_comparison(self):
        """Inicia processo de comparação"""
        # Validação
        if not self.baseline_dir:
            messagebox.showerror("Erro", "Selecione o diretório baseline!")
            return
        
        if not self.comparison_dir:
            messagebox.showerror("Erro", "Selecione o diretório de comparação!")
            return
        
        if not self.output_dir:
            messagebox.showerror("Erro", "Selecione o diretório de saída!")
            return
        
        # Executa comparação
        self.status_label.config(text="Processando... Por favor aguarde...")
        self.root.update()
        
        try:
            comparator = StructureComparator(
                self.baseline_dir, 
                self.comparison_dir,
                self.baseline_label_var.get(),
                self.comparison_label_var.get()
            )
            
            if comparator.load_all_data():
                comparator.create_comparison_plots(self.output_dir)
                
                self.status_label.config(text="✓ Comparação concluída com sucesso!", 
                                        foreground="green")
                messagebox.showinfo("Sucesso", 
                                   f"Comparação concluída!\nResultados salvos em:\n{self.output_dir}")
            else:
                messagebox.showerror("Erro", "Falha ao carregar os dados!")
                self.status_label.config(text="✗ Erro ao carregar dados", 
                                        foreground="red")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro durante comparação:\n{str(e)}")
            self.status_label.config(text="✗ Erro durante processamento", 
                                    foreground="red")
    
    def run(self):
        """Executa interface"""
        self.root.mainloop()


def main():
    """Função principal"""
    print("=" * 60)
    print("COMPARADOR DE ESTRUTURAS - StructRun 3.0")
    print("=" * 60)
    print()
    
    app = ComparatorGUI()
    app.run()


if __name__ == '__main__':
    main()
