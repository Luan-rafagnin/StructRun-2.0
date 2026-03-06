# 📊 EXEMPLOS DE USO - Comparador de Estruturas

## Exemplo 1: Comparação Rápida (Recomendado)

### Situação:
Você tem duas pastas já organizadas:
- `sem_isoladores/` com outputs da estrutura base
- `com_isoladores/` com outputs da estrutura com isoladores

### Passos:

```
📁 Estrutura antes:
Tratamento/
├── sem_isoladores/
│   ├── displacements.txt
│   ├── velocities.txt
│   ├── accelerations.txt
│   └── dof_map.txt
├── com_isoladores/
│   ├── displacements.txt
│   ├── velocities.txt
│   ├── accelerations.txt
│   └── dof_map.txt
└── quick_compare.bat  ← EXECUTAR ESTE

```

**Ação:** Clique duas vezes em `quick_compare.bat`

**Resultado:**
```
Tratamento/
└── outputs/
    └── comparacao/
        ├── comparison_displacements.png
        ├── comparison_velocities.png
        ├── comparison_accelerations.png
        ├── comparison_summary.txt
        ├── nodes/
        │   ├── node_1_displacements.png
        │   ├── node_2_displacements.png
        │   └── ... (todos os nós)
        ├── reduction/
        │   ├── reduction_displacements.png
        │   ├── reduction_velocities.png
        │   └── reduction_accelerations.png
        └── envelope/
            ├── envelope_displacements.png
            ├── envelope_velocities.png
            └── envelope_accelerations.png
```

---

## Exemplo 2: Comparação Personalizada

### Situação:
Você quer comparar duas estruturas em locais diferentes

### Passos:

#### 1. Execute o launcher
```
📁 Tratamento/
└── launch_comparison.bat  ← Clique aqui
```

#### 2. Interface gráfica abre

```
┌────────────────────────────────────────────────┐
│  Comparador de Estruturas - StructRun          │
├────────────────────────────────────────────────┤
│                                                 │
│  1. Selecione o diretório BASELINE:            │
│  [C:\Projetos\estrutura_base\outputs    ] 🔍   │
│  Rótulo: [Estrutura Base          ]            │
│                                                 │
│  2. Selecione o diretório de COMPARAÇÃO:       │
│  [C:\Projetos\estrutura_otimizada\    ] 🔍     │
│  Rótulo: [Estrutura Otimizada     ]            │
│                                                 │
│  3. Selecione o diretório de SAÍDA:            │
│  [C:\Projetos\comparacoes\teste_1     ] 🔍     │
│                                                 │
│  [ INICIAR COMPARAÇÃO ]  [ Cancelar ]          │
│                                                 │
│  ✓ Comparação concluída com sucesso!           │
└────────────────────────────────────────────────┘
```

#### 3. Resultados salvos na pasta especificada

---

## Exemplo 3: Comparar Múltiplos Casos

### Situação:
Você quer comparar 3 tipos de isoladores diferentes

### Passos:

#### 1. Organize suas pastas
```
📁 Tratamento/
├── caso_sem_isolador/
├── caso_isolador_tipo_A/
├── caso_isolador_tipo_B/
└── caso_isolador_tipo_C/
```

#### 2. Execute comparações múltiplas

**Comparação 1:** Sem isolador vs Tipo A
```
Baseline:    caso_sem_isolador/
Comparação:  caso_isolador_tipo_A/
Saída:       outputs/comp_tipo_A/
```

**Comparação 2:** Sem isolador vs Tipo B
```
Baseline:    caso_sem_isolador/
Comparação:  caso_isolador_tipo_B/
Saída:       outputs/comp_tipo_B/
```

**Comparação 3:** Sem isolador vs Tipo C
```
Baseline:    caso_sem_isolador/
Comparação:  caso_isolador_tipo_C/
Saída:       outputs/comp_tipo_C/
```

#### 3. Resultado final
```
📁 Tratamento/
└── outputs/
    ├── comp_tipo_A/     ← Comparação 1
    ├── comp_tipo_B/     ← Comparação 2
    └── comp_tipo_C/     ← Comparação 3
```

Agora você pode comparar visualmente qual tipo de isolador é mais efetivo!

---

## Exemplo 4: Analisar Eficiência dos Isoladores

### Situação:
Você quer um relatório de quanto os isoladores reduziram as acelerações

### Passos:

#### 1. Execute a comparação
```
📁 Baseline:    sem_isoladores/
📁 Comparação:  com_isoladores/
📁 Saída:       outputs/eficiencia/
```

#### 2. Abra o arquivo de resumo
```
📄 outputs/eficiencia/comparison_summary.txt
```

#### 3. Veja os resultados

```
================================================================================
RESUMO ESTATÍSTICO DA COMPARAÇÃO
================================================================================

Baseline: Sem Isoladores (C:\...\sem_isoladores)
Comparação: Com Isoladores (C:\...\com_isoladores)
Data: 2026-03-05 14:30:25

--------------------------------------------------------------------------------
ACELERAÇÕES
--------------------------------------------------------------------------------

Nó     Comp   Sem Isoladores       Com Isoladores       Redução %      
--------------------------------------------------------------------------------
1      Ux     2.456789e+00         8.234567e-01         66.47
1      Uy     3.123456e+00         1.023456e+00         67.24
1      Rz     1.234567e-02         4.567890e-03         63.01
2      Ux     2.789012e+00         9.012345e-01         67.69
2      Uy     3.456789e+00         1.123456e+00         67.51
...
```

