#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Teste Integrado Final: Verificar geração completa do arquivo estruturado
com E, ν, A, Iz, comprimentos e rótulas
"""

import math
from data_models import Material, Section, Element, ElementRepository, ReleaseType


def test_complete_structured_file():
    """Simula geração completa do arquivo estruturado"""
    
    print("=" * 80)
    print("TESTE INTEGRADO: Arquivo Estruturado Completo")
    print("=" * 80)
    
    # Criar repositório
    repo = ElementRepository()
    
    # Materiais diferentes
    mat_aco = Material(id="M1", name="Aço Estrutural", E=200000.0, G=80000.0, nu=0.3)
    mat_aluminio = Material(id="M3", name="Alumínio 6061", E=69000.0, G=26000.0, nu=0.33)
    
    repo.materials["M1"] = mat_aco
    repo.materials["M3"] = mat_aluminio
    
    # Seções diferentes
    sec_quad = Section(id="S1", name="Quadrada 300x300", section_type="rectangular", A=0.09, Iz=0.000675)
    sec_ret = Section(id="S2", name="Ret 200x400", section_type="rectangular", A=0.08, Iz=0.00106666)
    
    repo.sections["S1"] = sec_quad
    repo.sections["S2"] = sec_ret
    
    # Criar estrutura: pórtico simples
    # Nós: 1-2 (coluna esq), 2-3 (viga), 3-4 (coluna dir)
    elem1 = repo.add_element(n1=1, n2=2, material_id="M1", section_id="S1")  # Coluna aço
    elem2 = repo.add_element(n1=2, n2=3, material_id="M3", section_id="S2")  # Viga alumínio rotulada
    elem3 = repo.add_element(n1=3, n2=4, material_id="M1", section_id="S1")  # Coluna aço
    
    # Configurar rótulas na viga (típico de pórtico)
    elem2.set_release("n1", ReleaseType.PINNED)  # Rótula no início da viga
    elem2.set_release("n2", ReleaseType.PINNED)  # Rótula no fim da viga
    
    # Geometria do pórtico
    nodes = [
        {"id": 1, "x": 0.0, "y": 0.0},      # Base esquerda
        {"id": 2, "x": 0.0, "y": 4.0},      # Topo esquerdo
        {"id": 3, "x": 6.0, "y": 4.0},      # Topo direito
        {"id": 4, "x": 6.0, "y": 0.0},      # Base direita
    ]
    
    elements = [e.to_dict() for e in repo.elements.values()]
    nodes_dict = {n['id']: n for n in nodes}
    
    # Gerar arquivo estruturado
    print("\n" + "=" * 80)
    print("ARQUIVO ESTRUTURADO GERADO")
    print("=" * 80)
    
    print("\n#########################################################################")
    print("# ARQUIVO DE ENTRADA ESTRUTURAL")
    print("#########################################################################\n")
    
    print("[1] PARÂMETROS_GERAIS")
    print("   TIPO_ANALISE:  NAO_LINEAR_FISICA (Isoladores)")
    print("   GRAUS_LIBERDADE: X, Y, RZ\n")
    
    # Seção [2]: Material do primeiro elemento
    first_elem = elements[0]
    mat_id = first_elem.get("material_id")
    mat = repo.materials.get(mat_id)
    
    print("# -----------------------------------------------------------------------\n")
    print("[2] MATERIAIS")
    print("   ID: 1")
    print(f"   NOME: \"{mat.name if mat else 'Material_Padrão'}\"")
    print(f"   E:     {mat.E if mat else 200000.0}  MPa")
    print(f"   v:     {mat.nu if mat else 0.2}\n")
    
    # Seção [3]: Seção do primeiro elemento
    sec_id = first_elem.get("section_id")
    sec = repo.sections.get(sec_id)
    
    print("# -----------------------------------------------------------------------\n")
    print("[3] SEÇÕES_TRANSVERSAIS")
    print("   ID: 1")
    print(f"   NOME: \"{sec.name if sec else 'Seção_Padrão'}\"")
    print(f"   A:  {sec.A if sec else 0.05}  m²")
    print(f"   Iz: {sec.Iz if sec else 8.333e-6}  m⁴\n")
    
    # Seção [4]: Geometria dos nós
    print("# -----------------------------------------------------------------------\n")
    print("[4] NÓS (GEOMETRIA)")
    print("   NO_ID |  X (m) |  Y (m)")
    for n in nodes:
        print(f"     {n['id']}   |  {n['x']:.6g}  |  {n['y']:.6g}")
    
    # Seção [5]: Conectividade com comprimentos reais
    print("\n# -----------------------------------------------------------------------\n")
    print("[5] BARRAS (CONECTIVIDADE)")
    print("   BARRA_ID | NO_A | NO_B | MAT_ID | SEC_ID | COMPRIMENTO")
    
    lengths = []
    for e in elements:
        n1_data = nodes_dict.get(e['n1'])
        n2_data = nodes_dict.get(e['n2'])
        if n1_data and n2_data:
            dx = n2_data['x'] - n1_data['x']
            dy = n2_data['y'] - n1_data['y']
            length = math.sqrt(dx*dx + dy*dy)
            lengths.append(length)
            print(f"       {e['id']}    |   {e['n1']}  |   {e['n2']}  |    1   |    1   |  {length:.6g}")
        else:
            lengths.append(0)
            print(f"       {e['id']}    |   {e['n1']}  |   {e['n2']}  |    1   |    1   |  -")
    
    # Seção [6]: Rótulas
    print("\n# -----------------------------------------------------------------------\n")
    print("[6] LIBERAÇÕES (RÓTULAS)")
    print("   BARRA_ID | EXTREMIDADE | LIBERDADE")
    
    all_releases = repo.get_all_releases()
    any_rel = False
    for e in elements:
        rel = all_releases.get(e['id'], {})
        n1_release = rel.get("n1")
        n2_release = rel.get("n2")
        
        if n1_release and (n1_release == ReleaseType.PINNED or str(n1_release).endswith("pinned")):
            print(f"       {e['id']}    |   INICIO    | Mz_LIVRE")
            any_rel = True
        if n2_release and (n2_release == ReleaseType.PINNED or str(n2_release).endswith("pinned")):
            print(f"       {e['id']}    |    FIM      | Mz_LIVRE")
            any_rel = True
    
    if not any_rel:
        print("       0    |    -        | -")
    
    # Validação
    print("\n" + "=" * 80)
    print("VALIDAÇÃO DO ARQUIVO GERADO")
    print("=" * 80)
    
    success = True
    
    # Verificar material
    print("\n✓ MATERIAIS:")
    if mat and mat.E == 200000.0 and mat.nu == 0.3:
        print(f"   ✓ {mat.name}: E={mat.E} MPa, ν={mat.nu}")
    else:
        print("   ✗ Material incorreto!")
        success = False
    
    # Verificar seção
    print("\n✓ SEÇÕES:")
    if sec and sec.A == 0.09 and abs(sec.Iz - 0.000675) < 1e-9:
        print(f"   ✓ {sec.name}: A={sec.A} m², Iz={sec.Iz} m⁴")
    else:
        print("   ✗ Seção incorreta!")
        success = False
    
    # Verificar comprimentos
    print("\n✓ COMPRIMENTOS:")
    expected_lengths = [4.0, 6.0, 4.0]  # coluna esq (4m), viga (6m), coluna dir (4m)
    for i, (e, length) in enumerate(zip(elements, lengths)):
        if abs(length - expected_lengths[i]) < 1e-6:
            print(f"   ✓ Elemento {e['id']}: {length:.2f} m")
        else:
            print(f"   ✗ Elemento {e['id']}: {length:.2f} m (esperado {expected_lengths[i]:.2f} m)")
            success = False
    
    # Verificar rótulas
    print("\n✓ RÓTULAS:")
    rotulas_count = 0
    for e in elements:
        rel = all_releases.get(e['id'], {})
        n1_rel = rel.get("n1")
        n2_rel = rel.get("n2")
        
        if n1_rel == ReleaseType.PINNED:
            print(f"   ✓ Elemento {e['id']}, início: ROTULADO")
            rotulas_count += 1
        if n2_rel == ReleaseType.PINNED:
            print(f"   ✓ Elemento {e['id']}, fim: ROTULADO")
            rotulas_count += 1
    
    if rotulas_count == 2:  # Esperamos 2 rótulas (viga com ambas extremidades rotuladas)
        print(f"   ✓ Total de rótulas: {rotulas_count} (correto)")
    else:
        print(f"   ✗ Total de rótulas: {rotulas_count} (esperado 2)")
        success = False
    
    # Resultado final
    print("\n" + "=" * 80)
    print("RESULTADO FINAL")
    print("=" * 80)
    
    if success:
        print("\n✅ ARQUIVO ESTRUTURADO GERADO COM SUCESSO!")
        print("\n✓ Propriedades de material (E, ν) extraídas corretamente")
        print("✓ Propriedades de seção (A, Iz) extraídas corretamente")
        print("✓ Comprimentos calculados automaticamente")
        print("✓ Rótulas detectadas e listadas corretamente")
        print("\n🎉 Sistema completo funcionando perfeitamente!")
    else:
        print("\n❌ ALGUNS TESTES FALHARAM!")
    
    return success


if __name__ == "__main__":
    test_complete_structured_file()
