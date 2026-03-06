"""
Script para verificar e instalar dependências
Execução: python setup_dependencies.py
"""

import subprocess
import sys
from pathlib import Path

def check_and_install_dependencies():
    """Verifica e instala dependências necessárias"""
    
    print("=" * 70)
    print("VERIFICAÇÃO DE DEPENDÊNCIAS")
    print("=" * 70)
    print()
    
    dependencies = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib'
    }
    
    missing = []
    installed = []
    
    # Verifica cada dependência
    for name, package in dependencies.items():
        try:
            __import__(name)
            installed.append(name)
            print(f"✓ {name:15} - Instalado")
        except ImportError:
            missing.append(package)
            print(f"✗ {name:15} - Não encontrado")
    
    print()
    
    if not missing:
        print("✓ Todas as dependências estão instaladas!")
        return True
    
    # Oferece instalar dependências faltantes
    print(f"Faltam {len(missing)} dependência(s)")
    print()
    
    response = input("Deseja instalar as dependências faltantes? (s/n): ")
    
    if response.lower() in ['s', 'sim', 'yes', 'y']:
        print()
        print("Instalando dependências...")
        
        try:
            for package in missing:
                print(f"  Instalando {package}...")
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", package],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print(f"    ✓ {package} instalado com sucesso")
            
            print()
            print("=" * 70)
            print("✓ Todas as dependências foram instaladas!")
            print("=" * 70)
            return True
            
        except subprocess.CalledProcessError as e:
            print()
            print("=" * 70)
            print(f"✗ Erro ao instalar dependências: {e}")
            print("=" * 70)
            print()
            print("Instale manualmente com:")
            print(f"  pip install {' '.join(missing)}")
            return False
    
    else:
        print()
        print("Instalação cancelada pelo usuário")
        print()
        print("Instale manualmente com:")
        print(f"  pip install {' '.join(missing)}")
        return False


def main():
    """Função principal"""
    
    success = check_and_install_dependencies()
    
    if success:
        print()
        print("Você pode agora executar:")
        print("  python analysis_tool.py        (Interface gráfica)")
        print("  python run_full_analysis.py    (Análise em lote)")
        print()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
