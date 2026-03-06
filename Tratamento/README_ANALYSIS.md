# Ferramenta de Análise Dinâmica

Ferramenta completa para processar e visualizar dados de análise dinâmica estrutural.

## Funcionalidades

- **Interface gráfica intuitiva** para seleção de arquivos
- **Gráficos nó por nó** mostrando deslocamentos, velocidades e acelerações
- **Análise comparativa** entre todos os nós
- **Gráficos de energia** (potencial vs cinética)
- **Estatísticas detalhadas** em formato JSON
- **Organização automática** de resultados

## Tipos de Arquivo Suportados

- `displacements.txt` - Deslocamentos por GDL [m]
- `velocities.txt` - Velocidades por GDL [m/s]
- `accelerations.txt` - Acelerações por GDL [m/s²]
- `node_displacements.txt` - Deslocamentos por nó (formato alternativo)
- `dof_map.txt` - Mapeamento de nós para GDLs (obrigatório)

## Estrutura de Saída

Os resultados são organizados em pastas com timestamp:

```
outputs/
├── analysis_YYYYMMDD_HHMMSS/
│   ├── node_01_displacements.png
│   ├── node_02_displacements.png
│   ├── ...
│   ├── report.json
│   └── advanced_analysis/
│       ├── comparativo_Ux_displacements.png
│       ├── maximos_Ux_displacements.png
│       ├── energia_distribuicao.png
│       └── statistical_analysis.json
```

## Como Usar

### Opção 1: Interface Gráfica (Recomendado)

1. Abra o terminal na pasta `Tratamento`
2. Execute:
   ```
   python analysis_tool.py
   ```

3. A interface gráfica se abrirá com as seguintes etapas:
   - **Selecione DOF Map**: Arquivo que mapeia nós para GDLs
   - **Selecione Arquivos de Dados**: Escolha quais dados processar
   - **Configure Saída**: Local onde salvar resultados
   - **Processe**: Clique em "Processar Dados"

### Opção 2: Linha de Comando

```bash
# Processamento básico
python analysis_tool.py

# Análise avançada (após processamento básico)
python run_full_analysis.py
```

## Requisitos

- Python 3.7+
- pandas
- numpy
- matplotlib

### Instalação de Dependências

```bash
pip install pandas numpy matplotlib
```

## Formato dos Arquivos de Entrada

### dof_map.txt

```csv
NodeId,GDL_Ux,GDL_Uy,GDL_Rz
1,0,-1,-1
2,1,-1,-1
...
15,36,37,38
```

- `NodeId`: ID do nó
- `GDL_Ux`: Índice GDL para deslocamento X (-1 se não existe)
- `GDL_Uy`: Índice GDL para deslocamento Y
- `GDL_Rz`: Índice GDL para rotação Z

### Arquivos de Dados

```csv
Time[s],GDL_0[unidade],GDL_1[unidade],...
0.000000,0.00000000e+00,0.00000000e+00,...
0.010000,-4.04632168e-09,-4.04655533e-09,...
...
```

## Interpretação dos Resultados

### Gráficos por Nó

Cada figura mostra 3 componentes de movimento para 1 nó:
- **Ux**: Deslocamento horizontal
- **Uy**: Deslocamento vertical
- **Rz**: Rotação

Cada gráfico exibe:
- Série temporal do movimento
- Valor máximo, mínimo e médio
- Preenchimento da área para melhor visualização

### Gráficos Comparativos

- Mostram todos os nós em um único gráfico
- Cores diferentes para cada nó
- Úteis para identificar padrões globais

### Análise de Energia

- Estimativa da distribuição de energia ao longo do tempo
- Separação entre energia potencial (baseada em deslocamentos)
- E energia cinética (baseada em velocidades)

### Estatísticas (statistical_analysis.json)

Para cada nó e componente:
- `max`: Valor máximo
- `min`: Valor mínimo
- `mean`: Média aritmética
- `std`: Desvio padrão
- `rms`: Raiz quadrada da média dos quadrados

## Exemplo de Uso Prático

1. Coloque os arquivos de análise na pasta `com_isoladores/` ou `sem_isoladores/`:
   - `dof_map.txt`
   - `displacements.txt`
   - `velocities.txt`
   - `accelerations.txt`

2. Execute o análise:
   ```bash
   cd Tratamento
   python analysis_tool.py
   ```

3. Selecione o `dof_map.txt` da pasta correspondente

4. Selecione os arquivos que deseja processar

5. Deixe a pasta de saída como padrão (`outputs`) ou escolha outra

6. Clique em "Processar Dados"

7. Os resultados serão salvos em `outputs/analysis_YYYYMMDD_HHMMSS/`

## Troubleshooting

### "Erro ao carregar DOF Map"
- Verifique se o arquivo existe e tem formato correto
- Certifique-se que tem coluna headers: NodeId, GDL_Ux, GDL_Uy, GDL_Rz

### "Nenhum arquivo foi carregado"
- Verifique se os arquivos CSV têm a coluna "Time[s]"
- Certifique-se da codificação (UTF-8)

### Gráficos vazios ou incompletos
- Verifique se o mapeamento DOF está correto
- Confirme se os índices GDL coincidem com as colunas do arquivo

## Personalizações

Você pode personalizar:

### Cores e estilos
Edite `analysis_tool.py` e procure por `plt.plot()` ou `color='#1f77b4'`

### Tamanho das figuras
Procure por `figsize=` para ajustar largura x altura

### Resolução dos gráficos
Altere `dpi=150` para valores maiores (ex: 300 para alta resolução)

### Componentes a processar
Modifique a lista `file_types` na classe `AnalysisGUI`

## Notas Técnicas

- Gráficos são salvo em PNG (150 dpi padrão)
- Dados em científica são preservados com alta precisão
- Pastas são criadas automaticamente com timestamp
- Processa múltiplos nós em paralelo (eficiente)

## Suportes Futuros

Planejado implementar:
- Exportação em PDF
- Animações 3D
- Análise de frequência (FFT)
- Comparação entre múltiplas análises
- Geração de relatório em LaTeX

## Licença

Uso livre para fins acadêmicos e comerciais.

---

**Desenvolvido para análise dinâmica estrutural com cálculo de rigidez e deslocamentos.**
