#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Módulo de cálculo de esforços internos (N, V, M) em elementos estruturais.
Usa matriz de rigidez para calcular forças nodais e integra ao longo do elemento.
Respeita convenção de sinais brasileira para vigas e pórticos.

Convenção de sinais:
- CORTANTE POSITIVO: tira material da esquerda para cima
- MOMENTO POSITIVO: tração na fibra inferior (desenha-se ABAIXO do eixo)
- NORMAL POSITIVO: tração
"""

import math
import numpy as np
from typing import List, Dict, Tuple


class StressCalculator:
    """Calcula esforços internos em elementos estruturais usando rigidez e cargas."""
    
    def __init__(self, precision: int = 101):
        """
        precision: número de pontos para discretização do elemento
        """
        self.precision = precision
    
    def calculate_element_stresses(
        self,
        L: float,  # comprimento
        c: float, s: float,  # cos(ângulo), sin(ângulo)
        d_local: np.ndarray,  # deslocamentos locais [u1, v1, θ1, u2, v2, θ2]
        k_local: np.ndarray,  # matriz rigidez local 6x6
        q_fef: np.ndarray,  # forças equivalentes (FEF) locais
        q_dist_1: float,  # carga distribuída na extremidade 1 (+ para baixo)
        q_dist_2: float,  # carga distribuída na extremidade 2 (+ para baixo)
    ) -> Dict[str, List[Tuple[float, float]]]:
        """
        Calcula esforços internos ao longo do elemento.
        
        Retorna dicionário com:
        - 'cortante': [(x_global, y_global, x_esforço, y_esforço), ...]
        - 'momento': [(x_global, y_global, x_esforço, y_esforço), ...]
        - 'normal': [(x_global, y_global, x_esforço, y_esforço), ...]
        """
        
        # Forças internas nas extremidades (locais)
        # p = k*d - q_equiv
        p_local = k_local @ d_local - q_fef
        
        # Extrair forças/momentos nas extremidades
        # Convenção local: [Nx1, Vy1, Mz1, Nx2, Vy2, Mz2]
        N1 = p_local[0]
        V1 = p_local[1]
        M1 = p_local[2]
        N2 = -p_local[3]  # Força em nó 2 tem sinal inverso na convenção FEM
        V2 = -p_local[4]
        M2 = -p_local[5]
        
        # Verificação de equilíbrio (débug)
        # sum_V = V1 + V2 + q_dist_1*L + (q_dist_2-q_dist_1)*L/2
        # sum_M = M1 + M2 + V2*L + ...
        
        # Discretizar o elemento
        stations_cortante = []
        stations_momento = []
        stations_normal = []
        
        for i in range(self.precision):
            xi = L * i / (self.precision - 1)  # posição local
            
            # Carga distribuída nesta posição (interpolação linear)
            q_x = q_dist_1 + (q_dist_2 - q_dist_1) * (xi / L) if L > 0 else q_dist_1
            
            # Integral de carga (para cortante)
            int_q = q_dist_1 * xi + (q_dist_2 - q_dist_1) * xi * xi / (2.0 * L) if L > 0 else 0
            
            # Integral dupla de carga (para momento)
            int_int_q = (0.5 * q_dist_1 * xi * xi + 
                        (q_dist_2 - q_dist_1) * xi * xi * xi / (6.0 * L) if L > 0 else 0)
            
            # Cortante e Momento ao longo do elemento
            # Usando convenção: V(x) e M(x) são os esforços INTERNOS na seção
            V_x = V1 - int_q  # Cortante na seção
            M_x = M1 + V1 * xi - int_int_q  # Momento na seção
            N_x = N1 + (N2 - N1) * (xi / L) if L > 0 else N1  # Normal linear
            
            # CONVERSÃO DE SINAL PARA CONVENÇÃO BRASILEIRA:
            # No FEM local: cortante e momento são em relação ao eixo local
            # Para desenho: queremos cortante conforme corta o material
            # e momento com tração em baixo (negativo)
            
            # Posição global deste ponto no elemento
            x_global = 0 + c * xi  # assumindo nó1 em origem local
            y_global = 0 + s * xi
            
            # Direção perpendicular (para desenho, horário)
            perp_c = s    # cos da perpendicular (horária)
            perp_s = -c   # sin da perpendicular (horária)
            
            # Desenhos: cortante em vermelho, momento em azul
            # Convenção: valor positivo significa desenho para "baixo" da normal
            stations_cortante.append((
                x_global, y_global,
                x_global + perp_c * V_x,
                y_global + perp_s * V_x
            ))
            
            stations_momento.append((
                x_global, y_global,
                x_global + perp_c * (-M_x),  # Negativo para tração em baixo
                y_global + perp_s * (-M_x)
            ))
            
            stations_normal.append((
                x_global, y_global,
                x_global + perp_c * N_x,
                y_global + perp_s * N_x
            ))
        
        return {
            'cortante': stations_cortante,
            'momento': stations_momento,
            'normal': stations_normal,
            'V1': V1,
            'M1': M1,
            'N1': N1,
        }
    
    def calculate_portalized_stresses(
        self,
        nodes: List[Dict],  # lista de nós com id, x, y
        elements: List[Dict],  # lista de elementos
        displacements: np.ndarray,  # vetor de deslocamentos global [u1, v1, θ1, u2, v2, θ2, ...]
        element_matrices: List[Dict],  # matrizes k_local, q_fef para cada elemento
    ) -> Dict[int, Dict[str, List]]:
        """
        Calcula esforços para toda a estrutura (pórtico).
        
        Retorna: {elem_id: {'cortante': [...], 'momento': [...], ...}}
        """
        result = {}
        
        for elem_idx, elem in enumerate(elements):
            elem_id = elem.get('id', elem_idx + 1)
            mat = element_matrices[elem_idx]
            
            # Obter deslocamentos locais
            n1_idx, n2_idx = elem['n1'], elem['n2']
            # ... (conversão global para local)
            
            # Calcular esforços
            stresses = self.calculate_element_stresses(
                L=mat['L'],
                c=mat['c'],
                s=mat['s'],
                d_local=mat['d_local'],
                k_local=mat['k_local'],
                q_fef=mat['q_fef'],
                q_dist_1=elem.get('q_dist', 0) + elem.get('q_lin_i', 0),
                q_dist_2=elem.get('q_dist', 0) + elem.get('q_lin_j', 0),
            )
            
            result[elem_id] = stresses
        
        return result
