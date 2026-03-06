#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Cross-Section Calculator for STRUCTRUN
Supports: Rectangular, Circular, T-Shape, I-Shape
Calculates: Area (A), Moment of Inertia (Iz)
Includes visual preview of sections
"""

import math
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from dataclasses import dataclass
from typing import Callable


@dataclass
class SectionProperties:
    """Container for section geometric properties"""
    name: str
    section_type: str  # rectangular, circular, t_shape, i_shape
    A: float  # Area [m² or cm²]
    Iz: float  # Second moment of inertia [m⁴ or cm⁴]
    dimensions: dict  # Store original dimensions
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'name': self.name,
            'section_type': self.section_type,
            'A': self.A,
            'Iz': self.Iz,
            'dimensions': self.dimensions
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'SectionProperties':
        """Create from dictionary"""
        return SectionProperties(
            name=data['name'],
            section_type=data['section_type'],
            A=data['A'],
            Iz=data['Iz'],
            dimensions=data.get('dimensions', {})
        )


class SectionCalculator:
    """Calculate geometric properties for different section types"""
    
    @staticmethod
    def rectangular(b: float, h: float) -> tuple[float, float]:
        """
        Rectangular section
        
        Args:
            b: Base [units]
            h: Height [units]
        
        Returns:
            (A, Iz)
        """
        A = b * h
        Iz = (b * h**3) / 12
        return A, Iz
    
    @staticmethod
    def circular(d: float) -> tuple[float, float]:
        """
        Circular section (solid circle)
        
        Args:
            d: Diameter [units]
        
        Returns:
            (A, Iz)
        """
        r = d / 2
        A = math.pi * r**2
        Iz = (math.pi * d**4) / 64
        return A, Iz
    
    @staticmethod
    def t_shape(bf: float, tf: float, h: float, tw: float) -> tuple[float, float, float]:
        """
        T-Shape section (with centroid calculation)
        
        Args:
            bf: Flange width [units]
            tf: Flange thickness [units]
            h: Total height [units]
            tw: Web thickness [units]
        
        Returns:
            (A, Iz, yG) - yG is the distance from bottom to centroid
        """
        # Area
        A_flange = bf * tf
        A_web = tw * (h - tf)
        A = A_flange + A_web
        
        # Centroid from bottom
        yG = (A_flange * (h - tf / 2) + A_web * (h - tf) / 2) / A
        
        # Moment of inertia (parallel axis theorem)
        # Flange inertia
        Iz_flange = (bf * tf**3) / 12 + A_flange * (h - tf / 2 - yG)**2
        # Web inertia
        yG_web = (h - tf) / 2
        Iz_web = (tw * (h - tf)**3) / 12 + A_web * (yG_web - yG)**2
        
        Iz = Iz_flange + Iz_web
        
        return A, Iz, yG
    
    @staticmethod
    def i_shape(bf: float, tf: float, h: float, tw: float) -> tuple[float, float]:
        """
        I-Shape section (double symmetry - simplified formula)
        
        Args:
            bf: Flange width [units]
            tf: Flange thickness [units]
            h: Total height [units]
            tw: Web thickness [units]
        
        Returns:
            (A, Iz)
        """
        # Area
        A = 2 * bf * tf + tw * (h - 2 * tf)
        
        # Simplified formula for double-symmetric I-shape
        # Iz = (bf * h³) / 12 - ((bf - tw) * (h - 2*tf)³) / 12
        Iz = (bf * h**3) / 12 - ((bf - tw) * (h - 2 * tf)**3) / 12
        
        return A, Iz


class SectionDatabase:
    """Manage section persistence (JSON)"""
    
    def __init__(self, filepath: str = 'sections_db.json'):
        """
        Initialize database
        
        Args:
            filepath: Path to JSON database file
        """
        self.filepath = Path(filepath)
        self.sections: dict[str, SectionProperties] = {}
        self.load_from_json()
    
    def add_section(self, section: SectionProperties) -> None:
        """Add or update a section"""
        self.sections[section.name] = section
        self.save_to_json()
    
    def remove_section(self, name: str) -> None:
        """Remove a section by name"""
        if name in self.sections:
            del self.sections[name]
            self.save_to_json()
    
    def get_section(self, name: str) -> SectionProperties | None:
        """Get section by name"""
        return self.sections.get(name)
    
    def list_sections(self, section_type: str = None) -> list[str]:
        """Get list of section names, optionally filtered by type"""
        if section_type:
            return sorted([
                name for name, sec in self.sections.items()
                if sec.section_type == section_type
            ])
        return sorted(self.sections.keys())
    
    def save_to_json(self) -> None:
        """Save all sections to JSON file"""
        data = {
            name: sec.to_dict()
            for name, sec in self.sections.items()
        }
        try:
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving sections database: {e}")
    
    def load_from_json(self) -> None:
        """Load sections from JSON file"""
        if not self.filepath.exists():
            self._create_default_sections()
            return
        
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.sections = {
                name: SectionProperties.from_dict(sec_data)
                for name, sec_data in data.items()
            }
        except Exception as e:
            print(f"Error loading sections database: {e}")
            self._create_default_sections()
    
    def _create_default_sections(self) -> None:
        """Create default sections library"""
        defaults = [
            # Rectangular sections
            SectionProperties(
                "Ret 200x400", "rectangular",
                *SectionCalculator.rectangular(0.2, 0.4),
                {'b': 0.2, 'h': 0.4}
            ),
            SectionProperties(
                "Ret 300x500", "rectangular",
                *SectionCalculator.rectangular(0.3, 0.5),
                {'b': 0.3, 'h': 0.5}
            ),
            # Circular sections
            SectionProperties(
                "Circ ∅300", "circular",
                *SectionCalculator.circular(0.3),
                {'d': 0.3}
            ),
            # I-Shape sections
            SectionProperties(
                "IPE 200", "i_shape",
                *SectionCalculator.i_shape(0.1, 0.0085, 0.2, 0.0053),
                {'bf': 0.1, 'tf': 0.0085, 'h': 0.2, 'tw': 0.0053}
            ),
        ]
        for sec in defaults:
            self.add_section(sec)


class SectionPreview(ttk.Frame):
    """Canvas to preview section geometry"""
    
    def __init__(self, parent, width=200, height=200):
        super().__init__(parent)
        self.width = width
        self.height = height
        self.canvas = tk.Canvas(self, width=width, height=height, bg='#f5f5f5', relief='sunken', bd=1)
        self.canvas.pack(fill='both', expand=True)
        self.section_type = None
        self.dimensions = {}
    
    def draw_rectangular(self, b: float, h: float) -> None:
        """Draw rectangular section"""
        self.canvas.delete('all')
        
        # Scale to fit canvas
        scale = min((self.width - 40) / max(b, 0.001), (self.height - 40) / max(h, 0.001))
        
        x1 = (self.width - b * scale) / 2
        y1 = (self.height - h * scale) / 2
        x2 = x1 + b * scale
        y2 = y1 + h * scale
        
        # Draw rectangle
        self.canvas.create_rectangle(x1, y1, x2, y2, fill='#e8e4dc', outline='#a68b7c', width=2)
        
        # Draw dimensions
        self.canvas.create_line(x1, y2 + 10, x2, y2 + 10, width=1)
        self.canvas.create_text((x1 + x2) / 2, y2 + 20, text=f'b={b:.3f}', font=('Arial', 9))
        
        self.canvas.create_line(x2 + 10, y1, x2 + 10, y2, width=1)
        self.canvas.create_text(x2 + 25, (y1 + y2) / 2, text=f'h={h:.3f}', font=('Arial', 9))
    
    def draw_circular(self, d: float) -> None:
        """Draw circular section"""
        self.canvas.delete('all')
        
        r = d / 2
        scale = min((self.width - 40) / max(d, 0.001), (self.height - 40) / max(d, 0.001))
        
        x0 = self.width / 2
        y0 = self.height / 2
        r_px = r * scale
        
        # Draw circle
        self.canvas.create_oval(x0 - r_px, y0 - r_px, x0 + r_px, y0 + r_px, fill='#e8e4dc', outline='#a68b7c', width=2)
        
        # Draw diameter line
        self.canvas.create_line(x0 - r_px, y0, x0 + r_px, y0, width=1)
        
        # Draw dimension
        self.canvas.create_text(x0, y0 + r_px + 20, text=f'd={d:.3f}', font=('Arial', 9))
    
    def draw_t_shape(self, bf: float, tf: float, h: float, tw: float) -> None:
        """Draw T-shape section"""
        self.canvas.delete('all')
        
        scale = min((self.width - 40) / max(bf, 0.001), (self.height - 40) / max(h, 0.001))
        
        x0 = (self.width - bf * scale) / 2
        y0 = (self.height - h * scale) / 2
        
        # Draw flange
        self.canvas.create_rectangle(
            x0, y0, x0 + bf * scale, y0 + tf * scale,
            fill='#e8e4dc', outline='#a68b7c', width=2
        )
        
        # Draw web
        web_x1 = x0 + (bf - tw) / 2 * scale
        self.canvas.create_rectangle(
            web_x1, y0 + tf * scale, web_x1 + tw * scale, y0 + h * scale,
            fill='#e8e4dc', outline='#a68b7c', width=2
        )
        
        # Draw dimension text
        self.canvas.create_text(self.width / 2, self.height - 15, text=f'T-Shape', font=('Arial', 9))
    
    def draw_i_shape(self, bf: float, tf: float, h: float, tw: float) -> None:
        """Draw I-shape section"""
        self.canvas.delete('all')
        
        scale = min((self.width - 40) / max(bf, 0.001), (self.height - 40) / max(h, 0.001))
        
        x0 = (self.width - bf * scale) / 2
        y0 = (self.height - h * scale) / 2
        
        # Top flange
        self.canvas.create_rectangle(
            x0, y0, x0 + bf * scale, y0 + tf * scale,
            fill='#e8e4dc', outline='#a68b7c', width=2
        )
        
        # Web
        web_x1 = x0 + (bf - tw) / 2 * scale
        self.canvas.create_rectangle(
            web_x1, y0 + tf * scale, web_x1 + tw * scale, y0 + h * scale - tf * scale,
            fill='#e8e4dc', outline='#a68b7c', width=2
        )
        
        # Bottom flange
        self.canvas.create_rectangle(
            x0, y0 + h * scale - tf * scale, x0 + bf * scale, y0 + h * scale,
            fill='#e8e4dc', outline='#a68b7c', width=2
        )
        
        # Draw dimension text
        self.canvas.create_text(self.width / 2, self.height - 15, text=f'I-Shape', font=('Arial', 9))
    
    def update_preview(self, section_type: str, dimensions: dict) -> None:
        """Update preview based on section type and dimensions"""
        self.section_type = section_type
        self.dimensions = dimensions
        
        if section_type == 'rectangular':
            self.draw_rectangular(dimensions.get('b', 1), dimensions.get('h', 1))
        elif section_type == 'circular':
            self.draw_circular(dimensions.get('d', 1))
        elif section_type == 't_shape':
            self.draw_t_shape(
                dimensions.get('bf', 1), dimensions.get('tf', 0.1),
                dimensions.get('h', 1), dimensions.get('tw', 0.1)
            )
        elif section_type == 'i_shape':
            self.draw_i_shape(
                dimensions.get('bf', 1), dimensions.get('tf', 0.1),
                dimensions.get('h', 1), dimensions.get('tw', 0.1)
            )


class SectionWidget(ttk.Frame):
    """Section Manager Widget for GUI"""
    
    def __init__(self, parent, db: SectionDatabase = None, colors: dict = None):
        """
        Initialize Section Manager Widget
        
        Args:
            parent: Parent widget
            db: SectionDatabase instance (will create if None)
            colors: Color scheme dictionary
        """
        super().__init__(parent)
        self.db = db or SectionDatabase()
        self.colors = colors or {
            'bg': '#FDFBF7',
            'sidebar_bg': '#F3F0E7',
            'accent': '#A68B7C',
            'text': '#2F2F2F',
            'text_secondary': '#7A7A7A'
        }
        
        self.current_section: SectionProperties | None = None
        self.section_type_var = tk.StringVar(value='rectangular')
        self.section_type_var.trace('w', self._on_section_type_change)
        
        self._build_ui()
    
    def _build_ui(self) -> None:
        """Build the UI"""
        # Main content frame
        main_frame = ttk.Frame(self)
        main_frame.pack(fill='both', expand=True)
        
        # Left side: Controls
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 8))
        
        # Section type selection
        ttk.Label(left_frame, text="Tipo de Secção:").pack(anchor='w')
        type_frame = ttk.Frame(left_frame)
        type_frame.pack(fill='x', pady=(0, 12))
        
        for stype, label in [
            ('rectangular', 'Retangular'),
            ('circular', 'Circular'),
            ('t_shape', 'T-Shape'),
            ('i_shape', 'I-Shape')
        ]:
            ttk.Radiobutton(type_frame, text=label, variable=self.section_type_var, value=stype).pack(anchor='w')
        
        # Library selection
        ttk.Label(left_frame, text="Biblioteca:").pack(anchor='w', pady=(12, 0))
        self.lib_combo = ttk.Combobox(left_frame, state='readonly', width=20)
        self.lib_combo.pack(anchor='w', pady=(0, 8))
        self.lib_combo.bind('<<ComboboxSelected>>', self._on_library_select)
        
        # Buttons
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill='x', pady=(0, 12))
        ttk.Button(btn_frame, text="📂 Carregar", command=self._load_section, width=12).pack(side='left', padx=(0, 4))
        ttk.Button(btn_frame, text="✕ Limpar", command=self._clear_fields, width=10).pack(side='left')
        
        # Input fields frame
        self.input_frame = ttk.Frame(left_frame)
        self.input_frame.pack(fill='both', expand=True, pady=(0, 8))
        
        # Name
        ttk.Label(left_frame, text="Nome Secção:").pack(anchor='w', pady=(8, 0))
        self.name_var = tk.StringVar()
        ttk.Entry(left_frame, textvariable=self.name_var, width=30).pack(anchor='w', pady=(0, 8))
        
        # Results
        results_frame = ttk.LabelFrame(left_frame, text="Propriedades Calculadas")
        results_frame.pack(fill='x', pady=(8, 0))
        
        ttk.Label(results_frame, text="Área (A) [m²]:").pack(anchor='w')
        self.A_var = tk.StringVar()
        ttk.Entry(results_frame, textvariable=self.A_var, state='readonly').pack(anchor='w', pady=(0, 4))
        
        ttk.Label(results_frame, text="Inércia (Iz) [m⁴]:").pack(anchor='w')
        self.Iz_var = tk.StringVar()
        ttk.Entry(results_frame, textvariable=self.Iz_var, state='readonly').pack(anchor='w')
        
        # Save button
        ttk.Button(left_frame, text="💾 Salvar na Biblioteca", command=self._save_section).pack(anchor='w', pady=(8, 0))
        
        # Right side: Preview
        right_frame = ttk.LabelFrame(main_frame, text="Pré-visualização")
        right_frame.pack(side='right', fill='both', expand=True)
        
        self.preview = SectionPreview(right_frame, width=220, height=220)
        self.preview.pack(fill='both', expand=True)
        
        # Initialize with rectangular section inputs
        self._on_section_type_change()
    
    def _on_section_type_change(self, *args) -> None:
        """Update input fields based on section type"""
        # Clear previous inputs
        for widget in self.input_frame.winfo_children():
            widget.destroy()
        
        section_type = self.section_type_var.get()
        self.input_vars = {}
        
        if section_type == 'rectangular':
            self._add_input('b', 'Base (b) [m]:', 0.3)
            self._add_input('h', 'Altura (h) [m]:', 0.5)
        elif section_type == 'circular':
            self._add_input('d', 'Diâmetro (d) [m]:', 0.3)
        elif section_type == 't_shape':
            self._add_input('bf', 'Largura mesa (bf) [m]:', 0.3)
            self._add_input('tf', 'Espessura mesa (tf) [m]:', 0.015)
            self._add_input('h', 'Altura total (h) [m]:', 0.4)
            self._add_input('tw', 'Espessura alma (tw) [m]:', 0.01)
        elif section_type == 'i_shape':
            self._add_input('bf', 'Largura mesa (bf) [m]:', 0.1)
            self._add_input('tf', 'Espessura mesa (tf) [m]:', 0.01)
            self._add_input('h', 'Altura total (h) [m]:', 0.2)
            self._add_input('tw', 'Espessura alma (tw) [m]:', 0.006)
        
        # Update preview
        self._update_preview()
    
    def _add_input(self, key: str, label: str, default: float) -> None:
        """Add input field"""
        ttk.Label(self.input_frame, text=label).pack(anchor='w', pady=(0, 2))
        var = tk.StringVar(value=str(default))
        var.trace('w', lambda *args: self._update_preview())
        ttk.Entry(self.input_frame, textvariable=var, width=30).pack(anchor='w', pady=(0, 6))
        self.input_vars[key] = var
    
    def _update_preview(self) -> None:
        """Update preview and calculate properties"""
        section_type = self.section_type_var.get()
        
        try:
            # Get input values
            dims = {k: float(v.get()) if v.get() else 0 for k, v in self.input_vars.items()}
            
            # Calculate properties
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
            
            # Update results
            self.A_var.set(f"{A:.6f}")
            self.Iz_var.set(f"{Iz:.6f}")
            
            # Update preview
            self.preview.update_preview(section_type, dims)
        
        except (ValueError, ZeroDivisionError):
            self.A_var.set('')
            self.Iz_var.set('')
    
    def _on_library_select(self, *args) -> None:
        """Handle library selection"""
        name = self.lib_combo.get()
        if name:
            self._load_section()
    
    def _load_section(self) -> None:
        """Load selected section from library"""
        name = self.lib_combo.get()
        if not name:
            messagebox.showwarning("Selecione Secção", "Por favor, selecione uma secção da biblioteca.")
            return
        
        sec = self.db.get_section(name)
        if sec:
            self.current_section = sec
            self.section_type_var.set(sec.section_type)
            self.name_var.set(sec.name)
            
            # Load dimensions
            for key, value in sec.dimensions.items():
                if key in self.input_vars:
                    self.input_vars[key].set(str(value))
    
    def _save_section(self) -> None:
        """Save current section to database"""
        name = self.name_var.get().strip()
        
        if not name:
            messagebox.showwarning("Nome Obrigatório", "Por favor, insira um nome para a secção.")
            return
        
        try:
            # Get input values
            dims = {k: float(v.get()) if v.get() else 0 for k, v in self.input_vars.items()}
            
            # Calculate properties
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
                raise ValueError("Invalid section type")
            
            sec = SectionProperties(
                name=name,
                section_type=section_type,
                A=A,
                Iz=Iz,
                dimensions=dims
            )
            
            self.db.add_section(sec)
            self.lib_combo['values'] = self.db.list_sections()
            
            messagebox.showinfo("Sucesso", f"Secção '{name}' salva com sucesso!")
            self._clear_fields()
        
        except ValueError as e:
            messagebox.showerror("Erro de Validação", f"Valores inválidos: {e}")
    
    def _clear_fields(self) -> None:
        """Clear all fields"""
        self.name_var.set('')
        for var in self.input_vars.values():
            var.set('')
        self.A_var.set('')
        self.Iz_var.set('')
        self.current_section = None
        self.lib_combo.set('')
    
    def get_selected_section(self) -> SectionProperties | None:
        """Get currently selected section"""
        if not self.current_section:
            self._load_section()
        return self.current_section


if __name__ == '__main__':
    # Test the Section widget
    root = tk.Tk()
    root.title("Section Manager Test")
    root.geometry("600x500")
    
    db = SectionDatabase()
    widget = SectionWidget(root, db)
    widget.pack(fill='both', expand=True, padx=10, pady=10)
    
    root.mainloop()
