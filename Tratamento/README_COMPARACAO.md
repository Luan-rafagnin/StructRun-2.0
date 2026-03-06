# Comparador de Estruturas - StructRun 3.0

## Descrição

O **Comparador de Estruturas** é uma ferramenta que permite comparar os resultados de análises dinâmicas de duas estruturas diferentes, tipicamente uma estrutura com isoladores e outra sem isoladores.

A ferramenta gera diversos gráficos comparativos que permitem avaliar a eficácia dos isoladores na redução de deslocamentos, velocidades e acelerações.

## Como Usar

### Método 1: Interface Gráfica (Recomendado)

1. Execute o arquivo `launch_comparison.bat`
2. Na interface gráfica que abre:
   - **Passo 1**: Selecione o diretório BASELINE (estrutura de referência, geralmente sem isoladores)
   - **Passo 2**: Selecione o diretório de COMPARAÇÃO (estrutura a comparar, geralmente com isoladores)
   - **Passo 3**: Selecione o diretório onde os gráficos serão salvos
   - Opcionalmente, ajuste os rótulos das estruturas
3. Clique em "INICIAR COMPARAÇÃO"
4. Aguarde o processamento
5. Os gráficos serão salvos no diretório de saída especificado

### Método 2: Linha de Comando

```bash
python compare_analysis.py
```

## Estrutura de Diretórios

Os diretórios de entrada devem conter os seguintes arquivos:

```
pasta_estrutura/
├── displacements.txt       # Deslocamentos
├── velocities.txt          # Velocidades
├── accelerations.txt       # Acelerações
├── node_displacements.txt  # Deslocamentos por nó (opcional)
└── dof_map.txt            # Mapeamento de graus de liberdade
```

## Gráficos Gerados

A ferramenta gera os seguintes tipos de gráficos:

### 1. Comparação por Tipo de Dado
Gráficos comparativos de séries temporais para deslocamentos, velocidades e acelerações.

📁 Localização: `comparison_displacements.png`, `comparison_velocities.png`, `comparison_accelerations.png`

### 2. Comparação Nó por Nó
Gráficos detalhados para cada nó, mostrando as três componentes (Ux, Uy, Rz).

📁 Localização: `nodes/node_X_displacements.png`, `nodes/node_X_velocities.png`, etc.

### 3. Redução Percentual
Gráficos de barras mostrando a redução percentual dos valores máximos em cada nó.
- **Verde**: Redução (melhoria)
- **Vermelho**: Aumento

📁 Localização: `reduction/reduction_displacements.png`, etc.

### 4. Envelope de Valores Máximos
Comparação dos valores máximos absolutos em cada nó (gráficos de barras lado a lado).

📁 Localização: `envelope/envelope_displacements.png`, etc.

### 5. Resumo Estatístico
Arquivo de texto com tabela completa de valores máximos e reduções percentuais.

📁 Localização: `comparison_summary.txt`

## Exemplo de Uso

### Comparando estrutura com e sem isoladores:

1. Prepare os diretórios:
   ```
   Tratamento/
   ├── sem_isoladores/
   │   ├── displacements.txt
   │   ├── velocities.txt
   │   ├── accelerations.txt
   │   └── dof_map.txt
   └── com_isoladores/
       ├── displacements.txt
       ├── velocities.txt
       ├── accelerations.txt
       └── dof_map.txt
   ```

2. Execute `launch_comparison.bat`

3. Selecione:
   - **Baseline**: `Tratamento/sem_isoladores`
   - **Comparação**: `Tratamento/com_isoladores`
   - **Saída**: `Tratamento/outputs/comparacao_isoladores`

4. Os gráficos serão gerados automaticamente

## Interpretação dos Resultados

### Gráficos de Redução Percentual

- **Valores positivos (verde)**: Indicam que a estrutura de comparação tem valores menores (melhoria)
- **Valores negativos (vermelho)**: Indicam que a estrutura de comparação tem valores maiores (piora)

### Exemplo:
```
Redução de 65% em acelerações → Isoladores reduziram aceleração em 65%
Redução de -10% em deslocamentos → Isoladores aumentaram deslocamento em 10%
```

### Gráficos de Envelope

Compare visualmente as barras:
- Barras mais baixas na comparação = melhor desempenho
- Barras similares = pouco efeito
- Barras mais altas na comparação = pior desempenho

## Requisitos

- Python 3.7 ou superior
- Bibliotecas Python:
  - pandas
  - numpy
  - matplotlib
  - tkinter (geralmente incluído com Python)

As dependências são instaladas automaticamente ao executar `launch_comparison.bat`.

## Solução de Problemas

### Erro: "DOF map não disponível"
- Certifique-se de que pelo menos um dos diretórios contém o arquivo `dof_map.txt`

### Erro: "Falha ao carregar os dados"
- Verifique se os arquivos de entrada existem e estão no formato correto (CSV)
- Verifique se ambos os diretórios têm arquivos compatíveis

### Gráficos vazios ou incompletos
- Verifique se os arquivos CSV têm as colunas esperadas (`Time[s]`, `GDL_X`, etc.)
- Verifique se há dados válidos nos arquivos

## Customização

### Alterar Rótulos das Estruturas
Na interface gráfica, você pode alterar os rótulos:
- Baseline: padrão "Sem Isoladores"
- Comparação: padrão "Com Isoladores"

### Comparar Outros Tipos de Estruturas
A ferramenta pode ser usada para comparar quaisquer dois conjuntos de outputs:
- Diferentes configurações de isoladores
- Diferentes materiais
- Diferentes condições de carga
- Etc.

## Autor

StructRun 3.0 - Sistema de Análise Estrutural Dinâmica

---

**Última atualização**: 2026-03-05
