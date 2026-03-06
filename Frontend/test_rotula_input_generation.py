#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Teste de geração de entrada com rótulas
Valida que a seção [6] LIBERAÇÕES mostra rótula em APENAS UM elemento
"""

from data_models import ElementRepository, Element, ReleaseType
import json

def test_rotula_input_generation():
    """
    Cria uma estrutura de pórtico simples (3 elementos)
    Marca rótula no nó 2 (entre elemento 1 e 2)
    Verifica se a entrada gerada mostra rótula em APENAS um elemento
    """
    
    print("=" * 60)
    print("TESTE: Geração de Entrada com Rótula")
    print("=" * 60)
    
    # === SETUP ===
    elements = ElementRepository()
    
    # Adicionar 3 elementos simples
    # Elemento 1: nó 1-2 (comprimento 4m, horizontal)
    e1 = Element(id=1, n1=1, n2=2)
    elements.elements[1] = e1
    
    # Elemento 2: nó 2-3 (comprimento 4m, horizontal) 
    e2 = Element(id=2, n1=2, n2=3)
    elements.elements[2] = e2
    
    # Elemento 3: nó 3-4 (comprimento 4m, horizontal)
    e3 = Element(id=3, n1=3, n2=4)
    elements.elements[3] = e3
    
    # === SIMULAR UI: Usuário marca rótula no nó 2, elemento 1 FINAL ===
    # (Isto é o que acontece quando usuário clica em elemento 1, nó 2)
    print("\n[UI] Usuário marca rótula no nó 2, elemento 1 (FIM)")
    
    # Nova lógica: remover de TODOS os conectados
    node_id = 2
    
    # PASSO 1: Remover rótula de TODOS os elementos conectados ao nó 2
    for eid, e in elements.elements.items():
        if e.n1 == node_id:
            e.set_release('n1', ReleaseType.RIGID)
            print(f"  - Elemento {eid}: removido release em n1")
        if e.n2 == node_id:
            e.set_release('n2', ReleaseType.RIGID)
            print(f"  - Elemento {eid}: removido release em n2")
    
    # PASSO 2: Aplicar rótula APENAS no elemento selecionado (elemento 1, n2)
    elements.elements[1].set_release('n2', ReleaseType.PINNED)
    print(f"  ✓ Rótula aplicada ao elemento 1 (FIM)")
    
    # === VALIDAÇÃO: Checar estado ===
    print("\n[Validação] Estado dos releases:")
    for eid, e in sorted(elements.elements.items()):
        n1_rel = e.get_release('n1')
        n2_rel = e.get_release('n2')
        print(f"  Elemento {eid}:")
        print(f"    - n1_release: {n1_rel}")
        print(f"    - n2_release: {n2_rel}")
    
    # === GERAR ENTRADA SIMULADA ===
    print("\n[Geração] Seção [6] LIBERAÇÕES (simulado):")
    
    liberacoes_count = 0
    for eid, e in sorted(elements.elements.items()):
        if e.get_release('n1') == ReleaseType.PINNED:
            print(f"  {eid} | INICIO | Mz_LIVRE")
            liberacoes_count += 1
        if e.get_release('n2') == ReleaseType.PINNED:
            print(f"  {eid} | FIM | Mz_LIVRE")
            liberacoes_count += 1
    
    # === RESULTADO ===
    print("\n" + "=" * 60)
    if liberacoes_count == 1:
        print("✅ SUCESSO! Rótula presente em APENAS 1 elemento")
        print(f"   Total de liberações: {liberacoes_count}")
        return True
    else:
        print("❌ ERRO! Rótula em múltiplos elementos")
        print(f"   Total de liberações: {liberacoes_count} (esperado: 1)")
        return False
    
if __name__ == "__main__":
    success = test_rotula_input_generation()
    exit(0 if success else 1)
    
if __name__ == "__main__":
    success = test_rotula_input_generation()
    exit(0 if success else 1)
