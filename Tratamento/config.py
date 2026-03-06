"""
Arquivo de configuração para a ferramenta de análise
Personalize comportamentos sem editar o código Python

Uso: Edite este arquivo e a ferramenta lerá as configurações automaticamente
"""

# ============================================================================
# CONFIGURAÇÕES DE GRÁFICOS
# ============================================================================

GRAPH_CONFIG = {
    # Tamanho das figuras por nó (width, height) em polegadas
    'node_figsize': (16, 12),
    
    # Resolução dos gráficos em DPI (150=bem legível, 300=alta qualidade)
    'dpi': 150,
    
    # Cores
    'colors': {
        'node_plot': '#1f77b4',      # Azul padrão
        'fill_alpha': 0.3,            # Transparência do preenchimento
        'grid_alpha': 0.3,            # Transparência da grade
        'grid_color': 'black'
    },
    
    # Estilos de linha
    'line_width': 1.5,
    'line_style': '-',  # '-' (sólida), '--' (tracejada), ':' (pontilhada)
    
    # Fontes
    'font_title': ('Arial', 12, 'bold'),
    'font_label': ('Arial', 10),
    'font_legend': 9,
    
    # Layout
    'subplot_hspace': 0.3,           # Espaço vertical entre subplots
    'subplot_wspace': 0.3,           # Espaço horizontal entre subplots
}

# ============================================================================
# CONFIGURAÇÕES DE ANÁLISE
# ============================================================================

ANALYSIS_CONFIG = {
    # Realizar análise avançada por padrão
    'run_advanced_analysis': True,
    
    # Gerar gráficos comparativos (todos os nós em um gráfico)
    'generate_comparative_plots': True,
    
    # Gerar análise de energia
    'generate_energy_analysis': True,
    
    # Gerar estatísticas detalhadas em JSON
    'generate_statistics': True,
    
    # Tolerância para valores muito pequenos (considerar como zero)
    'tolerance': 1e-12,
    
    # Número de cores para gráficos comparativos (máx 20 antes de repetir)
    'max_colors': 20,
}

# ============================================================================
# CONFIGURAÇÕES DE SAÍDA
# ============================================================================

OUTPUT_CONFIG = {
    # Formato de data para nomes de pasta: 
    # '%Y%m%d_%H%M%S' = 20260305_143022
    # '%Y-%m-%d_%H-%M-%S' = 2026-03-05_14-30-22
    'timestamp_format': '%Y%m%d_%H%M%S',
    
    # Nome da pasta base para resultados
    'base_folder_name': 'analysis',
    
    # Criar subpasta para análise avançada
    'create_advanced_subfolder': True,
    
    # Nome da subpasta de análise avançada
    'advanced_folder_name': 'advanced_analysis',
    
    # Sobrescrever figuras existentes (True) ou guardar com número (False)
    'overwrite_existing': False,
}

# ============================================================================
# CONFIGURAÇÕES DE DADOS
# ============================================================================

DATA_CONFIG = {
    # Coluna de tempo nos CSVs
    'time_column': 'Time[s]',
    
    # Prefixo dos nomes de GDL
    'gdl_prefix': 'GDL_',
    
    # Componentes de movimento a processar
    'components': ['Ux', 'Uy', 'Rz'],
    
    # Rótulos de unidades por tipo de dado
    'units': {
        'displacements': 'm',
        'velocities': 'm/s',
        'accelerations': 'm/s²',
        'node_displacements': 'm'
    },
    
    # Rótulos descritivos
    'labels': {
        'displacements': 'Deslocamentos',
        'velocities': 'Velocidades',
        'accelerations': 'Acelerações',
        'node_displacements': 'Deslocamentos por Nó'
    }
}

# ============================================================================
# CONFIGURAÇÕES DE INTERFACE
# ============================================================================

GUI_CONFIG = {
    # Tamanho da janela principal
    'window_width': 800,
    'window_height': 600,
    
    # Fonte
    'font_title': ('Arial', 14, 'bold'),
    'font_subtitle': ('Arial', 10, 'bold'),
    'font_normal': ('Arial', 9),
    
    # Cores
    'color_success': 'green',
    'color_error': 'red',
    'color_warning': 'orange',
    'color_info': 'blue',
}

# ============================================================================
# CONFIGURAÇÕES DE PROCESSAMENTO
# ============================================================================

PROCESSING_CONFIG = {
    # Verbosidade (True para mais outputs)
    'verbose': True,
    
    # Salvarprogresso em arquivo de log
    'save_log': True,
    
    # Nome do arquivo de log
    'log_filename': 'analysis.log',
    
    # Processar arquivos em paralelo (experimental)
    'parallel_processing': False,
    
    # Número de workers para processamento paralelo
    'n_workers': 4,
}

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def load_config():
    """Carrega configurações deste arquivo"""
    return {
        'graphs': GRAPH_CONFIG,
        'analysis': ANALYSIS_CONFIG,
        'output': OUTPUT_CONFIG,
        'data': DATA_CONFIG,
        'gui': GUI_CONFIG,
        'processing': PROCESSING_CONFIG
    }


def get_config_value(section, key, default=None):
    """
    Obtém valor específico da configuração
    
    Args:
        section: 'graphs', 'analysis', 'output', 'data', 'gui', 'processing'
        key: Chave dentro da seção
        default: Valor padrão se não encontrar
    
    Returns:
        Valor da configuração ou default
    """
    config = load_config()
    section_dict = config.get(section.lower(), {})
    return section_dict.get(key, default)


# ============================================================================
# EXEMPLOS DE PERSONALIZAÇÃO
# ============================================================================

"""
EXEMPLOS - Descomente para usar:

# Exemplo 1: Gráficos maiores e de alta qualidade
GRAPH_CONFIG['node_figsize'] = (20, 14)
GRAPH_CONFIG['dpi'] = 300

# Exemplo 2: Cores diferentes (vermelho)
GRAPH_CONFIG['colors']['node_plot'] = '#d62728'
GRAPH_CONFIG['colors']['fill_alpha'] = 0.2

# Exemplo 3: Desabilitar análise avançada (mais rápido)
ANALYSIS_CONFIG['run_advanced_analysis'] = False

# Exemplo 4: Linha tracejada
GRAPH_CONFIG['line_style'] = '--'

# Exemplo 5: Fonte menor para visualização compacta
GRAPH_CONFIG['font_title'] = ('Arial', 10, 'bold')
"""

# ============================================================================

if __name__ == "__main__":
    # Teste de configuração
    import json
    
    config = load_config()
    
    print("CONFIGURAÇÃO ATUAL")
    print("=" * 70)
    print(json.dumps(config, indent=2, ensure_ascii=False))
