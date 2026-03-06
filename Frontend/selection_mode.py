#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
STRUCTRUN v2.0 - Selection & Assignment System

Classes:
  - SelectionMode: Gerencia modo de seleção/atribuição
  - ElementSelector: Detecção de clique em elementos
"""

import tkinter as tk
import math
from typing import Callable, Set, Optional, Tuple
from enum import Enum


class SelectionTarget(Enum):
    """O que será atribuído quando o usuário clica elementos"""
    MATERIAL = "material"
    SECTION = "section"
    LOADS = "loads"
    RELEASES = "releases"
    ISOLATORS = "isolators"


class SelectionMode:
    """
    Gerencia o modo de seleção/atribuição.
    
    Fluxo:
      1. User clica "Atribuir Material" → activate(SelectionTarget.MATERIAL, "M1")
      2. Modo ativo: cursor muda, canvas mostra "Click elements"
      3. User clica elementos → add_to_selection(elem_id)
      4. Elementos destacados visualmente
      5. User clica "Confirmar" → confirm()
      6. on_confirm callback chamado
      7. Modo encerra
    """
    
    def __init__(self, on_confirm: Callable = None, on_cancel: Callable = None):
        """
        Args:
            on_confirm: Callback(target_type, target_id, selected_elements)
            on_cancel: Callback()
        """
        self.is_active = False
        self.target_type: SelectionTarget = None
        self.target_id: str = None
        self.selected_elements: Set[int] = set()
        
        self.on_confirm = on_confirm or (lambda *args: None)
        self.on_cancel = on_cancel or (lambda: None)
    
    def activate(self, target_type: SelectionTarget, target_id: str) -> None:
        """
        Ativar modo de seleção.
        
        Args:
            target_type: O que será atribuído (MATERIAL, SECTION, etc)
            target_id: ID do item a atribuir (ex: "M1", "S1")
        """
        self.is_active = True
        self.target_type = target_type
        self.target_id = target_id
        self.selected_elements.clear()
    
    def deactivate(self) -> None:
        """Desativar modo de seleção"""
        self.is_active = False
        self.selected_elements.clear()
        self.target_type = None
        self.target_id = None
    
    def add_to_selection(self, element_id: int) -> None:
        """Adicionar elemento à seleção"""
        if self.is_active:
            self.selected_elements.add(element_id)
    
    def remove_from_selection(self, element_id: int) -> None:
        """Remover elemento da seleção (para Ctrl+Click toggle)"""
        self.selected_elements.discard(element_id)
    
    def toggle_selection(self, element_id: int) -> None:
        """Alternar seleção de elemento (Ctrl+Click)"""
        if element_id in self.selected_elements:
            self.remove_from_selection(element_id)
        else:
            self.add_to_selection(element_id)
    
    def confirm(self) -> None:
        """Confirmar seleção e chamar callback"""
        if self.is_active:
            self.on_confirm(self.target_type, self.target_id, 
                           list(self.selected_elements))
            self.deactivate()
    
    def cancel(self) -> None:
        """Cancelar seleção"""
        self.on_cancel()
        self.deactivate()
    
    def get_status_message(self) -> str:
        """Mensagem para mostrar ao usuário"""
        if not self.is_active:
            return ""
        
        count = len(self.selected_elements)
        if self.target_type == SelectionTarget.MATERIAL:
            return f"Selecione elementos para Material '{self.target_id}' ({count} selecionados)"
        elif self.target_type == SelectionTarget.SECTION:
            return f"Selecione elementos para Seção '{self.target_id}' ({count} selecionados)"
        else:
            return f"Selecionando para {self.target_type.value} ({count} selecionados)"


class ElementSelector:
    """
    Detecta cliques em elementos (nós e barras) no canvas.
    
    Usa raycasting simples: verificar distância do mouse para
    cada elemento dentro de uma tolerância.
    """
    
    def __init__(self, tolerance_pixels: float = 8.0):
        """
        Args:
            tolerance_pixels: Distância máxima para considerar clique
        """
        self.tolerance = tolerance_pixels
    
    def select_element_at(self, canvas_x: int, canvas_y: int,
                         elements: list, nodes: dict,
                         view_transform: dict,
                         canvas: tk.Canvas) -> Optional[int]:
        """
        Detectar qual elemento está sob o mouse.
        
        Lógica:
          1. Primeiro tentar cliques em NÓS (maior tolerância)
          2. Depois tentar cliques em BARRAS
        
        Args:
            canvas_x, canvas_y: Coordenadas do mouse (canvas pixels)
            elements: Lista de elementos
            nodes: Dict de nós {id: (x, y)}
            view_transform: Transformação de view
            canvas: Canvas widget
            
        Returns:
            ID do elemento clicado, ou None se nenhum foi clicado
        """
        # Tentar nós primeiro (maior tolerância)
        node_id = self._select_node_at(canvas_x, canvas_y, nodes, 
                                       view_transform, canvas)
        if node_id is not None:
            # Se clicou um nó, procurar elemento que contém esse nó
            # Retornar primeiro elemento com esse nó
            for elem in elements:
                if elem["n1"] == node_id or elem["n2"] == node_id:
                    return elem["id"]
        
        # Tentar barras
        elem_id = self._select_element_at(canvas_x, canvas_y, elements,
                                         nodes, view_transform, canvas)
        return elem_id
    
    def _select_node_at(self, canvas_x: int, canvas_y: int,
                       nodes: dict, view_transform: dict,
                       canvas: tk.Canvas) -> Optional[int]:
        """Detectar nó sob o mouse"""
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        
        for node_id, (model_x, model_y) in nodes.items():
            # Converter nó de modelo para canvas
            pixel_x, pixel_y = self._model_to_canvas(
                model_x, model_y, view_transform, canvas_width, canvas_height
            )
            
            # Calcular distância
            dist = math.sqrt((canvas_x - pixel_x)**2 + (canvas_y - pixel_y)**2)
            
            if dist <= self.tolerance:
                return node_id
        
        return None
    
    def _select_element_at(self, canvas_x: int, canvas_y: int,
                          elements: list, nodes: dict,
                          view_transform: dict,
                          canvas: tk.Canvas) -> Optional[int]:
        """Detectar barra sob o mouse (distância ponto-linha)"""
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        
        closest_dist = self.tolerance + 1
        closest_elem = None
        
        for elem in elements:
            n1_id = elem["n1"]
            n2_id = elem["n2"]
            
            if n1_id not in nodes or n2_id not in nodes:
                continue
            
            # Converter nós para canvas
            x1_m, y1_m = nodes[n1_id]
            x2_m, y2_m = nodes[n2_id]
            
            x1_p, y1_p = self._model_to_canvas(x1_m, y1_m, view_transform,
                                              canvas_width, canvas_height)
            x2_p, y2_p = self._model_to_canvas(x2_m, y2_m, view_transform,
                                              canvas_width, canvas_height)
            
            # Distância ponto-linha
            dist = self._point_to_line_distance(
                canvas_x, canvas_y, x1_p, y1_p, x2_p, y2_p
            )
            
            if dist < closest_dist:
                closest_dist = dist
                closest_elem = elem["id"]
        
        return closest_elem if closest_dist <= self.tolerance else None
    
    @staticmethod
    def _point_to_line_distance(px: float, py: float,
                               x1: float, y1: float,
                               x2: float, y2: float) -> float:
        """
        Calcular distância de ponto a segmento de linha.
        
        Usa fórmula: dist = |A×P| / |AB|
        onde A, B são extremidades da linha, P é o ponto
        """
        # Vetor AB
        dx = x2 - x1
        dy = y2 - y1
        
        # Comprimento do segmento
        length_sq = dx * dx + dy * dy
        
        if length_sq == 0:
            # Linha é um ponto
            return math.sqrt((px - x1)**2 + (py - y1)**2)
        
        # Projeção de P no segmento AB
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / length_sq))
        
        # Ponto mais próximo na linha
        closest_x = x1 + t * dx
        closest_y = y1 + t * dy
        
        # Distância
        return math.sqrt((px - closest_x)**2 + (py - closest_y)**2)
    
    @staticmethod
    def _model_to_canvas(model_x: float, model_y: float,
                        view_transform: dict,
                        canvas_width: int, canvas_height: int) -> Tuple[float, float]:
        """Converter coordenada do modelo para canvas pixels"""
        cx = view_transform.get("cx", 0.0)
        cy = view_transform.get("cy", 0.0)
        scale = view_transform.get("s", 1.0)
        
        canvas_x = (model_x - cx) * scale + canvas_width / 2
        canvas_y = (cy - model_y) * scale + canvas_height / 2
        
        return (canvas_x, canvas_y)


# ============================================================================
# TESTE/EXEMPLO
# ============================================================================

if __name__ == "__main__":
    # Criar modo de seleção
    def on_confirm(target_type, target_id, elements):
        print(f"✓ Atribuindo {target_type.value} '{target_id}' a: {elements}")
    
    mode = SelectionMode(on_confirm=on_confirm)
    
    # Ativar modo
    mode.activate(SelectionTarget.MATERIAL, "M1_Concreto")
    print(f"Ativo: {mode.get_status_message()}")
    
    # Simular cliques de usuário
    mode.add_to_selection(1)
    print(f"Após +elem 1: {mode.get_status_message()}")
    
    mode.add_to_selection(3)
    print(f"Após +elem 3: {mode.get_status_message()}")
    
    # Confirmar
    mode.confirm()
    print(f"Após confirmar: {mode.get_status_message()}")
    
    # Test ElementSelector
    print("\n--- ElementSelector Test ---")
    selector = ElementSelector(tolerance_pixels=10.0)
    
    elements = [
        {"id": 1, "n1": 1, "n2": 2},
        {"id": 2, "n1": 2, "n2": 3},
    ]
    
    nodes = {
        1: (0.0, 5.0),
        2: (5.0, 5.0),
        3: (10.0, 5.0)
    }
    
    view_transform = {
        "cx": 5.0,
        "cy": 5.0,
        "s": 50.0  # 50 pixels por metro
    }
    
    # Simular canvas com tamanho 600x400
    class FakeCanvas:
        def winfo_width(self): return 600
        def winfo_height(self): return 400
    
    canvas = FakeCanvas()
    
    # Clicar perto do nó 1 (0, 5)
    # No canvas: x = (0 - 5) * 50 + 300 = 50, y = (5 - 5) * 50 + 200 = 200
    result = selector.select_element_at(50, 200, elements, nodes, view_transform, canvas)
    print(f"Click perto nó 1: elemento {result} (esperado 1 ou 2)")
    
    # Clicar no meio da barra 1-2
    # Ponto médio: x ~= 175, y ~= 200
    result = selector.select_element_at(175, 200, elements, nodes, view_transform, canvas)
    print(f"Click na barra: elemento {result}")
