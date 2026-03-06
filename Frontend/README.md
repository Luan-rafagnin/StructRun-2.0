# StructRun - Frontend Visual para Análise de Pórticos Planos

**Autor:** Luan Paulo Rafagnin  
**Versão:** 01.2026

---

## Visão Geral

O StructRun é uma aplicação desktop desenvolvida em Python que oferece uma interface gráfica para modelagem e análise estrutural de pórticos planos 2D pelo Método da Rigidez Direta (Direct Stiffness Method). O sistema integra um frontend visual para desenho da estrutura com um solver em C++ de alta performance, permitindo ao utilizador construir o modelo graficamente e obter os resultados de forma automatizada.

---

## Arquitetura do Sistema

```
Frontend Visual (Python/Tkinter)
        |
        v
Geração de Inputs (.txt / .structrun)
        |
        v
Solver C++ (main.cpp)
        |
        v
Parser de Resultados (cpp_results_parser.py)
        |
        v
Visualização de Resultados (diagramas)
```

---

## Módulos Principais

### Interface Gráfica e Modelagem

| Arquivo | Descrição |
|---|---|
| `frontend.py` | Janela principal da aplicação. Gerencia o canvas de desenho, barra de ferramentas, menus e toda a lógica de interação com o utilizador. Controla o ciclo completo: modelagem, geração de input, chamada ao solver e exibição de resultados. |
| `canvas_grid.py` | Grid visual no canvas com suporte a snap magnético. Garante que nós sejam posicionados em coordenadas exatas do modelo, com indicador visual de snap e escala adaptável ao zoom. |
| `selection_mode.py` | Sistema de seleção e atribuição de propriedades por elemento. Permite ao utilizador selecionar elementos no canvas para atribuir materiais, seções, cargas, ou isoladores sísmicos. |
| `element_builder.py` | Widget unificado para criação de elementos. Combina o seletor de geometria de seção, o seletor de material e a pré-visualização das propriedades calculadas. |

### Dados e Propriedades

| Arquivo | Descrição |
|---|---|
| `data_models.py` | Modelos de dados centrais do sistema. Define as classes `Material`, `Section`, `Element` e `Release` com suporte a propriedades por elemento, validação e serialização JSON. |
| `materials.py` | Gerenciador da base de dados de materiais. Suporta propriedades E, G, ν, γ e α. Os materiais são persistidos em `materials_db.json`. |
| `sections.py` | Calculadora de seções transversais. Suporta secções retangulares, circulares, em T e em I. Calcula área (A) e momento de inércia (Iz) e inclui pré-visualização gráfica. |

### Visualização de Cargas e Libertações

| Arquivo | Descrição |
|---|---|
| `loads_viz.py` | Desenha indicadores visuais de cargas no canvas. Suporta cargas uniformes (retangulares), lineares e trapezoidais, representadas por setas proporcionais à intensidade. |
| `releases_viz.py` | Desenha símbolos de rótulas (libertações de rotação) nos elementos. As rótulas são indicadas por círculos nas extremidades dos elementos afetados. |

### Solvers e Cálculo Estrutural

| Arquivo | Descrição |
|---|---|
| `stiffness_method.py` | Implementação completa do Método da Rigidez Direta em Python. Define as estruturas de dados `Node`, `Element`, `Load` e `StructuralSystem`, montando e resolvendo o sistema global de equações. |
| `dsm_solver.py` | Funções núcleo do solver DSM. Contém as matrizes de rigidez local para elementos de viga com suporte a rótulas nas extremidades (Pinned-Fixed, Fixed-Pinned, Pinned-Pinned). |
| `rotula_analysis_complete.py` | Solver completo com suporte explícito a rótulas. Implementa `RotolaElement` e `RotolaAnalyzer` que resolvem pórticos planos com rótulas, isoladores sísmicos, cargas concentradas e distribuídas, calculando deslocamentos, reações e esforços internos. |
| `rotula_frontend_wrapper.py` | Adaptador entre o modelo visual do frontend e o `RotolaAnalyzer`. Converte o dicionário interno do frontend (nós, elementos, apoios, cargas) para a interface do solver de rótulas. |
| `solver_python.py` | Solver completo que lê diretamente arquivos `.txt` no formato estruturado por secções (`[2]` a `[8]`). Suporta rótulas, isoladores sísmicos, cargas nodais e distribuídas, com saída de diagramas via matplotlib. |
| `stress_calculator.py` | Calcula os diagramas de esforços internos (N, V, M) ao longo de cada elemento. Usa a convenção de sinais brasileira: momento positivo na fibra inferior, cortante positivo para cima na extremidade esquerda. |

