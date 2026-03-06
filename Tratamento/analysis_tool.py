"""
Ferramenta de Análise e Visualização de Dados de Output Dinâmico
Processa arquivos CSV de deslocamentos, velocidades e acelerações
Gera gráficos nó por nó e organiza os resultados em pasta estruturada
"""

import os
import sys
import re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for saving
from matplotlib.gridspec import GridSpec
from pathlib import Path
from tkinter import Tk, filedialog, messagebox
import tkinter as tk
from tkinter import ttk
from datetime import datetime
import json

class DataProcessor:
    """Processa dados de output dinâmico"""
    
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)
        self.files_data = {}
        self.dof_map = None
        
    def load_dof_map(self, dof_map_path):
        """Carrega mapeamento de nós para GDLs"""
        try:
            self.dof_map = pd.read_csv(dof_map_path)
            return True
        except Exception as e:
            print(f"Erro ao carregar DOF map: {e}")
            return False
    
    def load_data(self, file_path):
        """Carrega arquivo de dados CSV"""
        try:
            data = pd.read_csv(file_path)
            return data
        except Exception as e:
            print(f"Erro ao carregar {file_path}: {e}")
            return None

    def _normalize_data_type(self, data_type):
        """Normaliza chave de tipo de dado (ex.: displacements.txt -> displacements)."""
        return data_type.replace('.txt', '').strip().lower()

    def _find_time_column(self, data):
        """Retorna a coluna de tempo, com fallback para variações comuns."""
        if 'Time[s]' in data.columns:
            return 'Time[s]'

        for col in data.columns:
            if col.lower().startswith('time'):
                return col

        return None

    def _find_gdl_column(self, data, gdl_idx):
        """Resolve a coluna de um GDL, aceitando sufixo de unidade."""
        exact_name = f'GDL_{gdl_idx}'
        if exact_name in data.columns:
            return exact_name

        pattern = re.compile(rf'^GDL_{gdl_idx}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col

        return None

    def _find_node_component_column(self, data, node_id, component):
        """Resolve coluna no formato N{node}_{comp}[unidade]."""
        pattern = re.compile(rf'^N{node_id}_{component}(\[.*\])?$', re.IGNORECASE)
        for col in data.columns:
            if pattern.match(col):
                return col
        return None

    def _resolve_component_series(self, data, node_id, component, gdl_idx):
        """Resolve série de uma componente, tentando formato GDL e depois formato por nó."""
        if gdl_idx >= 0:
            gdl_col = self._find_gdl_column(data, gdl_idx)
            if gdl_col is not None:
                return data[gdl_col]

        node_col = self._find_node_component_column(data, node_id, component)
        if node_col is not None:
            return data[node_col]

        return None

    def _data_type_label(self, data_type):
        """Rótulo amigável do tipo de dado."""
        normalized = self._normalize_data_type(data_type)
        labels = {
            'displacements': 'Deslocamentos',
            'velocities': 'Velocidades',
            'accelerations': 'Aceleracoes',
            'node_displacements': 'Deslocamentos por No'
        }
        return labels.get(normalized, normalized)
    
    def extract_node_data(self, data, node_id, data_type):
        """Extrai dados de um nó específico
        
        Args:
            data: DataFrame com dados GDL
            node_id: ID do nó (1-15)
            data_type: Tipo de dado ('displacements', 'velocities', 'accelerations')
        
        Returns:
            DataFrame com dados do nó (Time, Ux, Uy, Rz)
        """
        if self.dof_map is None:
            return None
        
        try:
            # Encontra a linha do nó
            node_row = self.dof_map[self.dof_map['NodeId'] == node_id]
            if node_row.empty:
                return None
            
            gdl_ux = int(node_row['GDL_Ux'].values[0])
            gdl_uy = int(node_row['GDL_Uy'].values[0])
            gdl_rz = int(node_row['GDL_Rz'].values[0])
            
            # Cria DataFrame com dados do nó
            node_data = pd.DataFrame()
            time_col = self._find_time_column(data)
            if time_col is None:
                print("Erro: coluna de tempo nao encontrada")
                return None

            node_data['Time'] = data[time_col]

            # Resolve componentes, aceitando formato GDL_*[unidade] e N*_Comp[unidade]
            components = [
                ('Ux', gdl_ux),
                ('Uy', gdl_uy),
                ('Rz', gdl_rz),
            ]

            for component, gdl_idx in components:
                series = self._resolve_component_series(data, node_id, component, gdl_idx)
                node_data[component] = series if series is not None else np.nan
            
            return node_data
            
        except Exception as e:
            print(f"Erro ao extrair dados do nó {node_id}: {e}")
            return None
    
    def get_unit_label(self, data_type):
        """Retorna rótulo da unidade baseado no tipo de dado"""
        normalized = self._normalize_data_type(data_type)
        units = {
            'displacements': 'm',
            'velocities': 'm/s',
            'accelerations': 'm/s2',
            'node_displacements': 'm'
        }
        return units.get(normalized, '')
    
    def create_node_plots(self, files_dict, output_subdir):
        """Cria gráficos para todos os nós
        
        Args:
            files_dict: Dicionário {data_type: filepath}
            output_subdir: Subdiretório para salvar plots
        """
        # Carrega todos os dados
        data_loaded = {}
        for data_type, filepath in files_dict.items():
            data = self.load_data(filepath)
            if data is not None:
                data_loaded[data_type] = data
        
        if not data_loaded:
            print("Nenhum arquivo foi carregado com sucesso")
            return False
        
        if self.dof_map is None:
            print("DOF map não foi carregado")
            return False
        
        # Cria diretório de saída se não existir
        output_subdir.mkdir(parents=True, exist_ok=True)
        
        # Processa cada nó
        n_nodes = len(self.dof_map)
        for idx, row in self.dof_map.iterrows():
            node_id = int(row['NodeId'])
            
            # Coleta dados do nó para todos os tipos
            node_results = {'Time': None}
            for data_type, data in data_loaded.items():
                node_data = self.extract_node_data(data, node_id, data_type)
                if node_data is not None:
                    if node_results['Time'] is None:
                        node_results['Time'] = node_data['Time']
                    node_results[data_type] = node_data
            
            # Cria figuras para este nó
            if len(node_results) > 1:  # Se tem mais que só Time
                self.plot_node_results(node_id, node_results, output_subdir)
        
        return True
    
    def plot_node_results(self, node_id, node_results, output_dir):
        """Cria figura com gráficos de um nó
        
        Args:
            node_id: ID do nó
            node_results: Dicionário com DataFrames de cada tipo de dado
            output_dir: Diretório para salvar figura
        """
        try:
            # Determina quantos tipos de dado existem
            data_types = [k for k in node_results.keys() if k != 'Time']
            n_plots = len(data_types)
            
            if n_plots == 0:
                return
            
            # Cria figura com subplots
            fig = plt.figure(figsize=(16, 4*n_plots))
            gs = GridSpec(n_plots, 3, figure=fig, hspace=0.3, wspace=0.3)
            
            time = node_results['Time']
            
            for plot_idx, data_type in enumerate(data_types):
                node_data = node_results[data_type]
                unit = self.get_unit_label(data_type)
                data_type_label = self._data_type_label(data_type)
                
                # Três subplots por tipo de dado (Ux, Uy, Rz)
                for col_idx, component in enumerate(['Ux', 'Uy', 'Rz']):
                    ax = fig.add_subplot(gs[plot_idx, col_idx])
                    
                    if component in node_data.columns and not node_data[component].isna().all():
                        values = node_data[component]
                        ax.plot(time, values, linewidth=1.5, color='#1f77b4')
                        ax.fill_between(time, values, alpha=0.3, color='#1f77b4')
                        ax.grid(True, alpha=0.3)
                        
                        # Estatísticas
                        max_val = values.max()
                        min_val = values.min()
                        mean_val = values.mean()

                        ax.set_title(f'Nó {node_id} - {component} ({data_type_label})\n'
                                   f'Máx: {max_val:.3e} | Mín: {min_val:.3e} | Média: {mean_val:.3e}',
                                   fontsize=10, fontweight='bold')
                    else:
                        ax.text(0.5, 0.5, f'{component} não disponível',
                               ha='center', va='center', transform=ax.transAxes)
                        ax.set_title(f'Nó {node_id} - {component} ({data_type_label})', fontsize=10)
                        ax.axis('off')
                    
                    ax.set_xlabel('Tempo (s)', fontsize=9)
                    ax.set_ylabel(f'{component} ({unit})', fontsize=9)
            
            # Salva figura
            filename = f'node_{node_id:02d}_overview.png'
            filepath = output_dir / filename
            fig.suptitle(f'Análise Dinâmica - Nó {node_id}', 
                        fontsize=14, fontweight='bold', y=0.995)
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            plt.close(fig)
            
            print(f"✓ Gráfico do nó {node_id} salvo")
            
        except Exception as e:
            print(f"Erro ao criar plot do nó {node_id}: {e}")
    
    def create_summary_report(self, files_dict, output_subdir):
        """Cria relatório resumido em JSON"""
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'data_types_processed': list(files_dict.keys()),
                'files': files_dict,
                'statistics': {}
            }
            
            # Carrega e processa estatísticas de cada arquivo
            for data_type, filepath in files_dict.items():
                data = self.load_data(filepath)
                if data is not None:
                    time_col = self._find_time_column(data)
                    if time_col is None:
                        print(f"Aviso: coluna de tempo nao encontrada em {data_type}")
                        continue

                    # Remove coluna Time para análise
                    numeric_data = data.drop(time_col, axis=1)
                    
                    report['statistics'][data_type] = {
                        'n_gdls': len(numeric_data.columns),
                        'n_timesteps': len(data),
                        'time_range': [float(data[time_col].min()), float(data[time_col].max())],
                        'global_max': float(numeric_data.max().max()),
                        'global_min': float(numeric_data.min().min()),
                        'global_mean': float(numeric_data.mean().mean())
                    }
            
            # Salva relatório
            report_path = output_subdir / 'report.json'
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            print(f"✓ Relatório salvo em {report_path}")
            return True
            
        except Exception as e:
            print(f"Erro ao criar relatório: {e}")
            return False