**Interpretação:**
- Nó 1, Ux: Aceleração reduziu de 2.46 para 0.82 m/s² (66% de redução) ✅
- Nó 1, Uy: Aceleração reduziu de 3.12 para 1.02 m/s² (67% de redução) ✅

#### 4. Veja os gráficos de redução
```
📊 outputs/eficiencia/reduction/reduction_accelerations.png
```

Gráfico de barras mostra:
- **Barras VERDES**: Nós onde houve redução
- **Barras VERMELHAS**: Nós onde houve aumento (se houver)

---

## Exemplo 5: Comparação de Deslocamentos

### Objetivo:
Ver como os isoladores afetam os deslocamentos (geralmente aumentam)

### Passos:

#### 1. Execute a comparação

#### 2. Abra os gráficos de envelope
```
📊 outputs/comparacao/envelope/envelope_displacements.png
```

#### 3. Interpretação

```
Gráfico de barras lado a lado:

Nó 1:  [███ 0.05m] Sem Isoladores
       [██████ 0.12m] Com Isoladores
       
Nó 2:  [█████ 0.08m] Sem Isoladores
       [████████████ 0.18m] Com Isoladores
```

**Conclusão:** 
- Isoladores aumentaram deslocamentos ⚠️
- Mas reduziram acelerações ✅
- Trade-off típico dos isoladores sísmicos

---

## Exemplo 6: Análise Temporal Detalhada

### Objetivo:
Ver como as respostas evoluem ao longo do tempo

### Passos:

#### 1. Execute a comparação

#### 2. Abra gráficos de série temporal
```
📊 outputs/comparacao/comparison_accelerations.png
```

#### 3. O que você vê?

```
Gráfico com múltiplos subplots:

Plot 1 - GDL_0:
|         /\  /\               [Sem Isoladores]
|        /  \/  \             [Com Isoladores]
|   /\  /        \    /\
|  /  \/          \  /  \
| /                \/    \_
└────────────────────────────────→ Tempo [s]

Plot 2 - GDL_1:
...
```

**Observação:**
- Linha "Sem Isoladores" tem picos mais altos
- Linha "Com Isoladores" tem picos mais suaves
- Isoladores estão amortecendo as vibrações ✅

---

## Exemplo 7: Análise Nó por Nó

### Objetivo:
Ver detalhes de cada nó individualmente

### Passos:

#### 1. Navegue até pasta nodes
```
📁 outputs/comparacao/nodes/
```

#### 2. Abra arquivo de um nó específico
```
📊 node_5_accelerations.png
```

#### 3. Gráfico mostra 3 componentes:

```
┌─────────────────────────────────────┐
│  Nó 5 - Acelerações                │
├─────────────────────────────────────┤
│ Deslocamento X                      │
│ [Gráfico temporal Ux]               │
├─────────────────────────────────────┤
│ Deslocamento Y                      │
│ [Gráfico temporal Uy]               │
├─────────────────────────────────────┤
│ Rotação Z                           │
│ [Gráfico temporal Rz]               │
└─────────────────────────────────────┘
```

**Útil para:**
- Identificar nós críticos
- Verificar efetividade nó por nó
- Validar resultados detalhados

---

## Dicas e Truques

### 💡 Dica 1: Organize por data
```
outputs/
├── 2026-03-01_teste_inicial/
├── 2026-03-05_teste_otimizado/
└── 2026-03-10_teste_final/
```

### 💡 Dica 2: Use rótulos descritivos
```
Baseline:    "Base - Sem Isoladores"
Comparação:  "Proposta A - Isoladores HDR"
```

### 💡 Dica 3: Compare incrementalmente
```
Comparação 1:  Base vs Proposta A
Comparação 2:  Base vs Proposta B
Comparação 3:  Proposta A vs Proposta B
```

### 💡 Dica 4: Verifique o summary primeiro
Antes de abrir todos os gráficos, leia `comparison_summary.txt` para ter uma visão geral.

### 💡 Dica 5: Use quick_compare para testes rápidos
Para verificações rápidas, use `quick_compare.bat` e só use interface gráfica quando precisar de mais controle.

---

## Solução de Problemas por Exemplo

### ❌ Problema: "Nenhum arquivo foi carregado"

**Causa:** Arquivos não estão na pasta correta

**Solução:**
```
✅ Estrutura CORRETA:
   pasta_estrutura/
   ├── displacements.txt
   ├── velocities.txt
   └── dof_map.txt

❌ Estrutura ERRADA:
   pasta_estrutura/
   └── outputs/
       ├── displacements.txt
       └── ...
       
# Mova os arquivos para a raiz da pasta!
```

### ❌ Problema: "DOF map não disponível"

**Solução:** Copie `dof_map.txt` para pelo menos uma das pastas

### ❌ Problema: Gráficos aparecem em branco

**Causa:** Colunas não encontradas nos arquivos

**Solução:** Verifique se os arquivos CSV têm as colunas corretas:
```
Time[s], GDL_0, GDL_1, ...
```

---

**StructRun 3.0** - Sistema de Análise Estrutural  
Exemplos e Guias de Uso - Comparador de Estruturas
