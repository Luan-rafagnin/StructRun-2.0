#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
import os
import queue
import subprocess
import threading
import math
import random
import re
import importlib
import numpy as np
import tkinter as tk
from pathlib import Path
from typing import Optional
from tkinter import filedialog, messagebox, simpledialog, ttk

"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                        STRUCTRUN - FRONTEND VISUAL                            ║
║           Análise de Pórticos Planos pelo Método da Rigidez Direta           ║
╚═══════════════════════════════════════════════════════════════════════════════╝

═══════════════════════════════════════════════════════════════════════════════
⚙️  MÉTODO DA RIGIDEZ DIRETA (Direct Stiffness Method - DSM)
═══════════════════════════════════════════════════════════════════════════════

Este sistema implementa o MÉTODO UNIVERSAL utilizado por TODOS os programas
modernos de engenharia estrutural (SAP2000, ETABS, Ftool, ANSYS, Robot, etc.)
para análise de pórticos planos ISOSTÁTICOS e HIPERESTÁTICOS com qualquer
tipo de carregamento.

🎯 POR QUE ESTE MÉTODO É NECESSÁRIO?

Para estruturas hiperestáticas (grau de indeterminação > 0), as equações
de equilíbrio estático (ΣFx=0, ΣFy=0, ΣM=0) NÃO são suficientes para
resolver a estrutura. É necessário considerar também as DEFORMAÇÕES e a
COMPATIBILIDADE DE DESLOCAMENTOS entre os elementos.

O Método da Rigidez Direta resolve SIMULTANEAMENTE:
✓ Equilíbrio de forças
✓ Compatibilidade de deslocamentos
✓ Relações constitutivas (Lei de Hooke: σ = E·ε)

═══════════════════════════════════════════════════════════════════════════════
📐 ALGORITMO IMPLEMENTADO (7 PASSOS)
═══════════════════════════════════════════════════════════════════════════════

1️⃣ ESTRUTURA DE DADOS DE ENTRADA
   ────────────────────────────────
   • Nós: ID, Coordenadas (X,Y), Restrições de Apoio (Ux, Uy, Rz)
     - Cada nó possui 3 graus de liberdade (GDL)
     - Engaste: (True, True, True) → 3 reações
     - Apoio Simples: (True, True, False) → 2 reações
     - Apoio Móvel: (False, True, False) → 1 reação
   
   • Barras: ID, Nó Inicial, Nó Final, E, A, I, Rótulas
     - E: Módulo de elasticidade [kN/m²]
     - A: Área da seção transversal [m²]
     - I: Momento de inércia [m⁴]
     - Rótula: M = 0 na extremidade
   
   • Cargas Nodais: Fx, Fy, Mz aplicadas diretamente nos nós
   • Cargas Distribuídas: q ao longo das barras