---

## Fluxo de Geração de Inputs

### 1. Desenho da Estrutura no Canvas

O utilizador constrói o modelo graficamente sobre um canvas com grid magnético:

- **Nós:** criados por clique no canvas, posicionados com snap ao grid
- **Elementos:** definidos conectando dois nós, com atribuição individual de seção transversal e material
- **Apoios:** atributos por nó, configuráveis como engaste, apoio simples ou apoio móvel
- **Cargas:** distribuídas (uniformes, lineares, trapezoidais) atribuídas por elemento; cargas concentradas atribuídas por nó
- **Rótulas:** libertações de momento nas extremidades (ni ou nj) de qualquer elemento
- **Isoladores sísmicos:** dispositivos de base com rigidez bilinear (k1, k2, Fy) atribuíveis a nós de base

### 2. Geração do Arquivo Estruturado (.txt)

O módulo `input_generator.py` traduz o modelo visual para o formato de texto que o solver C++ (`main.cpp`) lê como entrada. São suportados dois modos de leitura:

**Modo 1 - Automático:** define apenas o número de vãos e pisos, altura e vão, e o sistema gera a topologia do pórtico regular automaticamente.

**Modo 2 - Pré-processamento:** exporta a geometria completa ponto a ponto, utilizado para estruturas irregulares ou quando o utilizador definiu a topologia manualmente no canvas.

O arquivo gerado segue um formato por secções identificadas numericamente:

```
[2] MATERIAIS          -> ID, nome, E, nu
[3] SECOES             -> ID, nome, A, Iz
[4] NOS (GEOMETRIA)    -> ID, X, Y
[5] ELEMENTOS          -> ID, ni, nj, mat_id, sec_id
[6] LIBERTACOES        -> elem_id, extremidade, tipo
[7] APOIOS             -> node_id, dx, dy, rz (restrições booleanas)
[7.1] ISOLADORES       -> node_id, k1, k2, Fy
[8] CARGAS             -> nós e elementos, tipo, valor
```

### 3. Geração do Arquivo de Projeto (.structrun)

Em paralelo ao `.txt`, o sistema serializa o estado completo do modelo em formato JSON com extensão `.structrun`. Este arquivo preserva toda a informação necessária para reabrir e continuar o projeto no frontend, incluindo propriedades por elemento, atribuições de materiais, posições de nós e configurações de cargas.

---

## Acelerogramas Sísmicos

### Geração de Acelerogramas Sintéticos EC8

O frontend inclui um gerador de acelerogramas sintéticos compatíveis com o espectro do Eurocódigo 8 (EC8), acessível diretamente pela interface gráfica. O gerador é implementado no método `gerar_acelerograma_ec8` de `frontend.py` e opera em quatro etapas:

**1. Parametrização do Espectro Alvo**

O utilizador define os parâmetros do espectro elástico EC8:

| Parâmetro | Descrição |
|---|---|
| agR | Aceleração de referência no solo de rocha [m/s²] |
| S | Fator de solo (amplificação geotécnica) |
| TB | Período inferior do patamar de aceleração espectral [s] |
| TC | Período superior do patamar de aceleração espectral [s] |
| TD | Período de início do ramo de deslocamento constante [s] |
| Cenário | Tipo 1 (sismo interplacas, longínquo) ou Tipo 2 (sismo intraplaca, próximo) |
| Duração | Duração total do registo [s] |
| Iterações | Número de iterações de ajuste espectral |

O espectro alvo é calculado pelas expressões analíticas da NP EN 1998-1:

- $0 \leq T \leq T_B$: $S_e(T) = a_{gR} \cdot S \cdot \left[1 + \frac{T}{T_B} \cdot 1.5\right]$
- $T_B \leq T \leq T_C$: $S_e(T) = a_{gR} \cdot S \cdot 2.5$
- $T_C \leq T \leq T_D$: $S_e(T) = a_{gR} \cdot S \cdot 2.5 \cdot \frac{T_C}{T}$
- $T > T_D$: $S_e(T) = a_{gR} \cdot S \cdot 2.5 \cdot \frac{T_C \cdot T_D}{T^2}$

