#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author Luan Paulo Rafagnin
# @version 01.2026
"""
Material Database Manager for STRUCTRUN
Handles material properties: E, ν (Poisson), G, γ (specific weight), α (thermal expansion)
Persistance in JSON format
"""

import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path


class Material:
    """Base class for material properties"""
    
    def __init__(self, name: str, E: float = 0, nu: float = 0, gamma: float = 0, alpha: float = 0):
        """
        Initialize a material
        
        Args:
            name: Material name (e.g., "Betão C25/30")
            E: Modulus of elasticity [MPa]
            nu: Poisson's ratio (dimensionless)
            gamma: Specific weight [kN/m³]
            alpha: Thermal expansion coefficient [1/°C]
        """
        self.name = name
        self.E = float(E) if E else 0  # Modulus of elasticity
        self.nu = float(nu) if nu else 0  # Poisson's ratio
        self.gamma = float(gamma) if gamma else 0  # Specific weight
        self.alpha = float(alpha) if alpha else 0  # Thermal expansion
    
    @property
    def G(self) -> float:
        """Calculate shear modulus G = E / (2 * (1 + ν))"""
        if self.E == 0 or self.nu == -1:
            return 0
        return self.E / (2 * (1 + self.nu))
    
    def to_dict(self) -> dict:
        """Convert material to dictionary"""
        return {
            'name': self.name,
            'E': self.E,
            'nu': self.nu,
            'gamma': self.gamma,
            'alpha': self.alpha
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'Material':
        """Create Material from dictionary"""
        return Material(
            name=data.get('name', 'Unnamed'),
            E=data.get('E', 0),
            nu=data.get('nu', 0),
            gamma=data.get('gamma', 0),
            alpha=data.get('alpha', 0)
        )
    
    def __repr__(self) -> str:
        return f"Material('{self.name}', E={self.E}, ν={self.nu}, G={self.G:.1f}, γ={self.gamma}, α={self.alpha})"


class MaterialDatabase:
    """Manages material persistence (JSON)"""
    
    def __init__(self, filepath: str = 'materials_db.json'):
        """
        Initialize database
        
        Args:
            filepath: Path to JSON database file
        """
        self.filepath = Path(filepath)
        self.materials: dict[str, Material] = {}
        self.load_from_json()
    
    def add_material(self, material: Material) -> None:
        """Add or update a material"""
        self.materials[material.name] = material
        self.save_to_json()
    
    def remove_material(self, name: str) -> None:
        """Remove a material by name"""
        if name in self.materials:
            del self.materials[name]
            self.save_to_json()
    
    def get_material(self, name: str) -> Material | None:
        """Get material by name"""
        return self.materials.get(name)
    
    def list_materials(self) -> list[str]:
        """Get list of all material names"""
        return sorted(self.materials.keys())
    
    def save_to_json(self) -> None:
        """Save all materials to JSON file"""
        data = {
            name: mat.to_dict()
            for name, mat in self.materials.items()
        }
        try:
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving materials database: {e}")
    
    def load_from_json(self) -> None:
        """Load materials from JSON file"""
        if not self.filepath.exists():
            self._create_default_materials()
            return
        
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.materials = {
                name: Material.from_dict(mat_data)
                for name, mat_data in data.items()
            }
        except Exception as e:
            print(f"Error loading materials database: {e}")
            self._create_default_materials()
    
    def _create_default_materials(self) -> None:
        """Create default materials library"""
        defaults = [
            Material("Betão C25/30", E=31000, nu=0.20, gamma=25.0, alpha=1.0e-5),
            Material("Betão C30/37", E=33000, nu=0.20, gamma=25.0, alpha=1.0e-5),
            Material("Aço A500", E=200000, nu=0.30, gamma=78.5, alpha=1.2e-5),
            Material("Aço S275", E=210000, nu=0.30, gamma=78.5, alpha=1.2e-5),
            Material("Aço S355", E=210000, nu=0.30, gamma=78.5, alpha=1.2e-5),
            Material("Alumínio 6061", E=69000, nu=0.33, gamma=27.0, alpha=2.3e-5),
            Material("Madeira Pinho", E=12000, nu=0.35, gamma=5.0, alpha=5.0e-5),
        ]
        for mat in defaults:
            self.add_material(mat)


class MaterialWidget(ttk.Frame):
    """Material Manager Widget for GUI"""
    
    def __init__(self, parent, db: MaterialDatabase = None, colors: dict = None):
        """
        Initialize Material Manager Widget
        
        Args:
            parent: Parent widget
            db: MaterialDatabase instance (will create if None)
            colors: Color scheme dictionary
        """
        super().__init__(parent)
        self.db = db or MaterialDatabase()
        self.colors = colors or {
            'bg': '#FDFBF7',
            'sidebar_bg': '#F3F0E7',
            'accent': '#A68B7C',
            'text': '#2F2F2F',
            'text_secondary': '#7A7A7A'
        }
        
        self.current_material: Material | None = None
        self._build_ui()
    
    def _build_ui(self) -> None:
        """Build the UI"""
        # Library selection frame
        lib_frame = ttk.Frame(self)
        lib_frame.pack(fill='x', pady=(0, 8))
        ttk.Label(lib_frame, text="Biblioteca:").pack(side='left')
        self.lib_combo = ttk.Combobox(lib_frame, values=self.db.list_materials(), state='readonly', width=20)
        self.lib_combo.pack(side='left', padx=(4, 0))
        self.lib_combo.bind('<<ComboboxSelected>>', self._on_library_select)
        
        # Buttons frame
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill='x', pady=(0, 12))
        ttk.Button(btn_frame, text="📂 Carregar", command=self._load_material, width=12).pack(side='left', padx=(0, 4))
        ttk.Button(btn_frame, text="✕ Limpar", command=self._clear_fields, width=10).pack(side='left')
        
        # Input form
        form_frame = ttk.Frame(self)
        form_frame.pack(fill='both', expand=True, pady=(0, 8))
        
        # Material name
        ttk.Label(form_frame, text="Nome Material:").pack(anchor='w')
        self.name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.name_var, width=30).pack(anchor='w', pady=(0, 8))
        
        # E (Modulus of Elasticity)
        ttk.Label(form_frame, text="E (Módulo de Elasticidade) [MPa]:").pack(anchor='w')
        self.E_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.E_var, width=30).pack(anchor='w', pady=(0, 8))
        
        # Poisson's ratio
        ttk.Label(form_frame, text="ν (Coeficiente de Poisson):").pack(anchor='w')
        self.nu_var = tk.StringVar()
        nu_entry = ttk.Entry(form_frame, textvariable=self.nu_var, width=30)
        nu_entry.pack(anchor='w', pady=(0, 8))
        self.nu_var.trace('w', self._on_nu_change)
        
        # G (Shear Modulus) - Auto-calculated
        g_frame = ttk.Frame(form_frame)
        g_frame.pack(anchor='w', fill='x', pady=(0, 8))
        ttk.Label(g_frame, text="G (Módulo de Distorção) [MPa]:").pack(anchor='w')
        self.G_var = tk.StringVar()
        ttk.Entry(g_frame, textvariable=self.G_var, state='readonly', width=30).pack(anchor='w')
        
        # Specific weight
        ttk.Label(form_frame, text="γ (Peso Específico) [kN/m³]:").pack(anchor='w')
        self.gamma_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.gamma_var, width=30).pack(anchor='w', pady=(0, 8))
        
        # Thermal expansion
        ttk.Label(form_frame, text="α (Coeficiente de Expansão Térmica) [1/°C]:").pack(anchor='w')
        self.alpha_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.alpha_var, width=30).pack(anchor='w', pady=(0, 12))
        
        # Save button
        ttk.Button(form_frame, text="💾 Salvar na Biblioteca", command=self._save_material).pack(anchor='w', pady=(4, 0))
    
    def _on_nu_change(self, *args) -> None:
        """Update G when ν or E changes"""
        try:
            E = float(self.E_var.get()) if self.E_var.get() else 0
            nu = float(self.nu_var.get()) if self.nu_var.get() else 0
            
            if E > 0 and nu > -1:
                G = E / (2 * (1 + nu))
                self.G_var.set(f"{G:.2f}")
            else:
                self.G_var.set("")
        except (ValueError, ZeroDivisionError):
            self.G_var.set("")
    
    def _load_material(self) -> None:
        """Load selected material from library"""
        name = self.lib_combo.get()
        if not name:
            messagebox.showwarning("Selecione Material", "Por favor, selecione um material da biblioteca.")
            return
        
        mat = self.db.get_material(name)
        if mat:
            self.current_material = mat
            self.name_var.set(mat.name)
            self.E_var.set(str(mat.E))
            self.nu_var.set(str(mat.nu))
            self.gamma_var.set(str(mat.gamma))
            self.alpha_var.set(str(mat.alpha))
            self._on_nu_change()  # Update G
    
    def _on_library_select(self, *args) -> None:
        """Handle library selection event"""
        # Auto-load when selected
        self._load_material()
    
    def _save_material(self) -> None:
        """Save current material to database"""
        name = self.name_var.get().strip()
        
        if not name:
            messagebox.showwarning("Nome Obrigatório", "Por favor, insira um nome para o material.")
            return
        
        try:
            E = float(self.E_var.get()) if self.E_var.get() else 0
            nu = float(self.nu_var.get()) if self.nu_var.get() else 0
            gamma = float(self.gamma_var.get()) if self.gamma_var.get() else 0
            alpha = float(self.alpha_var.get()) if self.alpha_var.get() else 0
            
            mat = Material(name=name, E=E, nu=nu, gamma=gamma, alpha=alpha)
            self.db.add_material(mat)
            
            # Update combo box
            self.lib_combo['values'] = self.db.list_materials()
            
            messagebox.showinfo("Sucesso", f"Material '{name}' salvo com sucesso!")
            self._clear_fields()
        except ValueError as e:
            messagebox.showerror("Erro de Validação", f"Valores inválidos: {e}")
    
    def _clear_fields(self) -> None:
        """Clear all input fields"""
        self.name_var.set('')
        self.E_var.set('')
        self.nu_var.set('')
        self.G_var.set('')
        self.gamma_var.set('')
        self.alpha_var.set('')
        self.current_material = None
        self.lib_combo.set('')
    
    def get_selected_material(self) -> Material | None:
        """Get currently selected material"""
        if not self.current_material:
            self._load_material()
        return self.current_material


if __name__ == '__main__':
    # Test the Material widget
    root = tk.Tk()
    root.title("Material Manager Test")
    root.geometry("400x600")
    
    db = MaterialDatabase()
    widget = MaterialWidget(root, db)
    widget.pack(fill='both', expand=True, padx=10, pady=10)
    
    root.mainloop()
