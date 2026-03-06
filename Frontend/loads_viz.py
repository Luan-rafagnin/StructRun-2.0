#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
STRUCTRUN v2.0 - Load Visualization

Desenha indicadores visuais de carregamentos nos elementos.

Suporta:
  - UNIFORM (retangular): carga constante ao longo da barra
  - LINEAR/TRIANGULAR: cargas variáveis (trapézios)

Classes:
  - LoadVisualizer: Desenha setas e formas de cargas no canvas
  - LoadUI: Interface para editar cargas
"""

import tkinter as tk
from typing import Dict, Tuple
from enum import Enum
import math


class LoadType(Enum):
    """Tipos de carregamento"""
    UNIFORM = "uniform"           # Carga constante (por unidade de comprimento)
    LINEAR = "linear"             # Varia linearmente (triangular ou trapezoidal)
    TRIANGULAR = "triangular"     # Triangular (zero em um extremo)
    TRAPEZOIDAL = "trapezoidal"   # Trapezóidal


class LoadVisualizer:
    """
    Desenha indicadores visuais de carregamentos no canvas.
    
    Convenção:
      - UNIFORM: setas paralelas de altura uniforme
      - LINEAR/TRIANGULAR: setas com altura variável (trapézio)
    
    Integração no frontend.py:
      ```python
      # 1. Importar
      from loads_viz import LoadVisualizer, LoadType
      
      # 2. No __init__ do MainWindow
      self.load_viz = LoadVisualizer()
      
      # 3. Em _draw_structure(), após desenhar elementos:
      loads = {
          elem_id: {
              "type": LoadType.UNIFORM,
              "q": -10.0,  # valor/metro, negativo = para baixo
              "q_end": 0.0 (p/ LINEAR)
          },
          ...
      }
      self.load_viz.draw_loads(
          self.canvas, loads, self.elements, self.nodes,
          self.view_transform
      )
      ```
    """
    
    # Estilos
    ARROW_COLOR = "#1976D2"         # Azul (cargas downward)
    ARROW_COLOR_UP = "#388E3C"      # Verde (cargas upward)
    ARROW_WIDTH = 1
    MAX_ARROW_HEIGHT = 30            # Altura máxima das setas em pixels
    N_ARROWS = 4                     # Número de setas por barra
    
    def __init__(self, arrow_color: str = "#1976D2",
                 max_arrow_height: int = 30, n_arrows: int = 4):
        """
        Args:
            arrow_color: Cor das setas de carga
            max_arrow_height: Altura máxima em pixels
            n_arrows: Número de setas a desenhar por barra
        """
        self.arrow_color = arrow_color
        self.arrow_color_up = "#388E3C"
        self.max_arrow_height = max_arrow_height
        self.n_arrows = n_arrows
        self.drawn_items = []
    
    def draw_loads(self, canvas: tk.Canvas,
                  loads: Dict[int, dict],
                  elements: list, nodes: dict,
                  view_transform: dict) -> None:
        """
        Desenhar todas as cargas dos elementos.
        
        Args:
            canvas: Canvas widget
            loads: {elem_id: {type: LoadType, q: float, q_end: float}}
            elements: Lista de elementos
            nodes: {node_id: (x, y)}
            view_transform: Transformação de view
        """
        self.clear_loads(canvas)
        
        canvas_w = canvas.winfo_width()
        canvas_h = canvas.winfo_height()
        
        for elem in elements:
            elem_id = elem["id"]
            
            if elem_id not in loads:
                continue
            
            load_data = loads[elem_id]
            load_type = load_data.get("type", LoadType.UNIFORM)
            q = load_data.get("q", 0.0)
            q_end = load_data.get("q_end", 0.0)
            
            if abs(q) < 1e-6 and abs(q_end) < 1e-6:
                continue  # Carga zero, não desenhar
            
            # Coordenadas dos nós
            n1_id = elem["n1"]
            n2_id = elem["n2"]
            
            if n1_id not in nodes or n2_id not in nodes:
                continue
            
            x1_m, y1_m = nodes[n1_id]
            x2_m, y2_m = nodes[n2_id]
            
            # Converter para canvas
            x1_p, y1_p = self._model_to_canvas(x1_m, y1_m, view_transform,
                                              canvas_w, canvas_h)
            x2_p, y2_p = self._model_to_canvas(x2_m, y2_m, view_transform,
                                              canvas_w, canvas_h)
            
            # Desenhar
            if load_type == LoadType.UNIFORM:
                self._draw_uniform_load(canvas, x1_p, y1_p, x2_p, y2_p, q)
            elif load_type in (LoadType.LINEAR, LoadType.TRIANGULAR):
                self._draw_linear_load(canvas, x1_p, y1_p, x2_p, y2_p, q, q_end)
    
    def _draw_uniform_load(self, canvas: tk.Canvas,
                          x1_p: float, y1_p: float,
                          x2_p: float, y2_p: float,
                          q: float) -> None:
        """Desenhar carregamento uniforme (setas paralelas)"""
        
        # Cor baseada no sinal (para cima ou para baixo)
        color = self.arrow_color_up if q > 0 else self.arrow_COLOR
        
        # Direção da barra
        dx = x2_p - x1_p
        dy = y2_p - y1_p
        length = math.sqrt(dx*dx + dy*dy)
        
        if length < 1e-6:
            return
        
        # Unidade normal à barra
        nx = -dy / length
        ny = dx / length
        
        # Altura das setas (proporcional a |q|, limitada)
        arrow_height = min(self.max_arrow_height, abs(q) * 2)
        
        # Desenhar N setas ao longo da barra
        for i in range(self.n_arrows):
            t = (i + 0.5) / self.n_arrows  # 0.1, 0.3, 0.5, 0.7
            
            # Posição na barra
            px = x1_p + t * dx
            py = y1_p + t * dy
            
            # Ponta da seta (afastada da barra)
            tip_x = px + arrow_height * nx * (1 if q > 0 else -1)
            tip_y = py + arrow_height * ny * (1 if q > 0 else -1)
            
            # Desenhar seta simples (linha + ponta)
            self._draw_arrow_simple(canvas, px, py, tip_x, tip_y, color)
    
    def _draw_linear_load(self, canvas: tk.Canvas,
                         x1_p: float, y1_p: float,
                         x2_p: float, y2_p: float,
                         q: float, q_end: float) -> None:
        """Desenhar carregamento linear (trapézio ou triângulo)"""
        
        # Cor baseada no maior q
        max_q = max(abs(q), abs(q_end))
        color_start = self.arrow_color_up if q > 0 else self.arrow_COLOR
        color_end = self.arrow_color_up if q_end > 0 else self.arrow_COLOR
        
        dx = x2_p - x1_p
        dy = y2_p - y1_p
        length = math.sqrt(dx*dx + dy*dy)
        
        if length < 1e-6:
            return
        
        # Normal à barra
        nx = -dy / length
        ny = dx / length
        
        # Desenhar: conectar bases das setas com linha
        # Parte inferior (na barra)
        points_base = [x1_p, y1_p, x2_p, y2_p]
        
        # Parte superior (pontas das setas)
        h1 = min(self.max_arrow_height, abs(q) * 2)
        h2 = min(self.max_arrow_height, abs(q_end) * 2)
        
        tip1_x = x1_p + h1 * nx * (1 if q > 0 else -1)
        tip1_y = y1_p + h1 * ny * (1 if q > 0 else -1)
        
        tip2_x = x2_p + h2 * nx * (1 if q_end > 0 else -1)
        tip2_y = y2_p + h2 * ny * (1 if q_end > 0 else -1)
        
        # Desenhar trapézio/triângulo
        points = [x1_p, y1_p, x2_p, y2_p, tip2_x, tip2_y, tip1_x, tip1_y]
        
        item_id = canvas.create_polygon(
            points, fill=None, outline=color_start, width=2, dash=(4, 4)
        )
        self.drawn_items.append(item_id)
        
        # Desenhar algumas setas internas para indicar sentido
        for i in range(self.n_arrows):
            t = (i + 0.5) / self.n_arrows
            
            px = x1_p + t * dx
            py = y1_p + t * dy
            
            # Interpolar altura
            h = q + t * (q_end - q)
            arrow_h = min(self.max_arrow_height, abs(h) * 2)
            
            tip_x = px + arrow_h * nx * (1 if h > 0 else -1)
            tip_y = py + arrow_h * ny * (1 if h > 0 else -1)
            
            color = self.arrow_color_up if h > 0 else self.arrow_color
            self._draw_arrow_simple(canvas, px, py, tip_x, tip_y, color)
    
    def _draw_arrow_simple(self, canvas: tk.Canvas,
                          x1: float, y1: float,
                          x2: float, y2: float,
                          color: str) -> None:
        """Desenhar seta simples de (x1,y1) até (x2,y2)"""
        # Linha
        item_id = canvas.create_line(x1, y1, x2, y2, fill=color, width=2,
                                    arrow=tk.LAST, arrowshape=(10, 10, -5))
        self.drawn_items.append(item_id)
    
    def clear_loads(self, canvas: tk.Canvas) -> None:
        """Limpar cargas desenhadas"""
        for item_id in self.drawn_items:
            try:
                canvas.delete(item_id)
            except:
                pass
        self.drawn_items.clear()
    
    @staticmethod
    def _model_to_canvas(model_x: float, model_y: float,
                        view_transform: dict,
                        canvas_w: int, canvas_h: int) -> Tuple[float, float]:
        """Converter coordenada do modelo para canvas"""
        cx = view_transform.get("cx", 0.0)
        cy = view_transform.get("cy", 0.0)
        s = view_transform.get("s", 1.0)
        
        canvas_x = (model_x - cx) * s + canvas_w / 2
        canvas_y = (cy - model_y) * s + canvas_h / 2
        
        return (canvas_x, canvas_y)


class LoadUI:
    """
    Interface para gerenciar carregamentos de um elemento.
    
    Permite:
      - Escolher tipo de carregamento
      - Inserir valores de q (e q_end para linear)
      - Salvar/cancelar
    """
    
    def __init__(self, parent, element_id: int, current_load: dict = None,
                 on_confirm=None):
        """
        Args:
            parent: Widget pai
            element_id: ID do elemento
            current_load: {type: LoadType, q: float, q_end: float}
            on_confirm: Callback(element_id, load_data)
        """
        self.element_id = element_id
        self.current_load = current_load or {"type": LoadType.UNIFORM, "q": 0.0}
        self.on_confirm = on_confirm or (lambda *args: None)
        
        # Diálogo
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Carregamentos - Elemento {element_id}")
        self.dialog.geometry("350x300")
        
        # Label
        tk.Label(self.dialog, text=f"Elemento {element_id} - Carregamento Distribuído",
                font=("Arial", 10, "bold")).pack(pady=10)
        
        # Frame de tipo
        type_frame = tk.LabelFrame(self.dialog, text="Tipo de Carregamento", padx=10, pady=5)
        type_frame.pack(padx=10, pady=5, fill="x")
        
        self.var_type = tk.StringVar(value=str(self.current_load.get("type", LoadType.UNIFORM)))
        
        tk.Radiobutton(type_frame, text="Uniforme (constante)",
                      variable=self.var_type,
                      value=str(LoadType.UNIFORM)).pack(anchor="w")
        tk.Radiobutton(type_frame, text="Linear (trapezóide/triângulo)",
                      variable=self.var_type,
                      value=str(LoadType.LINEAR)).pack(anchor="w")
        
        # Frame de valores
        val_frame = tk.LabelFrame(self.dialog, text="Valores", padx=10, pady=5)
        val_frame.pack(padx=10, pady=5, fill="x")
        
        tk.Label(val_frame, text="q início (kN/m):").grid(row=0, column=0, sticky="w")
        self.var_q = tk.StringVar(value=str(self.current_load.get("q", 0.0)))
        tk.Entry(val_frame, textvariable=self.var_q, width=15).grid(row=0, column=1)
        
        tk.Label(val_frame, text="q fim (kN/m):").grid(row=1, column=0, sticky="w")
        self.var_q_end = tk.StringVar(value=str(self.current_load.get("q_end", 0.0)))
        tk.Entry(val_frame, textvariable=self.var_q_end, width=15).grid(row=1, column=1)
        
        # Labels informativos
        tk.Label(self.dialog, text="(Negativo = para baixo / Positivo = para cima)",
                font=("Arial", 8, "italic")).pack()
        
        # Botões
        btn_frame = tk.Frame(self.dialog)
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Confirmar",
                 command=self._on_confirm,
                 bg="#4CAF50", fg="white").pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Limpar",
                 command=self._clear_loads,
                 bg="#FF9800", fg="white").pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Cancelar",
                 command=self.dialog.destroy,
                 bg="#f44336", fg="white").pack(side="left", padx=5)
        
        self.dialog.transient(parent)
        self.dialog.grab_set()
    
    def _on_confirm(self):
        """Aplicar mudanças"""
        try:
            q = float(self.var_q.get())
            q_end = float(self.var_q_end.get())
            
            load_type_str = self.var_type.get()
            if "UNIFORM" in load_type_str:
                load_type = LoadType.UNIFORM
            else:
                load_type = LoadType.LINEAR
            
            load_data = {
                "type": load_type,
                "q": q,
                "q_end": q_end
            }
            
            self.on_confirm(self.element_id, load_data)
            self.dialog.destroy()
        except ValueError:
            tk.messagebox.showerror("Erro", "Valores inválidos!")
    
    def _clear_loads(self):
        """Limpar cargas"""
        self.var_q.set("0.0")
        self.var_q_end.set("0.0")


# ============================================================================
# TESTE/EXEMPLO
# ============================================================================

if __name__ == "__main__":
    print("LoadType enum:")
    print(f"  UNIFORM: {LoadType.UNIFORM}")
    print(f"  LINEAR: {LoadType.LINEAR}")
    print(f"  TRIANGULAR: {LoadType.TRIANGULAR}")
    
    # Exemplo de estrutura de cargas
    loads = {
        1: {"type": LoadType.UNIFORM, "q": -10.0, "q_end": -10.0},
        2: {"type": LoadType.LINEAR, "q": -5.0, "q_end": -15.0},
    }
    
    print(f"\nExemplo de estrutura de cargas:")
    for elem_id, load in loads.items():
        print(f"  Elemento {elem_id}: {load}")
    
    viz = LoadVisualizer(max_arrow_height=35, n_arrows=5)
    print(f"\nLoadVisualizer configurado com altura máxima {viz.max_arrow_height}px")
    print(f"Número de setas por barra: {viz.n_arrows}")