**2. Geração do Sinal Base por Sobreposição de Sinusóides**

São geradas 220 componentes sinusoidais com frequências aleatórias e fases aleatórias no intervalo $[0, 2\pi)$. As frequências são amostradas no intervalo característico do cenário (Tipo 1: 0.2 a 6.0 Hz; Tipo 2: 0.8 a 12.0 Hz). A amplitude de cada componente é proporcional a $1/\sqrt{f}$, conferindo um conteúdo espectral do tipo ruído rosa. O sinal resultante é multiplicado por uma função envelope trapezoidal-exponencial que simula a fase de crescimento e decaimento da aceleração ao longo do tempo.

**3. Ajuste Espectral Iterativo**

Em cada iteração, o espectro de resposta do sinal é calculado numericamente por integração de osciladores SDOF com amortecimento de 5%, usando o método de Newmark-$\beta$ implícito ($\gamma = 0.5$, $\beta = 0.25$) para 60 períodos entre 0.02 s e 3.0 s. Para cada período, a razão entre a aceleração espectral calculada e a alvo determina um fator de correção, que é aplicado adicionando uma componente sinusoidal corretiva modulada pelo envelope. Após cada iteração, o sinal é renormalizado ao pico agR. Ao final, o desvio espectral máximo percentual é reportado ao utilizador.

**4. Exportação**

O acelerograma gerado é gravado em `InputStructures/` no formato de texto de duas colunas:

```
# t[s] ag[m/s2]  (sintético EC8)
0.0000   0.000162
0.0100  -0.002526
...
```

O caminho do arquivo gerado é automaticamente carregado no campo de acelerograma da interface, ficando imediatamente disponível para a análise dinâmica.

### Utilização no Solver C++

O acelerograma é lido pelo `main.cpp` e aplicado como carregamento inercial (força de massa) aos nós da estrutura a cada instante de tempo, permitindo a análise dinâmica não linear de pórticos equipados com isoladores sísmicos de base com comportamento bilinear.

---

## Processamento dos Resultados do Solver C++

Após a execução do `main.cpp`, o output textual gerado é processado pelo módulo `cpp_results_parser.py`, que identifica e extrai as seguintes grandezas:

**Deslocamentos nodais** (`parse_displacements`):  
Lê a matriz global de deslocamentos (`Global Displacement Matrix`), agrupa os graus de liberdade por nó (Ux, Uy, Rz) e retorna um dicionário `{node_id: (dx, dy, rz)}`.

**Reações de apoio** (`parse_reactions`):  
Extrai as forças e momentos de reação nos nós com restrições aplicadas.

**Esforços internos por elemento** (`parse_element_forces`):  
Localiza cada bloco `ELEMENT N` no output e extrai o vetor de esforços nas extremidades (`Vector Ed - Strength Materials`), devolvendo os perfis de N, V e M ao longo do elemento.

Os dados extraídos pelo parser são usados diretamente pelo frontend para:

- Desenhar os diagramas de esforços internos (N, V, M) sobre o modelo no canvas
- Exibir a deformada da estrutura com escala configurável
- Mostrar as reações nos apoios como anotações numéricas

---

## Dependências

| Pacote | Uso |
|---|---|
| `tkinter` | Interface gráfica (incluso na instalação padrão do Python) |
| `numpy` | Algebra linear para montagem e resolução do sistema de equações |
| `matplotlib` | Geração de diagramas de esforços e deformadas no solver Python |
| `json` | Serialização dos arquivos `.structrun` e bases de dados de materiais/seções |

A compilação do solver C++ (`main.cpp`) requer um compilador com suporte a C++17 (GCC, MSVC ou Clang).

---

## Execução

```bash
# Instalar dependências Python
pip install numpy matplotlib

# Iniciar a interface gráfica
python frontend.py
```

Alternativamente, no Windows, o arquivo `frontend.bat` inicia a aplicação directamente.

---

## Estrutura de Arquivos de Entrada (InputStructures/)

| Arquivo | Descrição |
|---|---|
| `*.txt` | Input estrutural para o solver C++ (formato por secções) |
| `*_cpp.txt` | Variante de input no formato pré-processado (Modo 2) para o C++ |
| `*_legacy.txt` | Variante de input no formato legado |
| `*.structrun` | Arquivo de projeto serializado em JSON para reabertura no frontend |
| `accel_ec8.txt` | Acelerograma sintético EC8 para análise dinâmica com isoladores |