class AnalysisGUI:
    """Interface gráfica para seleção de arquivos e processamento"""
    
    def __init__(self, root, base_dir):
        self.root = root
        self.base_dir = Path(base_dir)
        self.selected_files = {}
        self.dof_map_path = None
        
        # Configuração da janela
        self.root.title("Ferramenta de Análise Dinâmica")
        self.root.geometry("800x600")
        
        # Frame principal
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Título
        title = ttk.Label(main_frame, text="Processador de Dados Dinâmicos",
                         font=('Arial', 14, 'bold'))
        title.grid(row=0, column=0, columnspan=3, pady=10)
        
        # DOF Map
        ttk.Label(main_frame, text="1. Arquivo DOF Map:", 
                 font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky=tk.W, pady=5)
        
        self.dof_label = ttk.Label(main_frame, text="Nenhum arquivo selecionado",
                                   foreground="gray")
        self.dof_label.grid(row=1, column=1, sticky=tk.W, padx=5)
        
        ttk.Button(main_frame, text="Selecionar DOF Map",
                  command=self.select_dof_map).grid(row=1, column=2)
        
        # Seleção de arquivos
        ttk.Label(main_frame, text="2. Selecione os arquivos de dados:",
                 font=('Arial', 10, 'bold')).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=(15, 5))
        
        # Frame para checkboxes
        self.file_frame = ttk.Frame(main_frame)
        self.file_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.file_vars = {}
        self.file_labels = {}
        
        file_types = ['displacements.txt', 'velocities.txt', 'accelerations.txt', 'node_displacements.txt']
        for i, file_type in enumerate(file_types):
            var = tk.BooleanVar()
            self.file_vars[file_type] = var
            
            cb = ttk.Checkbutton(self.file_frame, text=f"Processar {file_type}",
                                variable=var)
            cb.grid(row=i, column=0, sticky=tk.W, pady=2)
            
            self.file_labels[file_type] = ttk.Label(self.file_frame, 
                                                    text="Não selecionado",
                                                    foreground="gray")
            self.file_labels[file_type].grid(row=i, column=1, sticky=tk.W, padx=10)
            
            ttk.Button(self.file_frame, text="Browse",
                      command=lambda ft=file_type: self.select_file(ft)).grid(row=i, column=2)
        
        # Diretório de saída
        ttk.Label(main_frame, text="3. Diretório de saída:",
                 font=('Arial', 10, 'bold')).grid(row=4, column=0, columnspan=3, 
                                                  sticky=tk.W, pady=(15, 5))
        
        self.output_label = ttk.Label(main_frame, text=str(self.base_dir / "outputs"),
                                     foreground="blue")
        self.output_label.grid(row=5, column=0, columnspan=2, sticky=tk.W, padx=5)
        
        ttk.Button(main_frame, text="Alterar",
                  command=self.select_output_dir).grid(row=5, column=2)
        
        self.output_dir = self.base_dir / "outputs"
        
        # Botões de controle
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=3, pady=20)
        
        ttk.Button(button_frame, text="Processar Dados",
                  command=self.process_data).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Sair",
                  command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
        # Status
        self.status_label = ttk.Label(main_frame, text="Pronto", foreground="green")
        self.status_label.grid(row=7, column=0, columnspan=3, sticky=tk.W, pady=10)
    
    def select_dof_map(self):
        """Seleciona arquivo DOF Map"""
        filepath = filedialog.askopenfilename(
            initialdir=str(self.base_dir),
            title="Selecione arquivo DOF Map",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filepath:
            self.dof_map_path = filepath
            self.dof_label.config(text=Path(filepath).name, foreground="black")
    
    def select_file(self, file_type):
        """Seleciona arquivo de dados"""
        filepath = filedialog.askopenfilename(
            initialdir=str(self.base_dir),
            title=f"Selecione {file_type}",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filepath:
            self.selected_files[file_type] = filepath
            self.file_labels[file_type].config(text=Path(filepath).name, 
                                              foreground="black")
            self.file_vars[file_type].set(True)
    
    def select_output_dir(self):
        """Seleciona diretório de saída"""
        dirpath = filedialog.askdirectory(
            initialdir=str(self.base_dir),
            title="Selecione diretório de saída"
        )
        
        if dirpath:
            self.output_dir = Path(dirpath)
            self.output_label.config(text=str(self.output_dir), foreground="blue")
    
    def process_data(self):
        """Processa dados selecionados"""
        # Validações
        if not self.dof_map_path:
            messagebox.showerror("Erro", "Selecione o arquivo DOF Map")
            return
        
        selected_types = {k: v for k, v in self.selected_files.items() 
                         if self.file_vars[k].get()}
        
        if not selected_types:
            messagebox.showerror("Erro", "Selecione pelo menos um arquivo de dados")
            return
        
        try:
            self.status_label.config(text="Processando...", foreground="orange")
            self.root.update()
            
            # Cria processador
            processor = DataProcessor(self.output_dir)
            
            # Carrega DOF Map
            if not processor.load_dof_map(self.dof_map_path):
                messagebox.showerror("Erro", "Erro ao carregar DOF Map")
                return
            
            # Cria subdiretório com timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_subdir = self.output_dir / f"analysis_{timestamp}"
            
            # Processa dados
            if processor.create_node_plots(selected_types, output_subdir):
                processor.create_summary_report(selected_types, output_subdir)
                
                self.status_label.config(
                    text=f"✓ Processamento concluído! Saída em: {output_subdir}",
                    foreground="green"
                )
                
                messagebox.showinfo("Sucesso",
                    f"Análise concluída!\n\nResultados salvos em:\n{output_subdir}")
            else:
                messagebox.showerror("Erro", "Erro durante o processamento")
                self.status_label.config(text="Erro no processamento", 
                                       foreground="red")
        
        except Exception as e:
            messagebox.showerror("Erro", f"Erro: {str(e)}")
            self.status_label.config(text=f"Erro: {str(e)}", foreground="red")


def main():
    """Função principal"""
    # Determina diretório base (Tratamento)
    base_dir = Path(__file__).parent
    
    # Cria janela
    root = Tk()
    gui = AnalysisGUI(root, base_dir)
    
    root.mainloop()


if __name__ == "__main__":
    main()
