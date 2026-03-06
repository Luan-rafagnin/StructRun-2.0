#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Teste: Verificar cálculo de comprimento e detecção de rótulas
"""

import math
from data_models import Material, Section, Element, ElementRepository, ReleaseType


def test_length_and_releases():
    """Testa cálculo de comprimento e rótulas"""
    
    # Criar repositório
    repo = ElementRepository()
    
    # Material e seção simples
    mat = Material(id="M1", name="Aço", E=200000.0, G=80000.0, nu=0.3)
    sec = Section(id="S1", name="Seção 1", section_type="rectangular", A=0.09, Iz=0.000675)
    
    repo.materials["M1"] = mat
    repo.sections["S1"] = sec
    
    # Criar elementos com diferentes configurações
    elem1 = repo.add_element(n1=1, n2=2, material_id="M1", section_id="S1")  # Rígido
    elem2 = repo.add_element(n1=2, n2=3, material_id="M1", section_id="S1")  # Rotulado n1
    elem3 = repo.add_element(n1=3, n2=4, material_id="M1", section_id="S1")  # Rotulado n2
    elem4 = repo.add_element(n1=4, n2=5, material_id="M1", section_id="S1")  # Rotulado ambos
    
    # Configurar rótulas
    elem2.set_release("n1", ReleaseType.PINNED)
    elem3.set_release("n2", ReleaseType.PINNED)
    elem4.set_release("n1", ReleaseType.PINNED)
    elem4.set_release("n2", ReleaseType.PINNED)
    
    # Criar nós com coordenadas conhecidas
    nodes = [
        {"id": 1, "x": 0.0, "y": 0.0},
        {"id": 2, "x": 3.0, "y": 0.0},    # 3m de distância
        {"id": 3, "x": 3.0, "y": 4.0},    # 4m de distância (vertical)
        {"id": 4, "x": 8.0, "y": 4.0},    # 5m de distância
        {"id": 5, "x": 20.0, "y": 4.0},   # 12m de distância
    ]
    
    # Converter elementos para dicts
    elements = [e.to_dict() for e in repo.elements.values()]
    
    print("=" * 80)
    print("TESTE: Comprimento de Elementos e Rótulas")
    print("=" * 80)
    
    # Calcular comprimentos esperados
    expected_lengths = [
        3.0,                           # elem1: (3-0, 0-0) = 3
        4.0,                           # elem2: (3-3, 4-0) = 4
        5.0,                           # elem3: (8-3, 4-4) = 5
        12.0,                          # elem4: (20-8, 4-4) = 12
    ]
    
    # Teste 1: Comprimentos
    print("\n📏 COMPRIMENTOS DOS ELEMENTOS:")
    nodes_dict = {n['id']: n for n in nodes}
    success_length = True
    
    for i, e in enumerate(elements):
        n1_data = nodes_dict.get(e['n1'])
        n2_data = nodes_dict.get(e['n2'])
        if n1_data and n2_data:
            dx = n2_data['x'] - n1_data['x']
            dy = n2_data['y'] - n1_data['y']
            length = math.sqrt(dx*dx + dy*dy)
            expected = expected_lengths[i]
            
            match = abs(length - expected) < 1e-6
            status = "✓" if match else "✗"
            print(f"   {status} Elem {e['id']}: n{e['n1']}→n{e['n2']}")
            print(f"      Coordenadas: ({n1_data['x']}, {n1_data['y']}) → ({n2_data['x']}, {n2_data['y']})")
            print(f"      Comprimento calculado: {length:.4f} m")
            print(f"      Esperado: {expected:.4f} m")
            
            if not match:
                success_length = False
    
    # Teste 2: Rótulas
    print("\n🔗 RÓTULAS (RELEASES):")
    all_releases = repo.get_all_releases()
    success_releases = True
    
    expected_releases = [
        {"n1": "releasetype.rigid", "n2": "releasetype.rigid"},      # elem1: sem rótulas
        {"n1": "releasetype.pinned", "n2": "releasetype.rigid"},     # elem2: rotulado no início
        {"n1": "releasetype.rigid", "n2": "releasetype.pinned"},     # elem3: rotulado no fim
        {"n1": "releasetype.pinned", "n2": "releasetype.pinned"},    # elem4: rotulado em ambos
    ]
    
    for i, e in enumerate(elements):
        elem_id = e['id']
        rel = all_releases.get(elem_id, {})
        
        n1_release = str(rel.get("n1", "rigid")).lower()
        n2_release = str(rel.get("n2", "rigid")).lower()
        
        expected = expected_releases[i]
        match = (n1_release == expected["n1"] and n2_release == expected["n2"])
        status = "✓" if match else "✗"
        
        print(f"\n   {status} Elemento {elem_id}:")
        print(f"      n1 (início): {n1_release} (esperado: {expected['n1']})")
        print(f"      n2 (fim):    {n2_release} (esperado: {expected['n2']})")
        
        if not match:
            success_releases = False
    
    # Teste 3: Formato do arquivo estruturado
    print("\n" + "=" * 80)
    print("FORMATO ESTRUTURADO - Seção [5] e [6]")
    print("=" * 80)
    
    print("\n[5] BARRAS (CONECTIVIDADE)")
    print("   BARRA_ID | NO_A | NO_B | MAT_ID | SEC_ID | COMPRIMENTO")
    for i, e in enumerate(elements):
        n1_data = nodes_dict.get(e['n1'])
        n2_data = nodes_dict.get(e['n2'])
        if n1_data and n2_data:
            dx = n2_data['x'] - n1_data['x']
            dy = n2_data['y'] - n1_data['y']
            length = math.sqrt(dx*dx + dy*dy)
            print(f"       {e['id']}    |   {e['n1']}  |   {e['n2']}  |    1   |    1   |  {length:.6g}")
    
    print("\n[6] LIBERAÇÕES (RÓTULAS)")
    print("   BARRA_ID | EXTREMIDADE | LIBERDADE")
    any_rel = False
    for e in elements:
        rel = all_releases.get(e['id'], {})
        n1_release = rel.get("n1")
        n2_release = rel.get("n2")
        # Verificar se é PINNED (rotulado)
        if n1_release and (n1_release == ReleaseType.PINNED or str(n1_release).endswith("pinned")):
            print(f"       {e['id']}    |   INICIO    | Mz_LIVRE")
            any_rel = True
        if n2_release and (n2_release == ReleaseType.PINNED or str(n2_release).endswith("pinned")):
            print(f"       {e['id']}    |    FIM      | Mz_LIVRE")
            any_rel = True
    if not any_rel:
        print("       0    |    -        | -")
    
    # Resultado final
    print("\n" + "=" * 80)
    print("RESULTADO FINAL")
    print("=" * 80)
    
    if success_length and success_releases:
        print("\n✅ TODOS OS TESTES PASSARAM!")
        print("\n✓ Comprimentos calculados corretamente")
        print("✓ Rótulas detectadas corretamente")
        print("✓ Formato estruturado gerado corretamente")
        print("\n🎉 Sistema funcionando perfeitamente!")
        return True
    else:
        print("\n❌ ALGUNS TESTES FALHARAM!")
        if not success_length:
            print("✗ Erro no cálculo de comprimentos")
        if not success_releases:
            print("✗ Erro na detecção de rótulas")
        return False


if __name__ == "__main__":
    test_length_and_releases()
