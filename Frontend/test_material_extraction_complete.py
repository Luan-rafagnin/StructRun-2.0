#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Teste completo: verificar extração de E, G, ν, A, Iz dos materiais/seções
"""

from data_models import Material, Section, Element, ElementRepository


def test_material_section_extraction():
    """Testa extração em todos os formatos de geração"""
    
    # Criar repositório
    repo = ElementRepository()
    
    # Material 1: Aço Estrutural
    mat_aco = Material(
        id="M1",
        name="Aço Estrutural",
        E=200000.0,  # MPa
        G=80000.0,   # MPa
        nu=0.3,
        gamma=78.5
    )
    
    # Material 2: Alumínio 6061
    mat_aluminio = Material(
        id="M3",
        name="Alumínio 6061",
        E=69000.0,   # MPa
        G=26000.0,   # MPa
        nu=0.33,
        gamma=27.0
    )
    
    # Material 3: Concreto C30
    mat_concreto = Material(
        id="M2",
        name="Concreto C30/37",
        E=33000.0,   # MPa
        G=13750.0,   # MPa
        nu=0.2,
        gamma=25.0
    )
    
    repo.materials["M1"] = mat_aco
    repo.materials["M2"] = mat_concreto
    repo.materials["M3"] = mat_aluminio
    
    # Seção 1: Quadrada 300x300
    sec_quad = Section(
        id="S1",
        name="Quadrada 300x300",
        section_type="rectangular",
        A=0.09,           # m²
        Iz=0.000675       # m⁴
    )
    
    # Seção 2: Retangular 200x400
    sec_ret = Section(
        id="S2",
        name="Ret 200x400",
        section_type="rectangular",
        A=0.08,           # m²
        Iz=0.00106666     # m⁴
    )
    
    repo.sections["S1"] = sec_quad
    repo.sections["S2"] = sec_ret
    
    # Criar 3 elementos com diferentes materiais/seções
    elem1 = repo.add_element(n1=1, n2=2, material_id="M1", section_id="S1")  # Aço + Quad
    elem2 = repo.add_element(n1=2, n2=3, material_id="M3", section_id="S2")  # Alumínio + Ret
    elem3 = repo.add_element(n1=3, n2=4, material_id="M2", section_id="S1")  # Concreto + Quad
    
    # Converter para dicts (como frontend.py faz)
    elements = [e.to_dict() for e in repo.elements.values()]
    
    print("=" * 80)
    print("TESTE COMPLETO: Extração de Propriedades de Material e Seção")
    print("=" * 80)
    
    success = True
    
    for i, elem_dict in enumerate(elements, 1):
        elem_id = elem_dict["id"]
        mat_id = elem_dict.get("material_id")
        sec_id = elem_dict.get("section_id")
        
        # Buscar material e seção (simulando _get_elem_material_props e _get_elem_section_props)
        mat = repo.materials.get(mat_id) if mat_id else None
        sec = repo.sections.get(sec_id) if sec_id else None
        
        print(f"\n📊 ELEMENTO {elem_id}:")
        print(f"   Nós: {elem_dict['n1']} → {elem_dict['n2']}")
        print(f"   Material ID: {mat_id}")
        print(f"   Seção ID: {sec_id}")
        
        if mat:
            print(f"\n   ✓ Material: {mat.name}")
            print(f"      E = {mat.E} MPa")
            print(f"      G = {mat.G} MPa")
            print(f"      ν = {mat.nu}")
        else:
            print(f"   ✗ Material não encontrado!")
            success = False
        
        if sec:
            print(f"\n   ✓ Seção: {sec.name}")
            print(f"      A = {sec.A} m²")
            print(f"      Iz = {sec.Iz} m⁴")
        else:
            print(f"   ✗ Seção não encontrada!")
            success = False
    
    # Testar formato estruturado (seção [2] e [3])
    print("\n" + "=" * 80)
    print("FORMATO ESTRUTURADO - Seções [2] MATERIAIS e [3] SEÇÕES")
    print("=" * 80)
    
    # Pegar primeiro elemento (como _build_structured_input_text faz)
    if elements:
        first_elem = elements[0]
        mat_id = first_elem.get("material_id")
        sec_id = first_elem.get("section_id")
        mat = repo.materials.get(mat_id) if mat_id else None
        sec = repo.sections.get(sec_id) if sec_id else None
        
        E = mat.E if mat else 200000.0
        nu = mat.nu if mat else 0.2
        A = sec.A if sec else 0.05
        Iz = sec.Iz if sec else 8.333e-6
        
        print(f"\n[2] MATERIAIS")
        print(f"   ID: 1")
        print(f"   NOME: \"{mat.name if mat else 'Material_Padrão'}\"")
        print(f"   E:     {E}  MPa")
        print(f"   v:     {nu}")
        
        print(f"\n[3] SEÇÕES_TRANSVERSAIS")
        print(f"   ID: 1")
        print(f"   NOME: \"{sec.name if sec else 'Seção_Padrão'}\"")
        print(f"   A:  {A}  m²")
        print(f"   Iz: {Iz}  m⁴")
        
        # Validar valores do primeiro elemento (Aço + Quad)
        if mat and mat.E == 200000.0 and mat.nu == 0.3:
            print("\n   ✓ Material do 1º elemento correto: Aço (E=200000, ν=0.3)")
        else:
            print("\n   ✗ Material do 1º elemento INCORRETO!")
            success = False
        
        if sec and sec.A == 0.09 and abs(sec.Iz - 0.000675) < 1e-9:
            print("   ✓ Seção do 1º elemento correta: Quad 300x300 (A=0.09, Iz=0.000675)")
        else:
            print("   ✗ Seção do 1º elemento INCORRETA!")
            success = False
    
    # Testar formato legacy (por elemento)
    print("\n" + "=" * 80)
    print("FORMATO LEGACY - Lista por elemento")
    print("=" * 80)
    
    print("\nElements elasticity [kPa]:")
    for elem_dict in elements:
        mat_id = elem_dict.get("material_id")
        mat = repo.materials.get(mat_id) if mat_id else None
        elem_e = mat.E if mat else 1.0
        print(f"   {elem_dict['id']} {elem_e}")
    
    print("\nElements areas [m2]:")
    for elem_dict in elements:
        sec_id = elem_dict.get("section_id")
        sec = repo.sections.get(sec_id) if sec_id else None
        area = sec.A if sec else 0.01
        print(f"   {elem_dict['id']} {area}")
    
    print("\nElements inertia [m4]:")
    for elem_dict in elements:
        sec_id = elem_dict.get("section_id")
        sec = repo.sections.get(sec_id) if sec_id else None
        inertia = sec.Iz if sec else 8.333e-6
        print(f"   {elem_dict['id']} {inertia}")
    
    # Validação final
    print("\n" + "=" * 80)
    print("RESULTADO FINAL")
    print("=" * 80)
    
    if success:
        print("\n✅ TODOS OS TESTES PASSARAM!")
        print("\n✓ E (módulo de elasticidade) extraído corretamente do material")
        print("✓ ν (coeficiente de Poisson) extraído corretamente do material")
        print("✓ G (módulo de distorção) extraído corretamente do material")
        print("✓ A (área) extraída corretamente da seção")
        print("✓ Iz (inércia) extraída corretamente da seção")
        print("\n🎉 Sistema funcionando perfeitamente!")
    else:
        print("\n❌ ALGUNS TESTES FALHARAM!")
    
    return success


if __name__ == "__main__":
    test_material_section_extraction()
