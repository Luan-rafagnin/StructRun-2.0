#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
STRUCTRUN v2.0 - Releases (Libertações/Rótulas) Visualization

Desenha indicadores visuais de libertações (rótulas de rotação) nos elementos.

Classes:
  - ReleaseVisualizer: Desenha símbolos de rótulas no canvas
"""

import tkinter as tk
from typing import Dict, Tuple
from enum import Enum


class ReleaseType(Enum):
    """Tipos de libertação"""
    RIGID = "rigid"      # Transmite momento (engastado)
    PINNED = "pinned"    # Permite rotação livre (rótula)


class ReleaseVisualizer:
    """
    Desenha indicadores visuais de libertações (rótulas) no canvas.
    
    Convenção:
      - Rótula: circulo branco no nó (permite rotação)
      - Engastado: sem símbolo (transmite momento)
    
    Integração no frontend.py:
      ```python
      # 1. Importar
      from releases_viz import ReleaseVisualizer, ReleaseType
      
      # 2. No __init__ do MainWindow
      self.release_viz = ReleaseVisualizer()
      
      # 3. Em _draw_structure(), antes de desenhar elementos:
      releases = element_repo.get_all_releases()  # {elem_id: {n1: type, n2: type}}
      self.release_viz.draw_releases(
          self.canvas, releases, self.elements, self.nodes,
          self.view_transform
      )
      ```
    """
    
    # Estilos
    CIRCLE_RADIUS = 10     # Raio do círculo de rótula (maior para envolver o nó)
    CIRCLE_OUTLINE_WIDTH = 2
    CIRCLE_COLOR = "#FFC107"   # Amarelo (visível)
    CIRCLE_OUTLINE = "#FF9800"  # Laranja (contorno)
    
    def __init__(self, circle_radius: int = 10):
        """
        Args:
            circle_radius: Raio do círculo de rótula em pixels
        """
        self.circle_radius = circle_radius
        self.drawn_items = []  # IDs dos items desenhados para cleanup
    
    def draw_releases(self, canvas: tk.Canvas,
                     releases: Dict[int, Dict],
                     elements: list, nodes: dict,
                     view_transform: dict) -> None:
        """
        Desenhar todas as rótulas dos elementos.
        
        Args:
            canvas: Canvas widget
            releases: {elem_id: {n1: ReleaseType, n2: ReleaseType}}
            elements: Lista de elementos
            nodes: {node_id: (x, y)}
            view_transform: Transformação de view
        """
        self.clear_releases(canvas)
        
        canvas_w = canvas.winfo_width()
        canvas_h = canvas.winfo_height()
        
        for elem in elements:
            elem_id = elem["id"]
            
            if elem_id not in releases:
                continue
            
            elem_releases = releases[elem_id]
            n1_id = elem["n1"]
            n2_id = elem["n2"]
            
            # Desenhar rótula no nó inicial (n1)
            if "n1" in elem_releases:
                if n1_id in nodes:
                    x1_m, y1_m = nodes[n1_id]
                    self._draw_release_at_node(
                        canvas, x1_m, y1_m, elem_releases["n1"],
                        view_transform, canvas_w, canvas_h
                    )
            
            # Desenhar rótula no nó final (n2)
            if "n2" in elem_releases:
                if n2_id in nodes:
                    x2_m, y2_m = nodes[n2_id]
                    self._draw_release_at_node(
                        canvas, x2_m, y2_m, elem_releases["n2"],
                        view_transform, canvas_w, canvas_h
                    )
    
    def draw_releases_for_element(self, canvas: tk.Canvas,
                                 element_id: int,
                                 releases: Dict[int, Dict],
                                 elements: list, nodes: dict,
                                 view_transform: dict) -> None:
        """
        Desenhar rótulas de um elemento específico.
        
        Útil para highlight quando selecionado.
        
        Args:
            canvas: Canvas widget
            element_id: ID do elemento
            releases: {elem_id: {n1: ReleaseType, n2: ReleaseType}}
            elements: Lista de elementos
            nodes: {node_id: (x, y)}
            view_transform: Transformação de view
        """
        elem = next((e for e in elements if e["id"] == element_id), None)
        if not elem or element_id not in releases:
            return
        
        canvas_w = canvas.winfo_width()
        canvas_h = canvas.winfo_height()
        
        elem_releases = releases[element_id]
        
        # n1
        if "n1" in elem_releases and elem["n1"] in nodes:
            x1_m, y1_m = nodes[elem["n1"]]
            self._draw_release_at_node(
                canvas, x1_m, y1_m, elem_releases["n1"],
                view_transform, canvas_w, canvas_h, hightlight=True
            )
        
        # n2
        if "n2" in elem_releases and elem["n2"] in nodes:
            x2_m, y2_m = nodes[elem["n2"]]
            self._draw_release_at_node(
                canvas, x2_m, y2_m, elem_releases["n2"],
                view_transform, canvas_w, canvas_h, hightlight=True
            )
    
    def _draw_release_at_node(self, canvas: tk.Canvas,
                             model_x: float, model_y: float,
                             release_type: ReleaseType,
                             view_transform: dict,
                             canvas_w: int, canvas_h: int,
                             hightlight: bool = False) -> None:
        """
        Desenhar símbolo de rótula em uma posição.
        
        Rótula (PINNED): Círculo branco com contorno preto
        """
        rtype = release_type.value if hasattr(release_type, "value") else str(release_type)
        if str(rtype).lower() != "pinned":
            return  # Só desenhar rótulas (PINNED)
        
        # Converter para canvas pixel
        canvas_x, canvas_y = self._model_to_canvas(
            model_x, model_y, view_transform, canvas_w, canvas_h
        )
        
        # Desenhar círculo amarelo
        r = self.circle_radius
        color = "#FFEB3B" if hightlight else self.CIRCLE_COLOR  # Amarelo mais claro quando highlight
        outline = "#F57C00" if hightlight else self.CIRCLE_OUTLINE  # Laranja escuro
        width = 3 if hightlight else self.CIRCLE_OUTLINE_WIDTH
        
        item_id = canvas.create_oval(
            canvas_x - r, canvas_y - r,
            canvas_x + r, canvas_y + r,
            fill=color, outline=outline, width=width
        )
        
        self.drawn_items.append(item_id)
    
    def clear_releases(self, canvas: tk.Canvas) -> None:
        """Limpar rótulas desenhadas"""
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


class ReleaseUI:
    """
    Interface para gerenciar libertações de um elemento.
    
    Uso esperado:
      ```python
      # 1. User clica no elemento (ou menu)
      # 2. Abre diálogo:
      ui = ReleaseUI(root, element_id, current_releases, on_confirm)
      
      # 3. User marca checkboxes para n1 e n2
      # 4. Confirma
      # 5. on_confirm é chamado com novo dicionário de libertações
      ```
    """
    
    def __init__(self, parent, element_id: int, current_releases: dict = None,
                 on_confirm=None):
        """
        Args:
            parent: Widget pai (root ou frame)
            element_id: ID do elemento
            current_releases: {n1: ReleaseType, n2: ReleaseType} ou {}
            on_confirm: Callback(element_id, new_releases)
        """
        self.element_id = element_id
        self.current = current_releases or {}
        self.on_confirm = on_confirm or (lambda *args: None)
        
        # Criar diálogo
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Libertações - Elemento {element_id}")
        self.dialog.geometry("300x200")
        
        # Label
        tk.Label(self.dialog, text=f"Elemento {element_id} - Libertações (Rótulas)",
                font=("Arial", 10, "bold")).pack(pady=10)
        
        # Frame para checkboxes
        frame = tk.Frame(self.dialog)
        frame.pack(pady=10, padx=20)
        
        # Checkbox para n1
        self.var_n1 = tk.BooleanVar(value=("n1" in self.current))
        tk.Checkbutton(frame, text="Rótula em nó inicial (n1)",
                      variable=self.var_n1).pack(anchor="w")
        
        # Checkbox para n2
        self.var_n2 = tk.BooleanVar(value=("n2" in self.current))
        tk.Checkbutton(frame, text="Rótula em nó final (n2)",
                      variable=self.var_n2).pack(anchor="w")
        
        # Botões
        btn_frame = tk.Frame(self.dialog)
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Confirmar",
                 command=self._on_confirm,
                 bg="#4CAF50", fg="white").pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Cancelar",
                 command=self.dialog.destroy,
                 bg="#f44336", fg="white").pack(side="left", padx=5)
        
        self.dialog.transient(parent)
        self.dialog.grab_set()
    
    def _on_confirm(self):
        """Aplicar mudanças e chama callback"""
        new_releases = {}
        
        if self.var_n1.get():
            new_releases["n1"] = ReleaseType.PINNED
        if self.var_n2.get():
            new_releases["n2"] = ReleaseType.PINNED
        
        self.on_confirm(self.element_id, new_releases)
        self.dialog.destroy()


# ============================================================================
# TESTE/EXEMPLO
# ============================================================================

if __name__ == "__main__":
    # Teste básico de tipos
    print("ReleaseType enum:")
    print(f"  RIGID: {ReleaseType.RIGID}")
    print(f"  PINNED: {ReleaseType.PINNED}")
    
    # Exemple de uso
    releases = {
        1: {"n1": ReleaseType.RIGID, "n2": ReleaseType.PINNED},
        2: {"n1": ReleaseType.PINNED, "n2": ReleaseType.RIGID},
    }
    
    print(f"\nExemplo de estrutura de libertações:")
    for elem_id, elem_releases in releases.items():
        print(f"  Elemento {elem_id}: {elem_releases}")
    
    # Teste ReleaseVisualizer
    viz = ReleaseVisualizer(circle_radius=8)
    print(f"\nReleaseVisualizer configurado com raio {viz.circle_radius}px")
