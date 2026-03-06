#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
STRUCTRUN v2.0 - Canvas Improvements Module
Grid visualization + Snap to Grid + Snap preview

Classes:
  - CanvasGrid: Gerencia grid visual e snap logic
  - SnapIndicator: Visualização do snap point
"""

import tkinter as tk
import math


class CanvasGrid:
    """
    Gerencia grid visual no canvas e snap magnético.
    
    Features:
      - Draw grid background (linhas finas tipo papel milimetrado)
      - Snap to grid logic (x_snap = round(x / step) * step)
      - Snap preview indicator (mostra onde nó será criado)
      - Zoom aware (grid escala com zoom)
    """
    
    def __init__(self, canvas: tk.Canvas, grid_step: float = 1.0):
        """
        Inicializa o grid.
        
        Args:
            canvas: tkinter Canvas widget
            grid_step: tamanho do grid em unidades do modelo (default 1.0 m)
        """
        self.canvas = canvas
        self.grid_step = grid_step
        self.grid_color = "#E0E0E0"  # Cinza claro
        self.grid_width = 1  # pixels
        self.grid_visible = True
        self.snap_tolerance = 15  # pixels de distância para snap ativar
        
        # Para snap preview
        self.snap_indicator_size = 8  # raio do quadrado indicador
        self.snap_indicator_color = "#FF4444"  # vermelho translúcido
        self.snap_indicator_alpha = 0.6
        
    def set_grid_step(self, step: float) -> None:
        """Atualizar tamanho do grid"""
        if step > 0:
            self.grid_step = step
    
    def draw_grid(self, view_transform: dict) -> None:
        """
        Desenhar grid de fundo no canvas.
        
        Args:
            view_transform: Contains "cx", "cy", "s" (center x, center y, scale)
        """
        if not self.grid_visible:
            return
        
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width < 1 or canvas_height < 1:
            return
        
        # Extrair parâmetros de transformação
        cx = view_transform.get("cx", 0.0)
        cy = view_transform.get("cy", 0.0)
        scale = view_transform.get("s", 1.0)
        
        # Calcular primeiro/último ponto do grid visível
        # Converter cantos do canvas para coordenadas do modelo
        x_min = (0 - canvas_width/2) / scale + cx
        x_max = (canvas_width - canvas_width/2) / scale + cx
        y_min = (0 - canvas_height/2) / scale + cy
        y_max = (canvas_height - canvas_height/2) / scale + cy
        
        # Qual a primeira linha do grid que preciso desenhar?
        start_x = math.floor(x_min / self.grid_step) * self.grid_step
        start_y = math.floor(y_min / self.grid_step) * self.grid_step
        
        # Desenhar linhas verticais (X constante)
        x = start_x
        while x <= x_max:
            # Converter coordenada do modelo para canvas
            canvas_x = self._model_to_canvas_x(x, view_transform, canvas_width)
            if 0 <= canvas_x <= canvas_width:
                self.canvas.create_line(
                    canvas_x, 0, canvas_x, canvas_height,
                    fill=self.grid_color,
                    width=self.grid_width,
                    dash=(2, 2),  # linha tracejada
                    tags="grid"
                )
            x += self.grid_step
        
        # Desenhar linhas horizontais (Y constante)
        y = start_y
        while y <= y_max:
            # Converter coordenada do modelo para canvas
            canvas_y = self._model_to_canvas_y(y, view_transform, canvas_height)
            if 0 <= canvas_y <= canvas_height:
                self.canvas.create_line(
                    0, canvas_y, canvas_width, canvas_y,
                    fill=self.grid_color,
                    width=self.grid_width,
                    dash=(2, 2),
                    tags="grid"
                )
            y += self.grid_step
    
    def snap_point(self, model_x: float, model_y: float) -> tuple[float, float]:
        """
        Aplicar snap to grid em um ponto.
        
        Lógica: x_snap = round(x / step) * step
        
        Args:
            model_x, model_y: Coordenadas do ponto no modelo
            
        Returns:
            (snapped_x, snapped_y) tupla de coordenadas snapped
        """
        snapped_x = round(model_x / self.grid_step) * self.grid_step
        snapped_y = round(model_y / self.grid_step) * self.grid_step
        return (snapped_x, snapped_y)
    
    def get_snap_preview(self, mouse_x: int, mouse_y: int, 
                        view_transform: dict) -> tuple[float, float, bool]:
        """
        Obter informação para desenhar snap preview.
        
        Args:
            mouse_x, mouse_y: Coordenadas do mouse (canvas pixels)
            view_transform: Transformação de view
            
        Returns:
            (snapped_model_x, snapped_model_y, should_show)
            should_show: True se mouse está perto de um snap point
        """
        # Converter mouse para coordenadas do modelo
        model_x, model_y = self._canvas_to_model(mouse_x, mouse_y, view_transform)
        
        # Aplicar snap
        snapped_x, snapped_y = self.snap_point(model_x, model_y)
        
        # Converter snap point de volta para canvas
        snap_canvas_x = self._model_to_canvas_x(snapped_x, view_transform, 
                                               self.canvas.winfo_width())
        
        # Checar distância: se canvas mouse está perto do snap point
        dist = math.sqrt((mouse_x - snap_canvas_x)**2 + 
                        (mouse_y - snap_canvas_y)**2)
        should_show = dist < self.snap_tolerance
        
        return (snapped_x, snapped_y, should_show)
    
    def draw_snap_indicator(self, snapped_x: float, snapped_y: float, 
                           should_show: bool, view_transform: dict) -> None:
        """
        Desenhar indicador de snap (pequeno quadrado vermelho).
        
        Args:
            snapped_x, snapped_y: Coordenadas snapped no modelo
            should_show: Se deve desenhar (True se mouse perto do snap)
            view_transform: Transformação de view
        """
        if not should_show:
            # Limpar snap indicator anterior
            self.canvas.delete("snap_indicator")
            return
        
        # Converter para canvas
        canvas_x = self._model_to_canvas_x(snapped_x, view_transform, 
                                          self.canvas.winfo_width())
        canvas_y = self._model_to_canvas_y(snapped_y, view_transform,
                                          self.canvas.winfo_height())
        
        size = self.snap_indicator_size
        
        # Desenhar quadrado vermelho (simples, sem alpha real em Tkinter)
        self.canvas.delete("snap_indicator")
        self.canvas.create_rectangle(
            canvas_x - size, canvas_y - size,
            canvas_x + size, canvas_y + size,
            fill=self.snap_indicator_color,
            outline="#DD0000",
            width=2,
            tags="snap_indicator"
        )
        
        # TODO: Para transparency real, usar PIL/Pillow em vez disso
    
    def _model_to_canvas_x(self, model_x: float, view_transform: dict, 
                          canvas_width: int) -> float:
        """Converter coordenada X do modelo para canvas pixel"""
        cx = view_transform.get("cx", 0.0)
        scale = view_transform.get("s", 1.0)
        return (model_x - cx) * scale + canvas_width / 2
    
    def _model_to_canvas_y(self, model_y: float, view_transform: dict,
                          canvas_height: int) -> float:
        """Converter coordenada Y do modelo para canvas pixel"""
        cy = view_transform.get("cy", 0.0)
        scale = view_transform.get("s", 1.0)
        # Y invertido (canvas Y cresce para baixo)
        return (cy - model_y) * scale + canvas_height / 2
    
    def _canvas_to_model(self, canvas_x: int, canvas_y: int, 
                        view_transform: dict) -> tuple[float, float]:
        """Converter pixel do canvas para coordenadas do modelo"""
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        cx = view_transform.get("cx", 0.0)
        cy = view_transform.get("cy", 0.0)
        scale = view_transform.get("s", 1.0)
        
        model_x = (canvas_x - canvas_width / 2) / scale + cx
        model_y = (canvas_height / 2 - canvas_y) / scale + cy
        
        return (model_x, model_y)


class SnapIndicator:
    """
    Abstração para visualizar o snap indicator.
    Futura extensão: usar PIL para transparency real.
    """
    
    def __init__(self, canvas: tk.Canvas, size: int = 8, color: str = "#FF4444"):
        self.canvas = canvas
        self.size = size
        self.color = color
        self.indicator_id = None
    
    def show(self, canvas_x: int, canvas_y: int) -> None:
        """Mostrar indicador em posição"""
        self.hide()
        self.indicator_id = self.canvas.create_rectangle(
            canvas_x - self.size, canvas_y - self.size,
            canvas_x + self.size, canvas_y + self.size,
            fill=self.color,
            outline="#DD0000",
            width=2,
            stipple="",  # gray50 para translúcido?
            tags="snap_indicator"
        )
    
    def hide(self) -> None:
        """Esconder indicador"""
        self.canvas.delete("snap_indicator")
        self.indicator_id = None


# ============================================================================
# INTEGRAÇÃO COM FRONTEND
# ============================================================================
#
# No frontend.py, fazer:
#
#   1. Importar no topo:
#      from canvas_grid import CanvasGrid
#
#   2. No __init__ de StructRunFrontend:
#      self.canvas_grid = CanvasGrid(self.canvas)
#
#   3. Na toolbar do canvas, adicionar input para Grid Step:
#      tk.Label(canvas_toolbar, text="Grid Step [m]:", ...)
#      ttk.Entry(canvas_toolbar, textvariable=self.passo_grade_var, width=6,
#                command=self._update_grid_step)
#
#   4. No mouse motion evento:
#      def _on_canvas_motion(self, event):
#          model_x, model_y = self._canvas_to_model(event.x, event.y)
#          snapped_x, snapped_y, show = self.canvas_grid.get_snap_preview(...)
#          self.canvas_grid.draw_snap_indicator(snapped_x, snapped_y, show, ...)
#
#   5. No _draw_structure():
#      self.canvas.delete("grid")  # Limpar grid anterior
#      self.canvas_grid.draw_grid(self.view_transform)
#      # ... depois desenhar resto dos elementos
#
#   6. No mouse click (add_node):
#      snapped_x, snapped_y = self.canvas_grid.snap_point(model_x, model_y)
#      # Usar snapped_x, snapped_y em vez de brutos
#
# ============================================================================
