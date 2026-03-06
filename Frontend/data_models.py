#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
STRUCTRUN v2.0 - Element Data Model (Refactored)

Classes refatoradas para suportar propriedades POR ELEMENTO:
  - Material: material properties (id, E, G, ν, γ, α)
  - Section: seção properties (id, A, Iz, type)
  - Element: REFATORADO - agora tem material_id, section_id, releases
  - Release: Nova classe para gestão de libertações (rótulas)
"""

import json
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Optional, Dict, Any


class ReleaseType(Enum):
    """Tipo de libertação em uma extremidade de elemento"""
    RIGID = "rigid"      # Rígida - transmite momento
    PINNED = "pinned"    # Rotulada - permite rotação livre


class LoadType(Enum):
    """Tipo de carga distribuída"""
    UNIFORM = "uniform"        # Carga uniforme (retangular)
    LINEAR = "linear"          # Carga linear triangular
    TRIANGULAR = "triangular"  # Carga triangular (q_ini != q_fim)


@dataclass
class Material:
    """Propriedades de material"""
    id: str              # Identificador único (ex: "M1", "Concreto_C30")
    name: str            # Nome (ex: "Concreto C30/37")
    E: float             # Módulo de elasticidade [MPa]
    G: float             # Módulo de distorção [MPa]
    nu: float            # Coeficiente de Poisson (0.0-0.5)
    gamma: float = 25.0  # Peso volúmico [kN/m³]
    alpha: float = 0.00001  # Coeficiente de dilatação térmica [1/°C]
    
    def __post_init__(self):
        """Validação básica"""
        if self.E <= 0 or self.G <= 0:
            raise ValueError(f"E e G devem ser positivos")
        if not (0 <= self.nu <= 0.5):
            raise ValueError(f"Poisson deve estar entre 0 e 0.5")
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Material':
        return cls(**data)


@dataclass
class Section:
    """Propriedades de seção transversal"""
    id: str              # Identificador único (ex: "S1", "Ret_30x50")
    name: str            # Nome (ex: "Retangular 30x50")
    section_type: str    # Tipo: "rectangular", "circular", "i_shape", "t_shape"
    A: float             # Área [m²]
    Iz: float            # Inércia (momento de 2ª ordem) [m⁴]
    dimensions: Dict[str, float] = None  # Parâmetros geométricos
    
    def __post_init__(self):
        """Validação"""
        if self.A <= 0 or self.Iz <= 0:
            raise ValueError(f"A e Iz devem ser positivos")
        if self.dimensions is None:
            self.dimensions = {}
    
    def to_dict(self) -> Dict:
        data = asdict(self)
        if isinstance(self.dimensions, dict):
            data['dimensions'] = self.dimensions
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Section':
        return cls(**data)


@dataclass
class Release:
    """Libertação em uma extremidade de elemento"""
    element_id: int           # ID do elemento
    node_position: str        # "n1" ou "n2" (qual extremidade)
    release_type: ReleaseType # RIGID ou PINNED
    
    def to_dict(self) -> Dict:
        return {
            "element_id": self.element_id,
            "node_position": self.node_position,
            "release_type": self.release_type.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Release':
        data_copy = data.copy()
        data_copy['release_type'] = ReleaseType(data['release_type'])
        return cls(**data_copy)


@dataclass
class Element:
    """
    REFATORADO: Elemento estrutural com propriedades locais
    
    ANTES (v1.0):
      - area: float (global)
      - inertia: float (global)
    
    DEPOIS (v2.0):
      - material_id: str (referência ao material)
      - section_id: str (referência à seção)
      - releases: dict com libertações
    """
    id: int                      # Identificador único
    n1: int                       # Nó inicial
    n2: int                       # Nó final
    material_id: str = None       # ← NOVO: ID do material (ex: "M1")
    section_id: str = None        # ← NOVO: ID da seção (ex: "S1")
    releases: Dict[str, ReleaseType] = None  # ← NOVO: {"n1": RIGID, "n2": PINNED}
    q_dist: float = 0.0           # Carga distribuída uniforme [kN/m]
    q_type: LoadType = LoadType.UNIFORM  # tipo de carga
    q_end: float = 0.0            # valor final para cargas trapezoidais (legado)
    q_lin_i: float = 0.0          # Carga triangular: intensidade no nó i [kN/m]
    q_lin_j: float = 0.0          # Carga triangular: intensidade no nó j [kN/m]
    
    def __post_init__(self):
        """Inicializar defaults"""
        if self.releases is None:
            # Default: ambas extremidades rígidas
            self.releases = {
                "n1": ReleaseType.RIGID,
                "n2": ReleaseType.RIGID
            }
        
        if isinstance(self.q_type, str):
            self.q_type = LoadType(self.q_type)
    
    def set_release(self, node_position: str, release_type: ReleaseType) -> None:
        """
        Definir libertação em uma extremidade.
        
        Args:
            node_position: "n1" ou "n2"
            release_type: ReleaseType.RIGID ou .PINNED
        """
        if node_position not in ("n1", "n2"):
            raise ValueError(f"node_position deve ser 'n1' ou 'n2'")
        self.releases[node_position] = release_type
    
    def get_release(self, node_position: str) -> ReleaseType:
        """Obter libertação de uma extremidade"""
        return self.releases.get(node_position, ReleaseType.RIGID)
    
    def has_release_at_n1(self) -> bool:
        """Rótula no nó inicial?"""
        return self.releases.get("n1") == ReleaseType.PINNED
    
    def has_release_at_n2(self) -> bool:
        """Rótula no nó final?"""
        return self.releases.get("n2") == ReleaseType.PINNED
    
    def to_dict(self) -> Dict[str, Any]:
        """Serializar para JSON"""
        release_dict = {
            k: (v.value if hasattr(v, "value") else v)
            for k, v in self.releases.items()
        }
        
        return {
            "id": self.id,
            "n1": self.n1,
            "n2": self.n2,
            "material_id": self.material_id,
            "section_id": self.section_id,
            "releases": release_dict,
            "q_dist": self.q_dist,
            "q_type": self.q_type.value if isinstance(self.q_type, LoadType) else self.q_type,
            "q_end": self.q_end,
            "q_lin_i": self.q_lin_i,
            "q_lin_j": self.q_lin_j,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Element':
        """Deserializar de JSON"""
        data_copy = data.copy()
        
        # Converter release strings para enums
        if "releases" in data_copy and isinstance(data_copy["releases"], dict):
            data_copy["releases"] = {
                k: ReleaseType(v) if isinstance(v, str) else v
                for k, v in data_copy["releases"].items()
            }
        
        # Converter q_type string para enum
        if "q_type" in data_copy and isinstance(data_copy["q_type"], str):
            data_copy["q_type"] = LoadType(data_copy["q_type"])
        
        return cls(**data_copy)
    
    def __repr__(self) -> str:
        releases_str = ", ".join(f"{k}:{v.value}" for k, v in self.releases.items())
        return (f"Element(id={self.id}, n{self.n1}-n{self.n2}, "
                f"mat={self.material_id}, sec={self.section_id}, "
                f"releases={{{releases_str}}})")


class ElementRepository:
    """
    Repository para gerenciar elementos com suas propriedades.
    Encapsula lógica de CRUD e validações.
    """
    
    def __init__(self):
        self.elements: Dict[int, Element] = {}
        self.next_id = 1
        self.materials: Dict[str, Material] = {}
        self.sections: Dict[str, Section] = {}
    
    # ==================== ELEMENTOS ====================
    
    def add_element(self, n1: int, n2: int, 
                   material_id: str = None, 
                   section_id: str = None) -> Element:
        """Adicionar novo elemento"""
        elem = Element(
            id=self.next_id,
            n1=n1,
            n2=n2,
            material_id=material_id,
            section_id=section_id
        )
        self.elements[elem.id] = elem
        self.next_id += 1
        return elem
    
    def get_element(self, elem_id: int) -> Optional[Element]:
        """Obter elemento por ID"""
        return self.elements.get(elem_id)
    
    def update_element(self, elem_id: int, **kwargs) -> Optional[Element]:
        """Atualizar propriedades de um elemento"""
        elem = self.elements.get(elem_id)
        if not elem:
            return None
        
        for key, value in kwargs.items():
            if hasattr(elem, key):
                setattr(elem, key, value)
        
        return elem
    
    def assign_material_to_elements(self, material_id: str, 
                                   element_ids: list[int]) -> int:
        """
        Atribuir um material a múltiplos elementos.
        
        Returns: número de elementos atualizados
        """
        count = 0
        for elem_id in element_ids:
            if elem_id in self.elements:
                self.elements[elem_id].material_id = material_id
                count += 1
        return count
    
    def assign_section_to_elements(self, section_id: str,
                                  element_ids: list[int]) -> int:
        """Atribuir uma seção a múltiplos elementos."""
        count = 0
        for elem_id in element_ids:
            if elem_id in self.elements:
                self.elements[elem_id].section_id = section_id
                count += 1
        return count
    
    def elements_list(self) -> list[Element]:
        """Listar todos os elementos"""
        return sorted(self.elements.values(), key=lambda e: e.id)
    
    def get_all_releases(self) -> Dict[int, Dict[str, ReleaseType]]:
        """FASE 4: Get all releases organized by element ID
        
        Returns: {elem_id: {n1: ReleaseType, n2: ReleaseType}}
        """
        result = {}
        for elem_id, elem in self.elements.items():
            if elem.releases:
                result[elem_id] = elem.releases.copy()
        return result
    
    def set_element_releases(self, elem_id: int, releases: Dict[str, ReleaseType]) -> bool:
        """FASE 4: Set releases for an element
        
        Args:
            elem_id: Element ID
            releases: {n1: ReleaseType, n2: ReleaseType}
            
        Returns: True if updated, False if element not found
        """
        elem = self.elements.get(elem_id)
        if not elem:
            return False
        elem.releases = releases.copy()
        return True
    
    # ==================== MATERIAIS ====================
    
    def add_material(self, mat_id: str, name: str, E: float, G: float, 
                    nu: float, **kwargs) -> Material:
        """Adicionar novo material"""
        mat = Material(id=mat_id, name=name, E=E, G=G, nu=nu, **kwargs)
        self.materials[mat_id] = mat
        return mat
    
    def get_material(self, mat_id: str) -> Optional[Material]:
        """Obter material por ID"""
        return self.materials.get(mat_id)
    
    def materials_list(self) -> list[Material]:
        """Listar todos os materiais"""
        return list(self.materials.values())
    
    # ==================== SEÇÕES ====================
    
    def add_section(self, sec_id: str, name: str, section_type: str,
                   A: float, Iz: float, **kwargs) -> Section:
        """Adicionar nova seção"""
        sec = Section(id=sec_id, name=name, section_type=section_type,
                     A=A, Iz=Iz, **kwargs)
        self.sections[sec_id] = sec
        return sec
    
    def get_section(self, sec_id: str) -> Optional[Section]:
        """Obter seção por ID"""
        return self.sections.get(sec_id)
    
    def sections_list(self) -> list[Section]:
        """Listar todas as seções"""
        return list(self.sections.values())
    
    # ==================== SERIALIZAÇÃO ====================
    
    def to_dict(self) -> Dict:
        """Serializar para JSON"""
        return {
            "version": "2.0",
            "elements": [e.to_dict() for e in self.elements_list()],
            "materials": [m.to_dict() for m in self.materials_list()],
            "sections": [s.to_dict() for s in self.sections_list()]
        }
    
    def from_dict(self, data: Dict) -> None:
        """Deserializar de JSON"""
        version = data.get("version", "1.0")
        
        # Carregar materiais
        for mat_data in data.get("materials", []):
            mat = Material.from_dict(mat_data)
            self.materials[mat.id] = mat
        
        # Carregar seções
        for sec_data in data.get("sections", []):
            sec = Section.from_dict(sec_data)
            self.sections[sec.id] = sec
        
        # Carregar elementos
        for elem_data in data.get("elements", []):
            elem = Element.from_dict(elem_data)
            self.elements[elem.id] = elem
            if elem.id >= self.next_id:
                self.next_id = elem.id + 1


# ============================================================================
# TESTE/EXEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    # Criar repositório
    repo = ElementRepository()
    
    # Criar materiais
    m1 = repo.add_material("M1", "Concreto C30/37", E=33000, G=13750, nu=0.2)
    m2 = repo.add_material("M2", "Aço S275", E=210000, G=81000, nu=0.3)
    
    # Criar seções
    s1 = repo.add_section("S1", "Ret 30x50", "rectangular", A=0.15, Iz=0.003125)
    s2 = repo.add_section("S2", "Circ ⌀30", "circular", A=0.0707, Iz=0.000398)
    
    # Criar elementos
    e1 = repo.add_element(n1=1, n2=2, material_id="M1", section_id="S1")
    e2 = repo.add_element(n1=2, n2=3, material_id="M2", section_id="S2")
    e3 = repo.add_element(n1=3, n2=4, material_id="M1", section_id="S1")
    
    # Definir libertações
    e1.set_release("n2", ReleaseType.PINNED)  # Rótula no nó 2
    e2.set_release("n1", ReleaseType.PINNED)  # Rótula no nó 2
    
    # Testar queries
    print("Elementos:") 
    for e in repo.elements_list():
        print(f"  {e}")
    
    # Atribuir Aço a todos os elementos
    print("\nAtribuindo Aço S275 a todos...")
    repo.assign_material_to_elements("M2", [e1.id, e2.id, e3.id])
    
    print("\nApós atribuição:")
    for e in repo.elements_list():
        print(f"  {e}")
    
    # Serializar
    print("\nJSON:")
    import json
    print(json.dumps(repo.to_dict(), indent=2))
