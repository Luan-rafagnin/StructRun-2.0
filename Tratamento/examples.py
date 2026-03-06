"""
Exemplo de uso programático da ferramenta
Use este arquivo para integrar em seus próprios scripts
"""

from pathlib import Path
from analysis_tool import DataProcessor
from advanced_analysis import run_advanced_analysis
from datetime import datetime


def example_basic_analysis():
    """Exemplo 1: Análise básica simples"""
    
    print("=" * 70)
    print("EXEMPLO 1: Análise Básica")
    print("=" * 70)
    
    # Caminhos
    base_dir = Path(__file__).parent
    data_dir = base_dir / "com_isoladores"
    output_dir = base_dir / "outputs"
    
    # Cria processador
    processor = DataProcessor(output_dir)
    
    # Carrega mapeamento de nós
    dof_map_path = data_dir / "dof_map.txt"
    if not processor.load_dof_map(str(dof_map_path)):
        print("Erro ao carregar DOF Map")
        return False
    
    # Arquivos para análise
    files_dict = {
        'displacements.txt': str(data_dir / 'displacements.txt'),
        'velocities.txt': str(data_dir / 'velocities.txt')
    }
    
    # Cria pasta de saída
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_subdir = output_dir / f"example_basic_{timestamp}"
    
    # Processa
    if processor.create_node_plots(files_dict, output_subdir):
        print(f"✓ Gráficos salvos em {output_subdir}")
        processor.create_summary_report(files_dict, output_subdir)
        return True
    
    return False


def example_advanced_analysis():
    """Exemplo 2: Análise avançada com comparativas"""
    
    print("\n" + "=" * 70)
    print("EXEMPLO 2: Análise Avançada")
    print("=" * 70)
    
    base_dir = Path(__file__).parent
    data_dir = base_dir / "com_isoladores"
    output_dir = base_dir / "outputs"
    
    dof_map_path = data_dir / "dof_map.txt"
    
    files_dict = {
        'displacements.txt': str(data_dir / 'displacements.txt'),
        'velocities.txt': str(data_dir / 'velocities.txt'),
        'accelerations.txt': str(data_dir / 'accelerations.txt')
    }
    
    # Executa análise avançada
    try:
        run_advanced_analysis(str(dof_map_path), files_dict, output_dir)
        print("✓ Análise avançada concluída")
        return True
    except Exception as e:
        print(f"✗ Erro: {e}")
        return False


def example_custom_processing():
    """Exemplo 3: Processamento customizado"""
    
    print("\n" + "=" * 70)
    print("EXEMPLO 3: Processamento Customizado")
    print("=" * 70)
    
    base_dir = Path(__file__).parent
    data_dir = base_dir / "com_isoladores"
    
    processor = DataProcessor(base_dir / "outputs")
    processor.load_dof_map(str(data_dir / "dof_map.txt"))
    
    # Carrega dados
    data = processor.load_data(str(data_dir / "displacements.txt"))
    if data is None:
        print("Erro ao carregar dados")
        return False
    
    print(f"✓ Dados carregados: {len(data)} timesteps")
    
    # Extrai dados de um nó específico
    node_id = 5
    node_data = processor.extract_node_data(data, node_id, 'displacements')
    
    if node_data is not None:
        print(f"✓ Nó {node_id}:")
        print(f"  - Máx Ux: {node_data['Ux'].max():.3e}")
        print(f"  - Máx Uy: {node_data['Uy'].max():.3e}")
        print(f"  - Máx Rz: {node_data['Rz'].max():.3e}")
        return True
    
    return False


