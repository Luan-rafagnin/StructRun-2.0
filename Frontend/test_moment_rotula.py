#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""Teste: Verificar se momento é zero na rótula"""

from solver_python import StructuralSolver
import numpy as np

# Criar solver e resolver
solver = StructuralSolver()
solver.parse_file('InputStructures/teste_rotula.txt')
U, R = solver.solve()

if U is None:
    print("❌ Falha na solução")
    exit(1)

# Calcular esforços no elemento 1
forces = solver.calculate_element_forces(1, 11)

print("\n" + "="*60)
print("VERIFICAÇÃO DE RÓTULA - Elemento 1")
print("="*60)
print(f"\nRótula configurada: INICIO (nó 1)")
print(f"\nDiagrama de Momentos (kN·m):")
print(f"{'Posição':<15} {'x (m)':<10} {'M (kN·m)':<15}")
print("-" * 50)

for i, pos in enumerate(forces['positions']):
    x = pos * 10.0  # L = 10m
    M = forces['M'][i]
    label = ""
    if i == 0:
        label = " ← RÓTULA (deve ser ~0)"
    elif i == len(forces['M']) - 1:
        label = " ← Engaste"
    
    print(f"{pos:<15.2f} {x:<10.2f} {M:<15.6f}{label}")

print("\n" + "="*60)
print("RESULTADO:")
M_rotula = forces['M'][0]
if abs(M_rotula) < 1e-3:  # Tolerância de 0.001 kN·m
    print(f"✅ SUCESSO! Momento na rótula = {M_rotula:.10f} kN·m ≈ 0")
else:
    print(f"❌ ERRO! Momento na rótula = {M_rotula:.6f} kN·m (deveria ser ~0)")
print("="*60)
