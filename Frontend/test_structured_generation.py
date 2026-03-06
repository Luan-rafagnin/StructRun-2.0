#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Teste de geração do arquivo estruturado com material/seção corretamente extraídos
"""

from data_models import Material, Section, Element, ElementRepository


def test_structured_generation():
    """Simula a geração do arquivo estruturado"""
    # Criar repositório
    repo = ElementRepository()
    
    # Adicionar materiais (igual ao materials_db.json)
    mat_aco = Material(
        id="M1",
        name="Aço Estrutural",
        E=200000.0,
        G=80000.0,
        nu=0.3,
        gamma=78.5
    )
    mat_aluminio = Material(
        id="M3",
        name="Alumínio 6061",
        E=69000.0,
        G=26000.0,
        nu=0.33,
        gamma=27.0
    )
    repo.materials["M1"] = mat_aco
    repo.materials["M3"] = mat_aluminio
    
    # Adicionar seções (igual ao sections_db.json)
    sec_quad = Section(
        id="S1",
        name="Quadrada 300x300",
        section_type="rectangular",
        A=0.09,
        Iz=0.000675
    )
    sec_ret = Section(
        id="S2",
        name="Ret 200x400",
        section_type="rectangular",
        A=0.08,
        Iz=0.00106666
    )
    repo.sections["S1"] = sec_quad
    repo.sections["S2"] = sec_ret
    
    # Adicionar elemento com Alumínio 6061 + Ret 200x400
    elem = repo.add_element(n1=1, n2=2, material_id="M3", section_id="S2")
    
    # Simular extração (igual ao código corrigido)
    elements = [e.to_dict() for e in repo.elements.values()]
    
    print("=" * 70)
    print("TESTE: Extração de Material/Seção de Elementos")
    print("=" * 70)
    
    if elements:
        first_elem = elements[0]
        print(f"\nElemento #{first_elem['id']}:")
        print(f"  n1={first_elem['n1']}, n2={first_elem['n2']}")
        print(f"  material_id={first_elem.get('material_id')}")
        print(f"  section_id={first_elem.get('section_id')}")
        
        mat_id = first_elem.get("material_id")
        sec_id = first_elem.get("section_id")
        
        mat = repo.materials.get(mat_id) if mat_id else None
        sec = repo.sections.get(sec_id) if sec_id else None
        
        print(f"\nMaterial extraído: {mat.name if mat else 'None'}")
        if mat:
            print(f"  E = {mat.E} MPa")
            print(f"  ν = {mat.nu}")
        
        print(f"\nSeção extraída: {sec.name if sec else 'None'}")
        if sec:
            print(f"  A = {sec.A} m²")
            print(f"  Iz = {sec.Iz} m⁴")
        
        # Verificar valores esperados
        print("\n" + "=" * 70)
        print("VALIDAÇÃO:")
        print("=" * 70)
        
        success = True
        if mat and mat.E == 69000.0 and mat.nu == 0.33:
            print("✓ Material correto: Alumínio 6061 (E=69000 MPa, ν=0.33)")
        else:
            print("✗ Material INCORRETO!")
            success = False
        
        if sec and sec.A == 0.08 and sec.Iz == 0.00106666:
            print("✓ Seção correta: Ret 200x400 (A=0.08 m², Iz=0.00106666 m⁴)")
        else:
            print("✗ Seção INCORRETA!")
            success = False
        
        if success:
            print("\n🎉 TESTE APROVADO! Material e seção extraídos corretamente.")
        else:
            print("\n❌ TESTE FALHOU!")
        
        return success
    else:
        print("❌ Nenhum elemento encontrado!")
        return False


if __name__ == "__main__":
    test_structured_generation()
