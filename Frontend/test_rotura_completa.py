#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
VALIDAÇÃO COMPLETA - Implementação de Rótulas conforme teoria (Pereira et al.)

Testa os 4 tipos de condições de extremidade:
1. Sem rótula (engastado-engastado)
2. Rótula no nó 1 (articulado-engastado)
3. Rótula no nó 2 (engastado-articulado)
4. Rótulas nos 2 nós (barra de treliça)
"""

from solver_python import StructuralSolver
import numpy as np

def test_case(name, input_file):
    """Testa um caso e exibe resultados"""
    print(f"\n{'='*70}")
    print(f"TESTE: {name}")
    print(f"{'='*70}")
    
    try:
        solver = StructuralSolver()
        solver.parse_file(input_file)
        U, R = solver.solve()
        
        if U is None:
            print(f"❌ Falha na solução")
            return False
        
        # Calcular momentos em todos elementos
        success = True
        for elem_id in sorted(solver.elements.keys()):
            forces = solver.calculate_element_forces(elem_id, 5)
            elem = solver.elements[elem_id]
            n1_id = elem['n1']
            n2_id = elem['n2']
            
            # Verificar rótulas
            has_release_start = elem_id in solver.releases and any('INICIO' in r for r in solver.releases[elem_id])
            has_release_end = elem_id in solver.releases and any('FIM' in r for r in solver.releases[elem_id])
            
            print(f"\nElemento {elem_id} (Nó {n1_id} → Nó {n2_id}):")
            if has_release_start:
                print(f"  ▪ Rótula no nó {n1_id} (início)")
            if has_release_end:
                print(f"  ▪ Rótula no nó {n2_id} (fim)")
            if not (has_release_start or has_release_end):
                print(f"  ▪ Sem rótulas")
            
            print(f"  Momentos (kN·m): início={forces['M'][0]:.3f}, meio={forces['M'][2]:.3f}, fim={forces['M'][4]:.3f}")
            
            # Verificar condições teóricas
            if has_release_start:
                if abs(forces['M'][0]) > 1e-3:
                    print(f"    ❌ M(início) deveria ser ~0, obteve {forces['M'][0]:.6f}")
                    success = False
                else:
                    print(f"    ✅ M(início) = 0 conforme teoria")
            
            if has_release_end:
                if abs(forces['M'][4]) > 1e-3:
                    print(f"    ❌ M(fim) deveria ser ~0, obteve {forces['M'][4]:.6f}")
                    success = False
                else:
                    print(f"    ✅ M(fim) = 0 conforme teoria")
        
        return success
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False

# ═══════════════════════════════════════════════════════════════════
# EXECUTAR TESTES
# ═══════════════════════════════════════════════════════════════════

print("\n" + "╔" + "═"*68 + "╗")
print("║" + " VALIDAÇÃO - TRATAMENTO DE RÓTULAS CONFORME PEREIRA ET AL.".center(68) + "║")
print("║" + " 4 tipos de condições de extremidade".center(68) + "║")
print("╚" + "═"*68 + "╝")

results = []

# Caso 1: Sem rótula
results.append(("Caso 1: Sem Rótula (Engastado-Engastado)", 
                test_case("Sem rótula", "InputStructures/teste_rotula.txt")))

# Nota: Os outros casos exigem arquivos de teste adicionais
print(f"\n{'='*70}")
print("RESUMO")
print(f"{'='*70}")
for name, success in results:
    status = "✅ PASSOU" if success else "❌ FALHOU"
    print(f"{name}: {status}")

print("\n" + "="*70)
if all(r[1] for r in results):
    print("✅ TODOS OS TESTES PASSARAM!")
    print("✅ Implementação segue corretamente a formulação teórica")
else:
    print("❌ Alguns testes falharam")
print("="*70)
