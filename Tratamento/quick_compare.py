"""
Script de Comparação Rápida
Compara automaticamente as estruturas nas pastas padrão:
- sem_isoladores/
- com_isoladores/
E salva os resultados em outputs/comparacao/
"""

import os
from pathlib import Path
from compare_analysis import StructureComparator

def quick_comparison():
    """Executa comparação rápida com pastas padrão"""
    
    # Define diretórios padrão
    script_dir = Path(__file__).parent
    baseline_dir = script_dir / "sem_isoladores"
    comparison_dir = script_dir / "com_isoladores"
    output_dir = script_dir / "outputs" / "comparacao"
    
    print("=" * 70)
    print("COMPARAÇÃO RÁPIDA DE ESTRUTURAS")
    print("=" * 70)
    print()
    print(f"Baseline:    {baseline_dir}")
    print(f"Comparação:  {comparison_dir}")
    print(f"Saída:       {output_dir}")
    print()
    
    # Verifica se os diretórios existem
    if not baseline_dir.exists():
        print(f"ERRO: Diretório baseline não encontrado: {baseline_dir}")
        print("Por favor, crie a pasta 'sem_isoladores' com os arquivos de output.")
        input("\nPressione ENTER para sair...")
        return
    
    if not comparison_dir.exists():
        print(f"ERRO: Diretório de comparação não encontrado: {comparison_dir}")
        print("Por favor, crie a pasta 'com_isoladores' com os arquivos de output.")
        input("\nPressione ENTER para sair...")
        return
    
    # Verifica arquivos essenciais
    required_files = ['displacements.txt', 'velocities.txt', 'accelerations.txt', 'dof_map.txt']
    
    missing_baseline = [f for f in required_files if not (baseline_dir / f).exists()]
    missing_comparison = [f for f in required_files if not (comparison_dir / f).exists()]
    
    if missing_baseline or missing_comparison:
        print("AVISO: Alguns arquivos não foram encontrados:")
        if missing_baseline:
            print(f"  Baseline: {', '.join(missing_baseline)}")
        if missing_comparison:
            print(f"  Comparação: {', '.join(missing_comparison)}")
        print()
        continuar = input("Deseja continuar mesmo assim? (s/n): ")
        if continuar.lower() != 's':
            return
    
    # Cria diretório de saída
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Executa comparação
    print("\nIniciando comparação...")
    print()
    
    try:
        comparator = StructureComparator(
            baseline_dir, 
            comparison_dir,
            "Sem Isoladores",
            "Com Isoladores"
        )
        
        if comparator.load_all_data():
            comparator.create_comparison_plots(output_dir)
            
            print()
            print("=" * 70)
            print("✓ COMPARAÇÃO CONCLUÍDA COM SUCESSO!")
            print("=" * 70)
            print()
            print(f"Resultados salvos em: {output_dir}")
            print()
            print("Gráficos gerados:")
            print("  • Comparações por tipo de dado")
            print("  • Comparações nó por nó (pasta 'nodes')")
            print("  • Reduções percentuais (pasta 'reduction')")
            print("  • Envelopes de máximos (pasta 'envelope')")
            print("  • Resumo estatístico (comparison_summary.txt)")
            print()
        else:
            print()
            print("=" * 70)
            print("✗ ERRO: Falha ao carregar os dados")
            print("=" * 70)
            print()
            print("Verifique se os arquivos existem e estão no formato correto.")
    
    except Exception as e:
        print()
        print("=" * 70)
        print("✗ ERRO DURANTE COMPARAÇÃO")
        print("=" * 70)
        print()
        print(f"Erro: {str(e)}")
        print()
    
    input("\nPressione ENTER para sair...")


if __name__ == '__main__':
    quick_comparison()
