# Início Rápido - Ferramenta de Análise Dinâmica

## ⚡ Início em 3 passos

### 1️⃣ Preparar Dependências (primeira vez apenas)

Abra PowerShell ou CMD na pasta `Tratamento` e execute:

```bash
python setup_dependencies.py
```

Isso verificará e instalará (se necessário):
- pandas
- numpy
- matplotlib

### 2️⃣ Colocar Arquivos de Dados

Coloque os arquivos de saída do processamento em uma das pastas:
- `Tratamento/com_isoladores/` ou
- `Tratamento/sem_isoladores/`

Os arquivos necessários são:
- `dof_map.txt` (obrigatório - mapeia nós para GDLs)
- `displacements.txt` (deslocamentos)
- `velocities.txt` (velocidades)
- `accelerations.txt` (acelerações)

### 3️⃣ Executar a Análise

**Opção A - Interface Gráfica (simples):**
```bash
python analysis_tool.py
```

Ou clique em `launch_analysis.bat` (Windows)

**Opção B - Análise Automática (linha de comando):**
```bash
python run_full_analysis.py
```

## 📊 Resultados

Os gráficos serão salvos em:
```
Tratamento/outputs/analysis_YYYYMMDD_HHMMSS/
```

Com estrutura:
- `node_01_displacements.png` - Gráfico do nó 1
- `node_02_displacements.png` - Gráfico do nó 2
- ...e assim por diante
- `report.json` - Sumário de análise
- `advanced_analysis/` - Gráficos comparativos (se análise completa)

## 🎯 O que cada script faz

| Script | Função | Interface |
|--------|--------|-----------|
| `analysis_tool.py` | Análise básica com seleção de arquivos | GUI (gráfica) |
| `run_full_analysis.py` | Análise completa automática | CLI (linha de comando) |
| `launch_analysis.bat` | Atalho para iniciar com GUI | Clique duplo |
| `setup_dependencies.py` | Verificar/instalar bibliotecas | CLI |
| `advanced_analysis.py` | Módulo de análises avançadas | (interno) |

## 🔍 Tipos de Gráficos Gerados

### Gráficos por Nó (node_XX)
3 componentes para cada nó:
- **Ux** - Deslocamento horizontal
- **Uy** - Deslocamento vertical  
- **Rz** - Rotação

### Gráficos Comparativos (se análise avançada)
- Todos os nós em um gráfico
- Identificar padrões globais
- Máximos absolutos por nó

### Gráficos de Energia
- Distribuição de energia potencial vs cinética
- Ao longo do tempo

## ❓ Dúvidas Comuns

**P: Preciso instalar Python antes?**
R: Sim, baixe em python.org (versão 3.7+)

**P: Posso processar múltiplos "casos" diferentes?**
R: Sim! Crie pastas para cada caso:
- `Tratamento/caso1/`
- `Tratamento/caso2/`
E processe cada uma

**P: Como faço para comparar dois casos?**
R: Os gráficos comparativos mostram todos os nós de uma vez. Você pode também copiar as pastas de `outputs` para compará-las visualmente.

**P: Posso modificar os gráficos?**
R: Os arquivos `.png` são pré-renderizados. Para customizar, edite os scripts Python (procure por `figsize`, `dpi`, cores, etc.)

**P: Onde estão os valores numéricos?**
R: No arquivo `analysis_*/report.json` (sumário) e `advanced_analysis/statistical_analysis.json` (detalhado)

## 🚀 Próximos Passos

1. Leia `README_ANALYSIS.md` para documentação completa
2. Customizar cores, tamanhos e estilos
3. Exportar dados em formato diferente

## 📞 Troubleshooting

### "ModuleNotFoundError: No module named 'pandas'"
```bash
pip install pandas numpy matplotlib
```

### "Nenhum arquivo foi carregado"
Verifique se os CSVs têm a coluna `Time[s]` (maiúscula)

### Gráficos vazios
Confirme que `dof_map.txt` tem o mapeamento correto

---

**Pronto! Divirta-se com a análise! 📈**
