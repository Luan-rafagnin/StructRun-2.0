"""
Script de integração completa - executa análise básica + avançada
Uso: python run_full_analysis.py
"""

import sys
from pathlib import Path
from analysis_tool import DataProcessor
from advanced_analysis import AdvancedAnalyzer, run_advanced_analysis
from datetime import datetime
import json

def run_full_analysis(dof_map_path, files_dict, output_dir, run_advanced=True):
    """
    Executa análise completa dos dados
    
    Args:
        dof_map_path: Caminho para arquivo dof_map.txt
        files_dict: Dicionário {tipo_dado: caminho_arquivo}
        output_dir: Diretório de saída
        run_advanced: Se deve rodar análise avançada
    """
    
    print("=" * 70)
    print("FERRAMENTA DE ANÁLISE DINÂMICA - ANÁLISE COMPLETA")
    print("=" * 70)
    
    # Cria processador
    processor = DataProcessor(output_dir)
    
    # Carrega DOF Map
    print("\n[1/3] Carregando mapeamento de nós (DOF Map)...")
    if not processor.load_dof_map(dof_map_path):
        print("❌ Erro ao carregar DOF Map")
        return False
    print("✓ DOF Map carregado com sucesso")
    
    # Análise básica
    print("\n[2/3] Gerando gráficos por nó...")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_subdir = output_dir / f"analysis_{timestamp}"
    
    if not processor.create_node_plots(files_dict, output_subdir):
        print("❌ Erro ao gerar gráficos")
        return False
    print(f"✓ Gráficos salvos em {output_subdir}")
    
    # Relatório básico
    print("\n[3/3] Gerando relatórios...")
    if processor.create_summary_report(files_dict, output_subdir):
        print("✓ Relatório básico criado")
    
    # Análise avançada
    if run_advanced:
        print("\n[4/3] Executando análise avançada...")
        try:
            run_advanced_analysis(dof_map_path, files_dict, output_subdir.parent)
            print("✓ Análise avançada concluída")
        except Exception as e:
            print(f"⚠ Aviso: Análise avançada teve problemas: {e}")
    
    # Sumário final
    print("\n" + "=" * 70)
    print("ANÁLISE CONCLUÍDA COM SUCESSO!")
    print("=" * 70)
    print(f"Resultados salvos em: {output_subdir}")
    print(f"Timestamp: {timestamp}")
    
    # Informações sobre os arquivos gerados
    print("\nArquivos gerados:")
    
    # Conta gráficos por nó
    node_plots = list(output_subdir.glob("node_*.png"))
    print(f"  • {len(node_plots)} gráficos por nó")
    
    # Verifica relatório
    if (output_subdir / "report.json").exists():
        print(f"  • Relatório resumido (report.json)")
    
    # Verifica análise avançada
    advanced_dir = output_subdir.parent / "advanced_analysis"
    if advanced_dir.exists():
        comp_plots = list(advanced_dir.glob("comparativo_*.png"))
        max_plots = list(advanced_dir.glob("maximos_*.png"))
        print(f"  • {len(comp_plots)} gráficos comparativos")
        print(f"  • {len(max_plots)} gráficos de máximos")
        if (advanced_dir / "energia_distribuicao.png").exists():
            print(f"  • Análise de energia")
        if (advanced_dir / "statistical_analysis.json").exists():
            print(f"  • Análise estatística detalhada (statistical_analysis.json)")
    
    print("\n" + "=" * 70)
    
    return True


def main():
    """Função principal - análise em lote de exemplo"""
    
    treatment_dir = Path(__file__).parent
    
    # Exemplo: processar pasta "com_isoladores"
    example_data_dir = treatment_dir / "com_isoladores"
    output_dir = treatment_dir / "outputs"
    
    # Verifica se a pasta existe
    if not example_data_dir.exists():
        print(f"❌ Pasta não encontrada: {example_data_dir}")
        print("\nPor favor, coloque os arquivos de dados em:")
        print(f"  {example_data_dir}/")
        return False
    
    # Detecta arquivos disponíveis
    dof_map_path = example_data_dir / "dof_map.txt"
    
    if not dof_map_path.exists():
        print(f"❌ Arquivo não encontrado: {dof_map_path}")
        return False
    
    # Procura pelos arquivos de dados
    files_dict = {}
    data_files = [
        'displacements.txt',
        'velocities.txt', 
        'accelerations.txt',
        'node_displacements.txt'
    ]
    
    print("Arquivos detectados:")
    for file_name in data_files:
        file_path = example_data_dir / file_name
        if file_path.exists():
            files_dict[file_name] = str(file_path)
            print(f"  ✓ {file_name}")
        else:
            print(f"  ✗ {file_name} (não encontrado)")
    
    if not files_dict:
        print("\n❌ Nenhum arquivo de dados foi encontrado!")
        return False
    
    # Executa análise completa
    output_dir.mkdir(parents=True, exist_ok=True)
    
    return run_full_analysis(
        str(dof_map_path),
        files_dict,
        output_dir,
        run_advanced=True
    )


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
