#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Unified Section & Material Builder for STRUCTRUN
Combines geometry selection, material selection, and properties preview
"""

import tkinter as tk
from tkinter import ttk, messagebox
from sections import SectionCalculator, SectionDatabase, SectionPreview
from materials import MaterialDatabase


class ElementBuilder(ttk.Frame):
    """Unified widget for creating elements with geometry and material"""
    
    def __init__(self, parent, on_element_created=None, colors: dict = None):
        """
        Initialize Element Builder
        
        Args:
            parent: Parent widget
            on_element_created: Callback function(name, n1, n2, area, inertia, material_name)
            colors: Color scheme dictionary
        """
        super().__init__(parent)
        self.on_element_created = on_element_created
        self.colors = colors or {
            'bg': '#FDFBF7',
            'sidebar_bg': '#F3F0E7',
            'accent': '#A68B7C',
            'text': '#2F2F2F',
            'text_secondary': '#7A7A7A'
        }
        
        self.section_db = SectionDatabase()
        self.material_db = MaterialDatabase()
        self.section_type_var = tk.StringVar(value='rectangular')
        self.section_type_var.trace('w', self._on_section_type_change)
        
        self.current_area = 0.0
        self.current_inertia = 0.0
        self.current_section_type = 'rectangular'
        self.current_dimensions = {}
        
        self._build_ui()
    
    def _build_ui(self) -> None:
        """Build the UI"""
        # ---------- TOP SECTION: GEOMETRY SELECTOR ----------
        geom_frame = ttk.LabelFrame(self, text="1. Selecionar Geometria da Seção")
        geom_frame.pack(fill='x', pady=(0, 8))
        
        # Type selection
        ttk.Label(geom_frame, text="Tipo de Secção:").pack(anchor='w', padx=5, pady=(5, 0))
        type_frame = ttk.Frame(geom_frame)
        type_frame.pack(fill='x', padx=5, pady=(0, 8))
        
        for stype, label in [
            ('rectangular', 'Retangular'),
            ('circular', 'Circular'),
            ('t_shape', 'T-Shape'),
            ('i_shape', 'I-Shape')
        ]:
            ttk.Radiobutton(type_frame, text=label, variable=self.section_type_var, value=stype).pack(anchor='w')
        
        # Dimensions input frame
        self.dimensions_frame = ttk.Frame(geom_frame)
        self.dimensions_frame.pack(fill='x', padx=5, pady=(0, 8))
        self.input_vars = {}
        
        # Library selection
        lib_frame = ttk.Frame(geom_frame)
        lib_frame.pack(fill='x', padx=5, pady=(0, 8))
        ttk.Label(lib_frame, text="Ou selecione da biblioteca:").pack(anchor='w')
        self.lib_combo = ttk.Combobox(lib_frame, state='readonly', width=20)
        self.lib_combo.pack(anchor='w', pady=(0, 4))
        self.lib_combo.bind('<<ComboboxSelected>>', self._on_library_select)
        
        ttk.Button(lib_frame, text="📂 Carregar", command=self._load_section, width=12).pack(anchor='w')
        
        # Section properties display
        props_frame = ttk.Frame(geom_frame)
        props_frame.pack(fill='x', padx=5, pady=(0, 8))
        
        ttk.Label(props_frame, text="Área (A) [m²]:").pack(anchor='w')
        self.area_var = tk.StringVar()
        ttk.Entry(props_frame, textvariable=self.area_var, state='readonly', width=20).pack(anchor='w', pady=(0, 4))
        
        ttk.Label(props_frame, text="Inércia (Iz) [m⁴]:").pack(anchor='w')
        self.inertia_var = tk.StringVar()
        ttk.Entry(props_frame, textvariable=self.inertia_var, state='readonly', width=20).pack(anchor='w')
        
        # Section preview
        preview_frame = ttk.LabelFrame(geom_frame, text="Pré-visualização")
        preview_frame.pack(fill='x', padx=5, pady=(8, 0))
        
        self.preview = SectionPreview(preview_frame, width=180, height=150)
        self.preview.pack(fill='both', expand=True, padx=2, pady=2)
        
        # ---------- MIDDLE SECTION: MATERIAL SELECTOR ----------
        mat_frame = ttk.LabelFrame(self, text="2. Selecionar Material")
        mat_frame.pack(fill='x', pady=(0, 8))
        
        ttk.Label(mat_frame, text="Biblioteca de Materiais:").pack(anchor='w', padx=5, pady=(5, 0))
        mat_lib_frame = ttk.Frame(mat_frame)
        mat_lib_frame.pack(fill='x', padx=5, pady=(0, 8))
        
        self.mat_combo = ttk.Combobox(mat_lib_frame, values=self.material_db.list_materials(), state='readonly', width=20)
        self.mat_combo.pack(side='left', padx=(0, 4))
        ttk.Button(mat_lib_frame, text="📂 Carregar", command=self._load_material, width=12).pack(side='left')
        
        # Material properties display
        mat_props_frame = ttk.Frame(mat_frame)
        mat_props_frame.pack(fill='x', padx=5, pady=(0, 8))
        
        ttk.Label(mat_props_frame, text="E [MPa]:").pack(anchor='w')
        self.mat_e_var = tk.StringVar()
        ttk.Entry(mat_props_frame, textvariable=self.mat_e_var, state='readonly', width=20).pack(anchor='w', pady=(0, 2))
        
        ttk.Label(mat_props_frame, text="ν (Poisson):").pack(anchor='w')
        self.mat_nu_var = tk.StringVar()
        ttk.Entry(mat_props_frame, textvariable=self.mat_nu_var, state='readonly', width=20).pack(anchor='w', pady=(0, 2))
        
        ttk.Label(mat_props_frame, text="G [MPa]:").pack(anchor='w')
        self.mat_g_var = tk.StringVar()
        ttk.Entry(mat_props_frame, textvariable=self.mat_g_var, state='readonly', width=20).pack(anchor='w')
        
        # ---------- BOTTOM SECTION: ELEMENT CREATION ----------
        elem_frame = ttk.LabelFrame(self, text="3. Criar Elemento")
        elem_frame.pack(fill='x', pady=(0, 8))
        
        row1 = ttk.Frame(elem_frame)
        row1.pack(fill='x', padx=5, pady=(5, 4))
        ttk.Label(row1, text="Nome Elemento:").pack(side='left', padx=(0, 4))
        self.elem_name_var = tk.StringVar(value="Viga_1")
        ttk.Entry(row1, textvariable=self.elem_name_var, width=15).pack(side='left', padx=(0, 12))
        
        ttk.Label(row1, text="Nó Inicial:").pack(side='left', padx=(0, 4))
        self.elem_n1_var = tk.StringVar(value="")
        ttk.Entry(row1, textvariable=self.elem_n1_var, width=8).pack(side='left', padx=(0, 12))
        
        ttk.Label(row1, text="Nó Final:").pack(side='left', padx=(0, 4))
        self.elem_n2_var = tk.StringVar(value="")
        ttk.Entry(row1, textvariable=self.elem_n2_var, width=8).pack(side='left')
        
        row2 = ttk.Frame(elem_frame)
        row2.pack(fill='x', padx=5, pady=(0, 8))
        ttk.Button(row2, text="✓ Adicionar Elemento", command=self._create_element, width=20).pack(side='left', padx=(0, 4))
        ttk.Button(row2, text="✕ Limpar", command=self._clear_all, width=15).pack(side='left')
        
        # Initialize dimensions
        self._on_section_type_change()
    
    def _on_section_type_change(self, *args) -> None:
        """Update dimension inputs based on section type"""
        # Clear previous inputs
        for widget in self.dimensions_frame.winfo_children():
            widget.destroy()
        
        section_type = self.section_type_var.get()
        self.current_section_type = section_type
        self.input_vars = {}
        
        if section_type == 'rectangular':
            self._add_dimension_input('b', 'Base (b) [m]:', 0.3)
            self._add_dimension_input('h', 'Altura (h) [m]:', 0.5)
        elif section_type == 'circular':
            self._add_dimension_input('d', 'Diâmetro (d) [m]:', 0.3)
        elif section_type == 't_shape':
            self._add_dimension_input('bf', 'Largura mesa (bf) [m]:', 0.3)
            self._add_dimension_input('tf', 'Espessura mesa (tf) [m]:', 0.015)
            self._add_dimension_input('h', 'Altura total (h) [m]:', 0.4)
            self._add_dimension_input('tw', 'Espessura alma (tw) [m]:', 0.01)
        elif section_type == 'i_shape':
            self._add_dimension_input('bf', 'Largura mesa (bf) [m]:', 0.1)
            self._add_dimension_input('tf', 'Espessura mesa (tf) [m]:', 0.01)
            self._add_dimension_input('h', 'Altura total (h) [m]:', 0.2)
            self._add_dimension_input('tw', 'Espessura alma (tw) [m]:', 0.006)
        
        self._update_section_properties()
    
    def _add_dimension_input(self, key: str, label: str, default: float) -> None:
        """Add dimension input field"""
        ttk.Label(self.dimensions_frame, text=label).pack(anchor='w', pady=(0, 2))
        var = tk.StringVar(value=str(default))
        var.trace('w', lambda *args: self._update_section_properties())
        ttk.Entry(self.dimensions_frame, textvariable=var, width=20).pack(anchor='w', pady=(0, 4))
        self.input_vars[key] = var
    
    def _update_section_properties(self) -> None:
        """Calculate section properties"""
        try:
            dims = {k: float(v.get()) if v.get() else 0 for k, v in self.input_vars.items()}
            section_type = self.section_type_var.get()
            
            if section_type == 'rectangular':
                A, Iz = SectionCalculator.rectangular(dims['b'], dims['h'])
            elif section_type == 'circular':
                A, Iz = SectionCalculator.circular(dims['d'])
            elif section_type == 't_shape':
                A, Iz, _ = SectionCalculator.t_shape(dims['bf'], dims['tf'], dims['h'], dims['tw'])
            elif section_type == 'i_shape':
                A, Iz = SectionCalculator.i_shape(dims['bf'], dims['tf'], dims['h'], dims['tw'])
            else:
                A, Iz = 0, 0
            
            self.current_area = A
            self.current_inertia = Iz
            self.current_dimensions = dims
            
            self.area_var.set(f"{A:.6f}")
            self.inertia_var.set(f"{Iz:.8f}")
            self.preview.update_preview(section_type, dims)
        
        except (ValueError, ZeroDivisionError):
            self.area_var.set('')
            self.inertia_var.set('')
    
    def _on_library_select(self, *args) -> None:
        """Handle library selection"""
        name = self.lib_combo.get()
        if name:
            self._load_section()
    
    def _load_section(self) -> None:
        """Load section from library"""
        name = self.lib_combo.get()
        if not name:
            messagebox.showwarning("Selecione Secção", "Por favor, selecione uma secção.")
            return
        
        sec = self.section_db.get_section(name)
        if sec:
            self.section_type_var.set(sec.section_type)
            for key, value in sec.dimensions.items():
                if key in self.input_vars:
                    self.input_vars[key].set(str(value))
    
    def _load_material(self) -> None:
        """Load material from library"""
        name = self.mat_combo.get()
        if not name:
            messagebox.showwarning("Selecione Material", "Por favor, selecione um material.")
            return
        
        mat = self.material_db.get_material(name)
        if mat:
            self.mat_e_var.set(f"{mat.E:.0f}")
            self.mat_nu_var.set(f"{mat.nu:.3f}")
            self.mat_g_var.set(f"{mat.G:.1f}")
    
    def _create_element(self) -> None:
        """Create element with selected section and material"""
        n1_str = self.elem_n1_var.get().strip()
        n2_str = self.elem_n2_var.get().strip()
        name = self.elem_name_var.get().strip()
        mat_name = self.mat_combo.get()
        
        if not n1_str or not n2_str:
            messagebox.showwarning("Nós Obrigatórios", "Por favor, insira os nós inicial e final.")
            return
        
        if not mat_name:
            messagebox.showwarning("Material Obrigatório", "Por favor, selecione um material.")
            return
        
        if self.current_area <= 0:
            messagebox.showwarning("Seção Inválida", "Calcule uma seção válida primeiro.")
            return
        
        try:
            n1 = int(n1_str)
            n2 = int(n2_str)
        except ValueError:
            messagebox.showerror("Nós Inválidos", "Os nós devem ser números inteiros.")
            return
        
        # Callback
        if self.on_element_created:
            self.on_element_created(
                name=name,
                n1=n1,
                n2=n2,
                area=self.current_area,
                inertia=self.current_inertia,
                material_name=mat_name
            )
        
        messagebox.showinfo("Sucesso", f"Elemento '{name}' criado com sucesso!\nA={self.current_area:.6f}, Iz={self.current_inertia:.8f}")
        self._clear_all()
    
    def _clear_all(self) -> None:
        """Clear all fields"""
        self.elem_name_var.set("Viga_1")
        self.elem_n1_var.set("")
        self.elem_n2_var.set("")
        self.mat_combo.set("")
        self.mat_e_var.set("")
        self.mat_nu_var.set("")
        self.mat_g_var.set("")
        for var in self.input_vars.values():
            var.set("")
        self.area_var.set("")
        self.inertia_var.set("")


if __name__ == '__main__':
    # Test the Element Builder
    root = tk.Tk()
    root.title("Element Builder - Test")
    root.geometry("600x800")
    
    def on_element_created(**kwargs):
        print(f"Element created: {kwargs}")
    
    widget = ElementBuilder(root, on_element_created=on_element_created)
    widget.pack(fill='both', expand=True, padx=10, pady=10)
    
    root.mainloop()