2️⃣ MATRIZ DE RIGIDEZ LOCAL DA BARRA [k']
   ───────────────────────────────────────
   Para cada barra, monta-se a matriz 6×6 no sistema LOCAL da barra:
   
   [k'] = matriz que relaciona forças e deslocamentos locais:
   {f'} = [k'] · {d'}
   
   onde {d'} = [u₁, v₁, θ₁, u₂, v₂, θ₂]ᵀ (deslocamentos locais)
         {f'} = [N₁, V₁, M₁, N₂, V₂, M₂]ᵀ (forças locais)
   
   Os coeficientes dependem de:
   • EA/L (rigidez axial)
   • 12EI/L³, 6EI/L², 4EI/L, 2EI/L (rigidez à flexão)
   
   Base teórica: Teoria de vigas de Euler-Bernoulli

3️⃣ MATRIZ DE TRANSFORMAÇÃO DE COORDENADAS [R]
   ─────────────────────────────────────────────
   Calcula-se o ângulo β da barra:
   • L = √[(Xⱼ - Xᵢ)² + (Yⱼ - Yᵢ)²]
   • cos(β) = (Xⱼ - Xᵢ) / L
   • sin(β) = (Yⱼ - Yᵢ) / L
   
   Transformação para sistema GLOBAL:
   [k] = [R]ᵀ · [k'] · [R]
   
   onde [R] é a matriz de rotação 6×6

4️⃣ SUPERPOSIÇÃO DE EFEITOS (Estágios I e II)
   ────────────────────────────────────────────
   Para tratar cargas distribuídas ao longo das barras:
   
   ESTÁGIO I (Efeito Local):
   • Calcula reações de ENGASTAMENTO PERFEITO
   • Solução particular no sistema local da barra
   • Exemplos:
     - Carga uniforme q: M = ±qL²/12, V = qL/2
     - Carga triangular: fórmulas específicas
   
   ESTÁGIO II (Efeito Global):
   • Converte reações locais para sistema global: {f_global} = [R]ᵀ · {f_local}
   • INVERTE os sinais (ação/reação)
   • Aplica como CARGAS EQUIVALENTES NODAIS
   • Soma com cargas nodais reais: {F_total} = {F_nodal} + {F_equiv}

5️⃣ MONTAGEM DO SISTEMA GLOBAL
   ───────────────────────────────
   Monta a Matriz de Rigidez Global [K] e vetor de forças {F}:
   
   [K] = Σ [k]ᵢ  (soma contribuições de todas as barras)
   {F} = {F_nodal} + {F_equiv}
   
   Dimensão: 3n × 3n (onde n = número de nós)
   
   Aplica CONDIÇÕES DE CONTORNO:
   • Para GDL restrito (apoio): linha e coluna zeradas, diagonal = 1, F = 0
   • Ou: multiplicar diagonal por 10¹⁰ (apoio elástico fictício)

6️⃣ RESOLUÇÃO DO SISTEMA LINEAR
   ────────────────────────────────
   Resolve o sistema matricial:
   
   [K] · {D} = {F}
   
   Obtém o vetor de deslocamentos e rotações:
   {D} = [K]⁻¹ · {F}
   
   onde {D} = [U₁, V₁, θ₁, U₂, V₂, θ₂, ..., Uₙ, Vₙ, θₙ]ᵀ
   
   Método: Decomposição LU, Choleski, ou solver direto (numpy.linalg.solve)

7️⃣ OBTENÇÃO DOS ESFORÇOS INTERNOS
   ─────────────────────────────────
   Para cada barra:
   
   a) Extrai deslocamentos globais dos nós da barra:
      {d_global} = seleção de {D}
   
   b) Transforma para sistema local:
      {d_local} = [R] · {d_global}
   
   c) Calcula esforços nas extremidades:
      {f_local} = [k'] · {d_local} + {f_engast}
   
   d) Obtém N, V, M em cada extremidade
   
   e) Gera diagramas ao longo da barra usando equações de equilíbrio

═══════════════════════════════════════════════════════════════════════════════
📚 REFERÊNCIAS TEÓRICAS
═══════════════════════════════════════════════════════════════════════════════

1. McGuire, W., Gallagher, R.H., Ziemian, R.D. (2000)
   "Matrix Structural Analysis", 2nd Edition, Wiley

2. Martha, Luiz Fernando (2010)
   "Análise de Estruturas: Conceitos e Métodos Básicos"

3. Hibbeler, R.C. (2015)
   "Structural Analysis", 9th Edition, Pearson

4. Soriano, H.L. (2006)
   "Análise de Estruturas: Método das Forças e Método dos Deslocamentos"

═══════════════════════════════════════════════════════════════════════════════
🚀 USO NO STRUCTRUN
═══════════════════════════════════════════════════════════════════════════════

1. Desenhe a estrutura (nós, elementos, apoios)
2. Defina materiais (E, A, I) e carregamentos
3. Clique em "▶ Solver Python (DSM)"
4. O sistema executa os 7 passos automaticamente
5. Visualize diagramas de N, V, M e deformada

Implementação: dsm_solver.py (627 linhas de código)
Interface: frontend.py → run_python_solver()

═══════════════════════════════════════════════════════════════════════════════

REGRAS COMPLEMENTARES DE CÁLCULO ESTRUTURAL (Interpretação dos Resultados):

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. REAÇÕES DE APOIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Apoios:
  - Engaste: Impede Ux, Uy, Rz (3 reações)
  - Apoio Fixo: Impede Ux, Uy (2 reações)
  - Apoio Móvel: Impede apenas direção perpendicular (1 reação)

Rótulas:
  - M = 0 no ponto da rótula
  - Não transmite momento fletor

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. DIAGRAMAS DE ESFORÇOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Normal (N):
  - Tração: (+)
  - Compressão: (-)

Cortante (V):
  - Olhando da esquerda → direita: forças para cima são (+)
  - Relação: dV/dx = -q (derivada do cortante = -carga)
  - Formas do gráfico:
    * Sem carga: Constante
    * Carga uniforme: Reta inclinada
    * Carga triangular: Parábola de 2º grau

Momento Fletor (M):
  - Relação: dM/dx = V (cortante é derivada do momento)
  - Onde V = 0, M é máximo/mínimo
  - Formas do gráfico:
    * Cortante constante → M é reta inclinada
    * Carga uniforme → M é parábola de 2º grau
    * Carga triangular → M é parábola de 3º grau
  - Momento aplicado: Degrau instantâneo no diagrama

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3. DEFORMADA (Linha Elástica)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Apoios:
  - Fixo/Móvel: Deslocamento = 0
  - Engaste: Deslocamento = 0 E Rotação = 0 (curva sai reta)

Curvatura (segue o momento):
  - M > 0: Concavidade para cima (tração embaixo)
  - M < 0: Concavidade para baixo (tração em cima)
  - Relação: d²v/dx² = M/(EI) (curvatura proporcional ao momento)

Rótulas:
  - Permitem quebra brusca na inclinação (ângulo)
  - M = 0 no ponto
  - A deformada tem descontinuidade angular (mas não de posição)

IMPORTANTE: A deformada é AMPLIFICADA para visualização. O fator de zoom
não altera a estrutura real, apenas a representação gráfica.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
VERIFICAÇÃO: Equilíbrio global deve ser satisfeito!
  • ΣFx = 0 (soma de todas as forças horizontais)
  • ΣFy = 0 (soma de todas as forças verticais)
  • ΣM = 0 (soma de todos os momentos)
Se não fechar → erro numérico ou modelo incorreto!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# Import material, section and element builder modules
from materials import MaterialWidget, MaterialDatabase
from sections import SectionWidget, SectionDatabase, SectionCalculator, SectionProperties as SectionPropertiesLib
from element_builder import ElementBuilder
# FASE 1: Import canvas_grid for grid visualization + snap
from canvas_grid import CanvasGrid
# FASE 2: Import data models for element properties management
from data_models import ElementRepository, Element, Material, Section
# FASE 3: Import selection mode for element selection and property assignment
from selection_mode import SelectionMode, ElementSelector, SelectionTarget

from solver_python import StructuralSolver
from input_generator import InputGenerator

class StructRunFrontend:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("StructRun - Interface Visual")
        self.root.geometry("1320x820")
        self.project_dir = Path(__file__).resolve().parent
        self.build_dir = self.project_dir / "build"
        self.debug_dir = self.build_dir / "Debug"
        self.input_dir = self.project_dir / "InputStructures"
        self.output_dir = self.project_dir / "OutputStructures"
        self.log_queue: queue.Queue[str] = queue.Queue()
        self.is_running = False
        self.input_var = tk.StringVar(value="EstruturasP1_ComIsoladores.txt")
        self.template_var = tk.StringVar(value="EstruturasP1_ComIsoladores.txt")
        self.new_input_name_var = tk.StringVar(value="NovoModeloEstrutural.txt")
        self.read_mode_var = tk.StringVar(value="2")
        self.mod_e_var = tk.StringVar(value="200000.0")
        self.mod_g_var = tk.StringVar(value="80000.0")
        self.zoom_def_var = tk.StringVar(value="1.0")
        self.zoom_n_var = tk.StringVar(value="1.0")
        self.zoom_v_var = tk.StringVar(value="1.0")
        self.zoom_m_var = tk.StringVar(value="1.0")
        self.model_file_name_var = tk.StringVar(value="modelo_visual.txt")
        self.node_x_var = tk.StringVar(value="0.0")
        self.node_y_var = tk.StringVar(value="0.0")
        self.elem_n1_var = tk.StringVar(value="")
        self.elem_n2_var = tk.StringVar(value="")
        self.elem_area_var = tk.StringVar(value="0.05")
        self.elem_inertia_var = tk.StringVar(value="0.0001")
        self.elem_q_var = tk.StringVar(value="0.0")
        self.sup_node_var = tk.StringVar(value="")
        self.sup_ux_var = tk.BooleanVar(value=False)
        self.sup_uy_var = tk.BooleanVar(value=False)
        self.sup_rz_var = tk.BooleanVar(value=False)
        self.load_node_var = tk.StringVar(value="")
        self.load_fx_var = tk.StringVar(value="0")
        self.load_fy_var = tk.StringVar(value="0")
        self.load_mz_var = tk.StringVar(value="0")
        self.moment_node_var = tk.StringVar(value="")  # Para seção de momentos
        self.dist_elem_var = tk.StringVar(value="")
        self.dist_q_var = tk.StringVar(value="0.0")
        self.dist_q_end_var = tk.StringVar(value="0.0")  # Para carga trapezoidal


        # ── Painel de Propriedades ─────────────────────────────────────────
        self.mat_lib_var = tk.StringVar(value="")
        self.mat_name_var = tk.StringVar(value="")
        self.mat_E_var = tk.StringVar(value="")
        self.mat_nu_var = tk.StringVar(value="")
        self.mat_gamma_var = tk.StringVar(value="")
        self.mat_alpha_var = tk.StringVar(value="")
        self.mat_G_var = tk.StringVar(value="")
        self.sec_type_var = tk.StringVar(value="rectangular")
        self.sec_lib_var = tk.StringVar(value="")
        self.sec_name_var = tk.StringVar(value="")
        self.sec_A_var = tk.StringVar(value="—")
        self.sec_Iz_var = tk.StringVar(value="—")
        self.sec_input_vars: dict = {}  # Dinâmico, preenchido por _prop_sec_update_inputs
        self.assign_elem_var = tk.StringVar(value="")
        self.assign_mat_var = tk.StringVar(value="")
        self.assign_sec_var = tk.StringVar(value="")
        self.iso_support_node_var = tk.StringVar(value="")
        self.iso_k1_var = tk.StringVar(value="8000.0")
        self.iso_k2_var = tk.StringVar(value="800.0")
        self.iso_fy_var = tk.StringVar(value="250.0")
        self.iso_fps_var = tk.BooleanVar(value=False)
        self.iso_w_var = tk.StringVar(value="3000.0")
        self.iso_r_var = tk.StringVar(value="2.5")
        self.nodes: list[dict] = []
        # Initialize element repository for per-element property management
        self.element_repo = ElementRepository()
        self._init_default_materials_and_sections()
        self.material_db = MaterialDatabase()   # Catálogo JSON de materiais (materials.py)
        self.section_db = SectionDatabase()     # Catálogo JSON de seções (sections.py)
        self.supports: dict[int, tuple[int, int, int]] = {}
        self.nodal_loads: dict[int, tuple[float, float, float]] = {}
        self.isolators: list[dict] = []
        self.use_cpp_backend_var = tk.BooleanVar(value=True)  # True = usa C++ para cálculos
        self.modo_desenho_var = tk.StringVar(value="Nó")
        self.snap_ativo_var = tk.BooleanVar(value=True)
        self.passo_grade_var = tk.StringVar(value="0.5")
        self.view_transform = {
            "cx": 0.0,
            "cy": 0.0,
            "s": 40.0,
            "px_center": 0.0,
            "py_center": 0.0,
        }
        self.node_pix_map: dict[int, tuple[float, float]] = {}
        self.drag_elem_start_node_id: int | None = None
        self.drag_preview_line_id: int | None = None
        self.drag_move_node_id: int | None = None
        # Pan (deslocamento do canvas) com botão do meio do mouse
        self.pan_active = False
        self.pan_start_px = 0.0
        self.pan_start_py = 0.0
        self.zoom_canvas = 1.0
        self.zoom_canvas_min = 0.2
        self.zoom_canvas_max = 8.0
        # FASE 3: Initialize selection mode for element property assignment
        self.selection_mode = SelectionMode(on_confirm=self._on_selection_confirmed)
        self.element_selector = ElementSelector(tolerance_pixels=8.0)
        self.selected_elements_visual: set[int] = set()  # Track highlighted elements
        # Canvas selection tracking (Selecionar mode)
        self.canvas_sel_nodes: set[int] = set()
        self.canvas_sel_elems: set[int] = set()

        self.modo_geometria_var = tk.StringVar(value="Avançado")
        self.num_pisos_var = tk.StringVar(value="2")
        self.num_vaos_var = tk.StringVar(value="2")
        # VIEWPORT LOCK: Grid stays completely fixed - no auto-fit unless explicitly requested
        self._auto_fit_done = True  # Start in LOCKED mode (no auto-fit)
        self._last_structure_size = 0
        # FASE 1: Initialize CanvasGrid for enhanced visualization
        self.canvas_grid = None  # Will be initialized after canvas creation
        self.snap_indicator_id = None  # Track snap indicator on canvas
        self.pe_direito_var = tk.StringVar(value="3.0")
        self.largura_vao_var = tk.StringVar(value="5.0")
        self.massas_nodais: dict[int, float] = {}
        self.massa_node_var = tk.StringVar(value="")
        self.massa_valor_var = tk.StringVar(value="0.0")
        self.accel_file_var = tk.StringVar(value="")
        self.accel_dt_var = tk.StringVar(value="0.01")
        self.accel_scale_var = tk.StringVar(value="1.0")
        self.ec8_scenario_var = tk.StringVar(value="Tipo 1 (interplacas)")
        self.ec8_agr_var = tk.StringVar(value="1.5")
        self.ec8_soil_var = tk.StringVar(value="C")
        self.ec8_s_var = tk.StringVar(value="1.15")
        self.ec8_tb_var = tk.StringVar(value="0.20")
        self.ec8_tc_var = tk.StringVar(value="0.60")
        self.ec8_td_var = tk.StringVar(value="2.00")
        self.ec8_duration_var = tk.StringVar(value="30.0")
        self.ec8_match_iter_var = tk.StringVar(value="8")
        self.ec8_filename_var = tk.StringVar(value="accel_ec8.txt")
        self.newmark_gamma_var = tk.StringVar(value="0.5")
        self.newmark_beta_var = tk.StringVar(value="0.25")
        self.rayleigh_alpha_var = tk.StringVar(value="0.0")
        self.rayleigh_beta_var = tk.StringVar(value="0.0")
        self.amortecimento_modal_var = tk.StringVar(value="0.05")
        self.pacote_nome_var = tk.StringVar(value="projeto_estrutural")
        self.result_file_var = tk.StringVar(value="")
        self.keep_only_out_var = tk.BooleanVar(value=False)
        # === DIAGRAMA DE ESFORÇOS ===
        self.diagram_mode_var = tk.StringVar(value="Nenhum")   # Nenhum / M / V / N / Def
        self.diagram_scale_var = tk.StringVar(value="10.0")      # user scale multiplier
        self.displacement_type_var = tk.StringVar(value="total")  # total / horizontal / vertical / axial / transversal / rotation
        self.analysis_case_var = tk.StringVar(value="Estático") # Estático / Sísmico
        self.with_isolators_var = tk.BooleanVar(value=False)    # Com / Sem isoladores
        self._diagram_data: dict = {}       # base_name → {"moment": {...}, "shear": {...}, ...}
        self._reactions_data: dict = {}     # base_name → {node_id: (Rx, Ry, Mz), ...}
        self._active_diagram_base: str = "" # base name of last loaded results
        self._diagram_results_panel: "tk.LabelFrame | None" = None  # Deprecated - diagrams now in separate tab
        # === DEFORMAÇÕES DINÂMICAS (visualizador temporal) ===
        self._dyn_input_var: tk.StringVar = tk.StringVar(value="")
        self._dyn_output_var: tk.StringVar = tk.StringVar(value="")
        # === INPUT GENERATOR ===
        self.input_generator = InputGenerator(output_dir=str(self.input_dir))
        self._init_default_materials_and_sections()
        self._build_ui()
        self._bind_global_mousewheel()
        # TODO: Re-enable these after UI stabilization
        # self._refresh_input_files()
        # self._refresh_output_files()
        # self._refresh_selectors()
        # self._poll_logs()
        # self._draw_structure()
    
    def _init_default_materials_and_sections(self) -> None:
        """FASE 2: Initialize default materials and sections for element repository"""
        # Default material: Concreto C30/37
        self.element_repo.add_material(
            mat_id="M1",
            name="Concreto C30/37",
            E=28000.0,    # MPa
            G=11200.0,    # MPa
            nu=0.2,
            gamma=25.0,
            alpha=0.00001
        )
        
        # Default section: Rectangular 30x50 cm
        self.element_repo.add_section(
            sec_id="S1",
            name="Retangular 30x50",
            section_type="rectangular",
            A=0.15,        # 0.30 * 0.50 m²
            Iz=0.003125,   # (0.30 * 0.50³) / 12 m⁴
            dimensions={"width": 0.30, "height": 0.50}
        )
    
    @property
    def elements(self) -> list:
        """FASE 2: Convert ElementRepository to list for compatibility with existing code"""
        return [e.to_dict() for e in self.element_repo.elements.values()]
    
    @elements.setter
    def elements(self, value: list) -> None:
        """FASE 2: Set elements from list (for loading from files)"""
        self.element_repo.elements.clear()
        self.element_repo.next_id = 1
        for elem_dict in value:
            elem = Element.from_dict(elem_dict)
            self.element_repo.elements[elem.id] = elem
            if elem.id >= self.element_repo.next_id:
                self.element_repo.next_id = elem.id + 1
    
    def _build_ui(self) -> None:
        # Define color palette (Material Design 3 - Google-inspired)
        self.colors = {
            "bg": "#FFFFFF",
            "header_bg": "#F3F6FC",
            "sidebar_bg": "#FFFFFF",
            "accent": "#1F7FD4",
            "accent_dark": "#1565C0",
            "text": "#202124",
            "text_secondary": "#5F6368",
            "canvas_bg": "#FFFFFF",
            "section_header": "#E8EAED",
            "hover": "#F8F9FA",
            "button_active": "#E8F0FE",
        }
        # Configure root background
        self.root.configure(bg=self.colors["bg"])

        # === MENU BAR (Classic File/Edit/View) ===
        menubar = tk.Menu(self.root, bg=self.colors["header_bg"], fg=self.colors["text"])
        self.root.config(menu=menubar)
        self._build_menu_bar(menubar)

        # === TOP ACTION BAR (Modern Material Design) ===
        top_bar = tk.Frame(self.root, bg=self.colors["header_bg"], height=72)
        top_bar.pack(fill="x", padx=0, pady=0)
        top_bar.pack_propagate(False)
        self._build_action_bar(top_bar)

        # === MAIN CONTAINER (sidebar | canvas) ===
        main_pane = tk.PanedWindow(
            self.root,
            orient="horizontal",
            sashwidth=8,
            bg=self.colors["header_bg"],
            opaqueresize=True,
        )
        main_pane.pack(fill="both", expand=True, padx=0, pady=0)

        # === LEFT SIDEBAR (Dynamic stacked pages) ===
        self.sidebar_outer = tk.Frame(main_pane, bg=self.colors["sidebar_bg"], width=340)
        main_pane.add(self.sidebar_outer, minsize=300)

        # Sidebar header with file info
        self._build_sidebar_header()

        # Container for dynamic pages (replaces accordion sections)
        self.sidebar_pages_container = tk.Frame(self.sidebar_outer, bg=self.colors["sidebar_bg"])
        self.sidebar_pages_container.pack(fill="both", expand=True, padx=0, pady=0)
        # Minimum height ensures consistent panel size
        self.sidebar_pages_container.config(height=400)
        self.sidebar_pages_container.pack_propagate(False)

        # Create all sidebar pages
        self.sidebar_pages = {}
        self._create_sidebar_pages()

        # === RIGHT CANVAS AREA ===
        canvas_outer = tk.Frame(main_pane, bg=self.colors["bg"])
        main_pane.add(canvas_outer, minsize=600)

        # Canvas toolbar
        self.canvas_toolbar_frame = self._build_canvas_toolbar(canvas_outer)
        self.canvas_toolbar_frame.pack(fill="x", padx=8, pady=(8, 0))

        # Context bar (shown when items are selected in Selecionar mode)
        self.context_bar = tk.Frame(canvas_outer, bg="#F8F9FA", pady=4)
        # Not packed initially; _update_canvas_context_bar() controls visibility

        # Main canvas
        canvas_frame = tk.Frame(canvas_outer, bg=self.colors["canvas_bg"], relief="flat", bd=1)
        canvas_frame.pack(fill="both", expand=True, padx=12, pady=8)
        self.canvas = tk.Canvas(canvas_frame, bg=self.colors["canvas_bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=2, pady=2)

        # FASE 1: Initialize CanvasGrid after canvas creation
        self.canvas_grid = CanvasGrid(self.canvas, grid_step=0.5)
        self.canvas.bind("<Configure>", lambda _e: self._draw_structure())
        self.canvas.bind("<ButtonPress-1>", self._canvas_button_press)
        self.canvas.bind("<B1-Motion>", self._canvas_drag_motion)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_button_release)
        self.canvas.bind("<ButtonPress-2>", self._canvas_pan_start)  # Middle mouse button press
        self.canvas.bind("<B2-Motion>", self._canvas_pan_motion)     # Middle mouse button drag
        self.canvas.bind("<ButtonRelease-2>", self._canvas_pan_end)  # Middle mouse button release
        self.canvas.bind("<MouseWheel>", self._canvas_mouse_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self._zoom_canvas_by_factor(1.1))
        self.canvas.bind("<Button-5>", lambda _e: self._zoom_canvas_by_factor(1 / 1.1))
        self.canvas.bind("<Motion>", self._canvas_mouse_motion)
        # Grab focus on mouse enter so <MouseWheel> is always delivered to the canvas
        self.canvas.bind("<Enter>", lambda _e: self.canvas.focus_set())

        # Status bar
        status_bar = tk.Frame(canvas_outer, bg=self.colors["section_header"], height=28)
        status_bar.pack(fill="x", padx=12, pady=(0, 8))
        self.status_label = tk.Label(
            status_bar,
            text="Nó: clique | Elemento: arraste entre nós | Zoom: roda do mouse",
            font=("Segoe UI", 9),
            bg=self.colors["section_header"],
            fg=self.colors["text_secondary"],
        )
        self.status_label.pack(side="left", padx=8, pady=4)

    def _build_menu_bar(self, menubar: tk.Menu) -> None:
        """Build classic File/Edit/View menu."""
        # File menu
        file_menu = tk.Menu(menubar, tearoff=False, bg=self.colors["bg"], fg=self.colors["text"])
        menubar.add_cascade(label="Arquivo", menu=file_menu)
        file_menu.add_command(label="Novo Modelo", command=self.reset_model)
        file_menu.add_command(label="Abrir Entrada...", command=self.open_input_dir)
        file_menu.add_command(label="Salvar Modelo", command=self.save_model_input)
        file_menu.add_separator()
        file_menu.add_command(label="Sair", command=self.root.quit)

        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=False, bg=self.colors["bg"], fg=self.colors["text"])
        menubar.add_cascade(label="Editar", menu=edit_menu)
        edit_menu.add_command(label="Desfazer", command=lambda: None)
        edit_menu.add_command(label="Refazer", command=lambda: None)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=False, bg=self.colors["bg"], fg=self.colors["text"])
        menubar.add_cascade(label="Visualizar", menu=view_menu)
        view_menu.add_command(label="Zoom Adequado", command=self._reset_zoom_canvas)
        view_menu.add_command(label="Limpar Canvas", command=lambda: None)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=False, bg=self.colors["bg"], fg=self.colors["text"])
        menubar.add_cascade(label="Ajuda", menu=help_menu)
        help_menu.add_command(label="Sobre StructRun", command=self._show_about_dialog)

    def _build_action_bar(self, parent: tk.Frame) -> None:
        """Build the modern action buttons bar with file info badge."""
        # Left side: action buttons
        left = tk.Frame(parent, bg=self.colors["header_bg"])
        left.pack(side="left", fill="y", padx=12, pady=8)

        actions = [
            ("🏗️ Estrutura", self._show_page_geracao),
            ("📐 Propriedades", self._show_page_propriedades),
            ("⬇️ Cargas", self._show_page_cargas),
            ("〰️ Isoladores", self._show_page_isoladores),
            ("⚙️ Ação/Solver", self._show_page_acao_sismica),
            ("ℹ️ Sobre", self._show_about_dialog),
        ]

        self.action_buttons = {}
        for label, cmd in actions:
            btn = tk.Button(
                left,
                text=label,
                command=cmd,
                bg=self.colors["hover"],
                fg=self.colors["text"],
                relief="flat",
                padx=10,
                pady=6,
                font=("Segoe UI", 9),
                activebackground=self.colors["button_active"],
            )
            btn.pack(side="left", padx=4)
            self.action_buttons[label] = btn

        # Right side: current file badge
        right = tk.Frame(parent, bg=self.colors["header_bg"])
        right.pack(side="right", fill="y", padx=12, pady=8)

        self.file_badge_label = tk.Label(
            right,
            text="Modelo: ",
            bg=self.colors["section_header"],
            fg=self.colors["text"],
            padx=12,
            pady=6,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
        )
        self.file_badge_label.pack()
        self.input_var.trace_add("write", lambda *_: self._update_file_badge())
        self.model_file_name_var.trace_add("write", lambda *_: self._update_file_badge())
        self._update_file_badge()

    def _update_file_badge(self) -> None:
        """Update the file info badge."""
        model = (self.model_file_name_var.get() or "-").strip()
        text = f"Modelo: {model}"
        if hasattr(self, "file_badge_label"):
            self.file_badge_label.config(text=text)

    def _build_sidebar_header(self) -> None:
        """Build sidebar header with title."""
        header = tk.Frame(self.sidebar_outer, bg=self.colors["accent"], height=48)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="Painel de Controle",
            font=("Segoe UI", 12, "bold"),
            bg=self.colors["accent"],
            fg="#FFFFFF",
        ).pack(side="left", padx=16, pady=10)

    def _create_sidebar_pages(self) -> None:
        """Create all sidebar page content (stacked widget simulation)."""
        # Page 0: Geração de Estrutura
        wrapper0, page0 = self._create_scrollable_frame(self.sidebar_pages_container)
        self.sidebar_pages["geracao"] = (wrapper0, page0)
        self._build_sidebar_sections_in(page0)

        # Page 1: Propriedades
        wrapper1, page1 = self._create_scrollable_frame(self.sidebar_pages_container)
        self.sidebar_pages["propriedades"] = (wrapper1, page1)
        self._build_properties_section_in(page1)

        # Page 2: Cargas
        wrapper2, page2 = self._create_scrollable_frame(self.sidebar_pages_container)
        self.sidebar_pages["cargas"] = (wrapper2, page2)
        tk.Label(page2, text="Gerenciamento de Cargas", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=8)
        self._build_loads_section_in(page2)

        # Page 3: Isoladores
        wrapper3, page3 = self._create_scrollable_frame(self.sidebar_pages_container)
        self.sidebar_pages["isoladores"] = (wrapper3, page3)
        tk.Label(page3, text="Isoladores Sísmicos", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=8)
        self._build_isolators_section_in(page3)

        # Page 4: Ação Sísmica/Solver
        wrapper4, page4 = self._create_scrollable_frame(self.sidebar_pages_container)
        self.sidebar_pages["acao_sismica"] = (wrapper4, page4)
        tk.Label(page4, text="Ação Sísmica & Solver", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=8)
        self._build_acao_solver_page(page4)

        # Show page 0 initially
        self._show_page("geracao")

    def _create_scrollable_frame(self, parent: tk.Frame) -> tuple[tk.Frame, tk.Frame]:
        """Create a scrollable frame container with fixed dimensions. Returns (wrapper, content_frame)."""
        # Outer wrapper with fixed height
        wrapper = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        canvas = tk.Canvas(wrapper, bg=self.colors["sidebar_bg"], highlightthickness=0, height=400)
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        frame = tk.Frame(canvas, bg=self.colors["sidebar_bg"])
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel para scroll
        def _on_mousewheel(event):
            if event.delta:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            elif event.num == 4:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                canvas.yview_scroll(1, "units")
        
        canvas.bind("<MouseWheel>", _on_mousewheel)
        canvas.bind("<Button-4>", _on_mousewheel)
        canvas.bind("<Button-5>", _on_mousewheel)
        frame.bind("<MouseWheel>", _on_mousewheel)
        frame.bind("<Button-4>", _on_mousewheel)
        frame.bind("<Button-5>", _on_mousewheel)
        
        # Bind enter/leave para ativar scroll apenas quando mouse está sobre
        def _bind_children_mousewheel(widget):
            widget.bind("<MouseWheel>", _on_mousewheel, add="+")
            widget.bind("<Button-4>", _on_mousewheel, add="+")
            widget.bind("<Button-5>", _on_mousewheel, add="+")
            for child in widget.winfo_children():
                _bind_children_mousewheel(child)
        
        # Atualizar bindings quando novos widgets são adicionados
        def _on_child_configure(event):
            _bind_children_mousewheel(frame)
        
        frame.bind("<Map>", _on_child_configure)
        
        return wrapper, frame

    def _show_page(self, page_name: str) -> None:
        """Show a specific sidebar page."""
        # Hide all pages
        for name, (wrapper, _) in self.sidebar_pages.items():
            wrapper.pack_forget()
        # Show requested page
        if page_name in self.sidebar_pages:
            wrapper, _ = self.sidebar_pages[page_name]
            wrapper.pack(fill="both", expand=True)

    def _show_page_geracao(self) -> None:
        self._show_page("geracao")

    def _show_page_propriedades(self) -> None:
        self._show_page("propriedades")

    def _show_page_cargas(self) -> None:
        self._show_page("cargas")

    def _show_page_isoladores(self) -> None:
        self._show_page("isoladores")

    def _show_page_acao_sismica(self) -> None:
        self._show_page("acao_sismica")
    


    def _build_canvas_toolbar(self, parent: tk.Frame) -> tk.Frame:
        """Build the canvas drawing toolbar."""
        toolbar = tk.Frame(parent, bg=self.colors["bg"], height=48)
        tk.Label(toolbar, text="Modo:", font=("Segoe UI", 10), bg=self.colors["bg"]).pack(side="left", padx=(0, 4))
        self.cmb_modo_desenho = ttk.Combobox(
            toolbar,
            textvariable=self.modo_desenho_var,
            values=["Nó", "Elemento", "Selecionar"],
            state="readonly",
            width=12,
        )
        self.cmb_modo_desenho.pack(side="left", padx=(0, 12))
        self.cmb_modo_desenho.bind("<<ComboboxSelected>>", self._on_modo_changed)
        ttk.Checkbutton(toolbar, text="Snap", variable=self.snap_ativo_var).pack(side="left", padx=(0, 4))
        tk.Label(toolbar, text="Tamanho:", font=("Segoe UI", 9), bg=self.colors["bg"]).pack(side="left")
        ent_tamanho = ttk.Entry(toolbar, textvariable=self.passo_grade_var, width=6)
        ent_tamanho.pack(side="left", padx=(4, 12))
        ent_tamanho.bind("<Return>", lambda _e: self._apply_grid_step_fase1())
        ent_tamanho.bind("<FocusOut>", lambda _e: self._apply_grid_step_fase1())
        ttk.Button(toolbar, text="Importar", command=self._import_model_json, width=9).pack(side="right", padx=(4, 0))
        ttk.Button(toolbar, text="Exportar", command=self._export_model_json, width=9).pack(side="right", padx=(8, 0))
        return toolbar

    def _show_about_dialog(self) -> None:
        """Show the About dialog."""
        about_win = tk.Toplevel(self.root)
        about_win.title("Sobre StructRun")
        about_win.geometry("500x300")
        about_win.resizable(False, False)

        # Center on parent
        about_win.transient(self.root)
        about_win.grab_set()

        # Content
        frame = tk.Frame(about_win, bg=self.colors["bg"])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(frame, text="STRUCTRUN", font=("Segoe UI", 18, "bold"), bg=self.colors["bg"]).pack(pady=(0, 8))
        tk.Label(frame, text="v2.0 — Software para Análise Dinâmica Não-Linear com Isolamento Sísmico", font=("Segoe UI", 10), bg=self.colors["bg"]).pack(pady=(0, 16))

        tk.Label(frame, text="Desenvolvimento:", font=("Segoe UI", 10, "bold"), bg=self.colors["bg"]).pack(anchor="w")
        tk.Label(frame, text="Luan Paulo Rafagnin\nGilberto Antunes Ferreira Rouxinol", font=("Segoe UI", 9), bg=self.colors["bg"]).pack(anchor="w", pady=(0, 12))

        tk.Label(frame, text="Descrição:", font=("Segoe UI", 10, "bold"), bg=self.colors["bg"]).pack(anchor="w")
        tk.Label(
            frame,
            text="Software para modelagem e análise de estruturas planas, "
            "com foco em análise dinâmica não-linear e isolamento sísmico de base.",
            font=("Segoe UI", 9),
            bg=self.colors["bg"],
            wraplength=400,
            justify="left"
        ).pack(anchor="w", pady=(0, 12))

        tk.Label(frame, text="© 2025 — Todos os direitos reservados.", font=("Segoe UI", 8, "italic"), bg=self.colors["bg"], fg=self.colors["text_secondary"]).pack(pady=(12, 0))

        ttk.Button(frame, text="Fechar", command=about_win.destroy).pack(pady=(16, 0))

    def _build_sidebar_sections_in(self, parent: tk.Frame) -> None:
        """Build sidebar sections (for backward compatibility and geração page)."""
        # Section 1: Geração Automática de Pórticos (FIRST ITEM)
        tk.Label(parent, text="⚡ Geração Automática", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=8)
        self._build_auto_portico_section(parent)
        
        # Manual geometry management
        tk.Label(parent, text="📐 Gerenciamento de Estrutura", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=(16, 8))
        self._build_nodes_section(parent)
        self._build_elements_section(parent)
        self._build_supports_section(parent)

    def _build_loads_section_in(self, parent: tk.Frame) -> None:
        """Build loads section for the cargas page with organized subsections."""
        # Seção 1: Forças Pontuais (Fx, Fy)
        self._create_section_header(parent, "Forças Pontuais", "➡️")
        self._build_point_loads_section(parent)

        # Seção 2: Momentos Aplicados
        self._create_section_header(parent, "Momentos Aplicados", "🔄")
        self._build_moments_section(parent)

        # Seção 3: Cargas Retangulares Distribuídas
        self._create_section_header(parent, "Carga Retangular Distribuída", "📊")
        self._build_dist_loads_section(parent)

        # Seção 5: Massas Nodais
        self._create_section_header(parent, "Massas Nodais", "⚖️")
        self._build_masses_section(parent)

    def _build_isolators_section_in(self, parent: tk.Frame) -> None:
        """Build isolators section for the isoladores page."""
        self._build_isolators_section(parent)

    def _build_acao_solver_page(self, parent: tk.Frame) -> None:
        """Build reorganized Ação/Solver page with 3 clear sections."""
        bg = self.colors["sidebar_bg"]
        
        # ═══════════════════════════════════════════════════════════════════
        # SEÇÃO 1: SALVAR ESTRUTURA
        # ═══════════════════════════════════════════════════════════════════
        self._create_section_header(parent, "💾 Salvar Estrutura", "")
        save_frame = tk.Frame(parent, bg=bg)
        save_frame.pack(fill="x", pady=(4, 12), padx=8)
        
        row_save = tk.Frame(save_frame, bg=bg)
        row_save.pack(fill="x", pady=4)
        tk.Label(row_save, text="Nome:", font=("Segoe UI", 9), bg=bg, fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row_save, textvariable=self.model_file_name_var, width=25).pack(side="left", padx=(0, 4))
        ttk.Button(row_save, text="💾 Guardar", command=self._guardar_estrutura_input, width=12).pack(side="left")
        ttk.Button(row_save, text="📂 Abrir", command=self._abrir_estrutura_guardada, width=10).pack(side="left", padx=(4, 0))
        
        self.lbl_save_status = tk.Label(
            save_frame, text="", font=("Segoe UI", 8),
            bg=bg, fg=self.colors["text_secondary"], anchor="w"
        )
        self.lbl_save_status.pack(anchor="w", pady=(2, 0))
        
        # ═══════════════════════════════════════════════════════════════════
        # SEÇÃO 2: ACELEROGRAMA
        # ═══════════════════════════════════════════════════════════════════
        self._create_section_header(parent, "📈 Acelerograma Sísmico", "")
        self._build_dynamic_section(parent)
        
        # Espaçamento entre seções
        tk.Frame(parent, bg=bg, height=16).pack()
        
        # ═══════════════════════════════════════════════════════════════════
        # SEÇÃO 3: SOLVER PYTHON
        # ═══════════════════════════════════════════════════════════════════
        self._create_section_header(parent, "🐍 Solver Python", "")
        self._build_python_solver_section(parent)
        
        tk.Frame(parent, bg=bg, height=16).pack()


    def _build_global_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Modo leitura:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.read_mode_var, width=6).pack(side="left")
        tk.Label(row1, text="E [MPa]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(12, 4))
        ttk.Entry(row1, textvariable=self.mod_e_var, width=12).pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="G [MPa]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.mod_g_var, width=12).pack(side="left")
        tk.Label(parent, text="Escalas dos diagramas:", font=("Segoe UI", 9, "italic"), bg=self.colors["sidebar_bg"], fg=self.colors["text_secondary"]).pack(anchor="w", pady=(6, 2))
        row3 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3.pack(fill="x", pady=2)
        tk.Label(row3, text="Def:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row3, textvariable=self.zoom_def_var, width=7).pack(side="left")
        tk.Label(row3, text="N:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row3, textvariable=self.zoom_n_var, width=7).pack(side="left")
        tk.Label(row3, text="V:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row3, textvariable=self.zoom_v_var, width=7).pack(side="left")
        row4 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row4.pack(fill="x", pady=2)
        tk.Label(row4, text="M:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row4, textvariable=self.zoom_m_var, width=7).pack(side="left")
        ttk.Button(row4, text="Reset escalas", command=self.restaurar_escalas_padrao, width=12).pack(side="left", padx=(12, 0))
    def _build_auto_geom_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Modo:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Combobox(row1, textvariable=self.modo_geometria_var, values=["Avançado", "Rápido"], state="readonly", width=10).pack(side="left")
        tk.Label(row1, text="Pisos:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(12, 4))
        ttk.Entry(row1, textvariable=self.num_pisos_var, width=5).pack(side="left")
        tk.Label(row1, text="Vãos:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.num_vaos_var, width=5).pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="Pé-direito [m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.pe_direito_var, width=8).pack(side="left")
        tk.Label(row2, text="Largura vão [m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row2, textvariable=self.largura_vao_var, width=8).pack(side="left")
        ttk.Button(parent, text="Gerar pórtico", command=self.gerar_portico_automatico).pack(anchor="w", pady=(6, 0))

    def _build_auto_portico_section(self, parent: tk.Frame) -> None:
        """Build automatic frame generation section (simplified UI for quick generation)."""
        bg = self.colors["sidebar_bg"]
        
        # Input frame
        input_frame = tk.LabelFrame(parent, text="Parâmetros do Pórtico", 
                                     font=("Segoe UI", 9, "bold"), 
                                     bg=bg, fg=self.colors["text"], padx=10, pady=8)
        input_frame.pack(fill="x", padx=8, pady=(0, 8))
        
        # Row 1: Andares e Vãos
        row1 = tk.Frame(input_frame, bg=bg)
        row1.pack(fill="x", pady=(0, 8))
        
        tk.Label(row1, text="Andares:", font=("Segoe UI", 9), bg=bg, fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.num_pisos_var, width=6, justify="center").pack(side="left", padx=(0, 16))
        
        tk.Label(row1, text="Vãos:", font=("Segoe UI", 9), bg=bg, fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.num_vaos_var, width=6, justify="center").pack(side="left")
        
        # Row 2: Pé-direito e Largura
        row2 = tk.Frame(input_frame, bg=bg)
        row2.pack(fill="x", pady=(0, 8))
        
        tk.Label(row2, text="Pé-direito [m]:", font=("Segoe UI", 9), bg=bg, fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.pe_direito_var, width=7, justify="center").pack(side="left", padx=(0, 16))
        
        tk.Label(row2, text="Largura vão [m]:", font=("Segoe UI", 9), bg=bg, fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.largura_vao_var, width=7, justify="center").pack(side="left")
        
        # Button row
        btn_frame = tk.Frame(input_frame, bg=bg)
        btn_frame.pack(fill="x", pady=(4, 0))
        
        ttk.Button(btn_frame, text="🏗️  Gerar Pórtico", command=self._gerar_e_exportar_portico).pack(side="left", padx=(0, 4))
        ttk.Button(btn_frame, text="💾 Exportar para C++", command=self._exportar_portico_para_cpp, state="normal").pack(side="left")
        
        # Info frame
        info_frame = tk.Frame(input_frame, bg=bg)
        info_frame.pack(fill="x", pady=(8, 0))
        self.lbl_portico_info = tk.Label(info_frame, text="Pronto para gerar pórtico", 
                                         font=("Segoe UI", 8, "italic"), bg=bg, fg=self.colors["text_secondary"])
        self.lbl_portico_info.pack(anchor="w")

    def _create_section_header(self, parent: tk.Frame, title: str, icon: str = "") -> tk.Frame:
        """Create a styled section header with separator."""
        # Separator line
        sep = tk.Frame(parent, bg="#E0E0E0", height=1)
        sep.pack(fill="x", pady=(12, 0))
        # Header frame
        header = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        header.pack(fill="x", pady=(8, 6))
        tk.Label(header, text=title,
                 font=("Segoe UI", 10, "bold"), bg=self.colors["sidebar_bg"],
                 fg=self.colors["accent"]).pack(side="left")
        return header

    def _build_nodes_section(self, parent: tk.Frame) -> None:
        """Build nodes section with clean layout."""
        self._create_section_header(parent, "Nós", "📍")
        
        # Input row
        input_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        input_frame.pack(fill="x", pady=4)
        
        tk.Label(input_frame, text="X:", font=("Segoe UI", 9), 
                 bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(input_frame, textvariable=self.node_x_var, width=8).pack(side="left")
        
        tk.Label(input_frame, text="Y:", font=("Segoe UI", 9), 
                 bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(12, 4))
        ttk.Entry(input_frame, textvariable=self.node_y_var, width=8).pack(side="left")
        
        # Buttons row
        btn_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        btn_frame.pack(fill="x", pady=4)
        ttk.Button(btn_frame, text="+ Adicionar", command=self.add_node, width=12).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="- Remover", command=self.remove_selected_node, width=12).pack(side="left")
        
        # Table
        self.tree_nodes = ttk.Treeview(parent, columns=("id", "x", "y"), show="headings", height=4)
        self.tree_nodes.heading("id", text="ID")
        self.tree_nodes.heading("x", text="X [m]")
        self.tree_nodes.heading("y", text="Y [m]")
        self.tree_nodes.column("id", width=50, anchor="center")
        self.tree_nodes.column("x", width=90, anchor="center")
        self.tree_nodes.column("y", width=90, anchor="center")
        self.tree_nodes.pack(fill="x", pady=(4, 0))
        self.tree_nodes.bind("<Double-1>", self._editar_no_selecionado)
    def _build_elements_section(self, parent: tk.Frame) -> None:
        """Build elements section with clean layout and selection functionality."""
        self._create_section_header(parent, "Elementos", "📐")
        
        # Input row - only Nó i and Nó j
        input_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        input_frame.pack(fill="x", pady=4)
        
        tk.Label(input_frame, text="Nó i:", font=("Segoe UI", 9), 
                 bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_n1 = ttk.Combobox(input_frame, textvariable=self.elem_n1_var, width=6, state="readonly")
        self.cmb_n1.pack(side="left")
        
        tk.Label(input_frame, text="Nó j:", font=("Segoe UI", 9), 
                 bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(12, 4))
        self.cmb_n2 = ttk.Combobox(input_frame, textvariable=self.elem_n2_var, width=6, state="readonly")
        self.cmb_n2.pack(side="left")
        
        # Add/Remove buttons
        btn_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        btn_frame.pack(fill="x", pady=4)
        ttk.Button(btn_frame, text="+ Adicionar", command=self.add_element, width=12).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="- Remover", command=self.remove_selected_element, width=12).pack(side="left")
        
        # Table - simplified columns
        self.tree_elements = ttk.Treeview(parent, columns=("id", "ni", "nj", "material", "secao"), show="headings", height=4)
        for col, txt, w in [("id", "ID", 40), ("ni", "Nó i", 55), ("nj", "Nó j", 55), ("material", "Material", 75), ("secao", "Seção", 75)]:
            self.tree_elements.heading(col, text=txt)
            self.tree_elements.column(col, width=w, anchor="center")
        self.tree_elements.pack(fill="x", pady=(4, 0))
        self.tree_elements.bind("<<TreeviewSelect>>", self._on_element_selected)
        self.tree_elements.bind("<Double-1>", self._editar_elemento_selecionado)
        
        # Material/Section assignment frame
        assign_frame = tk.LabelFrame(parent, text="Atribuir Propriedades", 
                                     font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], 
                                     fg=self.colors["text_secondary"], padx=8, pady=6)
        assign_frame.pack(fill="x", pady=(8, 0))
        
        # Selection status
        self.selection_status_label = tk.Label(assign_frame, text="Selecione elementos na tabela ou canvas", 
                                               font=("Segoe UI", 8, "italic"), 
                                               bg=self.colors["sidebar_bg"], fg=self.colors["text_secondary"])
        self.selection_status_label.pack(fill="x", pady=(0, 6))
        
        # Material/Section buttons
        prop_row = tk.Frame(assign_frame, bg=self.colors["sidebar_bg"])
        prop_row.pack(fill="x", pady=2)
        
        ttk.Button(prop_row, text="🎨 Material", command=self._activate_assign_material, width=10).pack(side="left", padx=(0, 4))
        ttk.Button(prop_row, text="📏 Seção", command=self._activate_assign_section, width=10).pack(side="left", padx=(0, 4))
        ttk.Button(prop_row, text="🖱️ Selecionar Canvas", command=self._activate_canvas_selection, width=16).pack(side="left")

    def _on_element_selected(self, event=None) -> None:
        """Handle element selection in treeview."""
        selected = self.tree_elements.selection()
        if selected:
            count = len(selected)
            self.selection_status_label.config(
                text=f"{count} elemento(s) selecionado(s)", 
                fg=self.colors["accent"]
            )
        else:
            self.selection_status_label.config(
                text="Selecione elementos na tabela ou canvas", 
                fg=self.colors["text_secondary"]
            )

    def _activate_canvas_selection(self) -> None:
        """Activate canvas selection mode for elements."""
        self.modo_desenho_var.set("Selecionar")
        self.selection_status_label.config(
            text="Clique nos elementos no canvas", 
            fg="#f59e0b"
        )

    def _build_supports_section(self, parent: tk.Frame) -> None:
        """Build supports section with clean layout."""
        self._create_section_header(parent, "Apoios", "🔒")
        
        # Input row
        input_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        input_frame.pack(fill="x", pady=4)
        
        tk.Label(input_frame, text="Nó:", font=("Segoe UI", 9), 
                 bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_sup_node = ttk.Combobox(input_frame, textvariable=self.sup_node_var, width=6, state="readonly")
        self.cmb_sup_node.pack(side="left")
        
        # Checkboxes row
        check_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        check_frame.pack(fill="x", pady=4)
        ttk.Checkbutton(check_frame, text="Ux", variable=self.sup_ux_var).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(check_frame, text="Uy", variable=self.sup_uy_var).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(check_frame, text="Rz", variable=self.sup_rz_var).pack(side="left")
        
        # Buttons row
        btn_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        btn_frame.pack(fill="x", pady=4)
        ttk.Button(btn_frame, text="+ Aplicar", command=self.apply_support, width=12).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="- Remover", command=self.clear_support, width=12).pack(side="left")
        
        # Table
        self.tree_supports = ttk.Treeview(parent, columns=("node", "ux", "uy", "rz"), show="headings", height=3)
        for col, txt, w in [("node", "Nó", 60), ("ux", "Ux", 55), ("uy", "Uy", 55), ("rz", "Rz", 55)]:
            self.tree_supports.heading(col, text=txt)
            self.tree_supports.column(col, width=w, anchor="center")
        self.tree_supports.pack(fill="x", pady=(4, 0))
        self.tree_supports.bind("<Double-1>", self._editar_apoio_selecionado)



    def _build_point_loads_section(self, parent: tk.Frame) -> None:
        """Seção de forças pontuais (Fx, Fy)."""
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nó:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_load_node = ttk.Combobox(row1, textvariable=self.load_node_var, width=5, state="readonly")
        self.cmb_load_node.pack(side="left")
        tk.Label(row1, text="Fx [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.load_fx_var, width=8).pack(side="left")
        tk.Label(row1, text="Fy [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(4, 4))
        ttk.Entry(row1, textvariable=self.load_fy_var, width=8).pack(side="left")
        
        btn_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        btn_frame.pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Aplicar Força", command=self._apply_point_load, width=12).pack(side="left", padx=(0, 4))
        ttk.Button(btn_frame, text="Limpar", command=self._clear_point_load, width=8).pack(side="left")
        
        self.tree_point_loads = ttk.Treeview(parent, columns=("node", "fx", "fy"), show="headings", height=3)
        for col, txt, w in [("node", "Nó", 50), ("fx", "Fx [kN]", 80), ("fy", "Fy [kN]", 80)]:
            self.tree_point_loads.heading(col, text=txt)
            self.tree_point_loads.column(col, width=w, anchor="center")
        self.tree_point_loads.pack(fill="x", pady=(4, 0))

    def _build_moments_section(self, parent: tk.Frame) -> None:
        """Seção de momentos aplicados (Mz)."""
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nó:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_moment_node = ttk.Combobox(row1, textvariable=self.moment_node_var, width=5, state="readonly")
        self.cmb_moment_node.pack(side="left")
        tk.Label(row1, text="Mz [kN.m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.load_mz_var, width=10).pack(side="left")
        
        btn_frame = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        btn_frame.pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Aplicar Momento", command=self._apply_moment, width=14).pack(side="left", padx=(0, 4))
        ttk.Button(btn_frame, text="Limpar", command=self._clear_moment, width=8).pack(side="left")
        
        self.tree_moments = ttk.Treeview(parent, columns=("node", "mz"), show="headings", height=3)
        for col, txt, w in [("node", "Nó", 60), ("mz", "Mz [kN.m]", 100)]:
            self.tree_moments.heading(col, text=txt)
            self.tree_moments.column(col, width=w, anchor="center")
        self.tree_moments.pack(fill="x", pady=(4, 0))

    def _build_loads_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nó:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_load_node = ttk.Combobox(row1, textvariable=self.load_node_var, width=5, state="readonly")
        self.cmb_load_node.pack(side="left")
        tk.Label(row1, text="Fx [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.load_fx_var, width=8).pack(side="left")
        tk.Label(row1, text="Fy [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(4, 4))
        ttk.Entry(row1, textvariable=self.load_fy_var, width=8).pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="Mz [kN·m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.load_mz_var, width=8).pack(side="left")
        ttk.Button(row2, text="Aplicar", command=self.apply_nodal_load, width=8).pack(side="left", padx=(12, 4))
        ttk.Button(row2, text="Limpar", command=self.clear_nodal_load, width=8).pack(side="left")
        self.tree_loads = ttk.Treeview(parent, columns=("node", "fx", "fy", "mz"), show="headings", height=3)
        for col, txt, w in [("node", "Nó", 50), ("fx", "Fx [kN]", 75), ("fy", "Fy [kN]", 75), ("mz", "Mz [kN·m]", 85)]:
            self.tree_loads.heading(col, text=txt)
            self.tree_loads.column(col, width=w, anchor="center")
        self.tree_loads.pack(fill="x", pady=(4, 0))
        self.tree_loads.bind("<Double-1>", self._editar_carga_selecionada)
    def _build_dist_loads_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Elem:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_dist_elem = ttk.Combobox(row1, textvariable=self.dist_elem_var, width=5, state="readonly")
        self.cmb_dist_elem.pack(side="left")
        tk.Label(row1, text="q [kN/m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.dist_q_var, width=10).pack(side="left")
        ttk.Button(row1, text="Aplicar", command=self.apply_distributed_load, width=8).pack(side="left", padx=(8, 4))
        ttk.Button(row1, text="Limpar", command=self.clear_distributed_load, width=8).pack(side="left")
        self.tree_dist = ttk.Treeview(parent, columns=("elem", "q"), show="headings", height=3)
        self.tree_dist.heading("elem", text="Elem")
        self.tree_dist.heading("q", text="q [kN/m]")
        self.tree_dist.column("elem", width=60, anchor="center")
        self.tree_dist.column("q", width=100, anchor="center")
        self.tree_dist.pack(fill="x", pady=(4, 0))



    def _build_masses_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nó:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_massa_node = ttk.Combobox(row1, textvariable=self.massa_node_var, width=5, state="readonly")
        self.cmb_massa_node.pack(side="left")
        tk.Label(row1, text="Massa [kg]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.massa_valor_var, width=10).pack(side="left")
        ttk.Button(row1, text="Aplicar", command=self.apply_massa_nodal, width=8).pack(side="left", padx=(8, 4))
        ttk.Button(row1, text="Limpar", command=self.clear_massa_nodal, width=8).pack(side="left")
        self.tree_massas = ttk.Treeview(parent, columns=("node", "massa"), show="headings", height=3)
        self.tree_massas.heading("node", text="Nó")
        self.tree_massas.heading("massa", text="Massa [kg]")
        self.tree_massas.column("node", width=60, anchor="center")
        self.tree_massas.column("massa", width=100, anchor="center")
        self.tree_massas.pack(fill="x", pady=(4, 0))

    # ====================================================================
    # PAINEL DE PROPRIEDADES (Materiais + Seções + Atribuição)
    # ====================================================================

    def _build_properties_section_in(self, parent: tk.Frame) -> None:
        """Constrói o painel de Propriedades: Materiais, Seções e Atribuição."""
        bg = self.colors["sidebar_bg"]
        tx = self.colors["text"]
        tx2 = self.colors["text_secondary"]

        # ── MATERIAIS ─────────────────────────────────────────────────────
        self._create_section_header(parent, "Materiais", "🧱")

        # Biblioteca
        r = tk.Frame(parent, bg=bg); r.pack(fill="x", padx=6, pady=2)
        tk.Label(r, text="Biblioteca:", bg=bg, fg=tx, font=("Segoe UI", 9)).pack(side="left")
        self.cmb_mat_lib = ttk.Combobox(r, textvariable=self.mat_lib_var, state="readonly", width=13)
        self.cmb_mat_lib["values"] = self.material_db.list_materials()
        self.cmb_mat_lib.pack(side="left", padx=(4, 0))
        self.cmb_mat_lib.bind("<<ComboboxSelected>>", lambda e: self._prop_load_mat_from_lib())
        ttk.Button(r, text="▼", width=2, command=self._prop_load_mat_from_lib).pack(side="left", padx=(2, 0))

        # Formulário
        form = tk.Frame(parent, bg=bg); form.pack(fill="x", padx=6)
        for lbl, var in [
            ("Nome:", self.mat_name_var),
            ("E [MPa]:", self.mat_E_var),
            ("ν (Poisson):", self.mat_nu_var),
            ("γ [kN/m³]:", self.mat_gamma_var),
            ("α [1/°C]:", self.mat_alpha_var),
        ]:
            row = tk.Frame(form, bg=bg); row.pack(fill="x", pady=1)
            tk.Label(row, text=lbl, bg=bg, fg=tx, font=("Segoe UI", 9),
                     width=12, anchor="w").pack(side="left")
            ttk.Entry(row, textvariable=var, width=13).pack(side="left", fill="x", expand=True)
        row_g = tk.Frame(form, bg=bg); row_g.pack(fill="x", pady=1)
        tk.Label(row_g, text="G [MPa]:", bg=bg, fg=tx2, font=("Segoe UI", 9),
                 width=12, anchor="w").pack(side="left")
        ttk.Entry(row_g, textvariable=self.mat_G_var, state="readonly", width=13).pack(side="left")
        self.mat_E_var.trace_add("write", lambda *a: self._prop_recalc_G())
        self.mat_nu_var.trace_add("write", lambda *a: self._prop_recalc_G())

        bf = tk.Frame(parent, bg=bg); bf.pack(fill="x", padx=6, pady=3)
        ttk.Button(bf, text="💾 Salvar Bibliot.",
                   command=self._prop_mat_save_to_lib).pack(side="left", padx=(0, 4), fill="x", expand=True)
        ttk.Button(bf, text="➕ Modelo",
                   command=self._prop_mat_add_to_model).pack(side="left", fill="x", expand=True)

        self.tree_mat_model = ttk.Treeview(parent, columns=("id", "name", "E"), show="headings", height=3)
        for col, txt, w in [("id", "ID", 35), ("name", "Material", 110), ("E", "E[MPa]", 60)]:
            self.tree_mat_model.heading(col, text=txt)
            self.tree_mat_model.column(col, width=w, anchor="center")
        self.tree_mat_model.pack(fill="x", padx=6, pady=(2, 6))

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=6, pady=4)

        # ── SEÇÕES ────────────────────────────────────────────────────────
        self._create_section_header(parent, "Seções Transversais", "📐")

        # Tipo
        type_row = tk.Frame(parent, bg=bg); type_row.pack(fill="x", padx=6, pady=2)
        for val, lbl in [("rectangular", "Ret."), ("circular", "Circ."), ("t_shape", "T"), ("i_shape", "I")]:
            ttk.Radiobutton(type_row, text=lbl, variable=self.sec_type_var, value=val,
                            command=self._prop_sec_update_inputs).pack(side="left", padx=2)

        # Biblioteca de seções
        r2 = tk.Frame(parent, bg=bg); r2.pack(fill="x", padx=6, pady=2)
        tk.Label(r2, text="Biblioteca:", bg=bg, fg=tx, font=("Segoe UI", 9)).pack(side="left")
        self.cmb_sec_lib = ttk.Combobox(r2, textvariable=self.sec_lib_var, state="readonly", width=13)
        self.cmb_sec_lib["values"] = self.section_db.list_sections()
        self.cmb_sec_lib.pack(side="left", padx=(4, 0))
        self.cmb_sec_lib.bind("<<ComboboxSelected>>", lambda e: self._prop_load_sec_from_lib())
        ttk.Button(r2, text="▼", width=2, command=self._prop_load_sec_from_lib).pack(side="left", padx=(2, 0))

        # Frame dinâmico de dimensões
        self.sec_inputs_frame = tk.Frame(parent, bg=bg)
        self.sec_inputs_frame.pack(fill="x", padx=6, pady=2)

        # Nome da seção
        nr = tk.Frame(parent, bg=bg); nr.pack(fill="x", padx=6, pady=1)
        tk.Label(nr, text="Nome:", bg=bg, fg=tx, font=("Segoe UI", 9),
                 width=12, anchor="w").pack(side="left")
        ttk.Entry(nr, textvariable=self.sec_name_var, width=16).pack(side="left")

        # Resultados calculados
        calc = tk.Frame(parent, bg=bg); calc.pack(fill="x", padx=6, pady=2)
        tk.Label(calc, text="A [m²]:", bg=bg, fg=tx2, font=("Segoe UI", 9)).pack(side="left")
        ttk.Entry(calc, textvariable=self.sec_A_var, state="readonly", width=9).pack(side="left", padx=(2, 6))
        tk.Label(calc, text="Iz [m⁴]:", bg=bg, fg=tx2, font=("Segoe UI", 9)).pack(side="left")
        ttk.Entry(calc, textvariable=self.sec_Iz_var, state="readonly", width=9).pack(side="left", padx=(2, 0))

        bf2 = tk.Frame(parent, bg=bg); bf2.pack(fill="x", padx=6, pady=3)
        ttk.Button(bf2, text="💾 Salvar Bibliot.",
                   command=self._prop_sec_save_to_lib).pack(side="left", padx=(0, 4), fill="x", expand=True)
        ttk.Button(bf2, text="➕ Modelo",
                   command=self._prop_sec_add_to_model).pack(side="left", fill="x", expand=True)

        self.tree_sec_model = ttk.Treeview(parent, columns=("id", "name", "A", "Iz"), show="headings", height=3)
        for col, txt, w in [("id", "ID", 35), ("name", "Seção", 85), ("A", "A[m²]", 55), ("Iz", "Iz[m⁴]", 55)]:
            self.tree_sec_model.heading(col, text=txt)
            self.tree_sec_model.column(col, width=w, anchor="center")
        self.tree_sec_model.pack(fill="x", padx=6, pady=(2, 6))

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=6, pady=4)

        # ── ATRIBUIÇÃO ────────────────────────────────────────────────────
        self._create_section_header(parent, "Atribuição a Elementos", "🔗")

        ar = tk.Frame(parent, bg=bg); ar.pack(fill="x", padx=6, pady=2)
        tk.Label(ar, text="Elemento:", bg=bg, fg=tx, font=("Segoe UI", 9)).pack(side="left")
        self.cmb_assign_elem = ttk.Combobox(ar, textvariable=self.assign_elem_var,
                                             state="readonly", width=6)
        self.cmb_assign_elem.pack(side="left", padx=(4, 0))

        mr = tk.Frame(parent, bg=bg); mr.pack(fill="x", padx=6, pady=2)
        tk.Label(mr, text="Material:", bg=bg, fg=tx, font=("Segoe UI", 9),
                 width=10, anchor="w").pack(side="left")
        self.cmb_assign_mat = ttk.Combobox(mr, textvariable=self.assign_mat_var,
                                            state="readonly", width=18)
        self.cmb_assign_mat.pack(side="left")

        sr = tk.Frame(parent, bg=bg); sr.pack(fill="x", padx=6, pady=2)
        tk.Label(sr, text="Seção:", bg=bg, fg=tx, font=("Segoe UI", 9),
                 width=10, anchor="w").pack(side="left")
        self.cmb_assign_sec = ttk.Combobox(sr, textvariable=self.assign_sec_var,
                                            state="readonly", width=18)
        self.cmb_assign_sec.pack(side="left")

        bf3 = tk.Frame(parent, bg=bg); bf3.pack(fill="x", padx=6, pady=3)
        ttk.Button(bf3, text="✅ Atribuir",
                   command=self._prop_assign).pack(side="left", padx=(0, 4), fill="x", expand=True)
        ttk.Button(bf3, text="Atrib. a Todos",
                   command=self._prop_assign_all).pack(side="left", fill="x", expand=True)

        self.tree_assign = ttk.Treeview(parent, columns=("id", "mat", "sec"), show="headings", height=4)
        for col, txt, w in [("id", "Elem", 40), ("mat", "Material", 90), ("sec", "Seção", 90)]:
            self.tree_assign.heading(col, text=txt)
            self.tree_assign.column(col, width=w, anchor="center")
        self.tree_assign.pack(fill="x", padx=6, pady=(2, 6))

        # Inicializar inputs e preencher tabelas
        self._prop_sec_update_inputs()
        self._refresh_properties_views()

    def _prop_load_mat_from_lib(self) -> None:
        """Carrega material selecionado da biblioteca para os campos."""
        name = self.mat_lib_var.get()
        if not name:
            return
        mat = self.material_db.get_material(name)
        if mat:
            self.mat_name_var.set(mat.name)
            self.mat_E_var.set(str(mat.E))
            self.mat_nu_var.set(str(mat.nu))
            self.mat_gamma_var.set(str(mat.gamma))
            self.mat_alpha_var.set(str(mat.alpha))
            self._prop_recalc_G()

    def _prop_recalc_G(self) -> None:
        """Recalcula G = E / (2*(1+ν)) automaticamente."""
        try:
            E = float(self.mat_E_var.get())
            nu = float(self.mat_nu_var.get())
            G = E / (2 * (1 + nu))
            self.mat_G_var.set(f"{G:.1f}")
        except (ValueError, ZeroDivisionError):
            self.mat_G_var.set("")

    def _prop_mat_save_to_lib(self) -> None:
        """Salva material atual na biblioteca JSON."""
        from materials import Material as _MatLib
        try:
            name = self.mat_name_var.get().strip()
            if not name:
                messagebox.showwarning("Material", "Introduza um nome.")
                return
            E = float(self.mat_E_var.get())
            nu = float(self.mat_nu_var.get())
            gamma = float(self.mat_gamma_var.get()) if self.mat_gamma_var.get() else 25.0
            alpha = float(self.mat_alpha_var.get()) if self.mat_alpha_var.get() else 1e-5
        except ValueError:
            messagebox.showerror("Material", "Valores numéricos inválidos.")
            return
        self.material_db.add_material(_MatLib(name=name, E=E, nu=nu, gamma=gamma, alpha=alpha))
        self.cmb_mat_lib["values"] = self.material_db.list_materials()
        messagebox.showinfo("Material", f"'{name}' salvo na biblioteca.")

    def _prop_mat_add_to_model(self) -> None:
        """Adiciona material ao repositório do modelo (element_repo)."""
        try:
            name = self.mat_name_var.get().strip()
            if not name:
                messagebox.showwarning("Material", "Introduza um nome.")
                return
            E = float(self.mat_E_var.get())
            nu = float(self.mat_nu_var.get())
            G_val = E / (2 * (1 + nu)) if (1 + nu) != 0 else 0.0
            gamma = float(self.mat_gamma_var.get()) if self.mat_gamma_var.get() else 25.0
            alpha = float(self.mat_alpha_var.get()) if self.mat_alpha_var.get() else 1e-5
        except ValueError:
            messagebox.showerror("Material", "Valores numéricos inválidos.")
            return
        mat_id = f"M{len(self.element_repo.materials) + 1}"
        while mat_id in self.element_repo.materials:
            mat_id = f"M{int(mat_id[1:]) + 1}"
        self.element_repo.add_material(
            mat_id=mat_id, name=name, E=E, G=G_val, nu=nu, gamma=gamma, alpha=alpha
        )
        self._refresh_properties_views()
        messagebox.showinfo("Material", f"'{name}' adicionado ao modelo (ID: {mat_id}).")

    def _prop_sec_update_inputs(self) -> None:
        """Reconstrói os campos de dimensão de seção conforme tipo selecionado."""
        frame = self.sec_inputs_frame
        for w in frame.winfo_children():
            w.destroy()
        self.sec_input_vars = {}
        bg = self.colors["sidebar_bg"]
        tx = self.colors["text"]
        sec_type = self.sec_type_var.get()

        def make_row(key: str, label: str, default: str) -> None:
            row = tk.Frame(frame, bg=bg); row.pack(fill="x", pady=1)
            tk.Label(row, text=label, bg=bg, fg=tx, font=("Segoe UI", 9),
                     width=16, anchor="w").pack(side="left")
            var = tk.StringVar(value=default)
            var.trace_add("write", lambda *a: self._prop_sec_calculate())
            ttk.Entry(row, textvariable=var, width=10).pack(side="left")
            self.sec_input_vars[key] = var

        if sec_type == "rectangular":
            make_row("b", "Base b [m]:", "0.30")
            make_row("h", "Altura h [m]:", "0.50")
        elif sec_type == "circular":
            make_row("d", "Diâmetro d [m]:", "0.30")
        elif sec_type == "t_shape":
            make_row("bf", "Mesa bf [m]:", "0.30")
            make_row("tf", "Esp. mesa tf [m]:", "0.015")
            make_row("h", "Altura h [m]:", "0.40")
            make_row("tw", "Alma tw [m]:", "0.010")
        elif sec_type == "i_shape":
            make_row("bf", "Mesa bf [m]:", "0.20")
            make_row("tf", "Esp. mesa tf [m]:", "0.015")
            make_row("h", "Altura h [m]:", "0.40")
            make_row("tw", "Alma tw [m]:", "0.010")
        self._prop_sec_calculate()

    def _prop_sec_calculate(self) -> None:
        """Calcula A e Iz a partir das dimensões atuais."""
        try:
            dims = {k: float(v.get()) for k, v in self.sec_input_vars.items() if v.get().strip()}
            sec_type = self.sec_type_var.get()
            if sec_type == "rectangular":
                A, Iz = SectionCalculator.rectangular(dims["b"], dims["h"])
            elif sec_type == "circular":
                A, Iz = SectionCalculator.circular(dims["d"])
            elif sec_type == "t_shape":
                A, Iz, _ = SectionCalculator.t_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            elif sec_type == "i_shape":
                A, Iz = SectionCalculator.i_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            else:
                return
            self.sec_A_var.set(f"{A:.6g}")
            self.sec_Iz_var.set(f"{Iz:.6g}")
        except (ValueError, KeyError, ZeroDivisionError):
            self.sec_A_var.set("—")
            self.sec_Iz_var.set("—")

    def _prop_load_sec_from_lib(self) -> None:
        """Carrega seção selecionada da biblioteca para os campos."""
        name = self.sec_lib_var.get()
        if not name:
            return
        sec = self.section_db.get_section(name)
        if not sec:
            return
        self.sec_name_var.set(sec.name)
        self.sec_type_var.set(sec.section_type)
        self._prop_sec_update_inputs()
        dims = sec.dimensions or {}
        for key, var in self.sec_input_vars.items():
            if key in dims:
                var.set(str(dims[key]))
        self._prop_sec_calculate()

    def _prop_sec_save_to_lib(self) -> None:
        """Salva seção atual na biblioteca JSON."""
        try:
            name = self.sec_name_var.get().strip()
            if not name:
                messagebox.showwarning("Seção", "Introduza um nome.")
                return
            dims = {k: float(v.get()) for k, v in self.sec_input_vars.items() if v.get().strip()}
            sec_type = self.sec_type_var.get()
            if sec_type == "rectangular":
                A, Iz = SectionCalculator.rectangular(dims["b"], dims["h"])
            elif sec_type == "circular":
                A, Iz = SectionCalculator.circular(dims["d"])
            elif sec_type == "t_shape":
                A, Iz, _ = SectionCalculator.t_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            elif sec_type == "i_shape":
                A, Iz = SectionCalculator.i_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            else:
                return
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Seção", "Dimensões inválidas.")
            return
        sec = SectionPropertiesLib(name=name, section_type=sec_type, A=A, Iz=Iz, dimensions=dims)
        self.section_db.add_section(sec)
        self.cmb_sec_lib["values"] = self.section_db.list_sections()
        messagebox.showinfo("Seção", f"'{name}' salva na biblioteca.")

    def _prop_sec_add_to_model(self) -> None:
        """Adiciona seção ao repositório do modelo (element_repo)."""
        try:
            name = self.sec_name_var.get().strip()
            if not name:
                messagebox.showwarning("Seção", "Introduza um nome.")
                return
            dims = {k: float(v.get()) for k, v in self.sec_input_vars.items() if v.get().strip()}
            sec_type = self.sec_type_var.get()
            if sec_type == "rectangular":
                A, Iz = SectionCalculator.rectangular(dims["b"], dims["h"])
            elif sec_type == "circular":
                A, Iz = SectionCalculator.circular(dims["d"])
            elif sec_type == "t_shape":
                A, Iz, _ = SectionCalculator.t_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            elif sec_type == "i_shape":
                A, Iz = SectionCalculator.i_shape(dims["bf"], dims["tf"], dims["h"], dims["tw"])
            else:
                return
        except (ValueError, ZeroDivisionError):
            messagebox.showerror("Seção", "Dimensões inválidas.")
            return
        sec_id = f"S{len(self.element_repo.sections) + 1}"
        while sec_id in self.element_repo.sections:
            sec_id = f"S{int(sec_id[1:]) + 1}"
        self.element_repo.add_section(
            sec_id=sec_id, name=name, section_type=sec_type, A=A, Iz=Iz, dimensions=dims
        )
        self._refresh_properties_views()
        messagebox.showinfo("Seção", f"'{name}' adicionada ao modelo (ID: {sec_id}).")

    def _prop_assign(self) -> None:
        """Atribui material e/ou seção selecionados ao elemento selecionado."""
        try:
            elem_id = int(self.assign_elem_var.get())
        except ValueError:
            messagebox.showwarning("Atribuição", "Selecione um elemento válido.")
            return
        mat_str = self.assign_mat_var.get()
        sec_str = self.assign_sec_var.get()
        if mat_str and ":" in mat_str:
            mat_id = mat_str.split(":")[0].strip()
            self.element_repo.assign_material_to_elements(mat_id, [elem_id])
        if sec_str and ":" in sec_str:
            sec_id = sec_str.split(":")[0].strip()
            self.element_repo.assign_section_to_elements(sec_id, [elem_id])
        self._refresh_model_views()

    def _prop_assign_all(self) -> None:
        """Atribui material e/ou seção selecionados a TODOS os elementos."""
        all_ids = list(self.element_repo.elements.keys())
        if not all_ids:
            messagebox.showwarning("Atribuição", "Não há elementos no modelo.")
            return
        mat_str = self.assign_mat_var.get()
        sec_str = self.assign_sec_var.get()
        if mat_str and ":" in mat_str:
            mat_id = mat_str.split(":")[0].strip()
            self.element_repo.assign_material_to_elements(mat_id, all_ids)
        if sec_str and ":" in sec_str:
            sec_id = sec_str.split(":")[0].strip()
            self.element_repo.assign_section_to_elements(sec_id, all_ids)
        self._refresh_model_views()

    def _refresh_properties_views(self) -> None:
        """Atualiza as tabelas de materiais, seções e atribuições."""
        if not hasattr(self, "tree_mat_model"):
            return
        # Materiais no modelo
        for row in self.tree_mat_model.get_children():
            self.tree_mat_model.delete(row)
        for mat in self.element_repo.materials_list():
            self.tree_mat_model.insert("", "end", values=(mat.id, mat.name, f"{mat.E:.0f}"))
        # Seções no modelo
        for row in self.tree_sec_model.get_children():
            self.tree_sec_model.delete(row)
        for sec in self.element_repo.sections_list():
            self.tree_sec_model.insert("", "end", values=(sec.id, sec.name, f"{sec.A:.4g}", f"{sec.Iz:.4g}"))
        # Combos de atribuição
        mat_opts = [f"{m.id}: {m.name}" for m in self.element_repo.materials_list()]
        sec_opts = [f"{s.id}: {s.name}" for s in self.element_repo.sections_list()]
        elem_opts = [str(e.id) for e in self.element_repo.elements_list()]
        self.cmb_assign_mat["values"] = mat_opts
        self.cmb_assign_sec["values"] = sec_opts
        self.cmb_assign_elem["values"] = elem_opts
        # Tabela de atribuições por elemento
        for row in self.tree_assign.get_children():
            self.tree_assign.delete(row)
        for elem in self.element_repo.elements_list():
            mat_name = ""
            sec_name = ""
            if elem.material_id and elem.material_id in self.element_repo.materials:
                mat_name = self.element_repo.materials[elem.material_id].name
            if elem.section_id and elem.section_id in self.element_repo.sections:
                sec_name = self.element_repo.sections[elem.section_id].name
            self.tree_assign.insert("", "end", values=(
                elem.id,
                mat_name or elem.material_id or "—",
                sec_name or elem.section_id or "—",
            ))

    def _build_isolators_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nó apoio:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_iso_support_node = ttk.Combobox(row1, textvariable=self.iso_support_node_var, width=5, state="readonly")
        self.cmb_iso_support_node.pack(side="left")
        tk.Label(row1, text="k1 [kN/m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row1, textvariable=self.iso_k1_var, width=8).pack(side="left")
        tk.Label(row1, text="k2 [kN/m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(4, 4))
        ttk.Entry(row1, textvariable=self.iso_k2_var, width=8).pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="Fy [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.iso_fy_var, width=8).pack(side="left")
        ttk.Checkbutton(row2, text="FPS", variable=self.iso_fps_var).pack(side="left", padx=(8, 0))
        tk.Label(row2, text="W [kN]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row2, textvariable=self.iso_w_var, width=8).pack(side="left")
        tk.Label(row2, text="R [m]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(4, 4))
        ttk.Entry(row2, textvariable=self.iso_r_var, width=6).pack(side="left")
        row3 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3.pack(fill="x", pady=2)
        ttk.Button(row3, text="Aplicar isolador", command=self.apply_isolator, width=14).pack(side="left", padx=(0, 4))
        ttk.Button(row3, text="Remover", command=self.remove_isolator, width=10).pack(side="left")
        self.tree_isolators = ttk.Treeview(parent, columns=("node", "k1", "k2", "fy", "tipo", "w", "r"), show="headings", height=3)
        for col, txt, w in [("node", "Nó", 40), ("k1", "k1 [kN/m]", 75), ("k2", "k2 [kN/m]", 75), ("fy", "Fy [kN]", 65), ("tipo", "Tipo", 50), ("w", "W [kN]", 60), ("r", "R [m]", 55)]:
            self.tree_isolators.heading(col, text=txt)
            self.tree_isolators.column(col, width=w, anchor="center")
        self.tree_isolators.pack(fill="x", pady=(4, 0))
        self.tree_isolators.bind("<Double-1>", self._editar_isolador_selecionado)
    def _build_dynamic_section(self, parent: tk.Frame) -> None:
        tk.Label(parent, text="Ficheiro Acelerograma:", font=("Segoe UI", 9, "bold"), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(anchor="w", pady=(0, 2))
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        ttk.Entry(row1, textvariable=self.accel_file_var, width=30).pack(side="left")
        ttk.Button(row1, text="...", command=self.selecionar_acelerograma, width=3).pack(side="left", padx=(4, 0))
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="Δt [s]:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.accel_dt_var, width=8).pack(side="left")
        tk.Label(row2, text="Escala:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row2, textvariable=self.accel_scale_var, width=8).pack(side="left")
        tk.Label(parent, text="Parâmetros Newmark & Rayleigh:", font=("Segoe UI", 9, "bold"), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(anchor="w", pady=(8, 2))
        row3 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3.pack(fill="x", pady=2)
        tk.Label(row3, text="Î³:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row3, textvariable=self.newmark_gamma_var, width=6).pack(side="left")
        tk.Label(row3, text="Î²:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row3, textvariable=self.newmark_beta_var, width=6).pack(side="left")
        tk.Label(row3, text="Î±_R:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row3, textvariable=self.rayleigh_alpha_var, width=6).pack(side="left")
        tk.Label(row3, text="Î²_R:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row3, textvariable=self.rayleigh_beta_var, width=6).pack(side="left")
        row4 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row4.pack(fill="x", pady=2)
        tk.Label(row4, text="Amort. modal:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row4, textvariable=self.amortecimento_modal_var, width=8).pack(side="left")
        ec8_header = tk.Frame(parent, bg=self.colors["accent"], cursor="hand2")
        ec8_header.pack(fill="x", pady=(8, 0))
        tk.Label(ec8_header, text="📋 Gerador Sintético EC8", font=("Segoe UI", 10, "bold"), bg=self.colors["accent"], fg="#FFFFFF").pack(side="left", padx=8, pady=4)
        ttk.Button(ec8_header, text="[?]", width=3, command=self.show_ec8_help).pack(side="right", padx=4, pady=2)
        ec8_content = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        ec8_content.pack(fill="x", pady=(4, 0))
        row5 = tk.Frame(ec8_content, bg=self.colors["sidebar_bg"])
        row5.pack(fill="x", pady=2)
        tk.Label(row5, text="Cenário:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Combobox(row5, textvariable=self.ec8_scenario_var, values=["Tipo 1 (interplacas)", "Tipo 2 (intraplacas)"], state="readonly", width=18).pack(side="left")
        tk.Label(row5, text="Solo:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Combobox(row5, textvariable=self.ec8_soil_var, values=["A", "B", "C", "D", "E"], state="readonly", width=4).pack(side="left")
        row6 = tk.Frame(ec8_content, bg=self.colors["sidebar_bg"])
        row6.pack(fill="x", pady=2)
        ttk.Button(row6, text="Aplicar S,TB,TC,TD", command=self._apply_ec8_defaults, width=16).pack(side="left")
        tk.Label(row6, text="agR:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(12, 4))
        ttk.Entry(row6, textvariable=self.ec8_agr_var, width=6).pack(side="left")
        tk.Label(row6, text="S:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row6, textvariable=self.ec8_s_var, width=5).pack(side="left")
        row7 = tk.Frame(ec8_content, bg=self.colors["sidebar_bg"])
        row7.pack(fill="x", pady=2)
        tk.Label(row7, text="TB:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row7, textvariable=self.ec8_tb_var, width=5).pack(side="left")
        tk.Label(row7, text="TC:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row7, textvariable=self.ec8_tc_var, width=5).pack(side="left")
        tk.Label(row7, text="TD:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row7, textvariable=self.ec8_td_var, width=5).pack(side="left")
        tk.Label(row7, text="Dur:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row7, textvariable=self.ec8_duration_var, width=5).pack(side="left")
        row8 = tk.Frame(ec8_content, bg=self.colors["sidebar_bg"])
        row8.pack(fill="x", pady=2)
        tk.Label(row8, text="Iter:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row8, textvariable=self.ec8_match_iter_var, width=4).pack(side="left")
        tk.Label(row8, text="Ficheiro:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(8, 4))
        ttk.Entry(row8, textvariable=self.ec8_filename_var, width=18).pack(side="left")
        ttk.Button(ec8_content, text="Gerar acelerograma EC8", command=self.gerar_acelerograma_ec8).pack(anchor="w", pady=(4, 0))
    
    def _build_python_solver_section(self, parent: tk.Frame) -> None:
        """Build Python solver section with clean controls."""
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]
        
        # Input selection
        row_input = tk.Frame(parent, bg=bg)
        row_input.pack(fill="x", pady=(4, 8), padx=8)
        tk.Label(row_input, text="Arquivo:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        self.cmb_inputs = ttk.Combobox(row_input, textvariable=self.input_var, width=24, state="readonly")
        self.cmb_inputs.pack(side="left", padx=(0, 4))
        ttk.Button(row_input, text="↻", command=self._refresh_input_files, width=3).pack(side="left")
        
        # Solver buttons
        btn_frame = tk.Frame(parent, bg=bg)
        btn_frame.pack(fill="x", pady=4, padx=8)
        
        ttk.Button(btn_frame, text="💾 Gerar Input", 
                  command=self.generate_input_from_canvas, width=16).pack(side="left", padx=(0, 4))
        ttk.Button(btn_frame, text="▶ Solver Python", 
                  command=self.run_python_solver, width=16).pack(side="left", padx=(0, 4))
        
        # C++ Backend button
        btn_frame_cpp = tk.Frame(parent, bg=bg)
        btn_frame_cpp.pack(fill="x", pady=4, padx=8)
        ttk.Button(btn_frame_cpp, text="⚙️  Processar com main.cpp", 
                  command=self.processar_com_main_cpp, width=50).pack(side="left", fill="x")
        
        # Backend option
        row_backend = tk.Frame(parent, bg=bg)
        row_backend.pack(fill="x", pady=4, padx=8)
        ttk.Checkbutton(row_backend, text="Usar C++ como backend (mais preciso)", 
                       variable=self.use_cpp_backend_var).pack(anchor="w")
        
        # Log console
        tk.Label(parent, text="Console:", font=("Segoe UI", 9, "bold"), 
                bg=bg, fg=fg).pack(anchor="w", pady=(12, 4), padx=8)
        self.log_text = tk.Text(parent, wrap="word", font=("Consolas", 8), 
                               height=10, bg="#FAFAFA", fg=fg)
        self.log_text.pack(fill="x", pady=(0, 4), padx=8)
    
    def _build_diagramas_page(self, parent: tk.Frame) -> None:
        """Build diagrams page with controls for visualization."""
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]

        # === Deformações Dinâmicas (temporal viewer) ===
        self._create_section_header(parent, "📈 Deformações Dinâmicas", "")
        self._build_dyn_deformation_section(parent)

        # Separator
        tk.Frame(parent, bg="#E0E0E0", height=1).pack(fill="x", pady=8)

        # Diagram controls
        self._build_results_diagram_panel_inline(parent)
        
        # Separator
        tk.Frame(parent, bg="#E0E0E0", height=1).pack(fill="x", pady=12)
        
        # Scale controls
        self._create_section_header(parent, "⚙️ Escalas dos Diagramas", "")
        self._build_diagram_scales_section(parent)
    
    def _build_diagram_scales_section(self, parent: tk.Frame) -> None:
        """Build diagram scale controls."""
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]
        
        scale_frame = tk.Frame(parent, bg=bg)
        scale_frame.pack(fill="x", pady=4, padx=8)
        
        row1 = tk.Frame(scale_frame, bg=bg)
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Def:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.zoom_def_var, width=8).pack(side="left")
        tk.Label(row1, text="N:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(12, 4))
        ttk.Entry(row1, textvariable=self.zoom_n_var, width=8).pack(side="left")
        
        row2 = tk.Frame(scale_frame, bg=bg)
        row2.pack(fill="x", pady=2)
        tk.Label(row2, text="V:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.zoom_v_var, width=8).pack(side="left")
        tk.Label(row2, text="M:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(12, 4))
        ttk.Entry(row2, textvariable=self.zoom_m_var, width=8).pack(side="left")
        
        row3 = tk.Frame(scale_frame, bg=bg)
        row3.pack(fill="x", pady=6)
        ttk.Button(row3, text="Reset escalas", command=self.restaurar_escalas_padrao, width=15).pack(side="left")
    
    def _build_results_diagram_panel_inline(self, parent: tk.Frame) -> None:
        """Build diagram controls inline (not as separate panel)."""
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]
        
        diagram_frame = tk.Frame(parent, bg=bg)
        diagram_frame.pack(fill="x", pady=4, padx=8)
        
        # Diagram type
        row_type = tk.Frame(diagram_frame, bg=bg)
        row_type.pack(fill="x", pady=4)
        tk.Label(row_type, text="Mostrar:", font=("Segoe UI", 9, "bold"), bg=bg, fg=fg).pack(side="left", padx=(0, 8))
        for lbl, val in [("Nenhum", "Nenhum"), ("M", "M"), ("V", "V"), ("N", "N"), ("Def", "Def")]:
            ttk.Radiobutton(
                row_type, text=lbl,
                variable=self.diagram_mode_var, value=val,
                command=self._on_diagram_changed,
            ).pack(side="left", padx=2)
        
        # Analysis case
        row_case = tk.Frame(diagram_frame, bg=bg)
        row_case.pack(fill="x", pady=4)
        tk.Label(row_case, text="Análise:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        cmb_case = ttk.Combobox(
            row_case, textvariable=self.analysis_case_var,
            values=["Estático", "Sísmico"], width=12, state="readonly",
        )
        cmb_case.pack(side="left")
        cmb_case.bind("<<ComboboxSelected>>", self._on_diagram_changed)
        
        # With isolators
        row_iso = tk.Frame(diagram_frame, bg=bg)
        row_iso.pack(fill="x", pady=4)
        ttk.Checkbutton(
            row_iso, text="Com isoladores",
            variable=self.with_isolators_var,
            command=self._on_diagram_changed,
        ).pack(side="left")
        
        # Scale slider
        row_scale = tk.Frame(diagram_frame, bg=bg)
        row_scale.pack(fill="x", pady=4)
        tk.Label(row_scale, text="Escala ×:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        
        self.diagram_scale_slider = tk.Scale(
            row_scale, from_=0.01, to=1.0, resolution=0.01,
            orient="horizontal", variable=self.diagram_scale_var,
            command=lambda v: self._on_diagram_scale_changed(),
            bg=bg, fg=fg, highlightthickness=0, length=180,
            showvalue=True
        )
        self.diagram_scale_slider.pack(side="left", padx=(4, 4), fill="x", expand=True)
        ttk.Button(row_scale, text="0.1", command=lambda: self._reset_scale_to(0.1), width=4).pack(side="left")
        
        # Displacement type (for Def mode)
        self.row_disp_type = tk.Frame(diagram_frame, bg=bg)
        tk.Label(self.row_disp_type, text="Deslocamentos:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        disp_options = [
            ("Total", "total"),
            ("Horizontal (Ux)", "horizontal"),
            ("Vertical (Uy)", "vertical"),
            ("Axial", "axial"),
            ("Transversal", "transversal"),
            ("Rotação (Rz)", "rotation")
        ]
        disp_combo = ttk.Combobox(
            self.row_disp_type, textvariable=self.displacement_type_var,
            values=[opt[0] for opt in disp_options], width=18, state="readonly"
        )
        disp_combo.pack(side="left", padx=(4, 0))
        disp_combo.bind("<<ComboboxSelected>>", self._on_diagram_changed)
        
        # Info label
        self.lbl_results_info = tk.Label(
            diagram_frame, text="Aguardando análise…", font=("Segoe UI", 8),
            bg=bg, fg=self.colors["text_secondary"], anchor="w", justify="left", wraplength=280,
        )
        self.lbl_results_info.pack(anchor="w", pady=(6, 0))

    # ──────────────────────────────────────────────────────────────────────
    # DEFORMAÇÕES DINÂMICAS – sidebar section + visualizador
    # ──────────────────────────────────────────────────────────────────────

    def _build_dyn_deformation_section(self, parent: tk.Frame) -> None:
        """Build the 'Deformações Dinâmicas' file-picker section in the sidebar."""
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]

        frame = tk.Frame(parent, bg=bg)
        frame.pack(fill="x", pady=4, padx=8)

        # ── Input file ──
        row_inp = tk.Frame(frame, bg=bg)
        row_inp.pack(fill="x", pady=2)
        tk.Label(row_inp, text="Input (.txt):", font=("Segoe UI", 9), bg=bg, fg=fg,
                 width=11, anchor="w").pack(side="left")
        ttk.Entry(row_inp, textvariable=self._dyn_input_var, width=18).pack(side="left", padx=(0, 4))
        ttk.Button(row_inp, text="…", command=self._browse_dyn_input, width=3).pack(side="left")

        # ── Output file ──
        row_out = tk.Frame(frame, bg=bg)
        row_out.pack(fill="x", pady=2)
        tk.Label(row_out, text="Output (.txt):", font=("Segoe UI", 9), bg=bg, fg=fg,
                 width=11, anchor="w").pack(side="left")
        ttk.Entry(row_out, textvariable=self._dyn_output_var, width=18).pack(side="left", padx=(0, 4))
        ttk.Button(row_out, text="…", command=self._browse_dyn_output, width=3).pack(side="left")

        # ── Button ──
        ttk.Button(
            frame, text="🖥️  Visualizar Deformações",
            command=self._open_deformation_viewer,
        ).pack(anchor="w", pady=(6, 2))

    def _browse_dyn_input(self) -> None:
        """File picker for structural input file."""
        path = filedialog.askopenfilename(
            title="Selecionar arquivo de input estrutural",
            filetypes=[("Arquivos de texto", "*.txt"), ("Todos os arquivos", "*.*")],
            initialdir=str(self.input_dir),
        )
        if path:
            self._dyn_input_var.set(path)

    def _browse_dyn_output(self) -> None:
        """File picker for solver deformation output file."""
        path = filedialog.askopenfilename(
            title="Selecionar arquivo de output (deformações)",
            filetypes=[("Arquivos de texto", "*.txt"), ("Todos os arquivos", "*.*")],
        )
        if path:
            self._dyn_output_var.set(path)

    def _parse_structural_input(self, path: str):
        """
        Parse a structural input file (both legacy .txt and cpp format).
        Returns (nodes, elements, supports) where:
          nodes   : {node_id: (x, y)}
          elements: [(n1, n2), ...]
          supports: {node_id: [fix_ux, fix_uy, fix_rz]}   (1 = fixed, 0 = free)
        Returns (None, None, None) on failure.
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível ler o arquivo de input:\n{exc}")
            return None, None, None

        nodes: dict = {}
        elements: list = []
        supports: dict = {}

        # Detect format
        is_cpp = any("STRUCTRUN - Pre-processing Mode" in l for l in lines[:5])

        if is_cpp:
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                if line == "Number of nodes":
                    n_nodes = int(lines[i + 1].strip())
                    i += 3  # skip count + header line
                    for _ in range(n_nodes):
                        parts = lines[i].strip().split()
                        nid, x, y = int(parts[0]), float(parts[1]), float(parts[2])
                        nodes[nid] = (x, y)
                        i += 1
                elif line == "Number of elements":
                    n_elem = int(lines[i + 1].strip())
                    i += 3  # skip count + header line
                    for _ in range(n_elem):
                        parts = lines[i].strip().split()
                        elements.append((int(parts[1]), int(parts[2])))
                        i += 1
                elif line.startswith("Fixities"):
                    i += 1
                    while i < len(lines):
                        l = lines[i].strip()
                        if not l or not l[0].isdigit():
                            break
                        parts = l.split()
                        supports[int(parts[0])] = [int(parts[1]), int(parts[2]), int(parts[3])]
                        i += 1
                else:
                    i += 1
        else:
            # Legacy .txt format with [4] NÓS, [5] BARRAS, [7] VINCULAÇÕES sections
            section = None
            for raw_line in lines:
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                upper = raw_line.upper()
                if "[4]" in raw_line and ("NÓS" in raw_line or "NOS" in upper):
                    section = "nodes"
                    continue
                if "[5]" in raw_line and "BARRAS" in upper:
                    section = "elements"
                    continue
                if "[7]" in raw_line and ("VINCULA" in upper or "APOIOS" in upper):
                    section = "supports"
                    continue
                if line.startswith("[") and "]" in line:
                    section = None
                    continue
                # Skip header rows
                if line.upper().startswith("NO_ID") or line.upper().startswith("BARRA_ID"):
                    continue

                if section == "nodes":
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 3:
                        try:
                            nodes[int(parts[0])] = (float(parts[1]), float(parts[2]))
                        except ValueError:
                            pass
                elif section == "elements":
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 3:
                        try:
                            elements.append((int(parts[1]), int(parts[2])))
                        except ValueError:
                            pass
                elif section == "supports":
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 4:
                        try:
                            supports[int(parts[0])] = [int(parts[1]), int(parts[2]), int(parts[3])]
                        except ValueError:
                            pass

        return nodes, elements, supports

    def _parse_deformation_csv(self, path: str):
        """
        Parse solver deformation output CSV.
        Returns (times, displacements, n_gdl, node_col_map):
          times          : list of float (seconds)
          displacements  : list of list[float]  shape=[n_timesteps, n_gdl]
          n_gdl          : int
          node_col_map   : {node_id: [col_ux, col_uy, col_rz]} or None
                           (used when file is exported by node, e.g. node_displacements.txt)
        Returns (None, None, 0, None) on failure.
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                header_line = f.readline()
                data_lines = f.readlines()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível ler o arquivo de output:\n{exc}")
            return None, None, 0, None

        cols = [c.strip() for c in header_line.strip().split(",")]
        n_gdl = len(cols) - 1  # first column is Time[s]

        # Detect node-based exports like: Time[s],N1_Ux[m],N1_Uy[m],N1_Rz[rad],...
        node_col_map: dict[int, list] = {}
        dof_pos = {"Ux": 0, "Uy": 1, "Rz": 2}
        for idx, col_name in enumerate(cols[1:]):
            m = re.match(r"^N(\d+)_(Ux|Uy|Rz)\[", col_name)
            if not m:
                continue
            node_id = int(m.group(1))
            dof_name = m.group(2)
            if node_id not in node_col_map:
                node_col_map[node_id] = [None, None, None]
            node_col_map[node_id][dof_pos[dof_name]] = idx

        if not node_col_map:
            node_col_map = None

        times: list = []
        displacements: list = []
        for raw in data_lines:
            parts = raw.strip().split(",")
            if len(parts) < len(cols):
                continue
            try:
                times.append(float(parts[0]))
                displacements.append([float(parts[k + 1]) for k in range(n_gdl)])
            except ValueError:
                pass

        return times, displacements, n_gdl, node_col_map

    def _build_gdl_mapping(self, nodes: dict, supports: dict, n_gdl: int):
        """
        Build node → GDL index mapping from structural input.
        Returns node_to_gdl: {node_id: [gdl_ux | None, gdl_uy | None, gdl_rz | None]}
        """
        sorted_ids = sorted(nodes.keys())
        gdl_idx = 0
        node_to_gdl: dict = {}
        for nid in sorted_ids:
            fix = supports.get(nid, [0, 0, 0])
            dofs = []
            for dof in range(3):
                if fix[dof] == 0:
                    dofs.append(gdl_idx)
                    gdl_idx += 1
                else:
                    dofs.append(None)
            node_to_gdl[nid] = dofs
        return node_to_gdl

    def _open_deformation_viewer(self) -> None:
        """Open the dynamic deformation viewer as a modal Toplevel window."""
        input_path = self._dyn_input_var.get().strip()
        output_path = self._dyn_output_var.get().strip()

        if not input_path or not os.path.exists(input_path):
            messagebox.showerror("Erro", "Arquivo de input não encontrado.\nSelecione o arquivo de input estrutural.")
            return
        if not output_path or not os.path.exists(output_path):
            messagebox.showerror("Erro", "Arquivo de output não encontrado.\nSelecione o arquivo de deformações gerado pelo solver.")
            return

        # ── Parse files ──────────────────────────────────────────────────
        nodes, elements, supports = self._parse_structural_input(input_path)
        if nodes is None:
            return
        if not nodes:
            messagebox.showerror("Erro", "Nenhum nó encontrado no arquivo de input.")
            return

        times, displacements, n_gdl, node_col_map = self._parse_deformation_csv(output_path)
        if times is None or not times:
            messagebox.showerror("Erro", "Nenhum dado de deformação lido do arquivo de output.")
            return

        node_to_gdl = None
        if node_col_map is None:
            node_to_gdl = self._build_gdl_mapping(nodes, supports, n_gdl)

        # ── Build Toplevel ───────────────────────────────────────────────
        win = tk.Toplevel(self.root)
        win.title("Visualizador de Deformações Dinâmicas")
        win.geometry("1050x720")
        win.minsize(700, 500)
        win_bg = "#F4F4F4"
        win.configure(bg=win_bg)

        # Title bar
        tbar = tk.Frame(win, bg="#2C3E50", height=44)
        tbar.pack(fill="x")
        tbar.pack_propagate(False)
        tk.Label(tbar,
                 text="🏗️  Deformações Dinâmicas — Análise Temporal",
                 font=("Segoe UI", 11, "bold"),
                 bg="#2C3E50", fg="white").pack(side="left", padx=14, pady=10)
        file_short = os.path.basename(output_path)
        tk.Label(tbar, text=file_short,
                 font=("Segoe UI", 9), bg="#2C3E50", fg="#AAAAAA").pack(side="right", padx=14)

        # Canvas
        canvas_outer = tk.Frame(win, bg="#FFFFFF", relief="solid", bd=1)
        canvas_outer.pack(fill="both", expand=True, padx=10, pady=(8, 4))

        viz = tk.Canvas(canvas_outer, bg="#FFFFFF", highlightthickness=0)
        viz.pack(fill="both", expand=True)

        # Controls
        ctrl = tk.Frame(win, bg=win_bg)
        ctrl.pack(fill="x", padx=10, pady=(2, 10))

        # ── Time slider row ──────────────────────────────────────────────
        t_row = tk.Frame(ctrl, bg=win_bg)
        t_row.pack(fill="x", pady=(4, 2))

        lbl_t_head = tk.Label(t_row, text="Tempo:", font=("Segoe UI", 9, "bold"),
                              bg=win_bg, fg="#2C3E50", width=7, anchor="w")
        lbl_t_head.pack(side="left")

        lbl_t_val = tk.Label(t_row, text="t = 0.000 s",
                             font=("Segoe UI", 10, "bold"),
                             bg=win_bg, fg="#2C3E50", width=14, anchor="w")
        lbl_t_val.pack(side="left", padx=(0, 6))

        n_steps = len(times)
        time_slider = tk.Scale(
            t_row, from_=0, to=max(n_steps - 1, 1),
            orient="horizontal", showvalue=False,
            bg=win_bg, troughcolor="#C0C0C0",
            activebackground="#2C3E50", highlightthickness=0,
        )
        time_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Label(t_row, text=f"/ {times[-1]:.3f} s",
                 font=("Segoe UI", 9), bg=win_bg, fg="#777777").pack(side="left")

        # ── Scale slider row ─────────────────────────────────────────────
        s_row = tk.Frame(ctrl, bg=win_bg)
        s_row.pack(fill="x", pady=(2, 4))

        lbl_s_head = tk.Label(s_row, text="Escala:", font=("Segoe UI", 9, "bold"),
                              bg=win_bg, fg="#CC2222", width=7, anchor="w")
        lbl_s_head.pack(side="left")

        lbl_s_val = tk.Label(s_row, text="× 100",
                             font=("Segoe UI", 10, "bold"),
                             bg=win_bg, fg="#CC2222", width=14, anchor="w")
        lbl_s_val.pack(side="left", padx=(0, 6))

        scale_var = tk.DoubleVar(value=100.0)
        scale_slider = tk.Scale(
            s_row, from_=1, to=5000,
            orient="horizontal", variable=scale_var, showvalue=False,
            bg=win_bg, troughcolor="#FAC0C0",
            activebackground="#CC2222", highlightthickness=0,
        )
        scale_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Label(s_row, text="5000×",
                 font=("Segoe UI", 9), bg=win_bg, fg="#777777").pack(side="left")

        # ── Drawing helper ───────────────────────────────────────────────
        def _get_node_disp(t_idx: int, node_id: int):
            """Return (ux, uy, rz) for node_id at time index t_idx."""
            row = displacements[t_idx] if t_idx < len(displacements) else displacements[-1]

            # Preferred path for files already exported as nodal displacements.
            if node_col_map is not None:
                cols = node_col_map.get(node_id, [None, None, None])
                ux = row[cols[0]] if cols[0] is not None and cols[0] < len(row) else 0.0
                uy = row[cols[1]] if cols[1] is not None and cols[1] < len(row) else 0.0
                rz = row[cols[2]] if cols[2] is not None and cols[2] < len(row) else 0.0
                return ux, uy, rz

            gdls = node_to_gdl.get(node_id, [None, None, None])
            ux = row[gdls[0]] if gdls[0] is not None and gdls[0] < len(row) else 0.0
            uy = row[gdls[1]] if gdls[1] is not None and gdls[1] < len(row) else 0.0
            rz = row[gdls[2]] if gdls[2] is not None and gdls[2] < len(row) else 0.0
            return ux, uy, rz

        def _redraw(*_args):
            viz.delete("all")
            w = viz.winfo_width()
            h = viz.winfo_height()
            if w < 20 or h < 20:
                return

            t_idx = int(time_slider.get())
            scale = scale_var.get()
            t_val = times[t_idx] if t_idx < len(times) else times[-1]

            lbl_t_val.config(text=f"t = {t_val:.3f} s")
            lbl_s_val.config(text=f"× {int(scale)}")

            # Bounding box (undeformed)
            xs = [v[0] for v in nodes.values()]
            ys = [v[1] for v in nodes.values()]
            if not xs:
                return
            MARGIN = 55
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)
            span_x = x_max - x_min or 1.0
            span_y = y_max - y_min or 1.0
            fit = min((w - 2 * MARGIN) / span_x, (h - 2 * MARGIN) / span_y)

            # Offset so structure is centred
            ox = w / 2 - (x_min + x_max) / 2 * fit
            oy = h / 2 + (y_min + y_max) / 2 * fit  # Y-axis is flipped

            def to_px(mx: float, my: float):
                return mx * fit + ox, oy - my * fit

            # ── Undeformed structure (neutral, dimmed) ──────────────────
            for n1, n2 in elements:
                if n1 not in nodes or n2 not in nodes:
                    continue
                x1, y1 = to_px(*nodes[n1])
                x2, y2 = to_px(*nodes[n2])
                viz.create_line(x1, y1, x2, y2, fill="#C0C0C0", width=3, capstyle="round")

            for nid, (nx, ny) in nodes.items():
                px, py = to_px(nx, ny)
                r = 3
                viz.create_oval(px - r, py - r, px + r, py + r,
                                fill="#AAAAAA", outline="#888888", width=1)

            # Support markers (grey triangles)
            for nid, fix in supports.items():
                if nid not in nodes or sum(fix) == 0:
                    continue
                px, py = to_px(*nodes[nid])
                sz = 9
                viz.create_polygon(
                    px, py,
                    px - sz, py + sz * 1.6,
                    px + sz, py + sz * 1.6,
                    fill="#9E9E9E", outline="#666666", width=1,
                )

            # ── Deformed structure (red, thin — cubic Hermite per beam) ─
            for n1, n2 in elements:
                if n1 not in nodes or n2 not in nodes:
                    continue
                ux1, uy1, rz1 = _get_node_disp(t_idx, n1)
                ux2, uy2, rz2 = _get_node_disp(t_idx, n2)

                x1_m, y1_m = nodes[n1]
                x2_m, y2_m = nodes[n2]
                L = math.hypot(x2_m - x1_m, y2_m - y1_m)
                if L < 1e-12:
                    continue

                ca = (x2_m - x1_m) / L
                sa = (y2_m - y1_m) / L

                # Global → local transform
                u1_l = ux1 * ca + uy1 * sa
                v1_l = -ux1 * sa + uy1 * ca
                u2_l = ux2 * ca + uy2 * sa
                v2_l = -ux2 * sa + uy2 * ca

                N_PTS = 16
                coords: list = []
                for k in range(N_PTS + 1):
                    tp = k / N_PTS
                    # Hermite shape functions
                    H1 = 1 - 3 * tp * tp + 2 * tp * tp * tp
                    H2 = tp - 2 * tp * tp + tp * tp * tp
                    H3 = 3 * tp * tp - 2 * tp * tp * tp
                    H4 = -tp * tp + tp * tp * tp

                    u_l = u1_l * (1 - tp) + u2_l * tp   # linear axial
                    v_l = (H1 * v1_l + H2 * L * rz1 +
                           H3 * v2_l + H4 * L * rz2)    # Hermite bending

                    # Local displacement → global displacement
                    du = u_l * ca - v_l * sa
                    dv = u_l * sa + v_l * ca

                    # Original global position along beam
                    orig_x = x1_m + tp * (x2_m - x1_m)
                    orig_y = y1_m + tp * (y2_m - y1_m)

                    # Deformed position
                    def_x = orig_x + scale * du
                    def_y = orig_y + scale * dv

                    coords.extend(to_px(def_x, def_y))

                if len(coords) >= 4:
                    viz.create_line(*coords, fill="#CC2222", width=1,
                                   smooth=True, splinesteps=12)

            # Deformed node dots
            for nid, (nx, ny) in nodes.items():
                ux, uy, _ = _get_node_disp(t_idx, nid)
                px, py = to_px(nx + scale * ux, ny + scale * uy)
                r = 2
                viz.create_oval(px - r, py - r, px + r, py + r,
                                fill="#CC2222", outline="#AA0000", width=1)

            # Legend
            viz.create_line(16, h - 26, 46, h - 26, fill="#C0C0C0", width=3)
            viz.create_text(50, h - 26, text="Estrutura original", anchor="w",
                            font=("Segoe UI", 8), fill="#888888")
            viz.create_line(16, h - 12, 46, h - 12, fill="#CC2222", width=1)
            viz.create_text(50, h - 12, text="Deformada (ampliada)", anchor="w",
                            font=("Segoe UI", 8), fill="#CC2222")

        # Wire up events
        time_slider.configure(command=_redraw)
        scale_slider.configure(command=_redraw)
        win.bind("<Configure>", lambda e: win.after(40, _redraw))
        win.after(120, _redraw)

    # ──────────────────────────────────────────────────────────────────────

    def _build_execution_section(self, parent: tk.Frame) -> None:
        bg = self.colors["sidebar_bg"]
        fg = self.colors["text"]

        # ── Guardar estrutura ──────────────────────────────────────────────
        save_frame = tk.LabelFrame(
            parent, text="💾 Guardar estrutura",
            font=("Segoe UI", 9, "bold"), bg=bg, fg=fg,
            relief="groove", bd=1,
        )
        save_frame.pack(fill="x", pady=(0, 8))
        save_row = tk.Frame(save_frame, bg=bg)
        save_row.pack(fill="x", padx=6, pady=6)
        tk.Label(save_row, text="Nome:", font=("Segoe UI", 9), bg=bg, fg=fg).pack(side="left", padx=(0, 4))
        ttk.Entry(save_row, textvariable=self.model_file_name_var, width=20).pack(side="left", padx=(0, 4))
        ttk.Button(save_row, text="💾 Guardar", command=self._guardar_estrutura_input, width=11).pack(side="left")
        self.lbl_save_status = tk.Label(
            save_frame, text="", font=("Segoe UI", 8),
            bg=bg, fg=self.colors["text_secondary"], anchor="w",
        )
        self.lbl_save_status.pack(anchor="w", padx=6, pady=(0, 4))

        # ── CMake / Build ──────────────────────────────────────────────────
        row1 = tk.Frame(parent, bg=bg)
        row1.pack(fill="x", pady=2)
        self.btn_configure = ttk.Button(row1, text="CMake Config", command=self.configure_cmake, width=12)
        self.btn_configure.pack(side="left", padx=(0, 4))
        self.btn_build = ttk.Button(row1, text="Compilar", command=self.build_project, width=10)
        self.btn_build.pack(side="left", padx=(0, 4))
        self.btn_open_build = ttk.Button(row1, text="📂 Build", command=self.open_build_dir, width=8)
        self.btn_open_build.pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=(6, 2))
        tk.Label(row2, text="Input:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        self.cmb_inputs = ttk.Combobox(row2, textvariable=self.input_var, width=28, state="readonly")
        self.cmb_inputs.pack(side="left")
        ttk.Button(row2, text="↻", command=self._refresh_input_files, width=3).pack(side="left", padx=(4, 0))
        row3 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3.pack(fill="x", pady=2)
        self.btn_structrun = ttk.Button(row3, text="▶ StructRun", command=self.run_structrun, width=12)
        self.btn_structrun.pack(side="left", padx=(0, 4))
        self.btn_advanced = ttk.Button(row3, text="AdvancedDemo", command=lambda: self.run_exe("AdvancedDemo.exe"), width=13)
        self.btn_advanced.pack(side="left", padx=(0, 4))
        # Solver interno (Python DSM)
        row3b = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3b.pack(fill="x", pady=2)
        ttk.Button(row3b, text="💾 Gerar input (txt)", command=self.generate_input_from_canvas, width=18).pack(side="left", padx=(0, 4))
        ttk.Button(row3b, text="▶ Solver C++ (modelo)", command=self.run_cpp_from_canvas, width=20).pack(side="left", padx=(0, 4))
        ttk.Button(row3b, text="▶ Solver Python (DSM)", command=self.run_python_solver, width=20).pack(side="left", padx=(0, 4))
        row3c = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3c.pack(fill="x", pady=2)
        ttk.Checkbutton(row3c, text="Usar C++ como backend (mais preciso)", variable=self.use_cpp_backend_var).pack(anchor="w")
        
        row4 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row4.pack(fill="x", pady=2)
        self.btn_dissertation = ttk.Button(row4, text="DissertationDemo", command=lambda: self.run_exe("DissertationDemo.exe"), width=14)
        self.btn_dissertation.pack(side="left", padx=(0, 4))
        self.btn_isolator = ttk.Button(row4, text="IsolatorTest", command=lambda: self.run_exe("IsolatorTest.exe"), width=12)
        self.btn_isolator.pack(side="left")
        ttk.Checkbutton(parent, text="Manter apenas .out principal", variable=self.keep_only_out_var).pack(anchor="w", pady=(4, 0))
        tk.Label(parent, text="Log:", font=("Segoe UI", 9, "bold"), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(anchor="w", pady=(8, 2))
        self.log_text = tk.Text(parent, wrap="word", font=("Consolas", 9), height=8, bg="#FAFAFA", fg=self.colors["text"])
        self.log_text.pack(fill="x", pady=(0, 4))
        # Build (hidden) diagram results panel – revealed after a successful run
        self._build_results_diagram_panel(parent)

    def _build_element_builder_section(self, parent: tk.Frame) -> None:
        """Build Element Builder section (Geometry + Material unified interface)"""
        self.element_builder = ElementBuilder(parent, on_element_created=self._on_element_created_from_builder, colors=self.colors)
        self.element_builder.pack(fill="both", expand=True)

    def _on_element_created_from_builder(self, name: str, n1: int, n2: int, area: float, inertia: float, material_name: str) -> None:
        """Handle element creation from Element Builder"""
        # Update UI fields with selected values
        self.elem_n1_var.set(str(n1))
        self.elem_n2_var.set(str(n2))
        self.elem_area_var.set(f"{area:.6f}")
        self.elem_inertia_var.set(f"{inertia:.8f}")
        
        # Add the element
        self.add_element()
        
        # Log the creation
        self.log_text.insert("end", f"✓ Elemento criado via Construtor: {name} (N{n1}-N{n2}), A={area:.6f}, Iz={inertia:.8f}, Material: {material_name}\n")
        self.log_text.see("end")
        self.root.update_idletasks()

    def _build_actions_section(self, parent: tk.Frame) -> None:
        row1 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Nome ficheiro:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.model_file_name_var, width=24).pack(side="left")
        row2 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row2.pack(fill="x", pady=2)
        ttk.Button(row2, text="Novo modelo", command=self.reset_model, width=12).pack(side="left", padx=(0, 4))
        ttk.Button(row2, text="💾 Salvar entrada", command=self.save_model_input, width=14).pack(side="left")
        row3 = tk.Frame(parent, bg=self.colors["sidebar_bg"])
        row3.pack(fill="x", pady=(4, 2))
        tk.Label(row3, text="Nome pacote:", font=("Segoe UI", 9), bg=self.colors["sidebar_bg"], fg=self.colors["text"]).pack(side="left", padx=(0, 4))
        ttk.Entry(row3, textvariable=self.pacote_nome_var, width=18).pack(side="left")
        ttk.Button(row3, text="Salvar pacote", command=self.save_project_package, width=12).pack(side="left", padx=(8, 0))
    def _build_hidden_tabs(self) -> None:
        self.tab_model = tk.Frame(self.root)
        self.tab_run = tk.Frame(self.root)
        self.tab_io = tk.Frame(self.root)
        self.tab_files = tk.Frame(self.root)
        self.tab_results = tk.Frame(self.root)
        self._build_io_tab()
        self._build_files_tab()
        self._build_results_tab()
    def _build_model_snapshot(self) -> dict:
        """Return a full serializable snapshot of current model state."""
        # --- serialise materials ---
        mats_out = {}
        for mid, mat in self.element_repo.materials.items():
            mats_out[mid] = {
                "name": mat.name, "E": mat.E, "G": mat.G,
                "nu": mat.nu, "gamma": mat.gamma, "alpha": mat.alpha,
            }
        # --- serialise sections ---
        secs_out = {}
        for sid, sec in self.element_repo.sections.items():
            secs_out[sid] = {
                "name": sec.name, "section_type": sec.section_type,
                "A": sec.A, "Iz": sec.Iz, "dimensions": sec.dimensions or {},
            }
        return {
            "version": "2.0",
            "nodes": self.nodes,
            "elements": self.elements,
            "materials": mats_out,
            "sections": secs_out,
            "supports": {str(k): list(v) for k, v in self.supports.items()},
            "nodal_loads": {str(k): list(v) for k, v in self.nodal_loads.items()},
            "massas_nodais": {str(k): v for k, v in self.massas_nodais.items()},
            "isolators": self.isolators,
            "global_params": {
                "read_mode": self.read_mode_var.get(),
                "mod_e": self.mod_e_var.get(),
                "mod_g": self.mod_g_var.get(),
                "zoom_def": self.zoom_def_var.get(),
                "zoom_n": self.zoom_n_var.get(),
                "zoom_v": self.zoom_v_var.get(),
                "zoom_m": self.zoom_m_var.get(),
            },
        }

    def _export_model_json(self) -> None:
        """Export complete model (structure + props + loads + isolators) to JSON."""
        import json
        filepath = filedialog.asksaveasfilename(
            defaultextension=".structrun",
            filetypes=[("StructRun Model", "*.structrun"), ("JSON", "*.json"), ("All files", "*.*")],
            initialfile="modelo.structrun",
        )
        if not filepath:
            return
        model = self._build_model_snapshot()
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(model, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Exportar", f"Modelo exportado:\n{filepath}")
            self.status_label.config(text=f"Modelo exportado: {Path(filepath).name}")
        except Exception as exc:
            messagebox.showerror("Exportar", f"Erro ao exportar: {exc}")

    def _import_model_json_from_path(self, filepath: str) -> None:
        """Import model state from a specific .structrun/.json file path."""
        import json
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                model = json.load(f)
        except Exception as exc:
            messagebox.showerror("Importar", f"Erro ao ler arquivo: {exc}")
            return

        try:
            # --- Materials ---
            self.element_repo.materials.clear()
            for mid, mdata in model.get("materials", {}).items():
                self.element_repo.add_material(
                    mat_id=mid, name=mdata.get("name", mid),
                    E=mdata.get("E", 200000.0), G=mdata.get("G", 80000.0),
                    nu=mdata.get("nu", 0.2), gamma=mdata.get("gamma", 25.0),
                    alpha=mdata.get("alpha", 0.00001),
                )
            # --- Sections ---
            self.element_repo.sections.clear()
            for sid, sdata in model.get("sections", {}).items():
                self.element_repo.add_section(
                    sec_id=sid, name=sdata.get("name", sid),
                    section_type=sdata.get("section_type", "custom"),
                    A=sdata.get("A", 0.05), Iz=sdata.get("Iz", 0.0001),
                    dimensions=sdata.get("dimensions", {}),
                )
            # --- Nodes ---
            raw_nodes = model.get("nodes", [])
            self.nodes.clear()
            self.nodes.extend(raw_nodes)
            # --- Elements ---
            from data_models import Element
            self.element_repo.elements.clear()
            self.element_repo.next_id = 1
            for ed in model.get("elements", []):
                elem = Element.from_dict(ed)
                self.element_repo.elements[elem.id] = elem
                if elem.id >= self.element_repo.next_id:
                    self.element_repo.next_id = elem.id + 1
            # --- Supports ---
            self.supports.clear()
            for k, v in model.get("supports", {}).items():
                self.supports[int(k)] = tuple(v)
            # --- Nodal loads ---
            self.nodal_loads.clear()
            for k, v in model.get("nodal_loads", {}).items():
                self.nodal_loads[int(k)] = tuple(v)
            # --- Masses ---
            self.massas_nodais.clear()
            for k, v in model.get("massas_nodais", {}).items():
                self.massas_nodais[int(k)] = float(v)
            # --- Isolators ---
            self.isolators.clear()
            self.isolators.extend(model.get("isolators", []))
            # --- Global params ---
            gp = model.get("global_params", {})
            if gp.get("read_mode"):
                self.read_mode_var.set(gp["read_mode"])
            if gp.get("mod_e"):
                self.mod_e_var.set(gp["mod_e"])
            if gp.get("mod_g"):
                self.mod_g_var.set(gp["mod_g"])
            if gp.get("zoom_def"):
                self.zoom_def_var.set(gp["zoom_def"])
            if gp.get("zoom_n"):
                self.zoom_n_var.set(gp["zoom_n"])
            if gp.get("zoom_v"):
                self.zoom_v_var.set(gp["zoom_v"])
            if gp.get("zoom_m"):
                self.zoom_m_var.set(gp["zoom_m"])
            # Auto-fit after import
            self._auto_fit_done = False
            self._refresh_model_views()
            self._reset_zoom_canvas()
            self.status_label.config(text=f"Modelo importado: {Path(filepath).name}")
            messagebox.showinfo("Importar", "Modelo importado com sucesso!")
        except Exception as exc:
            messagebox.showerror("Importar", f"Erro ao aplicar modelo: {exc}")

    def _import_model_json(self) -> None:
        """Import a .structrun JSON file and restore all model state."""
        filepath = filedialog.askopenfilename(
            filetypes=[("StructRun Model", "*.structrun"), ("JSON", "*.json"), ("All files", "*.*")],
        )
        if not filepath:
            return
        self._import_model_json_from_path(filepath)

    def _abrir_estrutura_guardada(self) -> None:
        """Open a previously saved model, preferring InputStructures/<nome>.structrun."""
        name = self.model_file_name_var.get().strip() or "modelo_visual.txt"
        stem = Path(name).stem
        candidate = self.input_dir / f"{stem}.structrun"
        if candidate.exists():
            self._import_model_json_from_path(str(candidate))
            return
        filepath = filedialog.askopenfilename(
            initialdir=str(self.input_dir),
            filetypes=[("StructRun Model", "*.structrun"), ("JSON", "*.json"), ("All files", "*.*")],
        )
        if not filepath:
            return
        self._import_model_json_from_path(filepath)

    def _on_form_mousewheel(self, event) -> None:
        if hasattr(event, "delta") and event.delta != 0:
            step = -1 if event.delta > 0 else 1
        else:
            num = getattr(event, "num", 0)
            if num == 4:
                step = -1
            elif num == 5:
                step = 1
            else:
                return
        self.form_scroll_canvas.yview_scroll(step * 3, "units")

    def _bind_global_mousewheel(self) -> None:
        """Bind mousewheel globally, routing events to the proper canvas."""
        self.root.bind_all("<MouseWheel>", self._on_global_mousewheel, add="+")
        self.root.bind_all("<Button-4>", self._on_global_mousewheel, add="+")
        self.root.bind_all("<Button-5>", self._on_global_mousewheel, add="+")

    def _on_global_mousewheel(self, event) -> None:
        """Route wheel events to structural canvas or form scroll canvas."""
        try:
            widget = getattr(event, "widget", None)
            if widget is not None and hasattr(self, "canvas"):
                widget_name = str(widget)
                canvas_name = str(self.canvas)
                if widget_name == canvas_name or widget_name.startswith(canvas_name + "."):
                    self._canvas_mouse_wheel(event)
                    return
            if hasattr(self, "form_scroll_canvas") and self.form_scroll_canvas is not None:
                self._on_form_mousewheel(event)
        except Exception:
            pass
    def _build_run_tab(self) -> None:
        action_frame = ttk.LabelFrame(self.tab_run, text="Operações")
        action_frame.pack(fill="x", padx=10, pady=10)
        row1 = ttk.Frame(action_frame)
        row1.pack(fill="x", padx=8, pady=8)
        self.btn_configure = ttk.Button(row1, text="Configurar CMake", command=self.configure_cmake)
        self.btn_configure.pack(side="left", padx=(0, 8))
        self.btn_build = ttk.Button(row1, text="Compilar Projeto", command=self.build_project)
        self.btn_build.pack(side="left", padx=(0, 8))
        self.btn_open_build = ttk.Button(row1, text="Abrir pasta build", command=self.open_build_dir)
        self.btn_open_build.pack(side="left")
        row2 = ttk.Frame(action_frame)
        row2.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Label(row2, text="Arquivo de entrada para StructRun:").pack(side="left")
        self.cmb_inputs = ttk.Combobox(row2, textvariable=self.input_var, width=45, state="readonly")
        self.cmb_inputs.pack(side="left", padx=8)
        ttk.Button(row2, text="Atualizar", command=self._refresh_input_files).pack(side="left")
        run_frame = ttk.LabelFrame(self.tab_run, text="Executáveis")
        run_frame.pack(fill="x", padx=10, pady=(0, 10))
        row3 = ttk.Frame(run_frame)
        row3.pack(fill="x", padx=8, pady=8)
        self.btn_structrun = ttk.Button(row3, text="Executar StructRun", command=self.run_structrun)
        self.btn_structrun.pack(side="left", padx=(0, 8))
        self.btn_advanced = ttk.Button(
            row3, text="Executar AdvancedDemo", command=lambda: self.run_exe("AdvancedDemo.exe")
        )
        self.btn_advanced.pack(side="left", padx=(0, 8))
        self.btn_dissertation = ttk.Button(
            row3, text="Executar DissertationDemo", command=lambda: self.run_exe("DissertationDemo.exe")
        )
        self.btn_dissertation.pack(side="left", padx=(0, 8))
        self.btn_isolator = ttk.Button(
            row3, text="Executar IsolatorTest", command=lambda: self.run_exe("IsolatorTest.exe")
        )
        self.btn_isolator.pack(side="left")
        row4 = ttk.Frame(run_frame)
        row4.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Checkbutton(
            row4,
            text="Após executar StructRun, manter apenas o arquivo out principal",
            variable=self.keep_only_out_var,
        ).pack(side="left")
        log_frame = ttk.LabelFrame(self.tab_run, text="Log")
        log_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_text = tk.Text(log_frame, wrap="word", font=("Consolas", 10), height=22)
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)
    def _build_io_tab(self) -> None:
        create_frame = ttk.LabelFrame(self.tab_io, text="Criar novo arquivo de entrada")
        create_frame.pack(fill="x", padx=10, pady=10)
        row1 = ttk.Frame(create_frame)
        row1.pack(fill="x", padx=8, pady=8)
        ttk.Label(row1, text="Template:").pack(side="left")
        self.cmb_templates = ttk.Combobox(row1, textvariable=self.template_var, width=45, state="readonly")
        self.cmb_templates.pack(side="left", padx=8)
        ttk.Button(row1, text="Atualizar", command=self._refresh_input_files).pack(side="left")
        row2 = ttk.Frame(create_frame)
        row2.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Label(row2, text="Novo nome:").pack(side="left")
        ttk.Entry(row2, textvariable=self.new_input_name_var, width=48).pack(side="left", padx=8)
        ttk.Button(row2, text="Criar arquivo", command=self.create_input_file).pack(side="left")
        outputs_frame = ttk.LabelFrame(self.tab_io, text="Saídas geradas")
        outputs_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        toolbar = ttk.Frame(outputs_frame)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Atualizar lista", command=self._refresh_output_files).pack(side="left")
        ttk.Button(toolbar, text="Abrir pasta OutputStructures", command=self.open_output_dir).pack(side="left", padx=8)
        self.output_list = tk.Listbox(outputs_frame, font=("Consolas", 10))
        self.output_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.output_list.bind("<Double-Button-1>", self.open_selected_output)
    def _build_files_tab(self) -> None:
        file_ops = ttk.LabelFrame(self.tab_files, text="Exploração rápida")
        file_ops.pack(fill="x", padx=10, pady=10)
        row1 = ttk.Frame(file_ops)
        row1.pack(fill="x", padx=8, pady=8)
        ttk.Button(row1, text="Abrir InputStructures", command=self.open_input_dir).pack(side="left", padx=(0, 8))
        ttk.Button(row1, text="Abrir OutputStructures", command=self.open_output_dir).pack(side="left", padx=(0, 8))
        ttk.Button(row1, text="Abrir StructRun-master", command=self.open_project_dir).pack(side="left")
        row2 = ttk.LabelFrame(self.tab_files, text="Selecionar e abrir arquivo")
        row2.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        ttk.Button(row2, text="Escolher arquivo...", command=self.choose_and_open_file).pack(anchor="w", padx=8, pady=8)
    def _build_results_tab(self) -> None:
        top = ttk.LabelFrame(self.tab_results, text="Dashboard de resultados")
        top.pack(fill="x", padx=10, pady=10)
        ttk.Label(top, text="Ficheiro (2 colunas: x y)").grid(row=0, column=0, padx=6, pady=6, sticky="w")
        ttk.Entry(top, textvariable=self.result_file_var, width=70).grid(row=0, column=1, padx=6, pady=6, sticky="w")
        ttk.Button(top, text="Selecionar", command=self.selecionar_ficheiro_resultado).grid(row=0, column=2, padx=6)
        ttk.Button(top, text="Plotar", command=self.plotar_resultado_selecionado).grid(row=0, column=3, padx=6)
        ttk.Button(top, text="Sugerir histerese", command=self.sugerir_histerese_padrao).grid(row=0, column=4, padx=6)
        info = ttk.Label(
            self.tab_results,
            text="Sugestão: use ficheiros como hysteresis_data.dat ou séries temporais com duas colunas numéricas.",
        )
        info.pack(anchor="w", padx=12, pady=(0, 8))
    def _buttons(self) -> list[ttk.Button]:
        return [
            self.btn_configure,
            self.btn_build,
            self.btn_open_build,
            self.btn_structrun,
            self.btn_advanced,
            self.btn_dissertation,
            self.btn_isolator,
        ]
    def _set_running(self, running: bool) -> None:
        self.is_running = running
        state = "disabled" if running else "normal"
        for button in self._buttons():
            button.config(state=state)
    def _append_log(self, text: str) -> None:
        self.log_text.insert("end", text)
        self.log_text.see("end")
    def _poll_logs(self) -> None:
        while True:
            try:
                msg = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self._append_log(msg)
        self.root.after(120, self._poll_logs)
    def _run_background(self, title: str, command: list[str], cwd: Path, stdin_text: str | None = None, on_finished=None) -> None:
        if self.is_running:
            messagebox.showwarning("Operação em execução", "Aguarde a operação atual terminar.")
            return
        self._set_running(True)
        self.log_queue.put(f"\n==== {title} ====\n")
        self.log_queue.put(f"Diretório: {cwd}\n")
        self.log_queue.put("Comando: " + " ".join(command) + "\n\n")
        def worker() -> None:
            saw_zero_pivot = False
            try:
                proc = subprocess.Popen(
                    command,
                    cwd=str(cwd),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if stdin_text is not None and proc.stdin is not None:
                    proc.stdin.write(stdin_text)
                    proc.stdin.flush()
                    proc.stdin.close()
                if proc.stdout is not None:
                    for line in proc.stdout:
                        self.log_queue.put(line)
                        if "Zero pivot" in line or "ZERO PIVOT" in line:
                            saw_zero_pivot = True
                code = proc.wait()
                self.log_queue.put(f"\n[finalizado] código de saída: {code}\n")
                if on_finished is not None:
                    self.root.after(0, lambda code=code: on_finished(code))
                if saw_zero_pivot:
                    self.root.after(
                        0,
                        lambda: messagebox.showwarning(
                            "Modelo singular (Zero pivot)",
                            "O solver encontrou matriz singular (Zero pivot).\n\n"
                            "Causas comuns:\n"
                            "- nó desconectado de todos os elementos;\n"
                            "- estrutura com mecanismo (restrições insuficientes);\n"
                            "- elemento/isolador mal definido.\n\n"
                            "Verifique apoios e conectividade dos nós antes de executar.",
                        ),
                    )
            except FileNotFoundError as exc:
                self.log_queue.put(f"\n[erro] comando não encontrado: {exc}\n")
            except Exception as exc:
                self.log_queue.put(f"\n[erro] {exc}\n")
            finally:
                self.root.after(0, lambda: self._set_running(False))
                self.root.after(0, self._refresh_output_files)
        threading.Thread(target=worker, daemon=True).start()
    def _refresh_input_files(self) -> None:
        self.input_dir.mkdir(parents=True, exist_ok=True)
        files = sorted([p.name for p in self.input_dir.glob("*.txt")])
        if hasattr(self, "cmb_inputs"):
            self.cmb_inputs["values"] = files
        if hasattr(self, "cmb_templates"):
            self.cmb_templates["values"] = files
        if files and self.input_var.get() not in files:
            self.input_var.set(files[0])
        if files and hasattr(self, "template_var") and self.template_var.get() not in files:
            self.template_var.set(files[0])
    def _refresh_output_files(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        files = sorted([p.name for p in self.output_dir.glob("*") if p.is_file()])
        self.output_list.delete(0, "end")
        for file_name in files:
            self.output_list.insert("end", file_name)
    def _refresh_selectors(self) -> None:
        node_ids = [str(node["id"]) for node in self.nodes]
        elem_ids = [str(elem["id"]) for elem in self.elements]
        support_node_ids = [str(node_id) for node_id in sorted(self.supports.keys())]
        for attr in ["cmb_n1", "cmb_n2", "cmb_sup_node", "cmb_load_node", "cmb_massa_node"]:
            combo = getattr(self, attr, None)
            if combo is not None:
                combo["values"] = node_ids
        if hasattr(self, "cmb_moment_node"):
            self.cmb_moment_node["values"] = node_ids
        if hasattr(self, "cmb_linear_dist_elem"):
            self.cmb_linear_dist_elem["values"] = elem_ids
        if hasattr(self, "cmb_dist_elem"):
            self.cmb_dist_elem["values"] = elem_ids
        if hasattr(self, "cmb_rel_elem"):
            self.cmb_rel_elem["values"] = elem_ids
        if hasattr(self, "cmb_iso_support_node"):
            self.cmb_iso_support_node["values"] = support_node_ids
        if node_ids:
            if self.elem_n1_var.get() not in node_ids:
                self.elem_n1_var.set(node_ids[0])
            if self.elem_n2_var.get() not in node_ids:
                self.elem_n2_var.set(node_ids[0])
            if self.sup_node_var.get() not in node_ids:
                self.sup_node_var.set(node_ids[0])
            if self.load_node_var.get() not in node_ids:
                self.load_node_var.set(node_ids[0])
            if self.moment_node_var.get() not in node_ids:
                self.moment_node_var.set(node_ids[0])
            if self.massa_node_var.get() not in node_ids:
                self.massa_node_var.set(node_ids[0])
        else:
            self.elem_n1_var.set("")
            self.elem_n2_var.set("")
            self.sup_node_var.set("")
            self.load_node_var.set("")
            self.moment_node_var.set("")
            self.massa_node_var.set("")
        if elem_ids:
            if self.dist_elem_var.get() not in elem_ids:
                self.dist_elem_var.set(elem_ids[0])
            # Atualizar combobox de rótulas também
            if hasattr(self, "cmb_rel_elem"):
                current_rel = self.cmb_rel_elem.get()
                if current_rel not in elem_ids:
                    self.cmb_rel_elem.set(elem_ids[0] if elem_ids else "")
        else:
            self.dist_elem_var.set("")
            if hasattr(self, "cmb_rel_elem"):
                self.cmb_rel_elem.set("")
        if support_node_ids:
            if self.iso_support_node_var.get() not in support_node_ids:
                self.iso_support_node_var.set(support_node_ids[0])
        else:
            self.iso_support_node_var.set("")
    def cancelar_desenho(self) -> None:
        self.drag_elem_start_node_id = None
        self.drag_move_node_id = None
        if self.drag_preview_line_id is not None:
            self.canvas.delete(self.drag_preview_line_id)
            self.drag_preview_line_id = None
    
    def _activate_assign_material(self) -> None:
        """FASE 3: Activate selection mode to assign material to elements"""
        materials = self.element_repo.materials_list()
        if not materials:
            messagebox.showwarning("Atribuir Material", "Nenhum material cadastrado")
            return
        
        # Create simple dialog to select material
        dialog = tk.Toplevel(self.root)
        dialog.title("Selecionar Material")
        dialog.geometry("300x150")
        
        tk.Label(dialog, text="Escolha o material:", font=("Segoe UI", 10)).pack(pady=10)
        
        mat_var = tk.StringVar()
        mat_combo = ttk.Combobox(dialog, textvariable=mat_var, 
                                 values=[f"{m.id} - {m.name}" for m in materials],
                                 state="readonly", width=30)
        mat_combo.pack(pady=5)
        
        def on_select():
            selected = mat_var.get()
            if not selected:
                return
            material_id = selected.split(" - ")[0]
            self.selection_mode.activate(SelectionTarget.MATERIAL, material_id)
            self.selection_status_label.config(text=self.selection_mode.get_status_message())
            self._draw_structure()
            dialog.destroy()
        
        ttk.Button(dialog, text="OK", command=on_select, width=15).pack(pady=10)
    
    def _activate_assign_section(self) -> None:
        """FASE 3: Activate selection mode to assign section to elements"""
        sections = self.element_repo.sections_list()
        if not sections:
            messagebox.showwarning("Atribuir Seção", "Nenhuma seção cadastrada")
            return
        
        # Create simple dialog to select section
        dialog = tk.Toplevel(self.root)
        dialog.title("Selecionar Seção")
        dialog.geometry("300x150")
        
        tk.Label(dialog, text="Escolha a seção:", font=("Segoe UI", 10)).pack(pady=10)
        
        sec_var = tk.StringVar()
        sec_combo = ttk.Combobox(dialog, textvariable=sec_var,
                                 values=[f"{s.id} - {s.name}" for s in sections],
                                 state="readonly", width=30)
        sec_combo.pack(pady=5)
        
        def on_select():
            selected = sec_var.get()
            if not selected:
                return
            section_id = selected.split(" - ")[0]
            self.selection_mode.activate(SelectionTarget.SECTION, section_id)
            self.selection_status_label.config(text=self.selection_mode.get_status_message())
            self._draw_structure()
            dialog.destroy()
        
        ttk.Button(dialog, text="OK", command=on_select, width=15).pack(pady=10)
    
    def _update_selection_visual(self) -> None:
        """FASE 3: Update visual display of selected elements"""
        self.selected_elements_visual = self.selection_mode.selected_elements.copy()
        self.selection_status_label.config(text=self.selection_mode.get_status_message())
        self._draw_structure()
    
    def _on_selection_confirmed(self, target_type, target_id, selected_elements) -> None:
        """FASE 3: Process confirmed element selection and assign properties"""
        if not selected_elements:
            messagebox.showinfo("Seleção", "Nenhum elemento selecionado")
            return
        
        count = 0
        if target_type == SelectionTarget.MATERIAL:
            count = self.element_repo.assign_material_to_elements(target_id, selected_elements)
            messagebox.showinfo("Material Atribuído", f"Material '{target_id}' atribuído a {count} elemento(s)")
        elif target_type == SelectionTarget.SECTION:
            count = self.element_repo.assign_section_to_elements(target_id, selected_elements)
            messagebox.showinfo("Seção Atribuída", f"Seção '{target_id}' atribuída a {count} elemento(s)")
        
        self.selected_elements_visual.clear()
        self._refresh_model_views()
        self._draw_structure()

    # ====================================================================
    # CANVAS SELECIONAR MODE
    # ====================================================================

    def _on_modo_changed(self, _event=None) -> None:
        """Callback when drawing mode combobox changes."""
        modo = self.modo_desenho_var.get()
        if modo != "Selecionar":
            self.canvas_sel_nodes.clear()
            self.canvas_sel_elems.clear()
            self._update_canvas_context_bar()
            self._draw_structure()
        if self.selection_mode.is_active:
            self.selection_mode.deactivate()
            self.selected_elements_visual.clear()

    def _update_canvas_context_bar(self) -> None:
        """Show or hide the context bar depending on current canvas selection."""
        if not hasattr(self, "context_bar"):
            return
        for w in self.context_bar.winfo_children():
            w.destroy()
        total = len(self.canvas_sel_nodes) + len(self.canvas_sel_elems)
        if total == 0:
            self.context_bar.pack_forget()
            return
        # Show context bar after canvas toolbar
        self.context_bar.pack(fill="x", padx=8, pady=(2, 0), after=self.canvas_toolbar_frame)
        bg = "#F8F9FA"
        parts = []
        if self.canvas_sel_nodes:
            parts.append(f"{len(self.canvas_sel_nodes)} nó(s)")
        if self.canvas_sel_elems:
            parts.append(f"{len(self.canvas_sel_elems)} elem(s)")
        tk.Label(self.context_bar, text=", ".join(parts) + " selecionado(s)",
                 font=("Segoe UI", 9), bg=bg, fg="#5F6368").pack(side="left", padx=(8, 8))
        ttk.Button(self.context_bar, text="Excluir",
                   command=self._exec_delete_canvas_selection, width=8).pack(side="left", padx=(0, 8))
        if self.canvas_sel_elems:
            tk.Label(self.context_bar, text="│", fg="#CCCCCC", bg=bg,
                     font=("Segoe UI", 12)).pack(side="left", padx=4)
            tk.Label(self.context_bar, text="Seção:", font=("Segoe UI", 9), bg=bg).pack(side="left", padx=(0, 4))
            section_ids = list(self.element_repo.sections.keys())
            if not hasattr(self, "ctx_section_var"):
                self.ctx_section_var = tk.StringVar()
            self.ctx_section_var.set(section_ids[0] if section_ids else "")
            ttk.Combobox(self.context_bar, textvariable=self.ctx_section_var,
                         values=section_ids, state="readonly", width=8).pack(side="left", padx=(0, 8))
            tk.Label(self.context_bar, text="Material:", font=("Segoe UI", 9), bg=bg).pack(side="left", padx=(0, 4))
            mat_ids = list(self.element_repo.materials.keys())
            if not hasattr(self, "ctx_material_var"):
                self.ctx_material_var = tk.StringVar()
            self.ctx_material_var.set(mat_ids[0] if mat_ids else "")
            ttk.Combobox(self.context_bar, textvariable=self.ctx_material_var,
                         values=mat_ids, state="readonly", width=8).pack(side="left", padx=(0, 8))
            ttk.Button(self.context_bar, text="Aplicar",
                       command=self._apply_ctx_props, width=8).pack(side="left")

    def _exec_delete_canvas_selection(self) -> None:
        """Delete selected nodes and elements from the canvas selection."""
        if not self.canvas_sel_nodes and not self.canvas_sel_elems:
            return
        # Delete selected elements
        for eid in list(self.canvas_sel_elems):
            self.element_repo.elements.pop(eid, None)
        # Delete selected nodes only if they are no longer connected to any element
        still_connected: set[int] = set()
        for e in self.element_repo.elements.values():
            still_connected.add(e.n1)
            still_connected.add(e.n2)
        for nid in list(self.canvas_sel_nodes):
            if nid not in still_connected:
                self.nodes[:] = [n for n in self.nodes if n["id"] != nid]
                self.supports.pop(nid, None)
                self.nodal_loads.pop(nid, None)
                self.massas_nodais.pop(nid, None)
        self.canvas_sel_nodes.clear()
        self.canvas_sel_elems.clear()
        self._refresh_model_views()
        self._update_canvas_context_bar()

    def _apply_ctx_props(self) -> None:
        """Apply section and material from context bar to all selected elements."""
        sec_id = getattr(self, "ctx_section_var", None)
        mat_id = getattr(self, "ctx_material_var", None)
        count = 0
        for eid in self.canvas_sel_elems:
            if eid in self.element_repo.elements:
                if sec_id and sec_id.get():
                    self.element_repo.elements[eid].section_id = sec_id.get()
                if mat_id and mat_id.get():
                    self.element_repo.elements[eid].material_id = mat_id.get()
                count += 1
        self._refresh_model_views()
        self.status_label.config(text=f"Propriedades aplicadas a {count} elemento(s).")

    def _confirm_selection(self) -> None:
        """FASE 3: Confirm selection and apply properties"""
        if self.selection_mode.is_active:
            self.selection_mode.confirm()
    
    def _cancel_selection(self) -> None:
        """FASE 3: Cancel selection"""
        if self.selection_mode.is_active:
            self.selection_mode.cancel()
            self.selected_elements_visual.clear()
            self.selection_status_label.config(text="")
            self._draw_structure()
    

    
    def _reset_zoom_canvas(self) -> None:
        """Reset viewport to auto-fit all nodes"""
        self.zoom_canvas = 1.0
        
        # Get canvas dimensions
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        
        # If there are no nodes, reset to default view
        if not self.nodes:
            self.view_transform = {
                "cx": 0.0,
                "cy": 0.0,
                "s": 40.0 * self.zoom_canvas,
                "px_center": w / 2,
                "py_center": h / 2,
            }
            self._draw_structure()
            return
        
        # Calculate auto-fit viewport for all nodes
        xs = [n["x"] for n in self.nodes]
        ys = [n["y"] for n in self.nodes]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        dx = max(max_x - min_x, 1e-9)
        dy = max(max_y - min_y, 1e-9)
        
        # Calculate scale to fit all nodes with margin
        margin = 60
        sx = (w - 2 * margin) / dx
        sy = (h - 2 * margin) / dy
        s = min(sx, sy) * self.zoom_canvas
        
        # Center of all nodes
        cx = (min_x + max_x) / 2
        cy = (min_y + max_y) / 2
        px_center = w / 2
        py_center = h / 2
        
        # Update viewport transform
        self.view_transform = {
            "cx": cx,
            "cy": cy,
            "s": s,
            "px_center": px_center,
            "py_center": py_center,
        }
        
        self._draw_structure()
    def _apply_grid_step_fase1(self) -> None:
        """FASE 1: Apply new grid step and update CanvasGrid"""
        try:
            step = float(self.passo_grade_var.get())
            if step <= 0:
                messagebox.showwarning("Grid", "Passo da grade deve ser maior que 0")
                return
            if self.canvas_grid:
                self.canvas_grid.set_grid_step(step)
            self._draw_structure()
            self.status_label.config(text=f"✓ Grid aplicado: passo = {step}m | Snap {'ativado' if self.snap_ativo_var.get() else 'desativado'}")
        except ValueError:
            messagebox.showerror("Grid", "Valor inválido para o passo da grade")
    def _zoom_canvas_by_factor(self, factor: float) -> None:
        novo_zoom = self.zoom_canvas * factor
        novo_zoom = max(self.zoom_canvas_min, min(self.zoom_canvas_max, novo_zoom))
        if abs(novo_zoom - self.zoom_canvas) < 1e-12:
            return
        actual_factor = novo_zoom / self.zoom_canvas
        self.zoom_canvas = novo_zoom
        # Scale the stored viewport directly so _draw_structure picks it up
        self.view_transform["s"] = self.view_transform["s"] * actual_factor
        self._draw_structure()
    def _canvas_pan_start(self, event: tk.Event) -> None:
        """Start panning the canvas with middle mouse button."""
        self.pan_active = True
        self.pan_start_px = float(event.x)
        self.pan_start_py = float(event.y)
        self.canvas.config(cursor="hand2")
    
    def _canvas_pan_motion(self, event: tk.Event) -> None:
        """Pan the canvas while middle mouse button is held."""
        if not self.pan_active:
            return
        
        dx_px = float(event.x) - self.pan_start_px
        dy_px = float(event.y) - self.pan_start_py
        
        # Convert pixel movement to world coordinates
        s = self.view_transform["s"]
        if abs(s) > 1e-12:
            dx_world = -dx_px / s
            dy_world = dy_px / s
            
            self.view_transform["cx"] += dx_world
            self.view_transform["cy"] += dy_world
        
        # Update pan start position for next movement
        self.pan_start_px = float(event.x)
        self.pan_start_py = float(event.y)
        
        # Redraw structure
        self._draw_structure()
    
    def _canvas_pan_end(self, event: tk.Event) -> None:
        """End panning the canvas."""
        self.pan_active = False
        self.canvas.config(cursor="arrow")
    
    def _canvas_mouse_wheel(self, event: tk.Event) -> None:
        delta = getattr(event, "delta", 0)
        if delta > 0:
            self._zoom_canvas_by_factor(1.1)
        elif delta < 0:
            self._zoom_canvas_by_factor(1 / 1.1)
    def restaurar_escalas_padrao(self) -> None:
        self.zoom_def_var.set("1.0")
        self.zoom_n_var.set("1.0")
        self.zoom_v_var.set("1.0")
        self.zoom_m_var.set("1.0")
    def _obter_no_por_id(self, node_id: int) -> dict | None:
        return next((n for n in self.nodes if n["id"] == node_id), None)
    def _elemento_do_apoio(self, node_id: int) -> int | None:
        no_base = self._obter_no_por_id(node_id)
        if no_base is None:
            return None
        elementos_conectados = [e for e in self.elements if e["n1"] == node_id or e["n2"] == node_id]
        if not elementos_conectados:
            return None
        candidatos: list[tuple[float, int]] = []
        for e in elementos_conectados:
            outro_id = e["n2"] if e["n1"] == node_id else e["n1"]
            outro_no = self._obter_no_por_id(outro_id)
            if outro_no is None:
                continue
            dy = outro_no["y"] - no_base["y"]
            candidatos.append((dy, e["id"]))
        if not candidatos:
            return elementos_conectados[0]["id"]
        acima = [c for c in candidatos if c[0] > 0]
        if acima:
            acima.sort(key=lambda t: t[0], reverse=True)
            return acima[0][1]
        candidatos.sort(key=lambda t: abs(t[0]), reverse=True)
        return candidatos[0][1]
    def _isoladores_resolvidos(self) -> list[dict]:
        resolvidos: list[dict] = []
        for iso in self.isolators:
            node_id = iso.get("support_node")
            if node_id is None:
                continue
            element_id = self._elemento_do_apoio(node_id)
            if element_id is None:
                continue
            resolvidos.append(
                {
                    "support_node": node_id,
                    "element_id": element_id,
                    "k1": iso["k1"],
                    "k2": iso["k2"],
                    "fy": iso["fy"],
                    "fps": bool(iso.get("fps", False)),
                    "w": float(iso.get("w", 0.0)),
                    "r": float(iso.get("r", 0.0)),
                }
            )
        return resolvidos
    def _canvas_para_mundo(self, px: float, py: float) -> tuple[float, float]:
        s = self.view_transform["s"]
        if abs(s) < 1e-12:
            return 0.0, 0.0
        x = self.view_transform["cx"] + (px - self.view_transform["px_center"]) / s
        y = self.view_transform["cy"] - (py - self.view_transform["py_center"]) / s
        return x, y
    def _snap(self, valor: float) -> float:
        if not self.snap_ativo_var.get():
            return valor
        try:
            passo = float(self.passo_grade_var.get())
        except ValueError:
            passo = 0.0
        if passo <= 0:
            return valor
        return round(valor / passo) * passo
    def _no_mais_proximo(self, px: float, py: float, limite_px: float = 24.0) -> int | None:
        melhor_id = None
        melhor_dist2 = limite_px * limite_px
        for node_id, (nx, ny) in self.node_pix_map.items():
            dist2 = (px - nx) ** 2 + (py - ny) ** 2
            if dist2 <= melhor_dist2:
                melhor_dist2 = dist2
                melhor_id = node_id
        return melhor_id
    def _adicionar_no_xy(self, x: float, y: float) -> None:
        node_id = self._next_node_id()
        self.nodes.append({"id": node_id, "x": x, "y": y})
        self.node_x_var.set(self._format_num(x))
        self.node_y_var.set(self._format_num(y))
        self._refresh_model_views()
    def _adicionar_elemento_entre_nos(self, n1: int, n2: int) -> None:
        if n1 == n2:
            return
        for elem in self.elements:
            if (elem["n1"] == n1 and elem["n2"] == n2) or (elem["n1"] == n2 and elem["n2"] == n1):
                return
        # Usar valores default - propriedades serao definidas pelo material/secao
        area = 0.01
        inertia = 8.333e-6
        q = 0.0
        # FASE 2: Add element to repository with per-element properties
        self._add_element_to_repo(n1=n1, n2=n2, area=area, inertia=inertia, q=q, 
                                 material_id="M1", section_id="S1")
        self.elem_n1_var.set(str(n1))
        self.elem_n2_var.set(str(n2))
        self._refresh_model_views()
    def _canvas_mouse_motion(self, event: tk.Event) -> None:
        """FASE 1: Show snap indicator when mouse moves (visual feedback)"""
        if self.canvas_grid is None:
            return
        
        modo = self.modo_desenho_var.get()
        if modo != "Nó":
            # Only show snap indicator when in "Nó" (node creation) mode
            if self.snap_indicator_id:
                self.canvas.delete(self.snap_indicator_id)
                self.snap_indicator_id = None
            return
        
        px = float(event.x)
        py = float(event.y)
        
        try:
            # Convert canvas pixel to world coordinates
            x, y = self._canvas_para_mundo(px, py)
            
            # Apply snap
            x_snapped = self._snap(x)
            y_snapped = self._snap(y)
            
            # Convert back to canvas pixels to show where snap will happen
            px_snapped = self.view_transform["px_center"] + (x_snapped - self.view_transform["cx"]) * self.view_transform["s"]
            py_snapped = self.view_transform["py_center"] - (y_snapped - self.view_transform["cy"]) * self.view_transform["s"]
            
            # Draw snap indicator (small red square)
            if self.snap_indicator_id:
                self.canvas.delete(self.snap_indicator_id)
            
            snap_radius = 6
            self.snap_indicator_id = self.canvas.create_oval(
                px_snapped - snap_radius, py_snapped - snap_radius,
                px_snapped + snap_radius, py_snapped + snap_radius,
                fill="#ef4444", outline="#991b1b", width=2
            )
        except:
            pass
    
    def _canvas_button_press(self, event: tk.Event) -> None:
        # FASE 3: Check if selection mode is active (material/section assignment)
        if self.selection_mode.is_active:
            elem_id = self.element_selector.select_element_at(
                canvas_x=int(event.x),
                canvas_y=int(event.y),
                elements=self.elements,
                nodes={n["id"]: (n["x"], n["y"]) for n in self.nodes},
                view_transform=self.view_transform,
                canvas=self.canvas
            )
            if elem_id is not None:
                self.selection_mode.toggle_selection(elem_id)
                self._update_selection_visual()
            return

        modo = self.modo_desenho_var.get()
        px = float(event.x)
        py = float(event.y)

        if modo == "Selecionar":
            shift_held = bool(event.state & 0x0001)
            if not shift_held:
                self.canvas_sel_nodes.clear()
                self.canvas_sel_elems.clear()
            # Try node first
            node_id = self._no_mais_proximo(px, py)
            if node_id is not None:
                if node_id in self.canvas_sel_nodes:
                    self.canvas_sel_nodes.discard(node_id)
                else:
                    self.canvas_sel_nodes.add(node_id)
            else:
                # Try element
                elem_id = self.element_selector.select_element_at(
                    canvas_x=int(px), canvas_y=int(py),
                    elements=self.elements,
                    nodes={n["id"]: (n["x"], n["y"]) for n in self.nodes},
                    view_transform=self.view_transform, canvas=self.canvas
                )
                if elem_id is not None:
                    if elem_id in self.canvas_sel_elems:
                        self.canvas_sel_elems.discard(elem_id)
                    else:
                        self.canvas_sel_elems.add(elem_id)
            self._update_canvas_context_bar()
            self._draw_structure()
            return

        if modo == "Nó":
            x, y = self._canvas_para_mundo(px, py)
            x = self._snap(x)
            y = self._snap(y)
            self._adicionar_no_xy(x, y)
            return
        if modo == "Mover Nó":
            no = self._no_mais_proximo(px, py)
            if no is None:
                self.drag_move_node_id = None
                return
            self.drag_move_node_id = no
            return
        if modo == "Elemento":
            no = self._no_mais_proximo(px, py)
            if no is None:
                self.cancelar_desenho()
                return
            if self.drag_elem_start_node_id is not None and no != self.drag_elem_start_node_id:
                no_inicial = self.drag_elem_start_node_id
                self.cancelar_desenho()
                self._adicionar_elemento_entre_nos(no_inicial, no)
                return
            self.drag_elem_start_node_id = no
            p0 = self.node_pix_map.get(no)
            if p0 is not None:
                if self.drag_preview_line_id is not None:
                    self.canvas.delete(self.drag_preview_line_id)
                self.drag_preview_line_id = self.canvas.create_line(
                    p0[0], p0[1], px, py, fill="#f59e0b", width=2, dash=(6, 4)
                )
    def _canvas_drag_motion(self, event: tk.Event) -> None:
        if self.modo_desenho_var.get() == "Mover Nó" and self.drag_move_node_id is not None:
            x, y = self._canvas_para_mundo(float(event.x), float(event.y))
            x = self._snap(x)
            y = self._snap(y)
            no = self._obter_no_por_id(self.drag_move_node_id)
            if no is None:
                return
            no["x"] = x
            no["y"] = y
            self.node_x_var.set(self._format_num(x))
            self.node_y_var.set(self._format_num(y))
            self._draw_structure()
            return
        if self.drag_elem_start_node_id is None or self.drag_preview_line_id is None:
            return
        p0 = self.node_pix_map.get(self.drag_elem_start_node_id)
        if p0 is None:
            return
        self.canvas.coords(self.drag_preview_line_id, p0[0], p0[1], float(event.x), float(event.y))
    def _canvas_button_release(self, event: tk.Event) -> None:
        if self.modo_desenho_var.get() == "Mover Nó":
            if self.drag_move_node_id is not None:
                self.drag_move_node_id = None
                self._refresh_model_views()
            return
        if self.modo_desenho_var.get() != "Elemento":
            return
        if self.drag_elem_start_node_id is None:
            return
        no_final = self._no_mais_proximo(float(event.x), float(event.y))
        no_inicial = self.drag_elem_start_node_id
        self.cancelar_desenho()
        if no_final is None:
            return
        self._adicionar_elemento_entre_nos(no_inicial, no_final)
    def _desenhar_grade(self, w: float, h: float) -> None:
        try:
            passo = float(self.passo_grade_var.get())
        except ValueError:
            passo = 1.0
        if passo <= 0:
            passo = 1.0
        x_esq, y_inf = self._canvas_para_mundo(0, h)
        x_dir, y_sup = self._canvas_para_mundo(w, 0)
        xmin, xmax = sorted((x_esq, x_dir))
        ymin, ymax = sorted((y_inf, y_sup))
        kx_ini = math.floor(xmin / passo) - 1
        kx_fim = math.ceil(xmax / passo) + 1
        ky_ini = math.floor(ymin / passo) - 1
        ky_fim = math.ceil(ymax / passo) + 1
        cor_leve = "#eef2f7"
        cor_forte = "#e2e8f0"
        cor_eixo = "#cbd5e1"
        for kx in range(kx_ini, kx_fim + 1):
            xv = kx * passo
            px = self.view_transform["px_center"] + (xv - self.view_transform["cx"]) * self.view_transform["s"]
            if abs(xv) < 1e-12:
                cor = cor_eixo
            elif kx % 5 == 0:
                cor = cor_forte
            else:
                cor = cor_leve
            self.canvas.create_line(px, 0, px, h, fill=cor)
        for ky in range(ky_ini, ky_fim + 1):
            yv = ky * passo
            py = self.view_transform["py_center"] - (yv - self.view_transform["cy"]) * self.view_transform["s"]
            if abs(yv) < 1e-12:
                cor = cor_eixo
            elif ky % 5 == 0:
                cor = cor_forte
            else:
                cor = cor_leve
            self.canvas.create_line(0, py, w, py, fill=cor)
    def _editar_no_selecionado(self, _event=None) -> None:
        selected = self.tree_nodes.selection()
        if not selected:
            return
        node_id = int(self.tree_nodes.item(selected[0], "values")[0])
        no = next((n for n in self.nodes if n["id"] == node_id), None)
        if no is None:
            return
        novo_x = simpledialog.askfloat("Editar nó", f"Novo X do nó {node_id}:", initialvalue=no["x"], parent=self.root)
        if novo_x is None:
            return
        novo_y = simpledialog.askfloat("Editar nó", f"Novo Y do nó {node_id}:", initialvalue=no["y"], parent=self.root)
        if novo_y is None:
            return
        no["x"] = novo_x
        no["y"] = novo_y
        self._refresh_model_views()
    def _editar_elemento_selecionado(self, _event=None) -> None:
        selected = self.tree_elements.selection()
        if not selected:
            return
        elem_id = int(self.tree_elements.item(selected[0], "values")[0])
        elem = next((e for e in self.elements if e["id"] == elem_id), None)
        if elem is None:
            return
        area = simpledialog.askfloat("Editar elemento", f"Nova área do elemento {elem_id}:", initialvalue=elem["area"], parent=self.root)
        if area is None:
            return
        inertia = simpledialog.askfloat("Editar elemento", f"Nova inércia do elemento {elem_id}:", initialvalue=elem["inertia"], parent=self.root)
        if inertia is None:
            return
        q = simpledialog.askfloat("Editar elemento", f"Nova carga distribuída (q) do elemento {elem_id}:", initialvalue=elem["q"], parent=self.root)
        if q is None:
            return
        elem["area"] = area
        elem["inertia"] = inertia
        elem["q"] = q
        self._refresh_model_views()
    def _editar_apoio_selecionado(self, _event=None) -> None:
        selected = self.tree_supports.selection()
        if not selected:
            return
        node_id = int(self.tree_supports.item(selected[0], "values")[0])
        atual = self.supports.get(node_id, (0, 0, 0))
        ux = simpledialog.askinteger("Editar apoio", f"Nó {node_id}: Ux fixo? (0 ou 1)", initialvalue=atual[0], minvalue=0, maxvalue=1, parent=self.root)
        if ux is None:
            return
        uy = simpledialog.askinteger("Editar apoio", f"Nó {node_id}: Uy fixo? (0 ou 1)", initialvalue=atual[1], minvalue=0, maxvalue=1, parent=self.root)
        if uy is None:
            return
        rz = simpledialog.askinteger("Editar apoio", f"Nó {node_id}: Rz fixo? (0 ou 1)", initialvalue=atual[2], minvalue=0, maxvalue=1, parent=self.root)
        if rz is None:
            return
        self.supports[node_id] = (ux, uy, rz)
        self._refresh_model_views()
    def _editar_carga_selecionada(self, _event=None) -> None:
        selected = self.tree_point_loads.selection()
        if not selected:
            return
        node_id = int(self.tree_point_loads.item(selected[0], "values")[0])
        atual = self.nodal_loads.get(node_id, (0.0, 0.0, 0.0))
        fx = simpledialog.askfloat("Editar carga", f"Nó {node_id}: Fx", initialvalue=atual[0], parent=self.root)
        if fx is None:
            return
        fy = simpledialog.askfloat("Editar carga", f"Nó {node_id}: Fy", initialvalue=atual[1], parent=self.root)
        if fy is None:
            return
        mz = simpledialog.askfloat("Editar carga", f"Nó {node_id}: Mz", initialvalue=atual[2], parent=self.root)
        if mz is None:
            return
        self.nodal_loads[node_id] = (fx, fy, mz)
        self._refresh_model_views()
    def _editar_isolador_selecionado(self, _event=None) -> None:
        selected = self.tree_isolators.selection()
        if not selected:
            return
        node_id = int(self.tree_isolators.item(selected[0], "values")[0])
        iso = next((i for i in self.isolators if i["support_node"] == node_id), None)
        if iso is None:
            return
        k1 = simpledialog.askfloat("Editar isolador", f"Nó de apoio {node_id}: k1", initialvalue=iso["k1"], parent=self.root)
        if k1 is None:
            return
        k2 = simpledialog.askfloat("Editar isolador", f"Nó de apoio {node_id}: k2", initialvalue=iso["k2"], parent=self.root)
        if k2 is None:
            return
        fy = simpledialog.askfloat("Editar isolador", f"Nó de apoio {node_id}: Fy", initialvalue=iso["fy"], parent=self.root)
        if fy is None:
            return
        usa_fps = bool(iso.get("fps", False))
        resposta_fps = messagebox.askyesno("Editar isolador", "Ativar modo FPS para este isolador?", parent=self.root)
        w = iso.get("w", 0.0)
        r = iso.get("r", 0.0)
        if resposta_fps:
            w_new = simpledialog.askfloat("Editar isolador", f"Nó de apoio {node_id}: W [kN]", initialvalue=w, parent=self.root)
            if w_new is None:
                return
            r_new = simpledialog.askfloat("Editar isolador", f"Nó de apoio {node_id}: R [m]", initialvalue=r if r else 2.5, parent=self.root)
            if r_new is None:
                return
            w = w_new
            r = r_new
            usa_fps = True
        else:
            usa_fps = False
        iso["k1"] = k1
        iso["k2"] = k2
        iso["fy"] = fy
        iso["fps"] = usa_fps
        iso["w"] = float(w if usa_fps else 0.0)
        iso["r"] = float(r if usa_fps else 0.0)
        self._refresh_model_views()
    def apply_massa_nodal(self) -> None:
        try:
            node_id = int(self.massa_node_var.get())
            massa = float(self.massa_valor_var.get())
        except ValueError:
            messagebox.showerror("Massa nodal", "Nó ou massa inválidos.")
            return
        self.massas_nodais[node_id] = massa
        self._refresh_model_views()
    def clear_massa_nodal(self) -> None:
        try:
            node_id = int(self.massa_node_var.get())
        except ValueError:
            return
        self.massas_nodais.pop(node_id, None)
        self._refresh_model_views()
    def gerar_portico_automatico(self) -> None:
        if self.modo_geometria_var.get() != "Rápido":
            messagebox.showinfo("Modo de geometria", "Mude o modo para 'Rápido' para usar geração automática.")
            return
        try:
            pisos = int(self.num_pisos_var.get())
            vaos = int(self.num_vaos_var.get())
            pe = float(self.pe_direito_var.get())
            largura = float(self.largura_vao_var.get())
        except ValueError:
            messagebox.showerror("Geração automática", "Parâmetros inválidos para geração do pórtico.")
            return
        if pisos <= 0 or vaos <= 0 or pe <= 0 or largura <= 0:
            messagebox.showwarning("Geração automática", "Use valores positivos para pisos, vãos, pé-direito e largura.")
            return
        self.nodes.clear()
        self.elements.clear()
        self.supports.clear()
        self.nodal_loads.clear()
        self.massas_nodais.clear()
        self.isolators.clear()
        node_id = 1
        node_map: dict[tuple[int, int], int] = {}
        for i in range(pisos + 1):
            y = i * pe
            for j in range(vaos + 1):
                x = j * largura
                self.nodes.append({"id": node_id, "x": x, "y": y})
                node_map[(i, j)] = node_id
                node_id += 1
        elem_id = 1
        for i in range(pisos):
            for j in range(vaos + 1):
                n1 = node_map[(i, j)]
                n2 = node_map[(i + 1, j)]
                # FASE 2: Add to repository
                self._add_element_to_repo(
                    n1=n1, n2=n2,
                    area=0.01,
                    inertia=8.333e-6,
                    q=0.0,
                    material_id="M1", section_id="S1"
                )
        for i in range(1, pisos + 1):
            for j in range(vaos):
                n1 = node_map[(i, j)]
                n2 = node_map[(i, j + 1)]
                # FASE 2: Add to repository
                self._add_element_to_repo(
                    n1=n1, n2=n2,
                    area=0.01,
                    inertia=8.333e-6,
                    q=0.0,
                    material_id="M1", section_id="S1"
                )
        for j in range(vaos + 1):
            base_node = node_map[(0, j)]
            self.supports[base_node] = (1, 1, 1)
        self._refresh_model_views()
    
    def _gerar_e_exportar_portico(self) -> None:
        """Generate frame and update UI information label."""
        try:
            pisos = int(self.num_pisos_var.get())
            vaos = int(self.num_vaos_var.get())
            pe = float(self.pe_direito_var.get())
            largura = float(self.largura_vao_var.get())
        except ValueError:
            messagebox.showerror("Erro", "Parâmetros inválidos. Verifique andares, vãos, pé-direito e largura.")
            self.lbl_portico_info.config(text="❌ Erro nos parâmetros", fg="#ef4444")
            return
        
        if pisos <= 0 or vaos <= 0 or pe <= 0 or largura <= 0:
            messagebox.showwarning("Erro", "Use valores positivos para todos os parâmetros.")
            self.lbl_portico_info.config(text="❌ Valores inválidos", fg="#ef4444")
            return
        
        # Clear existing structure
        self.nodes.clear()
        self.elements.clear()
        self.supports.clear()
        self.nodal_loads.clear()
        self.massas_nodais.clear()
        self.isolators.clear()
        
        # Generate nodes
        node_id = 1
        node_map: dict[tuple[int, int], int] = {}
        for i in range(pisos + 1):
            y = i * pe
            for j in range(vaos + 1):
                x = j * largura
                self.nodes.append({"id": node_id, "x": x, "y": y})
                node_map[(i, j)] = node_id
                node_id += 1
        
        # Generate columns
        for i in range(pisos):
            for j in range(vaos + 1):
                n1 = node_map[(i, j)]
                n2 = node_map[(i + 1, j)]
                self._add_element_to_repo(
                    n1=n1, n2=n2, area=0.01, inertia=8.333e-6,
                    q=0.0, material_id="M1", section_id="S1"
                )
        
        # Generate beams
        for i in range(1, pisos + 1):
            for j in range(vaos):
                n1 = node_map[(i, j)]
                n2 = node_map[(i, j + 1)]
                self._add_element_to_repo(
                    n1=n1, n2=n2, area=0.01, inertia=8.333e-6,
                    q=0.0, material_id="M1", section_id="S1"
                )
        
        # Apply base supports
        for j in range(vaos + 1):
            base_node = node_map[(0, j)]
            self.supports[base_node] = (1, 1, 1)
        
        # Calculate total elements
        n_elems = pisos * (vaos + 1) + pisos * vaos
        
        # Update UI
        self.lbl_portico_info.config(
            text=f"✓ Pórtico gerado: {len(self.nodes)} nós, {n_elems} elementos",
            fg="#22c55e"
        )
        
        self._refresh_model_views()
    
    def _exportar_portico_para_cpp(self) -> None:
        """Export generated frame as input file for C++ backend."""
        if not self.nodes or not self.elements:
            messagebox.showwarning("Aviso", "Gere um pórtico antes de exportar.")
            self.lbl_portico_info.config(text="⚠️  Nenhum pórtico gerado", fg="#f59e0b")
            return
        
        try:
            pisos = int(self.num_pisos_var.get())
            vaos = int(self.num_vaos_var.get())
            pe = float(self.pe_direito_var.get())
            largura = float(self.largura_vao_var.get())
            E = float(self.mod_e_var.get())  # MPa
            G = float(self.mod_g_var.get())  # MPa
        except ValueError:
            messagebox.showerror("Erro", "Parâmetros inválidos para exportação.")
            return
        
        # Generate filename
        filename = f"portico_{vaos}x{pisos}_{int(largura)}m_{int(pe)}m.txt"
        
        # Prepare data
        distributed_loads = {}
        nodal_loads = {}
        
        # Add any user-defined loads
        for node_id, (fx, fy, mz) in self.nodal_loads.items():
            if fx != 0 or fy != 0 or mz != 0:
                nodal_loads[node_id] = (fx, fy, mz)
        
        try:
            # Generate input file for Mode 1 (Automatic)
            filepath = self.input_generator.generate_mode1_automatic(
                filename=filename,
                n_spans=vaos,
                n_stories=pisos,
                height_story=pe,
                width_frame=largura,
                E=E,
                G=G,
                areas=[0.01, 0.01],  # column, beam
                inertias=[8.333e-6, 8.333e-6],  # column, beam
                fixed_nodes=list(self.supports.keys()),
                distributed_loads=distributed_loads,
                nodal_loads=nodal_loads,
                zoom_factors=(float(self.zoom_def_var.get()),
                             float(self.zoom_n_var.get()),
                             float(self.zoom_v_var.get()),
                             float(self.zoom_m_var.get())),
                isolators=self._isoladores_resolvidos(),
            )
            
            self.lbl_portico_info.config(
                text=f"✓ Exportado: {filename}",
                fg="#22c55e"
            )
            
            messagebox.showinfo("Sucesso", f"Arquivo de entrada gerado:\n{filename}\n\nLocalização: InputStructures/")
        except Exception as e:
            messagebox.showerror("Erro na exportação", f"Erro ao gerar arquivo: {str(e)}")
            self.lbl_portico_info.config(text="❌ Erro na exportação", fg="#ef4444")

    def selecionar_acelerograma(self) -> None:
        file_path = filedialog.askopenfilename(initialdir=str(self.project_dir))
        if file_path:
            self.accel_file_var.set(file_path)
    def _apply_ec8_defaults(self) -> None:
        scenario = self.ec8_scenario_var.get().strip()
        soil = self.ec8_soil_var.get().strip().upper()
        defaults_t1 = {
            "A": (1.00, 0.15, 0.40, 2.00),
            "B": (1.20, 0.15, 0.50, 2.00),
            "C": (1.15, 0.20, 0.60, 2.00),
            "D": (1.35, 0.20, 0.80, 2.00),
            "E": (1.40, 0.15, 0.50, 2.00),
        }
        defaults_t2 = {
            "A": (1.00, 0.05, 0.25, 1.20),
            "B": (1.35, 0.05, 0.25, 1.20),
            "C": (1.50, 0.10, 0.25, 1.20),
            "D": (1.80, 0.10, 0.30, 1.20),
            "E": (1.60, 0.05, 0.25, 1.20),
        }
        if "Tipo 2" in scenario:
            s, tb, tc, td = defaults_t2.get(soil, defaults_t2["C"])
        else:
            s, tb, tc, td = defaults_t1.get(soil, defaults_t1["C"])
        self.ec8_s_var.set(self._format_num(s))
        self.ec8_tb_var.set(self._format_num(tb))
        self.ec8_tc_var.set(self._format_num(tc))
        self.ec8_td_var.set(self._format_num(td))
    def _ec8_spectrum(self, periods: list[float], agR: float, S: float, TB: float, TC: float, TD: float) -> list[float]:
        out: list[float] = []
        for T in periods:
            if T <= TB:
                val = agR * S * (1.0 + (T / max(TB, 1e-9)) * 1.5)
            elif T <= TC:
                val = agR * S * 2.5
            elif T <= TD:
                val = agR * S * 2.5 * (TC / max(T, 1e-9))
            else:
                val = agR * S * 2.5 * (TC * TD / max(T * T, 1e-9))
            out.append(val)
        return out
    def _sdof_psa_newmark(self, acc: list[float], dt: float, T: float, xi: float = 0.05) -> float:
        if T <= 1e-6:
            return max(abs(v) for v in acc)
        w = 2.0 * math.pi / T
        k = w * w
        c = 2.0 * xi * w
        gamma = 0.5
        beta = 0.25
        u = 0.0
        v = 0.0
        a = -acc[0] - c * v - k * u
        umax = abs(u)
        a0 = 1.0 / (beta * dt * dt)
        a1 = gamma / (beta * dt)
        a2 = 1.0 / (beta * dt)
        a3 = 1.0 / (2.0 * beta) - 1.0
        a4 = gamma / beta - 1.0
        a5 = dt * (gamma / (2.0 * beta) - 1.0)
        keff = k + a1 * c + a0
        if abs(keff) < 1e-12:
            return 0.0
        for i in range(1, len(acc)):
            p_eff = -acc[i] + (a0 * u + a2 * v + a3 * a) + c * (a1 * u + a4 * v + a5 * a)
            u_new = p_eff / keff
            a_new = a0 * (u_new - u) - a2 * v - a3 * a
            v_new = v + dt * ((1.0 - gamma) * a + gamma * a_new)
            u, v, a = u_new, v_new, a_new
            if abs(u) > umax:
                umax = abs(u)
        return w * w * umax
    def _response_spectrum(self, acc: list[float], dt: float, periods: list[float], xi: float = 0.05) -> list[float]:
        return [self._sdof_psa_newmark(acc, dt, T, xi) for T in periods]
    def gerar_acelerograma_ec8(self) -> None:
        try:
            agR = float(self.ec8_agr_var.get())
            S = float(self.ec8_s_var.get())
            TB = float(self.ec8_tb_var.get())
            TC = float(self.ec8_tc_var.get())
            TD = float(self.ec8_td_var.get())
            dt = float(self.accel_dt_var.get())
            duration = float(self.ec8_duration_var.get())
            n_iter = int(self.ec8_match_iter_var.get())
        except ValueError:
            messagebox.showerror("EC8", "Parâmetros inválidos no gerador EC8.")
            return
        if dt <= 0 or duration <= 0 or agR <= 0 or S <= 0:
            messagebox.showwarning("EC8", "Verifique a_gR, S, Δt e duração (devem ser positivos).")
            return
        n = max(2, int(duration / dt) + 1)
        t = [i * dt for i in range(n)]
        scenario = self.ec8_scenario_var.get().strip()
        rng = random.Random(42)
        if "Tipo 2" in scenario:
            fmin, fmax = 0.8, 12.0
            tr, td_env = 1.2, 7.0
        else:
            fmin, fmax = 0.2, 6.0
            tr, td_env = 3.5, 16.0
        env = [(1.0 - math.exp(-tt / max(tr, 1e-6))) * math.exp(-tt / max(td_env, 1e-6)) for tt in t]
        phases = [rng.uniform(0.0, 2.0 * math.pi) for _ in range(220)]
        freqs = [rng.uniform(fmin, fmax) for _ in range(220)]
        acc = [0.0] * n
        for freq, ph in zip(freqs, phases):
            amp = 1.0 / math.sqrt(max(freq, 1e-6))
            w = 2.0 * math.pi * freq
            for i, tt in enumerate(t):
                acc[i] += amp * math.sin(w * tt + ph)
        for i in range(n):
            acc[i] *= env[i]
        mean_acc = sum(acc) / len(acc)
        acc = [v - mean_acc for v in acc]
        peak = max(abs(v) for v in acc)
        if peak > 1e-12:
            scale0 = agR / peak
            acc = [v * scale0 for v in acc]
        periods = [0.02 + i * (3.0 - 0.02) / 59.0 for i in range(60)]
        target = self._ec8_spectrum(periods, agR, S, TB, TC, TD)
        corr_phases = [rng.uniform(0.0, 2.0 * math.pi) for _ in periods]
        for _ in range(max(1, n_iter)):
            cur = self._response_spectrum(acc, dt, periods, xi=0.05)
            for k, T in enumerate(periods):
                c = max(cur[k], 1e-6)
                ratio = target[k] / c
                ratio = max(0.6, min(1.7, ratio))
                gain = 0.10 * (ratio - 1.0)
                freq = 1.0 / max(T, 1e-6)
                w = 2.0 * math.pi * freq
                ph = corr_phases[k]
                for i, tt in enumerate(t):
                    acc[i] += gain * agR * env[i] * math.sin(w * tt + ph)
            peak_i = max(abs(v) for v in acc)
            if peak_i > 1e-12:
                acc = [v * (agR / peak_i) for v in acc]
        cur = self._response_spectrum(acc, dt, periods, xi=0.05)
        max_err = 0.0
        for a, b in zip(cur, target):
            if b > 1e-8:
                max_err = max(max_err, abs(a - b) / b)
        fname = self.ec8_filename_var.get().strip() or "accel_ec8.txt"
        if not fname.lower().endswith(".txt"):
            fname += ".txt"
        self.input_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.input_dir / fname
        lines = ["# t[s] ag[m/s2]  (sintético EC8)"]
        for tt, aa in zip(t, acc):
            lines.append(f"{tt:.4f} {aa:.6f}")
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.accel_file_var.set(str(out_path))
        self._refresh_input_files()
        messagebox.showinfo(
            "EC8",
            f"Acelerograma gerado: {out_path.name}\n"
            f"Pontos: {len(t)}  |  Δt={dt:.4f}s  |  a_gR={agR:.3f} m/s²\n"
            f"Erro espectral máx. (aprox.): {100.0*max_err:.1f}%",
        )
    def show_ec8_help(self) -> None:
        help_win = tk.Toplevel(self.root)
        help_win.title("Ajuda â€” Geração de Acelerograma EC8")
        help_win.geometry("900x700")
        wrap = ttk.Frame(help_win)
        wrap.pack(fill="both", expand=True, padx=10, pady=10)
        txt = tk.Text(wrap, wrap="word", font=("Segoe UI", 10), bg="#fcfaf5", fg="#2f2f2f", padx=14, pady=10)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=scroll.set)
        txt.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        txt.tag_configure("title", font=("Segoe UI", 14, "bold"), foreground="#6f4e37", spacing3=8)
        txt.tag_configure("subtitle", font=("Segoe UI", 11, "bold"), foreground="#7a5a4a", spacing1=8, spacing3=4)
        txt.tag_configure("body", font=("Segoe UI", 10), foreground="#2f2f2f", lmargin1=4, lmargin2=4, spacing3=2)
        txt.tag_configure("bullet", font=("Segoe UI", 10), foreground="#2f2f2f", lmargin1=18, lmargin2=28, spacing3=2)
        txt.tag_configure("note", font=("Segoe UI", 10, "italic"), foreground="#5f6368", lmargin1=10, lmargin2=10, spacing1=8)
        txt.tag_configure("math", font=("Consolas", 10), foreground="#3b3b3b")
        txt.insert("end", "💡 Guia de Preenchimento: Geração de Acelerograma Artificial\n", "title")
        txt.insert(
            "end",
            "Para realizar a análise dinâmica da estrutura, o software gera um acelerograma artificial sintético "
            "com base no Espectro de Resposta Elástica do Eurocódigo 8.\n"
            "Preencha os campos abaixo conforme o local de estudo (ex.: Lisboa).\n",
            "body",
        )
        txt.insert("end", "\n1) Cenário da Ação Sísmica (Tipo de Sismo)\n", "subtitle")
        txt.insert("end", "• Sismo Tipo 1 (Interplacas): distante, longa duração, rico em baixas frequências (ref. 1755).\n", "bullet")
        txt.insert("end", "• Sismo Tipo 2 (Intraplacas): próximo, curta duração, rico em altas frequências (ref. 1909).\n", "bullet")
        txt.insert("end", "\n2) Aceleração Máxima de Referência do Solo\n", "subtitle")
        txt.insert("end", "• Variável: ", "bullet")
        txt.insert("end", "$a_{gR}$ [m/s²]\n", "math")
        txt.insert("end", "• Definição: pico esperado para a zona sísmica (tipicamente 475 anos de retorno).\n", "bullet")
        txt.insert("end", "\n3) Tipo de Solo de Fundação\n", "subtitle")
        txt.insert("end", "• Tipos A, B, C, D, E.\n", "bullet")
        txt.insert("end", "• O solo define os parâmetros ", "bullet")
        txt.insert("end", "$S$, $T_B$, $T_C$, $T_D$\n", "math")
        txt.insert("end", "• Solos brandos (C/D/E) podem amplificar períodos longos (efeito de sítio).\n", "bullet")
        txt.insert("end", "\n4) Taxa de Amortecimento Viscoso\n", "subtitle")
        txt.insert("end", "• Variável: ", "bullet")
        txt.insert("end", "$\u03be$\n", "math")
        txt.insert("end", "• Valor elástico padrão: 5% (logo ", "bullet")
        txt.insert("end", "$\u03b7 = 1$", "math")
        txt.insert("end", ").\n", "bullet")
        txt.insert("end", "\n5) Passo de Tempo\n", "subtitle")
        txt.insert("end", "• Variável: ", "bullet")
        txt.insert("end", "$\u0394t$ [s]\n", "math")
        txt.insert("end", "• Sugestão: 0.01 s a 0.005 s para melhor captura das frequências relevantes.\n", "bullet")
        txt.insert("end", "\nEquação de Saída\n", "subtitle")
        txt.insert("end", "• Série temporal: ", "bullet")
        txt.insert("end", "$\u00fc_g(t)$\n", "math")
        txt.insert("end", "• Formato do ficheiro: 2 colunas → Tempo [s] | Aceleração [m/s²].\n", "bullet")
        txt.insert(
            "end",
            "\nNota importante: confirme no Anexo Nacional Português os valores finais de "
            "$S$, $T_B$, $T_C$, $T_D$ e $a_{gR}$ para o seu caso.",
            "note",
        )
        txt.config(state="disabled")
    def _build_geometry_txt(self) -> str:
        lines = ["# geometry.txt", "# id x y"]
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            lines.append(f"{n['id']} {self._format_num(n['x'])} {self._format_num(n['y'])}")
        lines.append("# connectividade: elem node_i node_j")
        for e in sorted(self.elements, key=lambda x: x["id"]):
            lines.append(f"{e['id']} {e['n1']} {e['n2']}")
        return "\n".join(lines) + "\n"
    def _build_props_txt(self) -> str:
        lines = ["# props.txt"]
        lines.append(f"E {self.mod_e_var.get().strip() or '0.0'}")
        lines.append(f"G {self.mod_g_var.get().strip() or '0.0'}")
        lines.append(f"newmark_gamma {self.newmark_gamma_var.get().strip() or '0.5'}")
        lines.append(f"newmark_beta {self.newmark_beta_var.get().strip() or '0.25'}")
        lines.append(f"rayleigh_alpha {self.rayleigh_alpha_var.get().strip() or '0.0'}")
        lines.append(f"rayleigh_beta {self.rayleigh_beta_var.get().strip() or '0.0'}")
        lines.append(f"amortecimento_modal {self.amortecimento_modal_var.get().strip() or '0.05'}")
        lines.append("# elementos: id area inercia qdist")
        for e in sorted(self.elements, key=lambda x: x["id"]):
            lines.append(
                f"{e['id']} {self._format_num(e['area'])} {self._format_num(e['inertia'])} {self._format_num(e['q'])}"
            )
        lines.append("# massas nodais: node massa")
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            lines.append(f"{n['id']} {self._format_num(self.massas_nodais.get(n['id'], 0.0))}")
        lines.append("# isoladores: support_node k1 k2 fy [FPS W R]")
        for iso in sorted(self.isolators, key=lambda x: x["support_node"]):
            base = f"{iso['support_node']} {self._format_num(iso['k1'])} {self._format_num(iso['k2'])} {self._format_num(iso['fy'])}"
            if iso.get("fps", False):
                base += f" FPS {self._format_num(float(iso.get('w', 0.0)))} {self._format_num(float(iso.get('r', 0.0)))}"
            lines.append(base)
        return "\n".join(lines) + "\n"
    def _build_accel_txt(self) -> str:
        source = self.accel_file_var.get().strip()
        dt = self.accel_dt_var.get().strip() or "0.01"
        scale_text = self.accel_scale_var.get().strip() or "1.0"
        try:
            scale = float(scale_text)
        except ValueError:
            scale = 1.0
        lines = ["# accel.txt", f"# dt {dt}", f"# scale {self._format_num(scale)}"]
        if not source or not Path(source).exists():
            lines.append("0.0 0.0")
            return "\n".join(lines) + "\n"
        for raw in Path(source).read_text(encoding="utf-8", errors="replace").splitlines():
            txt = raw.strip()
            if not txt or txt.startswith("#"):
                continue
            parts = txt.replace(",", " ").split()
            if len(parts) == 1:
                try:
                    ag = float(parts[0]) * scale
                    lines.append(self._format_num(ag))
                except ValueError:
                    continue
            elif len(parts) >= 2:
                try:
                    t = float(parts[0])
                    ag = float(parts[1]) * scale
                    lines.append(f"{self._format_num(t)} {self._format_num(ag)}")
                except ValueError:
                    continue
        if len(lines) <= 3:
            lines.append("0.0 0.0")
        return "\n".join(lines) + "\n"
    def save_project_package(self) -> None:
        if not self.nodes or not self.elements:
            messagebox.showwarning("Salvar pacote", "Modelo incompleto: adicione nós e elementos.")
            return
        base = self.pacote_nome_var.get().strip() or "projeto_estrutural"
        safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in base)
        self.input_dir.mkdir(parents=True, exist_ok=True)
        geom = self.input_dir / f"{safe}_geometry.txt"
        props = self.input_dir / f"{safe}_props.txt"
        accel = self.input_dir / f"{safe}_accel.txt"
        geom.write_text(self._build_geometry_txt(), encoding="utf-8")
        props.write_text(self._build_props_txt(), encoding="utf-8")
        accel.write_text(self._build_accel_txt(), encoding="utf-8")
        self._refresh_input_files()
        messagebox.showinfo(
            "Salvar pacote",
            f"Pacote salvo em InputStructures:\n- {geom.name}\n- {props.name}\n- {accel.name}",
        )
    def selecionar_ficheiro_resultado(self) -> None:
        file_path = filedialog.askopenfilename(initialdir=str(self.output_dir))
        if file_path:
            self.result_file_var.set(file_path)
    def sugerir_histerese_padrao(self) -> None:
        candidate = self.output_dir / "hysteresis_data.dat"
        if candidate.exists():
            self.result_file_var.set(str(candidate))
        else:
            messagebox.showinfo("Resultados", "hysteresis_data.dat não encontrado em OutputStructures.")
    def plotar_resultado_selecionado(self) -> None:
        file_path = self.result_file_var.get().strip()
        if not file_path:
            messagebox.showwarning("Resultados", "Selecione um ficheiro para plotar.")
            return
        path = Path(file_path)
        if not path.exists():
            messagebox.showwarning("Resultados", "Ficheiro selecionado não existe.")
            return
        self._plot_xy_file(path)
    def _plot_xy_file(self, path: Path) -> None:
        if self._try_plot_structural_overlay(path):
            return
        content = path.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()
        num_pattern = r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"
        series: list[list[tuple[float, float]]] = []
        # 1) Formato clássico: linhas com pelo menos 2 números (usa os 2 primeiros)
        pts_xy: list[tuple[float, float]] = []
        for raw in lines:
            txt = raw.strip()
            if not txt or txt.startswith("#"):
                continue
            nums = re.findall(num_pattern, txt)
            if len(nums) >= 2:
                try:
                    pts_xy.append((float(nums[0]), float(nums[1])))
                except ValueError:
                    continue
        if len(pts_xy) >= 2:
            series.append(pts_xy)
        # 2) Formato pythonOut: nomeX = [..] / nomeY = [..]
        if not series:
            x_arrays: dict[str, list[float]] = {}
            y_arrays: dict[str, list[float]] = {}
            for raw in lines:
                txt = raw.strip()
                if "=" not in txt or "[" not in txt or "]" not in txt:
                    continue
                left, right = txt.split("=", 1)
                var = left.strip()
                vals_str = right[right.find("[") + 1 : right.rfind("]")]
                nums = re.findall(num_pattern, vals_str)
                if not nums:
                    continue
                try:
                    vals = [float(v) for v in nums]
                except ValueError:
                    continue
                var_low = var.lower()
                if var_low.endswith("x"):
                    x_arrays[var[:-1].strip().lower()] = vals
                elif var_low.endswith("y"):
                    y_arrays[var[:-1].strip().lower()] = vals
            for base, xs in x_arrays.items():
                ys = y_arrays.get(base)
                if ys is None:
                    continue
                n = min(len(xs), len(ys))
                if n >= 2:
                    series.append([(xs[i], ys[i]) for i in range(n)])
        # 3) Fallback: 1 coluna numérica (usa índice como eixo X)
        if not series:
            y_vals: list[float] = []
            for raw in lines:
                txt = raw.strip()
                if not txt or txt.startswith("#"):
                    continue
                nums = re.findall(num_pattern, txt)
                if len(nums) == 1:
                    try:
                        y_vals.append(float(nums[0]))
                    except ValueError:
                        continue
            if len(y_vals) >= 2:
                series.append([(float(i), y) for i, y in enumerate(y_vals)])
        if not series:
            messagebox.showwarning(
                "Resultados",
                "Ficheiro não tem dados suficientes para plot (XY, listas x/y, ou série 1 coluna).",
            )
            return
        win = tk.Toplevel(self.root)
        win.title(f"Gráfico - {path.name}")
        win.geometry("860x560")
        canvas = tk.Canvas(win, bg="#ffffff")
        canvas.pack(fill="both", expand=True)
        def redraw(_event=None):
            canvas.delete("all")
            w = max(canvas.winfo_width(), 200)
            h = max(canvas.winfo_height(), 200)
            margin = 55
            all_pts = [p for s in series for p in s]
            xmin = min(p[0] for p in all_pts)
            xmax = max(p[0] for p in all_pts)
            ymin = min(p[1] for p in all_pts)
            ymax = max(p[1] for p in all_pts)
            dx = max(xmax - xmin, 1e-9)
            dy = max(ymax - ymin, 1e-9)
            canvas.create_rectangle(margin, margin, w - margin, h - margin, outline="#cbd5e1")
            colors = ["#1d4ed8", "#dc2626", "#059669", "#7c3aed", "#ea580c", "#0891b2", "#9333ea"]
            for idx, pts in enumerate(series):
                mapped: list[tuple[float, float]] = []
                for x, y in pts:
                    px = margin + (x - xmin) / dx * (w - 2 * margin)
                    py = h - margin - (y - ymin) / dy * (h - 2 * margin)
                    mapped.append((px, py))
                cor = colors[idx % len(colors)]
                for i in range(1, len(mapped)):
                    canvas.create_line(mapped[i - 1][0], mapped[i - 1][1], mapped[i][0], mapped[i][1], fill=cor, width=2)
            canvas.create_text(
                margin,
                18,
                anchor="w",
                text=f"{path.name} ({sum(len(s) for s in series)} pontos, {len(series)} série(s))",
                fill="#334155",
                font=("Segoe UI", 10, "bold"),
            )
            canvas.create_text(margin, h - 22, anchor="w", text=f"xmin={self._format_num(xmin)}  xmax={self._format_num(xmax)}", fill="#475569")
            canvas.create_text(w - margin, h - 22, anchor="e", text=f"ymin={self._format_num(ymin)}  ymax={self._format_num(ymax)}", fill="#475569")
        canvas.bind("<Configure>", redraw)
        redraw()
    def _try_plot_structural_overlay(self, path: Path) -> bool:
        name = path.name
        low = name.lower()
        prefixes = [
            "pythonoutdeformation",
            "latexmpoutmoment",
            "latexmpoutshear",
            "latexmpoutnormal",
            "out",
        ]
        for pref in prefixes:
            if low.startswith(pref):
                suffix = name[len(pref) :]
                return self._plot_structural_overlay(suffix)
        return False
    def _plot_structural_overlay(self, suffix: str) -> bool:
        deform_path = self.output_dir / f"pythonOutDeformation{suffix}"
        out_path = self.output_dir / f"out{suffix}"
        if not out_path.exists():
            return False
        model = self._parse_out_model(out_path)
        deform_series = self._parse_python_deformation_series(deform_path) if deform_path.exists() else []
        if not model:
            return False
        mom_path = self.output_dir / f"latexMPOutMoment{suffix}"
        she_path = self.output_dir / f"latexMPOutShear{suffix}"
        nor_path = self.output_dir / f"latexMPOutNormal{suffix}"
        mom_series = self._parse_latex_mp_series(mom_path) if mom_path.exists() else []
        she_series = self._parse_latex_mp_series(she_path) if she_path.exists() else []
        nor_series = self._parse_latex_mp_series(nor_path) if nor_path.exists() else []
        if not deform_series and not mom_series and not she_series and not nor_series:
            return False
        win = tk.Toplevel(self.root)
        win.title(f"Visual estrutural - {suffix}")
        win.geometry("1120x700")
        container = ttk.Frame(win)
        container.pack(fill="both", expand=True)
        canvas = tk.Canvas(container, bg="#ffffff")
        canvas.pack(side="left", fill="both", expand=True)
        controls = ttk.Frame(container, width=260)
        controls.pack(side="right", fill="y", padx=8, pady=8)
        ttk.Label(controls, text="Visual tipo Ftool", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        ttk.Label(controls, text="Estrutura original + sobreposição de diagramas").pack(anchor="w", pady=(0, 10))
        show_def = tk.BooleanVar(value=bool(deform_series))
        show_mom = tk.BooleanVar(value=True)
        show_she = tk.BooleanVar(value=False)
        show_nor = tk.BooleanVar(value=False)
        scale_def = tk.DoubleVar(value=1.0)
        scale_mom = tk.DoubleVar(value=1.0)
        scale_she = tk.DoubleVar(value=1.0)
        scale_nor = tk.DoubleVar(value=1.0)
        show_max = tk.BooleanVar(value=True)
        info_text = tk.StringVar(value="Clique num nó/elemento da estrutura original para ver valores.")
        compare_var = tk.BooleanVar(value=False)
        compare_name_var = tk.StringVar(value="(não selecionado)")
        compare_data: dict[str, list[list[tuple[float, float]]]] = {
            "def": [],
            "mom": [],
            "she": [],
            "nor": [],
        }
        nodes: dict[int, tuple[float, float]] = model["nodes"]
        elements: list[tuple[int, int, int]] = model["elements"]
        def_node_vals = self._node_displacements_from_series(deform_series, elements, nodes) if deform_series else {}
        def_max_vals = self._element_max_offset(deform_series, elements, nodes) if deform_series else {}
        mom_max_vals = self._element_max_offset(mom_series, elements, nodes) if mom_series else {}
        she_max_vals = self._element_max_offset(she_series, elements, nodes) if she_series else {}
        nor_max_vals = self._element_max_offset(nor_series, elements, nodes) if nor_series else {}
        pick_state: dict[str, int | None] = {"node": None, "elem": None}
        screen_nodes: dict[int, tuple[float, float]] = {}
        screen_elements: list[tuple[int, int, int, tuple[float, float], tuple[float, float]]] = []
        ttk.Checkbutton(controls, text="Mostrar deformada", variable=show_def).pack(anchor="w")
        ttk.Checkbutton(controls, text="Mostrar momento", variable=show_mom).pack(anchor="w")
        ttk.Checkbutton(controls, text="Mostrar cortante", variable=show_she).pack(anchor="w")
        ttk.Checkbutton(controls, text="Mostrar normal", variable=show_nor).pack(anchor="w")
        ttk.Checkbutton(controls, text="Mostrar máximos por elemento", variable=show_max).pack(anchor="w")
        ttk.Separator(controls, orient="horizontal").pack(fill="x", pady=8)
        ttk.Checkbutton(controls, text="Comparar com caso sem isoladores", variable=compare_var).pack(anchor="w")
        def _select_compare_case() -> None:
            file_path = filedialog.askopenfilename(
                title="Selecionar pythonOutDeformation do caso sem isoladores",
                initialdir=str(self.output_dir),
                filetypes=[("Deformação", "pythonOutDeformation*"), ("Todos", "*")],
            )
            if not file_path:
                return
            selected = Path(file_path)
            if not selected.name.startswith("pythonOutDeformation"):
                messagebox.showwarning("Comparação", "Selecione um ficheiro pythonOutDeformation válido.")
                return
            suf_cmp = selected.name[len("pythonOutDeformation") :]
            def_p = self.output_dir / f"pythonOutDeformation{suf_cmp}"
            mom_p = self.output_dir / f"latexMPOutMoment{suf_cmp}"
            she_p = self.output_dir / f"latexMPOutShear{suf_cmp}"
            nor_p = self.output_dir / f"latexMPOutNormal{suf_cmp}"
            compare_data["def"] = self._parse_python_deformation_series(def_p) if def_p.exists() else []
            compare_data["mom"] = self._parse_latex_mp_series(mom_p) if mom_p.exists() else []
            compare_data["she"] = self._parse_latex_mp_series(she_p) if she_p.exists() else []
            compare_data["nor"] = self._parse_latex_mp_series(nor_p) if nor_p.exists() else []
            compare_name_var.set(selected.name)
            compare_var.set(True)
            redraw()
        ttk.Button(controls, text="Selecionar caso base", command=_select_compare_case).pack(anchor="w", pady=(4, 0))
        ttk.Label(controls, textvariable=compare_name_var, wraplength=245, justify="left").pack(anchor="w", pady=(2, 0))
        ttk.Separator(controls, orient="horizontal").pack(fill="x", pady=8)
        ttk.Label(controls, text="Ajuste as escalas pela régua no desenho").pack(anchor="w")
        scale_min = 0.10
        scale_max = 5.0
        drag_state: dict[str, str | None] = {"key": None}
        ruler_geom: dict[str, tuple[float, float, float]] = {}
        scale_specs = {
            "def": {"label": "Def", "var": scale_def, "color": "#eab308"},
            "mom": {"label": "M", "var": scale_mom, "color": "#ef4444"},
            "she": {"label": "V", "var": scale_she, "color": "#2563eb"},
            "nor": {"label": "N", "var": scale_nor, "color": "#16a34a"},
        }
        def _value_to_x(value: float, x0: float, x1: float) -> float:
            t = (value - scale_min) / max(scale_max - scale_min, 1e-9)
            t = max(0.0, min(1.0, t))
            return x0 + t * (x1 - x0)
        def _x_to_value(x: float, x0: float, x1: float) -> float:
            if abs(x1 - x0) < 1e-9:
                return scale_min
            t = (x - x0) / (x1 - x0)
            t = max(0.0, min(1.0, t))
            return scale_min + t * (scale_max - scale_min)
        def _key_from_event(event) -> str | None:
            hits = canvas.find_overlapping(event.x - 6, event.y - 6, event.x + 6, event.y + 6)
            for item in reversed(hits):
                for tag in canvas.gettags(item):
                    if tag.startswith("scale_knob_"):
                        return tag[len("scale_knob_") :]
                    if tag.startswith("scale_line_"):
                        return tag[len("scale_line_") :]
            return None
        def on_press(event):
            key = _key_from_event(event)
            if key and key in ruler_geom:
                drag_state["key"] = key
                x0, x1, _ = ruler_geom[key]
                scale_specs[key]["var"].set(_x_to_value(event.x, x0, x1))
                return
            picked_node: int | None = None
            best_node_dist = 1e18
            for node_id, pp in screen_nodes.items():
                d = math.hypot(event.x - pp[0], event.y - pp[1])
                if d < best_node_dist:
                    best_node_dist = d
                    picked_node = node_id
            if picked_node is not None and best_node_dist <= 12.0:
                pick_state["node"] = picked_node
                pick_state["elem"] = None
                p = nodes[picked_node]
                msg = f"Nó N{picked_node}  x={self._format_num(p[0])}  y={self._format_num(p[1])}"
                if picked_node in def_node_vals:
                    dx, dy, mag = def_node_vals[picked_node]
                    msg += (
                        f"  |  ux={self._format_num(dx)}  uy={self._format_num(dy)}  "
                        f"|u|={self._format_num(mag)}"
                    )
                info_text.set(msg)
                redraw()
                return
            picked_elem: int | None = None
            best_elem_dist = 1e18
            for elem_id, _n1, _n2, p1, p2 in screen_elements:
                d = self._distance_point_to_segment((event.x, event.y), p1, p2)
                if d < best_elem_dist:
                    best_elem_dist = d
                    picked_elem = elem_id
            if picked_elem is not None and best_elem_dist <= 10.0:
                pick_state["node"] = None
                pick_state["elem"] = picked_elem
                txt = [f"Elemento E{picked_elem}"]
                if picked_elem in def_max_vals:
                    txt.append(f"u_max={self._format_num(def_max_vals[picked_elem])}")
                if picked_elem in mom_max_vals:
                    txt.append(f"M_max={self._format_num(mom_max_vals[picked_elem])}")
                if picked_elem in she_max_vals:
                    txt.append(f"V_max={self._format_num(she_max_vals[picked_elem])}")
                if picked_elem in nor_max_vals:
                    txt.append(f"N_max={self._format_num(nor_max_vals[picked_elem])}")
                info_text.set("  |  ".join(txt))
                redraw()
                return
            pick_state["node"] = None
            pick_state["elem"] = None
            info_text.set("Clique num nó/elemento da estrutura original para ver valores.")
            redraw()
        def on_drag(event):
            key = drag_state.get("key")
            if not key or key not in ruler_geom:
                return
            x0, x1, _ = ruler_geom[key]
            scale_specs[key]["var"].set(_x_to_value(event.x, x0, x1))
        def on_release(_event):
            drag_state["key"] = None
        def redraw(_event=None):
            canvas.delete("all")
            screen_nodes.clear()
            screen_elements.clear()
            undeformed_lines = [
                [nodes[n1], nodes[n2]]
                for _, n1, n2 in elements
                if n1 in nodes and n2 in nodes
            ]
            def_scaled = self._scale_series_on_elements(deform_series, elements, nodes, scale_def.get()) if show_def.get() else []
            mom_scaled = self._scale_series_on_elements(mom_series, elements, nodes, scale_mom.get()) if show_mom.get() else []
            she_scaled = self._scale_series_on_elements(she_series, elements, nodes, scale_she.get()) if show_she.get() else []
            nor_scaled = self._scale_series_on_elements(nor_series, elements, nodes, scale_nor.get()) if show_nor.get() else []
            cmp_def_scaled = (
                self._scale_series_on_elements(compare_data["def"], elements, nodes, scale_def.get())
                if compare_var.get() and show_def.get() and compare_data["def"]
                else []
            )
            cmp_mom_scaled = (
                self._scale_series_on_elements(compare_data["mom"], elements, nodes, scale_mom.get())
                if compare_var.get() and show_mom.get() and compare_data["mom"]
                else []
            )
            cmp_she_scaled = (
                self._scale_series_on_elements(compare_data["she"], elements, nodes, scale_she.get())
                if compare_var.get() and show_she.get() and compare_data["she"]
                else []
            )
            cmp_nor_scaled = (
                self._scale_series_on_elements(compare_data["nor"], elements, nodes, scale_nor.get())
                if compare_var.get() and show_nor.get() and compare_data["nor"]
                else []
            )
            all_pts = [p for seg in undeformed_lines for p in seg]
            for pack in [def_scaled, mom_scaled, she_scaled, nor_scaled, cmp_def_scaled, cmp_mom_scaled, cmp_she_scaled, cmp_nor_scaled]:
                for seg in pack:
                    all_pts.extend(seg)
            if not all_pts:
                return
            w = max(canvas.winfo_width(), 300)
            h = max(canvas.winfo_height(), 260)
            margin = 40
            xmin = min(p[0] for p in all_pts)
            xmax = max(p[0] for p in all_pts)
            ymin = min(p[1] for p in all_pts)
            ymax = max(p[1] for p in all_pts)
            dx = max(xmax - xmin, 1e-9)
            dy = max(ymax - ymin, 1e-9)
            s = min((w - 2 * margin) / dx, (h - 2 * margin) / dy)
            cx = (xmin + xmax) / 2.0
            cy = (ymin + ymax) / 2.0
            def m(p: tuple[float, float]) -> tuple[float, float]:
                return (w / 2 + (p[0] - cx) * s, h / 2 - (p[1] - cy) * s)
            # Original sem deformação (base)
            for elem_id, n1, n2 in elements:
                if n1 not in nodes or n2 not in nodes:
                    continue
                p1 = m(nodes[n1])
                p2 = m(nodes[n2])
                elem_color = "#0f172a" if pick_state.get("elem") == elem_id else "#94a3b8"
                elem_width = 3 if pick_state.get("elem") == elem_id else 2
                canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill=elem_color, width=elem_width)
                screen_elements.append((elem_id, n1, n2, p1, p2))
                if show_max.get():
                    tags: list[str] = []
                    if show_def.get() and elem_id in def_max_vals:
                        tags.append(f"u={self._format_num(def_max_vals[elem_id])}")
                    if show_mom.get() and elem_id in mom_max_vals:
                        tags.append(f"M={self._format_num(mom_max_vals[elem_id])}")
                    if show_she.get() and elem_id in she_max_vals:
                        tags.append(f"V={self._format_num(she_max_vals[elem_id])}")
                    if show_nor.get() and elem_id in nor_max_vals:
                        tags.append(f"N={self._format_num(nor_max_vals[elem_id])}")
                    if tags:
                        mx = 0.5 * (p1[0] + p2[0])
                        my = 0.5 * (p1[1] + p2[1])
                        canvas.create_text(
                            mx + 6,
                            my + 10,
                            anchor="w",
                            text=f"E{elem_id}: " + " | ".join(tags),
                            fill="#334155",
                            font=("Segoe UI", 8),
                        )
            for node_id, p in nodes.items():
                pp = m(p)
                screen_nodes[node_id] = pp
                r = 5 if pick_state.get("node") == node_id else 3
                fill = "#0f172a" if pick_state.get("node") == node_id else "#64748b"
                canvas.create_oval(pp[0] - r, pp[1] - r, pp[0] + r, pp[1] + r, fill=fill, outline=fill)
                canvas.create_text(pp[0] + 8, pp[1] - 8, text=f"N{node_id}", anchor="w", fill="#475569")
            self._draw_polyline_pack(canvas, def_scaled, m, "#eab308", 2)
            self._draw_polyline_pack(canvas, mom_scaled, m, "#ef4444", 2)
            self._draw_polyline_pack(canvas, she_scaled, m, "#2563eb", 2)
            self._draw_polyline_pack(canvas, nor_scaled, m, "#16a34a", 2)
            self._draw_polyline_pack(canvas, cmp_def_scaled, m, "#a1a1aa", 2, dash=(5, 3))
            self._draw_polyline_pack(canvas, cmp_mom_scaled, m, "#fca5a5", 2, dash=(5, 3))
            self._draw_polyline_pack(canvas, cmp_she_scaled, m, "#93c5fd", 2, dash=(5, 3))
            self._draw_polyline_pack(canvas, cmp_nor_scaled, m, "#86efac", 2, dash=(5, 3))
            ruler_geom.clear()
            x0 = w - 210
            x1 = w - 40
            y_start = 46
            step = 34
            for idx, key in enumerate(["def", "mom", "she", "nor"]):
                spec = scale_specs[key]
                y = y_start + idx * step
                val = float(spec["var"].get())
                kx = _value_to_x(val, x0, x1)
                ruler_geom[key] = (x0, x1, y)
                canvas.create_line(x0, y, x1, y, fill="#94a3b8", width=2, tags=(f"scale_line_{key}", "scale_ui"))
                canvas.create_oval(kx - 6, y - 6, kx + 6, y + 6, fill=spec["color"], outline="#0f172a", width=1, tags=(f"scale_knob_{key}", "scale_ui"))
                canvas.create_text(x0 - 8, y, anchor="e", text=spec["label"], fill=spec["color"], font=("Segoe UI", 9, "bold"), tags=("scale_ui",))
                canvas.create_text(x1 + 8, y, anchor="w", text=f"{val:.2f}", fill="#334155", font=("Segoe UI", 8), tags=("scale_ui",))
            canvas.create_text(
                12,
                14,
                anchor="w",
                text=(
                    f"Escalas → Def:{scale_def.get():.2f}  M:{scale_mom.get():.2f}  "
                    f"V:{scale_she.get():.2f}  N:{scale_nor.get():.2f}"
                ),
                fill="#334155",
                font=("Segoe UI", 9, "bold"),
            )
        for var in [show_def, show_mom, show_she, show_nor, scale_def, scale_mom, scale_she, scale_nor]:
            var.trace_add("write", lambda *_: redraw())
        show_max.trace_add("write", lambda *_: redraw())
        compare_var.trace_add("write", lambda *_: redraw())
        ttk.Separator(controls, orient="horizontal").pack(fill="x", pady=8)
        ttk.Label(controls, text="Valores no ponto clicado", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Label(controls, textvariable=info_text, wraplength=245, justify="left").pack(anchor="w", pady=(3, 0))
        canvas.bind("<Button-1>", on_press)
        canvas.bind("<B1-Motion>", on_drag)
        canvas.bind("<ButtonRelease-1>", on_release)
        canvas.bind("<Configure>", redraw)
        redraw()
        return True
    def _mk_scale_row(self, parent: ttk.Frame, text: str, var: tk.DoubleVar) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=text).pack(anchor="w")
        ttk.Scale(row, from_=0.10, to=5.0, orient="horizontal", variable=var).pack(fill="x")
    def _draw_polyline_pack(
        self,
        canvas: tk.Canvas,
        pack: list[list[tuple[float, float]]],
        mapper,
        color: str,
        width: int,
        dash: tuple[int, int] | None = None,
    ) -> None:
        for seg in pack:
            if len(seg) < 2:
                continue
            mapped = [mapper(p) for p in seg]
            for i in range(1, len(mapped)):
                canvas.create_line(
                    mapped[i - 1][0],
                    mapped[i - 1][1],
                    mapped[i][0],
                    mapped[i][1],
                    fill=color,
                    width=width,
                    dash=dash,
                )
    def _scale_series_on_elements(
        self,
        series: list[list[tuple[float, float]]],
        elements: list[tuple[int, int, int]],
        nodes: dict[int, tuple[float, float]],
        scale: float,
    ) -> list[list[tuple[float, float]]]:
        if not series:
            return []
        scaled: list[list[tuple[float, float]]] = []
        if len(series) == len(elements):
            for idx, seg in enumerate(series):
                _, n1, n2 = elements[idx]
                p1 = nodes.get(n1)
                p2 = nodes.get(n2)
                if p1 is None or p2 is None or len(seg) < 2:
                    scaled.append(seg)
                    continue
                seg_scaled: list[tuple[float, float]] = []
                n = len(seg) - 1
                for j, p in enumerate(seg):
                    t = j / n if n > 0 else 0.0
                    bx = p1[0] + (p2[0] - p1[0]) * t
                    by = p1[1] + (p2[1] - p1[1]) * t
                    dx = p[0] - bx
                    dy = p[1] - by
                    seg_scaled.append((bx + scale * dx, by + scale * dy))
                scaled.append(seg_scaled)
            return scaled
        # fallback por centróide
        for seg in series:
            if len(seg) < 2:
                scaled.append(seg)
                continue
            cx = sum(p[0] for p in seg) / len(seg)
            cy = sum(p[1] for p in seg) / len(seg)
            scaled.append([(cx + scale * (p[0] - cx), cy + scale * (p[1] - cy)) for p in seg])
        return scaled
    def _distance_point_to_segment(
        self,
        p: tuple[float, float],
        a: tuple[float, float],
        b: tuple[float, float],
    ) -> float:
        vx = b[0] - a[0]
        vy = b[1] - a[1]
        wx = p[0] - a[0]
        wy = p[1] - a[1]
        c1 = vx * wx + vy * wy
        c2 = vx * vx + vy * vy
        if c2 <= 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, c1 / c2))
        proj = (a[0] + t * vx, a[1] + t * vy)
        return math.hypot(p[0] - proj[0], p[1] - proj[1])
    def _element_max_offset(
        self,
        series: list[list[tuple[float, float]]],
        elements: list[tuple[int, int, int]],
        nodes: dict[int, tuple[float, float]],
    ) -> dict[int, float]:
        if not series:
            return {}
        out: dict[int, float] = {}
        if len(series) == len(elements):
            for idx, seg in enumerate(series):
                elem_id, n1, n2 = elements[idx]
                p1 = nodes.get(n1)
                p2 = nodes.get(n2)
                if p1 is None or p2 is None or len(seg) < 2:
                    continue
                n = len(seg) - 1
                max_off = 0.0
                for j, p in enumerate(seg):
                    t = j / n if n > 0 else 0.0
                    bx = p1[0] + (p2[0] - p1[0]) * t
                    by = p1[1] + (p2[1] - p1[1]) * t
                    off = math.hypot(p[0] - bx, p[1] - by)
                    if off > max_off:
                        max_off = off
                out[elem_id] = max_off
            return out
        for idx, seg in enumerate(series):
            if idx >= len(elements) or len(seg) < 2:
                continue
            elem_id = elements[idx][0]
            cx = sum(p[0] for p in seg) / len(seg)
            cy = sum(p[1] for p in seg) / len(seg)
            out[elem_id] = max(math.hypot(p[0] - cx, p[1] - cy) for p in seg)
        return out
    def _node_displacements_from_series(
        self,
        series: list[list[tuple[float, float]]],
        elements: list[tuple[int, int, int]],
        nodes: dict[int, tuple[float, float]],
    ) -> dict[int, tuple[float, float, float]]:
        if not series or len(series) != len(elements):
            return {}
        acc: dict[int, list[tuple[float, float]]] = {}
        for idx, seg in enumerate(series):
            if len(seg) < 2:
                continue
            _elem_id, n1, n2 = elements[idx]
            p1 = nodes.get(n1)
            p2 = nodes.get(n2)
            if p1 is None or p2 is None:
                continue
            d1 = (seg[0][0] - p1[0], seg[0][1] - p1[1])
            d2 = (seg[-1][0] - p2[0], seg[-1][1] - p2[1])
            acc.setdefault(n1, []).append(d1)
            acc.setdefault(n2, []).append(d2)
        out: dict[int, tuple[float, float, float]] = {}
        for node_id, vecs in acc.items():
            if not vecs:
                continue
            dx = sum(v[0] for v in vecs) / len(vecs)
            dy = sum(v[1] for v in vecs) / len(vecs)
            out[node_id] = (dx, dy, math.hypot(dx, dy))
        return out
    def _parse_out_model(self, out_path: Path) -> dict | None:
        lines = out_path.read_text(encoding="utf-8", errors="replace").splitlines()
        nodes: dict[int, tuple[float, float]] = {}
        elements: list[tuple[int, int, int]] = []
        i = 0
        while i < len(lines):
            txt = lines[i].strip()
            if txt.startswith("List of nodes") and i >= 1:
                try:
                    n_nodes = int(lines[i - 1].strip())
                except ValueError:
                    n_nodes = 0
                for k in range(i + 1, min(i + 1 + n_nodes, len(lines))):
                    parts = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", lines[k])
                    if len(parts) >= 3:
                        node_id = int(float(parts[0]))
                        nodes[node_id] = (float(parts[1]), float(parts[2]))
                i += n_nodes
            if txt.startswith("List of elements") and i >= 1:
                try:
                    n_elem = int(lines[i - 1].strip())
                except ValueError:
                    n_elem = 0
                for k in range(i + 1, min(i + 1 + n_elem, len(lines))):
                    parts = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", lines[k])
                    if len(parts) >= 3:
                        elem_id = int(float(parts[0]))
                        n1 = int(float(parts[1]))
                        n2 = int(float(parts[2]))
                        elements.append((elem_id, n1, n2))
                i += n_elem
            i += 1
        if not nodes or not elements:
            return None
        elements.sort(key=lambda x: x[0])
        return {"nodes": nodes, "elements": elements}
    def _parse_python_deformation_series(self, file_path: Path) -> list[list[tuple[float, float]]]:
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        num_pattern = r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"
        x_arrays: dict[str, list[float]] = {}
        y_arrays: dict[str, list[float]] = {}
        for raw in lines:
            txt = raw.strip()
            if "=" not in txt or "[" not in txt or "]" not in txt:
                continue
            left, right = txt.split("=", 1)
            var = left.strip()
            vals_str = right[right.find("[") + 1 : right.rfind("]")]
            vals_num = re.findall(num_pattern, vals_str)
            if not vals_num:
                continue
            vals = [float(v) for v in vals_num]
            low = var.lower()
            if low.endswith("x"):
                x_arrays[var[:-1].strip().lower()] = vals
            elif low.endswith("y"):
                y_arrays[var[:-1].strip().lower()] = vals
        series: list[list[tuple[float, float]]] = []
        for base in sorted(x_arrays.keys()):
            ys = y_arrays.get(base)
            if ys is None:
                continue
            xs = x_arrays[base]
            n = min(len(xs), len(ys))
            if n >= 2:
                series.append([(xs[i], ys[i]) for i in range(n)])
        return series
    def _parse_latex_mp_series(self, file_path: Path) -> list[list[tuple[float, float]]]:
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        pattern = re.compile(r"\(([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\*scale\+\s*offsetX,\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\*scale\+\s*offsetY\)")
        series: list[list[tuple[float, float]]] = []
        for raw in lines:
            txt = raw.strip()
            if not txt.startswith("listMP"):
                continue
            pts = [(float(a), float(b)) for a, b in pattern.findall(txt)]
            if len(pts) >= 2:
                series.append(pts)
        return series
    def _next_node_id(self) -> int:
        return (max((n["id"] for n in self.nodes), default=0) + 1)
    def _next_element_id(self) -> int:
        return (max((e["id"] for e in self.elements), default=0) + 1)
    
    def _add_element_to_repo(self, n1: int, n2: int, area: float, inertia: float, q: float = 0.0,
                            material_id: str = "M1", section_id: str = "S1") -> None:
        """FASE 2: Add element to repository with per-element properties"""
        # First add to repo (this generates the ID)
        elem = self.element_repo.add_element(
            n1=n1, n2=n2,
            material_id=material_id,
            section_id=section_id
        )
        # Set load properties
        elem.q_dist = q
        # The elements property will now return this element in the compatibility list
    
    def _format_num(self, value: float) -> str:
        return f"{value:.6g}"

    def _parse_float(self, txt: str, default: float | None = None) -> float | None:
        """Parse string to float accepting comma decimal; returns default on failure."""
        if txt is None:
            return default
        t = str(txt).strip()
        if not t:
            return default
        t = t.replace(',', '.').replace(' ', '')
        try:
            return float(t)
        except Exception:
            return default
    def add_node(self) -> None:
        try:
            x = float(self.node_x_var.get())
            y = float(self.node_y_var.get())
        except ValueError:
            messagebox.showerror("Nó", "Coordenadas inválidas.")
            return
        self._adicionar_no_xy(x, y)
    def remove_selected_node(self) -> None:
        selected = self.tree_nodes.selection()
        if not selected:
            return
        node_id = int(self.tree_nodes.item(selected[0], "values")[0])
        self.nodes = [n for n in self.nodes if n["id"] != node_id]
        removed_elem_ids = [e["id"] for e in self.elements if e["n1"] == node_id or e["n2"] == node_id]
        self.elements = [e for e in self.elements if e["n1"] != node_id and e["n2"] != node_id]
        self.supports.pop(node_id, None)
        self.nodal_loads.pop(node_id, None)
        self.massas_nodais.pop(node_id, None)
        self.isolators = [i for i in self.isolators if i.get("support_node") != node_id]
        if removed_elem_ids:
            self.isolators = [i for i in self.isolators if self._elemento_do_apoio(i.get("support_node", -1)) is not None]
        self._refresh_model_views()
    def add_element(self) -> None:
        try:
            n1 = int(self.elem_n1_var.get())
            n2 = int(self.elem_n2_var.get())
        except ValueError:
            messagebox.showerror("Elemento", "Dados do elemento inválidos.")
            return
        if n1 == n2:
            messagebox.showwarning("Elemento", "Os nós i e j devem ser diferentes.")
            return
        ids = {n["id"] for n in self.nodes}
        if n1 not in ids or n2 not in ids:
            messagebox.showwarning("Elemento", "Nó i/j não encontrado.")
            return
        # FASE 2: Add element to repository with per-element properties
        # Usar valores default - área/inércia serão calculados do material/seção
        self._add_element_to_repo(n1=n1, n2=n2, area=0.01, inertia=8.333e-6, q=0.0,
                                 material_id="M1", section_id="S1")
        self._refresh_model_views()
    def remove_selected_element(self) -> None:
        selected = self.tree_elements.selection()
        if not selected:
            return
        elem_id = int(self.tree_elements.item(selected[0], "values")[0])
        self.elements = [e for e in self.elements if e["id"] != elem_id]
        self.isolators = [i for i in self.isolators if self._elemento_do_apoio(i.get("support_node", -1)) is not None]
        self._refresh_model_views()
    def apply_support(self) -> None:
        try:
            node_id = int(self.sup_node_var.get())
        except ValueError:
            messagebox.showwarning("Apoio", "Selecione um nó válido.")
            return
        self.supports[node_id] = (
            1 if self.sup_ux_var.get() else 0,
            1 if self.sup_uy_var.get() else 0,
            1 if self.sup_rz_var.get() else 0,
        )
        self._refresh_model_views()
    def clear_support(self) -> None:
        try:
            node_id = int(self.sup_node_var.get())
        except ValueError:
            return
        self.supports.pop(node_id, None)
        self._refresh_model_views()
    def apply_nodal_load(self) -> None:
        try:
            node_id = int(self.load_node_var.get())
            fx = float(self.load_fx_var.get())
            fy = float(self.load_fy_var.get())
            mz = float(self.load_mz_var.get())
        except ValueError:
            messagebox.showerror("Carga nodal", "Valores de carga inválidos.")
            return
        self.nodal_loads[node_id] = (fx, fy, mz)
        self._refresh_model_views()
    def clear_nodal_load(self) -> None:
        try:
            node_id = int(self.load_node_var.get())
        except ValueError:
            return
        self.nodal_loads.pop(node_id, None)
        self._refresh_model_views()
    def apply_distributed_load(self) -> None:
        try:
            elem_id = int(self.dist_elem_var.get())
            q = float(self.dist_q_var.get())
        except ValueError:
            messagebox.showerror("Carga distribuída", "Elemento ou valor de q inválido.")
            return
        # Atualizar no repositório de elementos
        if elem_id not in self.element_repo.elements:
            messagebox.showwarning("Carga distribuída", "Elemento não encontrado.")
            return
        self.element_repo.elements[elem_id].q_dist = q
        self._refresh_model_views()
    def clear_distributed_load(self) -> None:
        try:
            elem_id = int(self.dist_elem_var.get())
        except ValueError:
            return
        # Limpar no repositório de elementos
        if elem_id in self.element_repo.elements:
            self.element_repo.elements[elem_id].q_dist = 0.0
        self._refresh_model_views()



    def _apply_point_load(self) -> None:
        """Aplicar força pontual (Fx, Fy) a um nó — SEM alterar Mz existente."""
        try:
            node_id = int(self.load_node_var.get())
            fx = float(self.load_fx_var.get())
            fy = float(self.load_fy_var.get())
        except ValueError:
            messagebox.showerror("Força Pontual", "Valores inválidos.")
            return
        _, _, mz_atual = self.nodal_loads.get(node_id, (0.0, 0.0, 0.0))
        self.nodal_loads[node_id] = (fx, fy, mz_atual)
        self._refresh_model_views()

    def _clear_point_load(self) -> None:
        """Zerar forças Fx e Fy num nó — mantém Mz."""
        try:
            node_id = int(self.load_node_var.get())
        except ValueError:
            return
        _, _, mz_atual = self.nodal_loads.get(node_id, (0.0, 0.0, 0.0))
        if abs(mz_atual) < 1e-12:
            self.nodal_loads.pop(node_id, None)
        else:
            self.nodal_loads[node_id] = (0.0, 0.0, mz_atual)
        self._refresh_model_views()

    def _apply_moment(self) -> None:
        """Aplicar momento Mz a um nó — SEM alterar Fx/Fy existentes."""
        try:
            node_id = int(self.moment_node_var.get())
            mz = float(self.load_mz_var.get())
        except ValueError:
            messagebox.showerror("Momento", "Valores inválidos.")
            return
        fx_atual, fy_atual, _ = self.nodal_loads.get(node_id, (0.0, 0.0, 0.0))
        self.nodal_loads[node_id] = (fx_atual, fy_atual, mz)
        self._refresh_model_views()

    def _clear_moment(self) -> None:
        """Zerar momento Mz num nó — mantém Fx/Fy."""
        try:
            node_id = int(self.moment_node_var.get())
        except ValueError:
            return
        fx_atual, fy_atual, _ = self.nodal_loads.get(node_id, (0.0, 0.0, 0.0))
        if abs(fx_atual) < 1e-12 and abs(fy_atual) < 1e-12:
            self.nodal_loads.pop(node_id, None)
        else:
            self.nodal_loads[node_id] = (fx_atual, fy_atual, 0.0)
        self._refresh_model_views()
    def apply_isolator(self) -> None:
        try:
            support_node = int(self.iso_support_node_var.get())
            k1 = float(self.iso_k1_var.get())
            k2 = float(self.iso_k2_var.get())
            fy = float(self.iso_fy_var.get())
            usar_fps = bool(self.iso_fps_var.get())
            w = float(self.iso_w_var.get()) if usar_fps else 0.0
            r = float(self.iso_r_var.get()) if usar_fps else 0.0
        except ValueError:
            messagebox.showerror("Isolador", "Dados de isolador inválidos.")
            return
        if usar_fps and (w <= 0.0 or r <= 0.0):
            messagebox.showwarning("Isolador", "Para FPS, informe W e R positivos.")
            return
        if support_node not in self.supports:
            messagebox.showwarning("Isolador", "Selecione um nó com apoio definido.")
            return
        if self._elemento_do_apoio(support_node) is None:
            messagebox.showwarning("Isolador", "Este apoio não possui barra conectada para receber isolador.")
            return
        self.isolators = [i for i in self.isolators if i["support_node"] != support_node]
        self.isolators.append(
            {
                "support_node": support_node,
                "k1": k1,
                "k2": k2,
                "fy": fy,
                "fps": usar_fps,
                "w": w,
                "r": r,
            }
        )
        self._refresh_model_views()
    def remove_isolator(self) -> None:
        selected = self.tree_isolators.selection()
        if not selected:
            return
        node_id = int(self.tree_isolators.item(selected[0], "values")[0])
        self.isolators = [i for i in self.isolators if i["support_node"] != node_id]
        self._refresh_model_views()
    def reset_model(self) -> None:
        if not messagebox.askyesno("Novo modelo", "Limpar todos os dados do modelador?"):
            return
        self.nodes.clear()
        self.elements.clear()
        self.supports.clear()
        self.nodal_loads.clear()
        self.massas_nodais.clear()
        self.isolators.clear()
        self.cancelar_desenho()
        self._refresh_model_views()
    def _refresh_model_views(self) -> None:
        self._refresh_selectors()
        for tree in [self.tree_nodes, self.tree_elements, self.tree_supports, self.tree_point_loads, self.tree_moments, self.tree_dist, self.tree_massas, self.tree_isolators]:
            for row in tree.get_children():
                tree.delete(row)
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            self.tree_nodes.insert("", "end", values=(n["id"], self._format_num(n["x"]), self._format_num(n["y"])))
        for e in sorted(self.elements, key=lambda x: x["id"]):
            self.tree_elements.insert(
                "",
                "end",
                values=(
                    e["id"],
                    e["n1"],
                    e["n2"],
                    e.get("material_id", "-"),
                    e.get("section_id", "-"),
                ),
            )
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            ux, uy, rz = self.supports.get(n["id"], (0, 0, 0))
            self.tree_supports.insert("", "end", values=(n["id"], ux, uy, rz))
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            fx, fy, mz = self.nodal_loads.get(n["id"], (0.0, 0.0, 0.0))
            if abs(fx) > 1e-12 or abs(fy) > 1e-12:
                self.tree_point_loads.insert("", "end", values=(n["id"], self._format_num(fx), self._format_num(fy)))
            if abs(mz) > 1e-12:
                self.tree_moments.insert("", "end", values=(n["id"], self._format_num(mz)))
        for e in sorted(self.elements, key=lambda x: x["id"]):
            self.tree_dist.insert("", "end", values=(e["id"], self._format_num(e.get("q_dist", 0.0))))
        for n in sorted(self.nodes, key=lambda x: x["id"]):
            massa = self.massas_nodais.get(n["id"], 0.0)
            self.tree_massas.insert("", "end", values=(n["id"], self._format_num(massa)))
        for i in sorted(self.isolators, key=lambda x: x["support_node"]):
            tipo = "FPS" if i.get("fps", False) else "BIL"
            w = self._format_num(float(i.get("w", 0.0))) if i.get("fps", False) else "-"
            r = self._format_num(float(i.get("r", 0.0))) if i.get("fps", False) else "-"
            self.tree_isolators.insert(
                "",
                "end",
                values=(
                    i["support_node"],
                    self._format_num(i["k1"]),
                    self._format_num(i["k2"]),
                    self._format_num(i["fy"]),
                    tipo,
                    w,
                    r,
                ),
            )
        self._draw_structure()
        self._refresh_properties_views()
    def _desenhar_carga_distribuida(self, p1: tuple[float, float], p2: tuple[float, float], 
                                     q_uniform: float) -> None:
        """Desenha cargas distribuídas uniformes.
        
        Args:
            p1, p2: Pontos inicial e final do elemento em pixels
            q_uniform: Carga uniforme [kN/m]
        """
        # Se a carga é zero, não desenhar
        if abs(q_uniform) <= 1e-12:
            return
        
        x1, y1 = p1
        x2, y2 = p2
        dx = x2 - x1
        dy = y2 - y1
        comp = math.hypot(dx, dy)
        if comp <= 1e-9:
            return
        
        # Vetores tangente e normal
        tx = dx / comp
        ty = dy / comp
        nx = -ty  # Normal perpendicular
        ny = tx
        
        # Carga uniforme: usar mesmo valor no início e no fim
        q_i_total = q_uniform
        q_j_total = q_uniform

        # Determinar direção dominante (baseado no sinal da carga)
        q_max = q_uniform
        if q_max < 0:
            nx = -nx
            ny = -ny
        
        n_setas = max(4, min(10, int(comp / 50)))
        offset = 14.0
        
        # Alturas das setas proporcionais aos valores de carga
        amp_i = min(40.0, 10.0 + 3.0 * math.log10(abs(q_i_total) + 1.0))
        amp_j = min(40.0, 10.0 + 3.0 * math.log10(abs(q_j_total) + 1.0))
        
        # Desenhar trapézio/triângulo preenchido
        # Pontos na barra
        base1_x = x1 + nx * offset
        base1_y = y1 + ny * offset
        base2_x = x2 + nx * offset
        base2_y = y2 + ny * offset
        
        # Pontos nas pontas (afastados da barra)
        tip1_x = x1 + nx * (offset + amp_i)
        tip1_y = y1 + ny * (offset + amp_i)
        tip2_x = x2 + nx * (offset + amp_j)
        tip2_y = y2 + ny * (offset + amp_j)
        
        # Desenhar polígono (trapézio) com preenchimento semitransparente
        self.canvas.create_polygon(
            base1_x, base1_y,
            tip1_x, tip1_y,
            tip2_x, tip2_y,
            base2_x, base2_y,
            fill="#fed7aa", outline="#f97316", width=2
        )
        
        # Desenhar setas ao longo do elemento para mostrar direção
        for i in range(n_setas + 1):
            t = i / n_setas
            # Interpolar a carga ao longo do elemento
            q_t = q_i_total + t * (q_j_total - q_i_total)
            amp_t = min(40.0, 10.0 + 3.0 * math.log10(abs(q_t) + 1.0))
            
            # Posição na barra
            bx = x1 + t * dx + nx * offset
            by = y1 + t * dy + ny * offset
            
            # Ponta da seta
            ex = x1 + t * dx + nx * (offset + amp_t)
            ey = y1 + t * dy + ny * (offset + amp_t)
            
            # Desenhar seta
            self.canvas.create_line(bx, by, ex, ey, fill="#ea580c", width=2, arrow="last")
        
        # Label com os valores
        mx = (x1 + x2) / 2 + nx * (offset + max(amp_i, amp_j) + 14)
        my = (y1 + y2) / 2 + ny * (offset + max(amp_i, amp_j) + 14)
        
        # Texto descritivo
        if abs(q_i_total - q_j_total) < 1e-9:
            # Carga uniforme
            label_text = f"q={self._format_num(q_i_total)} kN/m"
        else:
            # Carga triangular/trapezoidal
            label_text = f"q_i={self._format_num(q_i_total)}\nq_j={self._format_num(q_j_total)} kN/m"
        
        self.canvas.create_text(
            mx, my,
            text=label_text,
            fill="#c2410c",
            font=("Segoe UI", 9, "bold"),
        )
    def _desenhar_cargas_nodais(self, px: float, py: float, fx: float, fy: float, mz: float) -> None:
        """Desenha cargas nodais (Fx, Fy, Mz) com setas proporcionais e labels."""
        # Magnitude máxima para normalizar proporcionalmente
        all_loads = list(self.nodal_loads.values())
        max_F = max((max(abs(v[0]), abs(v[1])) for v in all_loads), default=1.0)
        max_F = max(max_F, 1e-9)
        max_M = max((abs(v[2]) for v in all_loads), default=1.0)
        max_M = max(max_M, 1e-9)

        CLR_F = "#dc2626"   # Vermelho para forças
        CLR_M = "#7c3aed"   # Roxo para momentos
        MIN_L, MAX_L = 22, 58  # Comprimento mínimo e máximo das setas em pixels

        if abs(fx) > 1e-12:
            lx = MIN_L + (MAX_L - MIN_L) * abs(fx) / max_F
            # Seta com ponta no nó (arrow="last" → ponta no fim do segmento)
            if fx > 0:  # →: tail à esquerda, ponta no nó
                x1, y1 = px - lx, py
                self.canvas.create_line(x1, y1, px, py, arrow="last", fill=CLR_F, width=2)
                self.canvas.create_text(x1 - 2, py - 8, text=f"{fx:g} kN", fill=CLR_F, font=("Segoe UI", 8, "bold"), anchor="e")
            else:  # ←: tail à direita, ponta no nó
                x1, y1 = px + lx, py
                self.canvas.create_line(x1, y1, px, py, arrow="last", fill=CLR_F, width=2)
                self.canvas.create_text(x1 + 2, py - 8, text=f"{fx:g} kN", fill=CLR_F, font=("Segoe UI", 8, "bold"), anchor="w")

        if abs(fy) > 1e-12:
            ly = MIN_L + (MAX_L - MIN_L) * abs(fy) / max_F
            # Canvas: y cresce para baixo → Fy > 0 (acima) = tail abaixo do nó
            if fy > 0:  # ↑ estrutural: tail abaixo, ponta no nó
                y1 = py + ly
                self.canvas.create_line(px, y1, px, py, arrow="last", fill=CLR_F, width=2)
                self.canvas.create_text(px + 4, y1 + 2, text=f"{fy:g} kN", fill=CLR_F, font=("Segoe UI", 8, "bold"), anchor="nw")
            else:  # ↓ estrutural: tail acima, ponta no nó
                y1 = py - ly
                self.canvas.create_line(px, y1, px, py, arrow="last", fill=CLR_F, width=2)
                self.canvas.create_text(px + 4, y1 - 2, text=f"{fy:g} kN", fill=CLR_F, font=("Segoe UI", 8, "bold"), anchor="sw")

        if abs(mz) > 1e-12:
            r = int(MIN_L * 0.6 + (MAX_L * 0.6 - MIN_L * 0.6) * abs(mz) / max_M)
            r = max(14, min(28, r))
            # Arc → counterclockwise (Mz > 0 = CCW = math positive) em coordenadas de tela
            # Tkinter angles: 0=leste, aumentam anti-horário em coordenadas canvas (y↓)
            # Mz > 0 positivo (CCW estrutural) = arco extent positivo no tkinter
            extent = 280 if mz > 0 else -280
            self.canvas.create_arc(px - r, py - r, px + r, py + r, start=40, extent=extent,
                                   style="arc", outline=CLR_M, width=2)
            # Arrowhead manual ao final do arco
            end_angle = math.radians(40 + extent)
            ax = px + r * math.cos(end_angle)
            ay = py - r * math.sin(end_angle)  # canvas y invertido
            tang_dir = 1 if mz > 0 else -1
            tx = tang_dir * math.sin(end_angle) * 6
            ty = tang_dir * math.cos(end_angle) * 6
            self.canvas.create_line(ax, ay, ax + tx, ay + ty, arrow="last", fill=CLR_M, width=2)
            # Label
            sign = "+" if mz > 0 else ""
            self.canvas.create_text(px + r + 4, py - r - 2, text=f"Mz={sign}{mz:g} kN.m",
                                    fill=CLR_M, font=("Segoe UI", 8, "bold"), anchor="w")

    def _desenhar_apoio(self, px: float, py: float, ux: int, uy: int, rz: int) -> None:
        cor = "#111827"
        def base_hachurada(x1: float, x2: float, y: float) -> None:
            self.canvas.create_line(x1, y, x2, y, fill=cor, width=2)
            x = x1 + 2
            while x < x2:
                self.canvas.create_line(x, y, x - 6, y + 10, fill=cor, width=1)
                x += 8
        # Engaste perfeito: Ux=1, Uy=1, Rz=1
        if ux == 1 and uy == 1 and rz == 1:
            self.canvas.create_line(px, py, px, py + 24, fill=cor, width=2)
            base_hachurada(px - 20, px + 20, py + 24)
            return
        # Apoio de segundo gênero: Ux=1, Uy=1, Rz=0
        if ux == 1 and uy == 1 and rz == 0:
            self.canvas.create_polygon(px - 10, py + 10, px + 10, py + 10, px, py - 2, outline=cor, fill="", width=2)
            base_hachurada(px - 16, px + 16, py + 12)
            return
        # Apoio de primeiro gênero: Ux=0, Uy=1, Rz=0
        if ux == 0 and uy == 1 and rz == 0:
            self.canvas.create_polygon(px - 10, py + 10, px + 10, py + 10, px, py - 2, outline=cor, fill="", width=2)
            self.canvas.create_line(px - 14, py + 16, px + 14, py + 16, fill=cor, width=2)
            return
        if ux or uy or rz:
            self.canvas.create_polygon(px - 10, py + 10, px + 10, py + 10, px, py - 2, outline=cor, fill="", width=2)
    # ─────────────────────────────────────────────────────────────────────────
    # DIAGRAMA DE ESFORÇOS – parsers, helpers e render overlay
    # ─────────────────────────────────────────────────────────────────────────

    def _model_to_canvas(self, mx: float, my: float) -> tuple[float, float]:
        """Convert model (global) coordinates → canvas pixel coordinates."""
        vt = self.view_transform
        px = vt["px_center"] + (mx - vt["cx"]) * vt["s"]
        py = vt["py_center"] - (my - vt["cy"]) * vt["s"]
        return px, py

    def _parse_latex_diagram(self, filepath) -> dict:
        """Parse a latexMPOut*.txt file.
        Returns {elem_idx: [(ax, ay, bx, by), ...11 stations]} where
        (ax, ay) = axis point and (bx, by) = diagram envelope point in model units.
        """
        import re
        result: dict[int, list] = {}
        pattern = re.compile(
            r'mp\w+\[(\d+)\]\s*=\s*'
            r'\(\s*([\-\d.eE+]+)\s*\*scale\+\s*offsetX\s*,\s*([\-\d.eE+]+)\s*\*scale\+\s*offsetY\s*\)'
            r'\s*--\s*'
            r'\(\s*([\-\d.eE+]+)\s*\*scale\+\s*offsetX\s*,\s*([\-\d.eE+]+)\s*\*scale\+\s*offsetY\s*\)\s*;'
        )
        n_stations = 11
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()
        except OSError:
            return result
        for line in lines:
            m = pattern.match(line.strip())
            if not m:
                continue
            j = int(m.group(1))
            ax, ay = float(m.group(2)), float(m.group(3))
            bx, by = float(m.group(4)), float(m.group(5))
            elem_idx = j // n_stations
            result.setdefault(elem_idx, []).append((ax, ay, bx, by))
        return result

    def _parse_deformation_py(self, filepath) -> dict:
        """Parse pythonOutDeformation*.txt.
        Returns {elem_idx_0based: [(x0,y0)...(x10,y10)]} in global model coords.
        """
        import re
        xs: dict[int, list] = {}
        ys: dict[int, list] = {}
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
        except OSError:
            return {}
        for mm in re.finditer(r'defElem(\d+)x\s*=\s*\[([^\]]+)\]', content):
            idx = int(mm.group(1)) - 1
            xs[idx] = [float(v.strip()) for v in mm.group(2).split(",")]
        for mm in re.finditer(r'defElem(\d+)y\s*=\s*\[([^\]]+)\]', content):
            idx = int(mm.group(1)) - 1
            ys[idx] = [float(v.strip()) for v in mm.group(2).split(",")]
        result: dict[int, list] = {}
        for i in set(xs) | set(ys):
            x_list = xs.get(i, [])
            y_list = ys.get(i, [])
            result[i] = list(zip(x_list, y_list))
        return result

    def _load_analysis_results(self, input_name: str) -> None:
        """Load all available output diagrams for a completed StructRun analysis."""
        base = input_name.strip()
        if not base:
            return
        # Solver capitalises the first character
        cap = base[0].upper() + base[1:]
        data: dict[str, dict] = {}
        type_map = {
            "moment": f"latexMPOutMoment{cap}",
            "shear": f"latexMPOutShear{cap}",
            "normal": f"latexMPOutNormal{cap}",
        }
        for type_key, fname in type_map.items():
            fp = self.output_dir / fname
            if fp.exists():
                try:
                    data[type_key] = self._parse_latex_diagram(fp)
                    self.log_queue.put(f"[diagrama] {fname}: {len(data[type_key])} elemento(s)\n")
                except Exception as exc:
                    self.log_queue.put(f"[diagrama] Erro ao ler {fname}: {exc}\n")
        def_fp = self.output_dir / f"pythonOutDeformation{cap}"
        if def_fp.exists():
            try:
                data["deformation"] = self._parse_deformation_py(def_fp)
                self.log_queue.put(f"[diagrama] Deformações: {len(data['deformation'])} elemento(s)\n")
            except Exception as exc:
                self.log_queue.put(f"[diagrama] Erro ao ler deformação: {exc}\n")
        if data:
            self._diagram_data[base] = data
            self._active_diagram_base = base
            available = list(data.keys())
            self.log_queue.put(f"[diagrama] Resultados disponíveis: {', '.join(available)}\n")
            # --- Auto-scale: fit largest force value to ~25% of structure height ---
            try:
                if self.nodes:
                    ys = [n["y"] for n in self.nodes]
                    xs = [n["x"] for n in self.nodes]
                    struct_dim = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
                    max_val = 0.0
                    for d_type, d_data in data.items():
                        if d_type == "deformation":
                            continue
                        for stations in d_data.values():
                            for ax, ay, bx, by in stations:
                                mag = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
                                max_val = max(max_val, mag)
                    if max_val > 1e-9:
                        auto_scale = (struct_dim * 0.25) / max_val
                        self.diagram_scale_var.set(f"{auto_scale:.5f}")
                        self.log_queue.put(f"[diagrama] Escala automática: {auto_scale:.5f}\n")
            except Exception:
                pass
            self.root.after(0, self._show_diagram_controls)
        else:
            self.log_queue.put("[diagrama] Nenhum arquivo de resultado encontrado.\n")

    def _show_diagram_controls(self) -> None:
        """Update diagram info label (controls are now always visible in Diagramas tab)."""
        base = self._active_diagram_base
        available = list(self._diagram_data.get(base, {}).keys())
        lbl_map = {"moment": "M", "shear": "V", "normal": "N", "deformation": "Def"}
        avail_labels = [lbl_map.get(k, k) for k in available]
        if hasattr(self, "lbl_results_info"):
            self.lbl_results_info.config(
                text=f"Disponível: {', '.join(avail_labels)} | Base: {base}"
            )
        self._draw_structure()

    def _on_diagram_changed(self, *_) -> None:
        """Called when diagram mode, scale or case changes — redraws canvas."""
        # Show/hide displacement type selector based on mode
        if hasattr(self, 'row_disp_type'):
            if self.diagram_mode_var.get() == "Def":
                self.row_disp_type.pack(fill="x", padx=6, pady=2, after=self.row_disp_type.master.winfo_children()[3])
            else:
                self.row_disp_type.pack_forget()
        self._draw_structure()

    def _on_diagram_scale_changed(self) -> None:
        """Called when scale slider is moved — redraws diagram in real time."""
        self._draw_structure()

    def _reset_scale_to(self, value: float) -> None:
        """Reset scale slider to specific value."""
        self.diagram_scale_var.set(str(value))
        self._draw_structure()

    def _draw_diagram_overlay(self) -> None:
        """Draw N/V/M diagram or deformed shape on the canvas (called from _draw_structure).

        CONVENÇÃO DE SINAIS (Conforme NBR - Imagem de Referência):
        
        ╔═══════════════════════════════════════════════════════════════════╗
        ║  VIGAS (Horizontais ou inclinadas)                                ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║  • MOMENTO FLETOR:                                                ║
        ║    M > 0 (Positivo): Desenhar ABAIXO da barra                     ║
        ║                     (traciona a fibra inferior)                   ║
        ║    M < 0 (Negativo): Desenhar ACIMA da barra                      ║
        ║                     (traciona a fibra superior)                   ║
        ║                                                                   ║
        ║  • ESFORÇO CORTANTE:                                             ║
        ║    V > 0 (Positivo): Desenhar ACIMA da barra                      ║
        ║    V < 0 (Negativo): Desenhar ABAIXO da barra                     ║
        ║                                                                   ║
        ║  • ESFORÇO NORMAL:                                               ║
        ║    N > 0 (Tração): Desenhar marcação (+)                         ║
        ║    N < 0 (Compressão): Desenhar marcação (-)                     ║
        ╚═══════════════════════════════════════════════════════════════════╝
        
        ╔═══════════════════════════════════════════════════════════════════╗
        ║  PÓRTICOS (Barras verticais = vigas rotacionadas 90°)            ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║  • MOMENTO FLETOR:                                                ║
        ║    Análise pela FACE TRACIONADA                                  ║
        ║    M > 0: Face interna do pórtico (para dentro)                 ║
        ║    M < 0: Face externa do pórtico (para fora)                    ║
        ║                                                                   ║
        ║  • BARRAS VERTICAIS:                                             ║
        ║    Tratar como viga rotacionada:                                 ║
        ║    V > 0: À esquerda da barra                                    ║
        ║    V < 0: À direita da barra                                     ║
        ╚═══════════════════════════════════════════════════════════════════╝
        
        IMPLEMENTAÇÃO:
          O vetor (bx-ax, by-ay) já sai do C++ com magnitude e direção corretas.
          O sinal é extraído pelo produto escalar com a normal CW do elemento:
            sv = (bx - ax) · nx_CW + (by - ay) · ny_CW
          
          Onde (nx_CW, ny_CW) = normal à direita (clockwise) do elemento.
        """
        mode = self.diagram_mode_var.get()
        if mode == "Nenhum" or not self._active_diagram_base:
            return
        base = self._active_diagram_base
        if base not in self._diagram_data:
            return
        type_key = {"M": "moment", "V": "shear", "N": "normal", "Def": "deformation"}
        key = type_key.get(mode)
        if not key:
            return
        data = self._diagram_data[base].get(key, {})
        if not data:
            return
        try:
            user_scale = float(self.diagram_scale_var.get())
        except ValueError:
            user_scale = 1.0

        color_map = {
            "moment": "#dc2626",
            "shear": "#16a34a",
            "normal": "#2563eb",
            "deformation": "#9333ea",
        }
        unit_map = {
            "moment": "kN\u00b7m",
            "shear": "kN",
            "normal": "kN",
            "deformation": "m",
        }
        label_map = {
            "moment": "Momento (M)",
            "shear": "Cortante (V)",
            "normal": "Normal (N)",
            "deformation": "Deformada",
        }
        color = color_map[key]
        unit = unit_map[key]

        if key == "deformation":
            # Get displacement type (from combobox friendly label)
            disp_label = self.displacement_type_var.get()
            
            # Map friendly label to internal type
            type_map = {
                "Total": "total",
                "Horizontal (Ux)": "horizontal",
                "Vertical (Uy)": "vertical",
                "Axial": "axial",
                "Transversal": "transversal",
                "Rotação (Rz)": "rotation"
            }
            disp_type = type_map.get(disp_label, "total")
            
            # Get components data if available
            components_data = self._diagram_data[base].get("deformation_components", {})
            
            # Draw deformed shape based on selected type
            elems_sorted = sorted(self.elements, key=lambda e: e["id"])
            node_map = {n["id"]: (n["x"], n["y"]) for n in self.nodes}
            
            for elem_idx, pts in sorted(data.items()):
                if len(pts) < 2:
                    continue
                    
                # Get original element axis
                if elem_idx >= len(elems_sorted):
                    continue
                e = elems_sorted[elem_idx]
                n1x, n1y = node_map.get(e["n1"], (0, 0))
                n2x, n2y = node_map.get(e["n2"], (0, 0))
                L = math.sqrt((n2x - n1x)**2 + (n2y - n1y)**2)
                if L < 1e-9:
                    continue
                dx, dy = (n2x - n1x) / L, (n2y - n1y) / L
                nx, ny = -dy, dx  # Normal CCW
                
                # Get components for this element
                components = components_data.get(elem_idx, [])
                
                # Draw based on displacement type
                flat: list[float] = []
                disp_vals: list[float] = []
                
                for i, comp in enumerate(components):
                    if not comp:
                        continue
                    
                    base_x = comp["base_x"]
                    base_y = comp["base_y"]
                    
                    # Select displacement component based on type
                    if disp_type == "horizontal":
                        disp_value = comp["ux"]
                        # Show horizontal displacement only
                        scaled_x = base_x + disp_value * user_scale
                        scaled_y = base_y
                    elif disp_type == "vertical":
                        disp_value = comp["uy"]
                        # Show vertical displacement only
                        scaled_x = base_x
                        scaled_y = base_y + disp_value * user_scale
                    elif disp_type == "axial":
                        disp_value = comp["u"]
                        # Show axial displacement along element axis
                        scaled_x = base_x + dx * disp_value * user_scale
                        scaled_y = base_y + dy * disp_value * user_scale
                    elif disp_type == "transversal":
                        disp_value = comp["v"]
                        # Show transversal displacement perpendicular to axis
                        scaled_x = base_x + nx * disp_value * user_scale
                        scaled_y = base_y + ny * disp_value * user_scale
                    elif disp_type == "rotation":
                        disp_value = comp["theta"]
                        # For rotation, show as small perpendicular vectors
                        # (this is a simplified visualization)
                        scaled_x = base_x
                        scaled_y = base_y
                    else:  # "total" - default full deformation
                        disp_value = math.sqrt(comp["ux"]**2 + comp["uy"]**2)
                        # Use original deformed position
                        if i < len(pts):
                            orig_x = n1x + dx * L * i / (len(pts) - 1)
                            orig_y = n1y + dy * L * i / (len(pts) - 1)
                            px, py = pts[i]
                            disp_x = px - orig_x
                            disp_y = py - orig_y
                            scaled_x = orig_x + disp_x * user_scale
                            scaled_y = orig_y + disp_y * user_scale
                        else:
                            scaled_x = base_x + comp["ux"] * user_scale
                            scaled_y = base_y + comp["uy"] * user_scale
                    
                    disp_vals.append(abs(disp_value))
                    cpx, cpy = self._model_to_canvas(scaled_x, scaled_y)
                    flat += [cpx, cpy]
                
                # Draw line
                if len(flat) >= 4:
                    self.canvas.create_line(*flat, fill=color, width=2,
                                            smooth=True, tags="diagram", dash=(6, 2))
                
                # Annotate extremities and max
                if disp_vals and len(disp_vals) >= 2:
                    # Get unit for display
                    unit_disp = "mm" if disp_type != "rotation" else "rad"
                    scale_factor = 1000.0 if disp_type != "rotation" else 1.0
                    
                    # Initial node
                    if abs(disp_vals[0]) > 1e-9:
                        cpx, cpy = flat[0], flat[1]
                        self.canvas.create_text(
                            cpx + 8, cpy - 8,
                            text=f"{disp_vals[0]*scale_factor:.3g} {unit_disp}",
                            anchor="w", fill=color,
                            font=("Segoe UI", 8, "bold"), tags="diagram"
                        )
                    
                    # Final node
                    if abs(disp_vals[-1]) > 1e-9:
                        cpx, cpy = flat[-2], flat[-1]
                        self.canvas.create_text(
                            cpx + 8, cpy - 8,
                            text=f"{disp_vals[-1]*scale_factor:.3g} {unit_disp}",
                            anchor="w", fill=color,
                            font=("Segoe UI", 8, "bold"), tags="diagram"
                        )
                    
                    # Maximum (if not at extremities)
                    max_i = max(range(len(disp_vals)), key=lambda i: abs(disp_vals[i]))
                    max_d = disp_vals[max_i]
                    if abs(max_d) > 1e-9 and max_i != 0 and max_i != len(disp_vals) - 1:
                        cpx, cpy = flat[max_i*2], flat[max_i*2+1]
                        self.canvas.create_text(
                            cpx + 8, cpy + 8,
                            text=f"MAX: {max_d*scale_factor:.3g} {unit_disp}",
                            anchor="w", fill=color,
                            font=("Segoe UI", 8, "bold"), tags="diagram"
                        )
        else:
            # ---- N / V / M diagrams ----
            elems_sorted = sorted(self.elements, key=lambda e: e["id"])
            node_map = {n["id"]: (n["x"], n["y"]) for n in self.nodes}

            for elem_idx, stations in sorted(data.items()):
                if len(stations) < 2:
                    continue

                # Compute CW normal of element for sign convention
                cw_nx, cw_ny = 0.0, -1.0
                if elem_idx < len(elems_sorted):
                    e = elems_sorted[elem_idx]
                    n1x, n1y = node_map.get(e["n1"], (0, 0))
                    n2x, n2y = node_map.get(e["n2"], (0, 0))
                    Lv = math.sqrt((n2x - n1x) ** 2 + (n2y - n1y) ** 2) or 1.0
                    dx_n, dy_n = (n2x - n1x) / Lv, (n2y - n1y) / Lv
                    cw_nx, cw_ny = dy_n, -dx_n  # CW normal

                # Collect axis and envelope canvas coords
                axis_pts_c: list[tuple[float, float]] = []
                env_pts_c:  list[tuple[float, float]] = []
                signed_vals: list[float] = []

                for ax, ay, bx, by in stations:
                    ex = ax + (bx - ax) * user_scale
                    ey = ay + (by - ay) * user_scale
                    cax, cay = self._model_to_canvas(ax, ay)
                    cex, cey = self._model_to_canvas(ex, ey)
                    axis_pts_c.append((cax, cay))
                    env_pts_c.append((cex, cey))
                    sv = (bx - ax) * cw_nx + (by - ay) * cw_ny
                    signed_vals.append(sv)

                # Draw preenchimento do diagrama (área hachurada translúcida)
                if len(axis_pts_c) >= 2 and len(env_pts_c) >= 2:
                    # Criar polígono: eixo → envelope → eixo (invertido)
                    polygon_pts = []
                    for cax, cay in axis_pts_c:
                        polygon_pts.extend([cax, cay])
                    for cex, cey in reversed(env_pts_c):
                        polygon_pts.extend([cex, cey])
                    
                    if len(polygon_pts) >= 6:
                        # Desenhar preenchimento azul translúcido
                        self.canvas.create_polygon(
                            *polygon_pts,
                            fill="#3b82f6",
                            stipple="gray50",  # Hachurado
                            outline="",
                            tags="diagram"
                        )
                        
                        # Desenhar contorno azul
                        self.canvas.create_line(
                            *[c for pt in env_pts_c for c in pt],
                            fill=color,
                            width=2,
                            smooth=True,
                            tags="diagram"
                        )
                
                # Draw axis baseline (dashed grey)
                axis_flat = [c for pt in axis_pts_c for c in pt]
                if len(axis_flat) >= 4:
                    self.canvas.create_line(*axis_flat, fill="#9ca3af", width=1,
                                            dash=(3, 3), tags="diagram")

                # Value annotations: extremities + maximum
                if signed_vals:
                    # Initial extremity (i=0)
                    if abs(signed_vals[0]) > 1e-9:
                        ax, ay, bx, by = stations[0]
                        ex = ax + (bx - ax) * user_scale
                        ey = ay + (by - ay) * user_scale
                        lx = (ax + ex) / 2
                        ly = (ay + ey) / 2
                        clx, cly = self._model_to_canvas(lx, ly)
                        sign = "+" if signed_vals[0] >= 0 else ""
                        lbl = f"{sign}{signed_vals[0]:.3g} {unit}"
                        self.canvas.create_text(
                            clx, cly, text=lbl,
                            fill=color, font=("Segoe UI", 8, "bold"),
                            tags="diagram"
                        )
                    
                    # Final extremity (i=-1)
                    if abs(signed_vals[-1]) > 1e-9:
                        ax, ay, bx, by = stations[-1]
                        ex = ax + (bx - ax) * user_scale
                        ey = ay + (by - ay) * user_scale
                        lx = (ax + ex) / 2
                        ly = (ay + ey) / 2
                        clx, cly = self._model_to_canvas(lx, ly)
                        sign = "+" if signed_vals[-1] >= 0 else ""
                        lbl = f"{sign}{signed_vals[-1]:.3g} {unit}"
                        self.canvas.create_text(
                            clx, cly, text=lbl,
                            fill=color, font=("Segoe UI", 8, "bold"),
                            tags="diagram"
                        )
                    
                    # Maximum absolute value (if not at extremities)
                    max_i = max(range(len(signed_vals)), key=lambda i: abs(signed_vals[i]))
                    max_sv = signed_vals[max_i]
                    if abs(max_sv) > 1e-9 and max_i != 0 and max_i != len(signed_vals) - 1:
                        ax, ay, bx, by = stations[max_i]
                        ex = ax + (bx - ax) * user_scale
                        ey = ay + (by - ay) * user_scale
                        lx = (ax + ex) / 2
                        ly = (ay + ey) / 2
                        clx, cly = self._model_to_canvas(lx, ly)
                        sign = "+" if max_sv >= 0 else ""
                        lbl = f"MAX: {sign}{max_sv:.3g} {unit}"
                        self.canvas.create_text(
                            clx, cly, text=lbl,
                            fill=color, font=("Segoe UI", 9, "bold"),
                            tags="diagram", anchor="center"
                        )

            # Destaque visual de rótulas foi removido


        # Desenhar reações de apoio nos nós com supports
        if key != "deformation" and base in self._reactions_data:
            reactions = self._reactions_data[base]
            node_map = {n["id"]: (n["x"], n["y"]) for n in self.nodes}
            
            for nid, (rx, ry, mz) in reactions.items():
                if nid not in node_map:
                    continue
                nx, ny = node_map[nid]
                cnx, cny = self._model_to_canvas(nx, ny)
                
                # Preparar texto das reações (apenas valores significativos)
                lines = []
                if abs(rx) > 1e-6:
                    lines.append(f"Rx={rx:+.2f}")
                if abs(ry) > 1e-6:
                    lines.append(f"Ry={ry:+.2f}")
                if abs(mz) > 1e-6:
                    lines.append(f"Mz={mz:+.2f}")
                
                if lines:
                    text = "\\n".join(lines)
                    
                    # Desenhar fundo amarelo claro
                    temp_id = self.canvas.create_text(
                        cnx + 20, cny + 15, text=text,
                        anchor="w", fill="#000000",
                        font=("Segoe UI", 7)
                    )
                    bbox = self.canvas.bbox(temp_id)
                    self.canvas.delete(temp_id)
                    
                    if bbox:
                        self.canvas.create_rectangle(
                            bbox[0] - 2, bbox[1] - 1, bbox[2] + 2, bbox[3] + 1,
                            fill="#ffffcc", outline="#666666", width=1,
                            tags="diagram"
                        )
                    
                    self.canvas.create_text(
                        cnx + 20, cny + 15, text=text,
                        anchor="w", fill="#000000",
                        font=("Segoe UI", 7, "bold"), tags="diagram"
                    )

        # Legend label (top-left)
        canvas_w = max(self.canvas.winfo_width(), 200)
        case_lbl = self.analysis_case_var.get()
        iso_lbl = " + isoladores" if self.with_isolators_var.get() else ""
        legend = f"{label_map[key]}  [{case_lbl}{iso_lbl}]  escala×{user_scale}"
        if key != "deformation":
            legend += f"  [{unit}]"
        self.canvas.create_text(
            10, 10, text=legend, anchor="nw",
            fill=color, font=("Segoe UI", 9, "bold"), tags="diagram"
        )

    def _draw_structure(self) -> None:
        self.canvas.delete("all")
        self.drag_preview_line_id = None
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 200)
        if not self.nodes:
            # No nodes: reset viewport to default (grid stays locked)
            self.view_transform = {
                "cx": 0.0,
                "cy": 0.0,
                "s": 40.0 * self.zoom_canvas,
                "px_center": w / 2,
                "py_center": h / 2,
            }
            self._desenhar_grade(w, h)
            self.canvas.create_text(w / 2, h / 2, text="Adicione nós para visualizar a estrutura", fill="#6b7280")
            self.node_pix_map = {}
            return
        
        xs = [n["x"] for n in self.nodes]
        ys = [n["y"] for n in self.nodes]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        dx = max(max_x - min_x, 1e-9)
        dy = max(max_y - min_y, 1e-9)
        
        # VIEWPORT LOCK: Grid is completely fixed - always use stored viewport
        # Never auto-fit unless user explicitly clicks "Reset Zoom"
        cx = self.view_transform["cx"]
        cy = self.view_transform["cy"]
        s = self.view_transform["s"]
        px_center = w / 2
        py_center = h / 2
        
        # Update px_center/py_center in stored transform for next draws
        self.view_transform["px_center"] = px_center
        self.view_transform["py_center"] = py_center
        
        node_pix: dict[int, tuple[float, float]] = {}
        for n in self.nodes:
            px = px_center + (n["x"] - cx) * s
            py = py_center - (n["y"] - cy) * s
            node_pix[n["id"]] = (px, py)
        
        self._desenhar_grade(w, h)
        self.canvas.create_rectangle(20, 20, w - 20, h - 20, outline="#d1d5db")
        
        try:
            passo = float(self.passo_grade_var.get())
        except ValueError:
            passo = 0.0
        
        if self.snap_ativo_var.get() and passo > 0 and s > 0:
            passo_px = passo * s
            if passo_px >= 12:
                x_ini = px_center + (min_x - cx) * s
                x_fim = px_center + (max_x - cx) * s
                y_ini = py_center - (max_y - cy) * s
                y_fim = py_center - (min_y - cy) * s
                kx_ini = int(min_x / passo) - 2
                kx_fim = int(max_x / passo) + 2
                ky_ini = int(min_y / passo) - 2
                ky_fim = int(max_y / passo) + 2
                for kx in range(kx_ini, kx_fim + 1):
                    xv = kx * passo
                    pxg = px_center + (xv - cx) * s
                    self.canvas.create_line(pxg, y_ini - 20, pxg, y_fim + 20, fill="#eef2f7")
                for ky in range(ky_ini, ky_fim + 1):
                    yv = ky * passo
                    pyg = py_center - (yv - cy) * s
                    self.canvas.create_line(x_ini - 20, pyg, x_fim + 20, pyg, fill="#eef2f7")
        
        self.view_transform = {
            "cx": cx,
            "cy": cy,
            "s": s,
            "px_center": px_center,
            "py_center": py_center,
        }
        self.node_pix_map = node_pix
        
        # Verificar se há diagrama ativo para ocultar anotações
        diagram_active = (self.diagram_mode_var.get() != "Nenhum" and 
                         self._active_diagram_base and 
                         self._active_diagram_base in self._diagram_data)
        
        for e in self.elements:
            p1 = node_pix.get(e["n1"])
            p2 = node_pix.get(e["n2"])
            if not p1 or not p2:
                continue
            # FASE 3: Highlight selected elements (selection_mode or canvas Selecionar)
            sel = e["id"] in self.selected_elements_visual or e["id"] in self.canvas_sel_elems
            color = "#fbbf24" if sel else "#1f4f8c"
            width = 5 if sel else 3
            self.canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill=color, width=width)
            
            # Ocultar cargas e labels quando diagrama está ativo
            if not diagram_active:
                q_u = float(e.get("q_dist", 0.0))
                self._desenhar_carga_distribuida(p1, p2, q_u)
                mx = (p1[0] + p2[0]) / 2
                my = (p1[1] + p2[1]) / 2
                self.canvas.create_text(mx + 12, my - 10, text=f"B{e['id']}", fill=color, font=("Segoe UI", 9, "bold"))
        
        for iso in self.isolators:
            node_id = iso.get("support_node")
            if node_id is None:
                continue
            p = node_pix.get(node_id)
            if not p:
                continue
            mx, my = p[0], p[1] + 16
            self.canvas.create_oval(mx - 5, my - 5, mx + 5, my + 5, fill="#ef4444", outline="#b91c1c")
        for n in self.nodes:
            px, py = node_pix[n["id"]]
            node_fill = "#e63946" if n["id"] in self.canvas_sel_nodes else "#111827"
            self.canvas.create_oval(px - 5, py - 5, px + 5, py + 5, fill=node_fill, outline=node_fill)
            
            # Ocultar labels e cargas quando diagrama está ativo
            if not diagram_active:
                self.canvas.create_text(px + 12, py - 12, text=f"N{n['id']} ({self._format_num(n['x'])},{self._format_num(n['y'])})", anchor="w", fill="#111827")
                fx, fy, mz = self.nodal_loads.get(n["id"], (0.0, 0.0, 0.0))
                self._desenhar_cargas_nodais(px, py, fx, fy, mz)
            
            ux, uy, rz = self.supports.get(n["id"], (0, 0, 0))
            self._desenhar_apoio(px, py, ux, uy, rz)
        self.canvas.create_text(
            w - 12,
            14,
            text=f"Zoom tela: {self.zoom_canvas:.2f}x",
            anchor="e",
            fill="#64748b",
            font=("Segoe UI", 9),
        )
        # Draw force-diagram / deformation overlay (if active)
        self._draw_diagram_overlay()
    
    
    def _build_solver_input_text(self) -> str:
        """
        Gera o arquivo de entrada no formato legacy (readMode=2) consumido pelo solver C++ atual.
        
        REGRAS DE CÁLCULO (conforme instruções de análise estrutural):
        
        1. CARGAS DISTRIBUÍDAS:
           - Retangular (q uniforme): F = q·L aplicada no centro (L/2)
           - Triangular (q_i a q_j): Forças nodais equivalentes:
             * Nó i: F_i = L·(2·q_i + q_j)/6
             * Nó j: F_j = L·(q_i + 2·q_j)/6
           
        2. DIAGRAMAS ESPERADOS:
           - Cortante: Reta (sem carga) → Inclinada (unif.) → Parábola 2° (triang.)
           - Momento: Reta (cortante const.) → Parábola 2° (unif.) → Parábola 3° (triang.)
        
        3. DEFORMADA:
           - Momento (+): Concavidade para cima
           - Momento (-): Concavidade para baixo
           - Rótulas: M = 0, permite quebra de inclinação
        """
        if not self.nodes:
            raise ValueError("Adicione ao menos um nó.")
        if not self.elements:
            raise ValueError("Adicione ao menos um elemento.")
        nodes = sorted(self.nodes, key=lambda x: x["id"])
        elements = sorted(self.elements, key=lambda x: x["id"])
        isolators = self._isoladores_resolvidos()
        
        lines: list[str] = []
        lines.append("Read mode - 1 automatic processing | 2 pre-processing")
        lines.append(self.read_mode_var.get().strip() or "2")
        lines.append("Number of nodes")
        lines.append(str(len(nodes)))
        lines.append("List of nodes")
        for n in nodes:
            lines.append(f"{n['id']} {self._format_num(n['x'])} {self._format_num(n['y'])}")
        lines.append("Number of Elements")
        lines.append(str(len(elements)))
        lines.append("List of elements")
        for e in elements:
            lines.append(f"{e['id']} {e['n1']} {e['n2']}")
        lines.append("Elasticity modulus [kPa]")
        lines.append(self.mod_e_var.get().strip() or "1.0")
        lines.append("Shear modulus [kPa]")
        lines.append(self.mod_g_var.get().strip() or "1.0")
        lines.append("Elements areas [m2]")
        for e in elements:
            area, _ = self._get_elem_section_props(e)
            lines.append(f"{e['id']} {self._format_num(area)}")
        lines.append("Elements inertia [m4]")
        for e in elements:
            _, inertia = self._get_elem_section_props(e)
            lines.append(f"{e['id']} {self._format_num(inertia)}")
        lines.append("Elements elasticity [kPa]")
        for e in elements:
            elem_e, _ = self._get_elem_material_props(e)
            lines.append(f"{e['id']} {self._format_num(elem_e)}")
        lines.append("Elements shear modulus [kPa]")
        for e in elements:
            _, elem_g = self._get_elem_material_props(e)
            lines.append(f"{e['id']} {self._format_num(elem_g)}")
        lines.append("Fixitie(s)")
        for n in nodes:
            ux, uy, rz = self.supports.get(n["id"], (0, 0, 0))
            lines.append(f"{n['id']} {ux} {uy} {rz}")
        
        # PASSO 2: Cargas distribuídas uniformes
        lines.append("Distributed loads [kN/m]")
        for e in elements:
            q_u = e.get("q_dist", 0.0)
            lines.append(f"{e['id']} {self._format_num(q_u)} {self._format_num(q_u)}")
        
        # PASSO 3: Cargas nodais - apenas as definidas pelo usuário
        # (cargas triangulares agora são tratadas diretamente pelo C++ via w1 e w2)
        lines.append("Nodal loads [kN]")
        for n in nodes:
            # Cargas definidas pelo usuário
            fx_user, fy_user, mz_user = self.nodal_loads.get(n["id"], (0.0, 0.0, 0.0))
            lines.append(f"{n['id']} {self._format_num(fx_user)} {self._format_num(fy_user)} {self._format_num(mz_user)}")
        lines.append("Zoom Factor Deformability")
        lines.append(self.zoom_def_var.get().strip() or "1")
        lines.append("Zoom Factor Normal Force")
        lines.append(self.zoom_n_var.get().strip() or "1")
        lines.append("Zoom Factor Shear Force")
        lines.append(self.zoom_v_var.get().strip() or "1")
        lines.append("Zoom Factor Bending Moment")
        lines.append(self.zoom_m_var.get().strip() or "1")
        
        # PASSO 4: Element releases - removidos (sem suporte a rótulas)
        lines.append("Element releases")
        for e in elements:
            # Formato: elem_id  i_ux i_uy i_rz  j_ux j_uy j_rz
            # Todos 0 (sem libertações)
            lines.append(f"{e['id']} 0 0 0 0 0 0")
        
        lines.append("Number of Isolators")
        lines.append(str(len(isolators)))
        lines.append("Isolator Properties (element ID | k1 [kN/m] | k2 [kN/m] | Fy [kN] [FPS W R])")
        for i in isolators:
            linha = f"{i['element_id']} {self._format_num(i['k1'])} {self._format_num(i['k2'])} {self._format_num(i['fy'])}"
            if i.get("fps", False):
                linha += f" FPS {self._format_num(float(i.get('w', 0.0)))} {self._format_num(float(i.get('r', 0.0)))}"
            lines.append(linha)
        
        # PASSO 5: Massas nodais
        lines.append("Nodal masses [kg]")
        for n in nodes:
            massa = self.massas_nodais.get(n["id"], 0.0)
            lines.append(f"{n['id']} {self._format_num(massa)}")
        return "\n".join(lines) + "\n"

    def _build_structured_input_text(self) -> str:
        """Gera input no formato estruturado (seções [1]..[8]) solicitado."""
        if not self.nodes:
            raise ValueError("Adicione ao menos um nó.")
        if not self.elements:
            raise ValueError("Adicione ao menos um elemento.")

        nodes = sorted(self.nodes, key=lambda x: x["id"])
        elements = sorted(self.elements, key=lambda x: x["id"])
        isolators = self._isoladores_resolvidos()

        # Coletar TODOS os materiais e seções únicos usados pelos elementos
        used_material_ids = set()
        used_section_ids = set()
        for e in elements:
            mat_id = e.get("material_id")
            sec_id = e.get("section_id")
            if mat_id:
                used_material_ids.add(mat_id)
            if sec_id:
                used_section_ids.add(sec_id)
        
        # Criar mapeamento material_id → índice numérico (ID no arquivo)
        material_map = {}  # {material_id_str: numeric_id}
        materials_list = []
        for idx, mat_id in enumerate(sorted(used_material_ids), start=1):
            mat = self.element_repo.materials.get(mat_id)
            if mat:
                material_map[mat_id] = idx
                materials_list.append((idx, mat))
        
        # Criar mapeamento section_id → índice numérico (ID no arquivo)
        section_map = {}  # {section_id_str: numeric_id}
        sections_list = []
        for idx, sec_id in enumerate(sorted(used_section_ids), start=1):
            sec = self.element_repo.sections.get(sec_id)
            if sec:
                section_map[sec_id] = idx
                sections_list.append((idx, sec))

        lines: list[str] = []
        lines.append("#########################################################################")
        lines.append("# ARQUIVO DE ENTRADA ESTRUTURAL")
        lines.append("#########################################################################\n")

        lines.append("[1] PARÂMETROS_GERAIS")
        lines.append("   TIPO_ANALISE:  NAO_LINEAR_FISICA (Isoladores)")
        lines.append("   GRAUS_LIBERDADE: X, Y, RZ\n")

        lines.append("# -----------------------------------------------------------------------\n")
        lines.append("[2] MATERIAIS")
        
        # Listar TODOS os materiais usados
        if materials_list:
            for mat_idx, mat in materials_list:
                lines.append(f"   ID: {mat_idx}")
                lines.append(f"   NOME: \"{mat.name}\"")
                lines.append(f"   E:     {mat.E}")
                lines.append(f"   v:     {mat.nu}")
                if mat_idx < len(materials_list):  # Adicionar linha em branco entre materiais
                    lines.append("")
        else:
            # Fallback se não houver materiais
            lines.append("   ID: 1")
            lines.append("   NOME: \"Material_Padrão\"")
            lines.append("   E:     200000.0")
            lines.append("   v:     0.2")
        lines.append("")

        lines.append("# -----------------------------------------------------------------------\n")
        lines.append("[3] SEÇÕES_TRANSVERSAIS")
        
        # Listar TODAS as seções usadas
        if sections_list:
            for sec_idx, sec in sections_list:
                lines.append(f"   ID: {sec_idx}")
                lines.append(f"   NOME: \"{sec.name}\"")
                lines.append(f"   A:  {self._format_num(sec.A)}")
                lines.append(f"   Iz: {self._format_num(sec.Iz)}")
                if sec_idx < len(sections_list):  # Adicionar linha em branco entre seções
                    lines.append("")
        else:
            # Fallback se não houver seções
            lines.append("   ID: 1")
            lines.append("   NOME: \"Seção_Padrão\"")
            lines.append("   A:  0.05")
            lines.append("   Iz: 8.333e-6")
        lines.append("")

        lines.append("# -----------------------------------------------------------------------\n")
        lines.append("[4] NÓS (GEOMETRIA)")
        lines.append("   NO_ID |  X (m) |  Y (m)")
        for n in nodes:
            lines.append(f"     {n['id']}   |  {self._format_num(n['x'])}  |  {self._format_num(n['y'])}")
        lines.append("\n# -----------------------------------------------------------------------\n")

        lines.append("[5] BARRAS (CONECTIVIDADE)")
        lines.append("   BARRA_ID | NO_A | NO_B | MAT_ID | SEC_ID | COMPRIMENTO")
        # Criar dicionário de nós para busca rápida
        nodes_dict = {n['id']: n for n in nodes}
        for e in elements:
            # Obter IDs numéricos corretos para este elemento
            mat_id_str = e.get("material_id")
            sec_id_str = e.get("section_id")
            mat_id_num = material_map.get(mat_id_str, 1)
            sec_id_num = section_map.get(sec_id_str, 1)
            
            # Calcular comprimento real do elemento
            n1_data = nodes_dict.get(e['n1'])
            n2_data = nodes_dict.get(e['n2'])
            if n1_data and n2_data:
                import math
                dx = n2_data['x'] - n1_data['x']
                dy = n2_data['y'] - n1_data['y']
                length = math.sqrt(dx*dx + dy*dy)
                length_str = self._format_num(length)
            else:
                length_str = "-"
            lines.append(f"       {e['id']}    |   {e['n1']}  |   {e['n2']}  |    {mat_id_num}   |    {sec_id_num}   |  {length_str}")
        lines.append("\n# -----------------------------------------------------------------------\n")

        lines.append("[6] LIBERAÇÕES (RÓTULAS) - REMOVIDO")
        lines.append("   Não há suporte para rótulas nesta versão")
        lines.append("       0    |    -        | -")
        lines.append("\n# -----------------------------------------------------------------------\n")

        lines.append("[7] VINCULAÇÕES RÍGIDAS (APOIOS)")
        lines.append("# NO_ID | DX | DY | RZ")
        for n in nodes:
            ux, uy, rz = self.supports.get(n["id"], (0, 0, 0))
            lines.append(f"     {n['id']}   |  {ux} |  {uy} |  {rz}")
        lines.append("\n# -----------------------------------------------------------------------\n")

        lines.append("[7.1] ISOLADORES SÍSMICOS (CUSTOMIZADO)")
        lines.append("   NO_APOIO | ELEM_ID | k1 (kN/m) | k2 (kN/m) | Fy (kN) | TIPO | W (kN) | R (m)")
        if isolators:
            for iso in isolators:
                tipo = "FPS" if iso.get("fps", False) else "BIL"
                w = self._format_num(float(iso.get("w", 0.0))) if iso.get("fps", False) else "0"
                r = self._format_num(float(iso.get("r", 0.0))) if iso.get("fps", False) else "0"
                lines.append(
                    f"      {iso['support_node']}     |    {iso['element_id']}    |   {self._format_num(iso['k1'])}   |   {self._format_num(iso['k2'])}  |   {self._format_num(iso['fy'])}  |   {tipo}   |   {w}   |  {r}"
                )
        else:
            lines.append("      0      |    0     |     0.0    |     0.0    |    0.0  |    -   |   0.0  |  0.0")
        lines.append("")

        lines.append("# -----------------------------------------------------------------------\n")
        lines.append("[7.2] MASSAS NODAIS (kg)")
        lines.append("   NO_ID | MASSA (kg)")
        massa_rows = []
        for n in nodes:
            massa = self.massas_nodais.get(n["id"], 0.0)
            if abs(massa) > 1e-12:
                massa_rows.append((n["id"], massa))
        if massa_rows:
            for node_id, massa in massa_rows:
                lines.append(f"     {node_id}   |  {self._format_num(massa)}")
        else:
            lines.append("      0    |   0.0")
        lines.append("")

        lines.append("# -----------------------------------------------------------------------\n")
        lines.append("[8] CARREGAMENTOS\n")
        lines.append("   # [8.1] Cargas Uniformes")
        lines.append("   TYPE: MEMBER_LOAD_UNIFORM")
        lines.append("   BARRA_ID | DIREÇÃO | VALOR (kN/m)")
        any_load = False
        for e in elements:
            q = e.get("q_dist", 0.0)
            if abs(q) < 1e-9:
                continue
            any_load = True
            lines.append(f"       {e['id']}    | GLOBAL_Y |   {self._format_num(q)}")
        if not any_load:
            lines.append("       0    |    -    |   0.00")
        lines.append("\n   # [8.2] Cargas Nodais")
        lines.append("   TYPE: NODE_LOAD")
        lines.append("   NO_ID | FX (kN) | FY (kN) | MZ (kNm)")
        nodal_rows = []
        for n in nodes:
            fx, fy, mz = self.nodal_loads.get(n["id"], (0.0, 0.0, 0.0))
            if abs(fx) > 1e-12 or abs(fy) > 1e-12 or abs(mz) > 1e-12:
                nodal_rows.append((n["id"], fx, fy, mz))
        if nodal_rows:
            for node_id, fx, fy, mz in nodal_rows:
                lines.append(f"     {node_id}   |  {self._format_num(fx)}  |   {self._format_num(fy)}  |   {self._format_num(mz)}")
        else:
            lines.append("      0    |   0.0   |   0.0   |   0.0")
        lines.append("\n   # [8.3] Cargas Triangulares (Zeradas)")
        lines.append("   TYPE: MEMBER_LOAD_TRAPEZOIDAL")
        lines.append("   BARRA_ID | DIREÇÃO | Wa (kN/m) | Wb (kN/m) | Dist_A | Dist_B")
        lines.append("       0    |    -    |    0.00   |    0.00   |  0.00  |  0.00\n")

        lines.append("#########################################################################")
        lines.append("# FIM DO ARQUIVO")
        lines.append("#########################################################################")
        return "\n".join(lines) + "\n"
    def _get_elem_section_props(self, e: dict) -> tuple:
        """Return (area, inertia) for an element dict by looking up its section in the repo."""
        sec_id = e.get("section_id")
        if not sec_id and e.get("id") is not None:
            try:
                repo_elem = self.element_repo.get_element(int(e["id"]))
                if repo_elem is not None:
                    sec_id = repo_elem.section_id
            except Exception:
                pass
        if sec_id:
            sec = self.element_repo.sections.get(sec_id)
            if sec is not None:
                return sec.A, sec.Iz
        # Fallback: try elem-level keys (legacy dicts that carried area/inertia directly)
        if "area" in e and "inertia" in e:
            return float(e["area"]), float(e["inertia"])
        # Last resort: use the sidebar entry vars
        try:
            return float(self.elem_area_var.get()), float(self.elem_inertia_var.get())
        except (ValueError, AttributeError):
            return 0.01, 8.333e-6

    def _get_elem_material_props(self, e: dict) -> tuple[float, float]:
        """Return (E, G) for an element by material assignment, with global fallback."""
        mat_id = e.get("material_id")
        if not mat_id and e.get("id") is not None:
            try:
                repo_elem = self.element_repo.get_element(int(e["id"]))
                if repo_elem is not None:
                    mat_id = repo_elem.material_id
            except Exception:
                pass

        if mat_id:
            mat = self.element_repo.materials.get(mat_id)
            if mat is not None:
                return float(mat.E), float(mat.G)

        try:
            return float(self.mod_e_var.get()), float(self.mod_g_var.get())
        except (ValueError, AttributeError):
            return 1.0, 1.0

    def save_model_input(self) -> None:
        try:
            text = self._build_structured_input_text()
        except ValueError as exc:
            messagebox.showwarning("Salvar modelo", str(exc))
            return
        name = self.model_file_name_var.get().strip() or "modelo_visual.txt"
        if not name.lower().endswith(".txt"):
            name += ".txt"
        self.input_dir.mkdir(parents=True, exist_ok=True)
        file_path = self.input_dir / name
        file_path.write_text(text, encoding="utf-8")
        self._refresh_input_files()
        self.input_var.set(name)
        messagebox.showinfo("Salvar modelo", f"Arquivo salvo em:\n{file_path}")

    def _guardar_estrutura_input(self) -> None:
        """Save current model in both structured and C++-compatible formats."""
        try:
            text = self._build_structured_input_text()
        except Exception as exc:
            msg = str(exc)
            if hasattr(self, "lbl_save_status"):
                self.lbl_save_status.config(text=f"Erro: {msg}", fg="#dc2626")
            messagebox.showwarning("Guardar estrutura", msg)
            return
        
        name = self.model_file_name_var.get().strip() or "modelo_visual.txt"
        if not name.lower().endswith(".txt"):
            name += ".txt"
        
        self.input_dir.mkdir(parents=True, exist_ok=True)
        file_path = self.input_dir / name
        file_path.write_text(text, encoding="utf-8")

        # Save legacy solver input used by C++ backend
        legacy_name = f"{Path(name).stem}_legacy.txt"
        legacy_text = self._build_solver_input_text()
        (self.input_dir / legacy_name).write_text(legacy_text, encoding="utf-8")

        # Save re-openable full model snapshot next to input files
        snapshot_path = self.input_dir / f"{Path(name).stem}.structrun"
        try:
            import json
            with open(snapshot_path, "w", encoding="utf-8") as fh:
                json.dump(self._build_model_snapshot(), fh, indent=2, ensure_ascii=False)
        except Exception:
            pass
        
        # Also generate C++-compatible version
        self._gerar_arquivo_cpp_compativel(name)
        
        # Refresh then force-select the saved file in the Input combobox
        self._refresh_input_files()
        self.input_var.set(name)
        if hasattr(self, "cmb_inputs"):
            files = sorted([p.name for p in self.input_dir.glob("*.txt")])
            self.cmb_inputs["values"] = files
            self.cmb_inputs.set(name)
        if hasattr(self, "lbl_save_status"):
            self.lbl_save_status.config(text=f"Guardado: {name} + {legacy_name} + {snapshot_path.name}", fg="#16a34a")
        self.status_label.config(text=f"Estrutura guardada → InputStructures/{name}")
    
    def _gerar_arquivo_cpp_compativel(self, original_filename: str) -> None:
        """Generate C++-compatible version of the saved model."""
        try:
            E = float(self.mod_e_var.get())
            G = float(self.mod_g_var.get())
            zoom_d = float(self.zoom_def_var.get())
            zoom_n = float(self.zoom_n_var.get())
            zoom_v = float(self.zoom_v_var.get())
            zoom_m = float(self.zoom_m_var.get())
        except ValueError:
            return  # Falha silenciosa se parâmetros inválidos
        
        # Prepare node and element data
        nodes = {n["id"]: (n["x"], n["y"]) for n in self.nodes}
        elements = {}
        for elem in self.elements:
            elements[elem["id"]] = (elem["n1"], elem["n2"])
        
        # Get areas and inertias (use default if not set)
        areas = {}
        inertias = {}
        for elem in self.elements:
            elem_id = elem["id"]
            areas[elem_id] = elem.get("area", 0.01)
            inertias[elem_id] = elem.get("inertia", 8.333e-6)

        isolators = self._isoladores_resolvidos()
        
        # Generate filename for C++ version (same name as original)
        cpp_filename = original_filename.replace(".txt", "_cpp.txt")
        
        try:
            self.input_generator.generate_mode2_preprocessing(
                filename=cpp_filename,
                nodes=nodes,
                elements=elements,
                E=E,
                G=G,
                areas=areas,
                inertias=inertias,
                fixities=self.supports,
                distributed_loads={},  # TODO: add from UI if needed
                nodal_loads=self.nodal_loads,
                nodal_masses=self.massas_nodais,
                zoom_factors=(zoom_d, zoom_n, zoom_v, zoom_m),
                isolators=isolators,
            )
        except Exception as e:
            print(f"Aviso: Não foi possível gerar arquivo C++ compatível: {e}")
            pass
    def configure_cmake(self) -> None:
        self.build_dir.mkdir(parents=True, exist_ok=True)
        command = ["cmake", "..", "-DCMAKE_BUILD_TYPE=Debug"]
        self._run_background("Configuração CMake", command, self.build_dir)
    def build_project(self) -> None:
        if not self.build_dir.exists():
            messagebox.showinfo("Compilação", "A pasta build não existe. Rode 'Configurar CMake' primeiro.")
            return
        command = ["cmake", "--build", ".", "--config", "Debug"]
        self._run_background("Compilação", command, self.build_dir)
    def run_exe(self, exe_name: str) -> None:
        exe = self.debug_dir / exe_name
        if not exe.exists():
            messagebox.showwarning("Executável não encontrado", f"Não encontrei {exe_name}. Compile o projeto primeiro.")
            return
        self._run_background(f"Execução {exe_name}", [str(exe)], self.debug_dir)

    def run_python_solver(self) -> None:
        """
        Executa o solver Python (solver_python.py) - Análise estrutural completa.
        
        Resolve pórticos planos e vigas usando Método da Rigidez Direta (DSM).
        Suporta múltiplos materiais/seções, rótulas, isoladores sísmicos.
        
        Pode usar:
        - Python puro: solver_python.py (novo, completo)
        - C++ backend: StructRun.exe (para análises não-lineares)
        """
        
        # Validação de entrada
        if not self.nodes or not self.elements:
            messagebox.showwarning("Solver Python", "Adicione nós e elementos antes de resolver.")
            return
        
        # DECISÃO: Usar C++ backend ou Python puro?
        use_cpp = self.use_cpp_backend_var.get()
        
        if use_cpp:
            # ═══════════════════════════════════════════════════════════════════
            # MODO C++ BACKEND: Usa StructRun.exe para cálculos precisos
            # ═══════════════════════════════════════════════════════════════════
            self._run_python_solver_with_cpp_backend()
        else:
            # ═══════════════════════════════════════════════════════════════════
            # MODO PYTHON PURO: Solver Python nativo (mais rápido para casos simples)
            # ═══════════════════════════════════════════════════════════════════
            self._run_python_solver_pure()

    # ------------------------------------------------------------------
    # Ações rápidas a partir do modelo desenhado
    # ------------------------------------------------------------------
    def generate_input_from_canvas(self) -> None:
        """Gera o .txt completo no formato do solver a partir do modelo atual."""
        name = self.model_file_name_var.get().strip() or "temp_solver_input.txt"
        if not name.lower().endswith(".txt"):
            name += ".txt"
        self.model_file_name_var.set(name)
        try:
            # Salva formato estruturado + arquivo legacy + snapshot reabrível
            self._guardar_estrutura_input()
            legacy_name = f"{Path(name).stem}_legacy.txt"
            self.log_queue.put(f"[input] Gerado arquivo: {name} (estruturado) + {legacy_name} (legacy solver)\n")
            self._refresh_input_files()
            self.input_var.set(name)
        except Exception as exc:
            messagebox.showerror("Gerar input", f"Erro ao gerar input: {exc}")

    def run_cpp_from_canvas(self) -> None:
        """Força backend C++ e executa solver usando o modelo atual desenhado."""
        self.use_cpp_backend_var.set(True)
        # Garante que o input existe antes de chamar o fluxo unificado
        self.generate_input_from_canvas()
        self.run_python_solver()
    
    def processar_com_main_cpp(self) -> None:
        """Process current canvas model with C++ and load diagrams immediately."""
        self.run_cpp_from_canvas()

    def _find_structrun_exe(self) -> Path | None:
        """Locate StructRun executable in known build locations."""
        candidates = [
            self.debug_dir / "StructRun.exe",
            self.build_dir / "StructRun.exe",
            self.project_dir / "back" / "structrun-dsm" / "build" / "Debug" / "StructRun.exe",
            self.project_dir / "back" / "structrun-dsm" / "build" / "StructRun.exe",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return None
    
    def _run_python_solver_pure(self) -> None:
        """Solver Python usando solver_python.py (novo - suporta pórticos)"""
        try:
            # Gera arquivo de entrada estruturado
            name = self.model_file_name_var.get().strip() or "temp_solver.txt"
            if not name.lower().endswith(".txt"):
                name += ".txt"
            
            # Salva estrutura no formato estruturado [1]-[8]
            self.model_file_name_var.set(name)
            self._guardar_estrutura_input()
            
            input_file = self.input_dir / name
            if not input_file.exists():
                raise FileNotFoundError(f"Arquivo não encontrado: {input_file}")
            
            self.log_queue.put(f"[solver_py] 🔧 Resolvendo: {name}\n")
            
            # Executa solver_python.py
            solver = StructuralSolver()
            solver.parse_file(str(input_file))  # Passa o caminho completo
            U, R = solver.solve()
            
            if U is None or R is None:
                self.log_queue.put("[solver_py] ❌ Falha na solução (estrutura instável ou matriz singular)\n")
                messagebox.showerror("Solver Python", "Falha ao resolver: estrutura instável ou mal condicionada")
                return
            
            # Mostra resultados no console
            self.log_queue.put("[solver_py] ✓ Solução encontrada!\n")
            self.log_queue.put("[solver_py] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
            self.log_queue.put("[solver_py] 📊 DESLOCAMENTOS NODAIS:\n")
            self.log_queue.put(f"[solver_py] {'Nó':<6} {'Ux (m)':<15} {'Uy (m)':<15} {'θz (rad)':<15}\n")
            self.log_queue.put(f"[solver_py] {'-'*52}\n")
            
            for node_id in sorted(solver.nodes.keys()):
                idx_base = (node_id - 1) * 3
                ux = U[idx_base]
                uy = U[idx_base + 1]
                rz = U[idx_base + 2]
                self.log_queue.put(f"[solver_py] {node_id:<6} {ux:<15.6e} {uy:<15.6e} {rz:<15.6e}\n")
            
            self.log_queue.put("\n[solver_py] ⚡ REAÇÕES DE APOIO:\n")
            self.log_queue.put(f"[solver_py] {'Nó':<6} {'Rx (kN)':<15} {'Ry (kN)':<15} {'Mz (kN·m)':<15}\n")
            self.log_queue.put(f"[solver_py] {'-'*52}\n")
            
            num_reactions = 0
            for node_id in sorted(solver.supports.keys()):
                idx_base = (node_id - 1) * 3
                rx = R[idx_base]
                ry = R[idx_base + 1]
                mz = R[idx_base + 2]
                self.log_queue.put(f"[solver_py] {node_id:<6} {rx:<15.3f} {ry:<15.3f} {mz:<15.3f}\n")
                num_reactions += 1
            
            self.log_queue.put("[solver_py] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
            
            # ═══════════════════════════════════════════════════════════════
            # CALCULAR ESFORÇOS INTERNOS (M, V, N) PARA DIAGRAMAS
            # ═══════════════════════════════════════════════════════════════
            self.log_queue.put("[solver_py] 📐 Calculando esforços internos...\n")
            try:
                forces_data = solver.calculate_all_element_forces(num_stations=11)
                
                # Converter para formato esperado pelo frontend (ax, ay, bx, by)
                diagram_data = {
                    'moment': {},
                    'shear': {},
                    'normal': {}
                }
                
                node_map = {nid: coords for nid, coords in solver.nodes.items()}
                
                for elem_id, elem in solver.elements.items():
                    forces = forces_data.get(elem_id)
                    if not forces:
                        continue
                    
                    n1_coords = node_map[elem['n1']]
                    n2_coords = node_map[elem['n2']]
                    dx = n2_coords[0] - n1_coords[0]
                    dy = n2_coords[1] - n1_coords[1]
                    L = np.sqrt(dx**2 + dy**2)
                    
                    if L < 1e-9:
                        continue
                    
                    # Vetores unitários
                    ux, uy = dx/L, dy/L  # Unitário ao longo do elemento
                    nx, ny = -uy, ux      # Normal (perpendicular, lado esquerdo)
                    
                    stations_M = []
                    stations_V = []
                    stations_N = []
                    
                    for i, pos in enumerate(forces['positions']):
                        # Posição base ao longo do elemento
                        base_x = n1_coords[0] + pos * dx
                        base_y = n1_coords[1] + pos * dy
                        
                        # Momento: desenhar perpendicular ao elemento
                        # M > 0: para baixo (vigas horizontais)
                        M_val = forces['M'][i]  # kN·m (já está em kN)
                        offset_x = M_val * nx
                        offset_y = M_val * ny
                        stations_M.append((base_x, base_y, offset_x, offset_y))
                        
                        # Cortante: desenhar perpendicular ao elemento
                        V_val = forces['V'][i]  # kN (já está em kN)
                        stations_V.append((base_x, base_y, V_val * nx, V_val * ny))
                        
                        # Normal: desenhar ao longo do elemento
                        N_val = forces['N'][i]  # kN (já está em kN)
                        stations_N.append((base_x, base_y, N_val * ux, N_val * uy))
                    
                    diagram_data['moment'][elem_id - 1] = stations_M
                    diagram_data['shear'][elem_id - 1] = stations_V
                    diagram_data['normal'][elem_id - 1] = stations_N
                
                # Armazenar dados de diagrama
                base_name = name.replace('.txt', '')
                self._diagram_data[base_name] = diagram_data
                self._active_diagram_base = base_name
                
                # Armazenar reações
                self._reactions_data[base_name] = {}
                for node_id in sorted(solver.supports.keys()):
                    idx_base = (node_id - 1) * 3
                    rx = R[idx_base]
                    ry = R[idx_base + 1]
                    mz = R[idx_base + 2]
                    self._reactions_data[base_name][node_id] = (rx, ry, mz)
                
                self.log_queue.put(f"[solver_py] ✓ Diagramas gerados: M, V, N\n")
                self.log_queue.put(f"[solver_py] ✓ {len(diagram_data['moment'])} elemento(s) processado(s)\n")
                
            except Exception as e:
                import traceback
                self.log_queue.put(f"[solver_py] ⚠ Erro ao calcular esforços: {e}\n")
                self.log_queue.put(traceback.format_exc() + "\n")
            
            self.log_queue.put("[solver_py] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
            
            # Atualizar canvas para mostrar diagramas
            self.root.after(0, self._draw_structure)
            
            # Plota estrutura deformada (thread separada para não bloquear UI)
            self.log_queue.put("[solver_py] 📈 Gerando gráfico...\n")
            import threading
            def plot_thread():
                try:
                    solver.plot_structure(scale_factor=100)
                except Exception as e:
                    self.log_queue.put(f"[solver_py] ⚠ Erro ao gerar gráfico: {e}\n")
            threading.Thread(target=plot_thread, daemon=True).start()
            
            messagebox.showinfo(
                "Solver Python - Análise Completa",
                f"✓ Solução encontrada!\n\n"
                f"• {len(solver.nodes)} nó(s) resolvido(s)\n"
                f"• {len(solver.elements)} elemento(s) analisado(s)\n"
                f"• {num_reactions} reação(ões) calculada(s)\n\n"
                f"Método: Direct Stiffness Method (DSM)\n"
                f"Suporta: Vigas, Pórticos, Rótulas, Isoladores"
            )
            
        except Exception as exc:
            import traceback
            error_msg = traceback.format_exc()
            self.log_queue.put(f"[solver_py] ❌ Erro: {exc}\n{error_msg}\n")
            messagebox.showerror("Solver Python", f"Erro ao resolver:\n{exc}")
            return
    
    def _run_python_solver_with_cpp_backend(self) -> None:
        """
        Executa solver C++ (StructRun.exe) a partir do modelo atual.
        Mantido para compatibilidade com análises não-lineares.
        """
        try:
            import cpp_results_parser
            
            # Verificar se executável C++ existe
            exe = self._find_structrun_exe()
            if exe is None:
                messagebox.showwarning(
                    "C++ Backend", 
                    "StructRun.exe não encontrado.\n\n"
                    "Por favor, compile o projeto primeiro ou desative a opção 'Usar C++ como backend'."
                )
                return
            
            # PASSO 1: Salvar estrutura atual
            temp_name = self.model_file_name_var.get().strip() or "temp_solver_input.txt"
            if not temp_name.lower().endswith(".txt"):
                temp_name += ".txt"
            
            # Salvar formato estruturado
            original_name = self.model_file_name_var.get()
            self.model_file_name_var.set(temp_name)
            
            try:
                text_struct = self._build_structured_input_text()
                text_legacy = self._build_solver_input_text()
            except Exception as exc:
                messagebox.showerror("C++ Backend", f"Erro ao gerar arquivo de entrada: {exc}")
                self.model_file_name_var.set(original_name)
                return
            
            self.input_dir.mkdir(parents=True, exist_ok=True)
            input_file = self.input_dir / temp_name
            legacy_name = f"{Path(temp_name).stem}_legacy.txt"
            legacy_file = self.input_dir / legacy_name

            input_file.write_text(text_struct, encoding="utf-8")
            legacy_file.write_text(text_legacy, encoding="utf-8")
            
            self.log_queue.put(f"[cpp_backend] ✓ Arquivo de entrada salvo: {temp_name}\n")
            self.log_queue.put(f"[cpp_backend]   {len(self.nodes)} nó(s), {len(self.elements)} elemento(s)\n")
            
            # PASSO 2: Executar StructRun.exe
            self.log_queue.put("[cpp_backend] Iniciando cálculos com StructRun C++...\n")
            self.log_queue.put(f"[cpp_backend] Executável: {exe}\n")
            
            # StructRun.exe espera o nome do arquivo via stdin
            # Ele está em build/Debug/ e busca em ../InputStructures/
            proc = subprocess.run(
                [str(exe)],
                input=legacy_name + "\n",
                cwd=str(self.build_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30
            )
            
            # Mostrar saída do C++ no log (para debug)
            if proc.stdout:
                self.log_queue.put("[cpp_backend] ──── Saída C++ ────\n")
                # Mostrar apenas últimas 20 linhas para não sobrecarregar
                lines = proc.stdout.split('\n')
                for line in lines[-20:]:
                    if line.strip():
                        self.log_queue.put(f"[cpp]   {line}\n")
                self.log_queue.put("[cpp_backend] ────────────────────\n")
            
            if proc.returncode != 0:
                self.log_queue.put(f"[cpp_backend] ✗ Erro ao executar C++: código {proc.returncode}\n")
                if proc.stderr:
                    self.log_queue.put(f"[cpp_backend] Stderr: {proc.stderr}\n")
                messagebox.showerror(
                    "C++ Backend", 
                    f"Erro ao executar StructRun.exe (código {proc.returncode})\n\n"
                    f"Veja o log para detalhes."
                )
                return
            
            self.log_queue.put("[cpp_backend] ✓ Cálculos C++ concluídos\n")
            
            # PASSO 3: Ler arquivo de saída
            # main.cpp gera: "out" + primeira letra maiúscula + resto
            # temp_solver_input.txt → outTemp_solver_input.txt
            output_name = "out" + temp_name[0].upper() + temp_name[1:]
            output_file = self.output_dir / output_name
            
            self.log_queue.put(f"[cpp_backend] Procurando arquivo de saída: {output_name}\n")
            
            if not output_file.exists():
                self.log_queue.put(f"[cpp_backend] ✗ Arquivo não encontrado: {output_file}\n")
                self.log_queue.put("[cpp_backend] Arquivos em OutputStructures/:\n")
                for f in self.output_dir.glob("*"):
                    self.log_queue.put(f"[cpp_backend]   - {f.name}\n")
                messagebox.showerror(
                    "C++ Backend", 
                    f"Arquivo de saída não encontrado: {output_name}\n\n"
                    f"O C++ pode não ter gerado o resultado.\n"
                    f"Veja o log para detalhes."
                )
                return
            
            self.log_queue.put(f"[cpp_backend] ✓ Arquivo de saída encontrado: {output_file.stat().st_size} bytes\n")
            self.log_queue.put("[cpp_backend] Processando resultados...\n")
            
            # 1) Ler resultados brutos do out* (reações + fallback de diagramas)
            results = cpp_results_parser.parse_cpp_output(output_file, self.nodes, self.elements) or {}
            reactions = results.get('reactions', {})
            fallback_diagrams = results.get('diagrams', {})

            # 2) Priorizar diagramas nativos gerados pelo backend C++
            #    (latexMPOutMoment/Shear/Normal + pythonOutDeformation)
            temp_base = temp_name
            self._load_analysis_results(temp_base)
            backend_diagrams = self._diagram_data.get(temp_base, {})

            # 3) Consolidar em base estável para a interface
            base = "cpp_solver"
            diagrams = backend_diagrams if backend_diagrams else fallback_diagrams
            if not diagrams:
                messagebox.showerror(
                    "C++ Backend",
                    "Falha ao processar resultados do C++.\n"
                    "Nenhum diagrama foi encontrado nos arquivos de saída."
                )
                return

            self._diagram_data[base] = diagrams
            self._reactions_data[base] = reactions
            self._active_diagram_base = base

            # Limpar base temporária, mantendo apenas a base consolidada
            if temp_base in self._diagram_data and temp_base != base:
                del self._diagram_data[temp_base]
            if temp_base in self._reactions_data and temp_base != base:
                del self._reactions_data[temp_base]

            # Escolher modo inicial com base nos dados disponíveis
            if diagrams.get("moment"):
                self.diagram_mode_var.set("M")
            elif diagrams.get("shear"):
                self.diagram_mode_var.set("V")
            elif diagrams.get("normal"):
                self.diagram_mode_var.set("N")
            elif diagrams.get("deformation"):
                self.diagram_mode_var.set("Def")
            else:
                self.diagram_mode_var.set("Nenhum")
            self.analysis_case_var.set("Estático")
            
            # Log de resultados
            n_m = len(diagrams.get('moment', {}))
            n_v = len(diagrams.get('shear', {}))
            n_n = len(diagrams.get('normal', {}))
            n_d = len(diagrams.get('deformation', {}))
            n_elem = max(n_m, n_v, n_n, n_d)

            if backend_diagrams:
                self.log_queue.put("[cpp_backend] ✓ Diagramas carregados dos arquivos nativos do C++ (backend)\n")
            else:
                self.log_queue.put("[cpp_backend] ⚠ Usando fallback do parser do arquivo out*\n")
            self.log_queue.put(f"[cpp_backend] ✓ Análise concluída: {n_elem} elemento(s)\n")
            if reactions:
                self.log_queue.put("[cpp_backend] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
                self.log_queue.put("[cpp_backend] REAÇÕES DE APOIO:\n")
                for nid, (rx, ry, rz) in sorted(reactions.items()):
                    self.log_queue.put(f"[cpp_backend]   Nó {nid}: Rx={rx:+.3f} kN, Ry={ry:+.3f} kN, Rz={rz:+.3f} kN·m\n")
                self.log_queue.put("[cpp_backend] ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
            
            # Atualizar interface
            self._show_diagram_controls()
            self._draw_structure()
            
            messagebox.showinfo(
                "Solver C++ Backend", 
                f"✓ Análise estática concluída!\n\n"
                f"• {n_elem} elemento(s) analisado(s)\n"
                f"• {len(reactions)} reação(ões) calculada(s)\n"
                f"• Diagramas: N, V, M, Deformada\n\n"
                f"Método: Direct Stiffness Method (DSM)\n"
                f"Motor: C++ (StructRun.exe)\n"
                f"Visualização: Python\n"
                f"✓ Precisão máxima com cálculos C++"
            )
            
            # Restaurar nome original do modelo
            self.model_file_name_var.set(original_name)
            
        except subprocess.TimeoutExpired:
            self.log_queue.put("[cpp_backend] ✗ Timeout: C++ demorou mais de 30 segundos\n")
            messagebox.showerror(
                "C++ Backend", 
                "Timeout: StructRun.exe demorou mais de 30 segundos.\n\n"
                "A estrutura pode ser muito complexa ou há um erro no C++."
            )
            self.model_file_name_var.set(original_name)
        except ImportError:
            messagebox.showerror(
                "C++ Backend", 
                "Módulo cpp_results_parser não encontrado.\n\n"
                "Desative a opção 'Usar C++ como backend' ou verifique a instalação."
            )
        except Exception as exc:
            self.log_queue.put(f"[cpp_backend] ✗ Erro inesperado: {exc}\n")
            import traceback
            self.log_queue.put(traceback.format_exc())
            messagebox.showerror("C++ Backend", f"Erro ao processar com C++: {exc}")
            # Restaurar nome original se deu erro
            try:
                self.model_file_name_var.set(original_name)
            except:
                pass
    
    def run_structrun(self) -> None:
        exe = self._find_structrun_exe()
        if exe is None:
            messagebox.showwarning("Executável não encontrado", "Não encontrei StructRun.exe. Compile o projeto primeiro.")
            return
        selected = self.input_var.get().strip()
        if not selected:
            messagebox.showwarning("Entrada", "Selecione um arquivo de entrada.")
            return
        input_file = self.input_dir / selected
        if not input_file.exists():
            messagebox.showwarning("Entrada", f"Arquivo não encontrado: {selected}")
            return
        stdin_text = selected + "\n"
        def _after_finish(code: int) -> None:
            if code == 0:
                # Always try to load diagram results on success
                self._load_analysis_results(selected)
            if code != 0 or not self.keep_only_out_var.get():
                return
            removed = self._cleanup_structrun_aux_outputs(selected)
            if removed > 0:
                self.log_queue.put(f"[limpeza] Removidos {removed} arquivo(s) auxiliar(es); mantido out principal.\n")
            else:
                self.log_queue.put("[limpeza] Nenhum arquivo auxiliar para remover neste caso.\n")
            self._refresh_output_files()
        self._run_background("Execução StructRun", [str(exe)], self.build_dir, stdin_text=stdin_text, on_finished=_after_finish)
    def _cleanup_structrun_aux_outputs(self, input_name: str) -> int:
        normalized = input_name.strip()
        if not normalized:
            return 0
        normalized = normalized[0].upper() + normalized[1:]
        prefixes = [
            "pythonOutDeformation",
            "latexMPOutDeformation",
            "latexMPOutMoment",
            "latexMPOutShear",
            "latexMPOutNormal",
        ]
        removed = 0
        for pref in prefixes:
            p = self.output_dir / f"{pref}{normalized}"
            if p.exists() and p.is_file():
                try:
                    p.unlink()
                    removed += 1
                except OSError:
                    pass
        return removed
    def create_input_file(self) -> None:
        source_name = self.template_var.get().strip()
        target_name = self.new_input_name_var.get().strip()
        if not source_name or not target_name:
            messagebox.showwarning("Criar arquivo", "Informe template e nome do novo arquivo.")
            return
        if not target_name.lower().endswith(".txt"):
            target_name += ".txt"
        source = self.input_dir / source_name
        target = self.input_dir / target_name
        if not source.exists():
            messagebox.showwarning("Modelo", "Template selecionado não existe.")
            return
        if target.exists():
            overwrite = messagebox.askyesno("Sobrescrever", f"{target_name} já existe. Deseja sobrescrever?")
            if not overwrite:
                return
        content = source.read_text(encoding="utf-8", errors="replace")
        target.write_text(content, encoding="utf-8")
        self._refresh_input_files()
        self.input_var.set(target_name)
        messagebox.showinfo("Criar arquivo", f"Arquivo criado: {target_name}")
    def open_selected_output(self, _event=None) -> None:
        selection = self.output_list.curselection()
        if not selection:
            return
        name = self.output_list.get(selection[0])
        file_path = self.output_dir / name
        if file_path.exists():
            os.startfile(str(file_path))
    def open_build_dir(self) -> None:
        self.build_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(self.build_dir))
    def open_input_dir(self) -> None:
        self.input_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(self.input_dir))
    def open_output_dir(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(self.output_dir))
    def open_project_dir(self) -> None:
        os.startfile(str(self.project_dir))
    def choose_and_open_file(self) -> None:
        file_path = filedialog.askopenfilename(initialdir=str(self.project_dir))
        if file_path:
            os.startfile(file_path)
def main() -> None:
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    StructRunFrontend(root)
    root.mainloop()
if __name__ == "__main__":
    main()
  