def example_batch_processing():
    """Exemplo 4: Processo em lote (múltiplos casos)"""
    
    print("\n" + "=" * 70)
    print("EXEMPLO 4: Processamento em Lote")
    print("=" * 70)
    
    base_dir = Path(__file__).parent
    output_dir = base_dir / "outputs"
    
    # Lista de casos para processar
    cases = [
        base_dir / "com_isoladores",
        base_dir / "sem_isoladores"
    ]
    
    results = {}
    
    for case_dir in cases:
        if not case_dir.exists():
            print(f"⚠ Pasta não encontrada: {case_dir}")
            continue
        
        case_name = case_dir.name
        print(f"\nProcessando: {case_name}")
        
        dof_map_path = case_dir / "dof_map.txt"
        if not dof_map_path.exists():
            print(f"  ✗ DOF Map não encontrado")
            continue
        
        # Encontra arquivos de dados
        files_dict = {}
        for file_type in ['displacements.txt', 'velocities.txt', 'accelerations.txt']:
            file_path = case_dir / file_type
            if file_path.exists():
                files_dict[file_type] = str(file_path)
        
        if not files_dict:
            print(f"  ✗ Nenhum arquivo de dados encontrado")
            continue
        
        # Processa
        processor = DataProcessor(output_dir)
        processor.load_dof_map(str(dof_map_path))
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_subdir = output_dir / f"batch_{case_name}_{timestamp}"
        
        if processor.create_node_plots(files_dict, output_subdir):
            processor.create_summary_report(files_dict, output_subdir)
            results[case_name] = str(output_subdir)
            print(f"  ✓ Processado com sucesso")
    
    # Sumário
    print("\n" + "-" * 70)
    print("Resumo do processamento em lote:")
    for case, output_path in results.items():
        print(f"  {case}: {output_path}")
    
    return len(results) > 0


def example_data_extraction():
    """Exemplo 5: Extração de dados para análise custom"""
    
    print("\n" + "=" * 70)
    print("EXEMPLO 5: Extração de Dados Custom")
    print("=" * 70)
    
    import pandas as pd
    
    base_dir = Path(__file__).parent
    data_dir = base_dir / "com_isoladores"
    
    processor = DataProcessor(base_dir / "outputs")
    processor.load_dof_map(str(data_dir / "dof_map.txt"))
    
    # Carrega todos os tipos de dados
    data_types = {
        'displacements': processor.load_data(str(data_dir / "displacements.txt")),
        'velocities': processor.load_data(str(data_dir / "velocities.txt")),
    }
    
    # Extrai dados para alguns nós
    nodes_of_interest = [1, 5, 10, 15]
    
    results = {}
    
    for node_id in nodes_of_interest:
        print(f"\nNó {node_id}:")
        
        results[node_id] = {}
        
        for data_type, data in data_types.items():
            if data is None:
                continue
            
            node_data = processor.extract_node_data(data, node_id, data_type)
            if node_data is not None:
                results[node_id][data_type] = {
                    'Ux_max': float(node_data['Ux'].max()),
                    'Uy_max': float(node_data['Uy'].max()),
                    'Rz_max': float(node_data['Rz'].max()),
                }
                
                print(f"  {data_type}:")
                print(f"    - Ux máx: {node_data['Ux'].max():.3e}")
                print(f"    - Uy máx: {node_data['Uy'].max():.3e}")
                print(f"    - Rz máx: {node_data['Rz'].max():.3e}")
    
    # Salva em JSON para outras ferramentas
    import json
    output_file = base_dir / "outputs" / "custom_data_extract.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n✓ Dados salvos em {output_file}")
    
    return True


def main():
    """Executa todos os exemplos"""
    
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "  EXEMPLOS DE USO - Ferramenta de Análise Dinâmica".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")
    
    examples = [
        ("Básica", example_basic_analysis),
        ("Avançada", example_advanced_analysis),
        ("Custom", example_custom_processing),
        ("Lote", example_batch_processing),
        ("Extração", example_data_extraction),
    ]
    
    for i, (name, func) in enumerate(examples, 1):
        print(f"\n[{i}/5] Rodando exemplo: {name}...")
        try:
            success = func()
            if success:
                print(f"    ✓ {name} completado")
            else:
                print(f"    ✗ {name} falhou")
        except Exception as e:
            print(f"    ✗ Erro em {name}: {e}")
    
    print("\n" + "=" * 70)
    print("Exemplos concluídos!")
    print("=" * 70)
    print("\nVeja os resultados em: outputs/")


if __name__ == "__main__":
    main()
