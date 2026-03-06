# StructRun — Solver de Análise Estrutural Estática e Dinâmica

StructRun é um programa em C++ voltado para a análise de estruturas do tipo pórtico plano 2D. O projeto conta com dois executáveis independentes: um solver estático linear (`StructRun`) e um solver dinâmico não-linear (`StructRunDynamic`). Ambos leem arquivos de texto como entrada e produzem arquivos de resultados prontos para pós-processamento em Python ou MATLAB.

---

## Visão Geral

O solver estático resolve pórticos planos sujeitos a cargas nodais e distribuídas, calculando deslocamentos, esforços internos (normal, cortante e momento fletor) e a deformada da estrutura. O solver dinâmico estende essas capacidades para análises de resposta sísmica no tempo, incorporando isoladores sísmicos com comportamento bilinear e amortecimento de Rayleigh.

Os dois programas compartilham o mesmo sistema de unidades SI (metros, kiloPascal, kilonewton, segundos) e foram projetados para ser executados via linha de comando.

---

## Estrutura do Projeto

```
StructRun-master/
├── CMakeLists.txt                   Configuração de build (CMake 3.20+)
├── main.cpp                         Ponto de entrada do solver estático
├── main_dynamic.cpp                 Ponto de entrada do solver dinâmico
├── DataStructures.hpp               Definição de todas as estruturas de dados
├── FileReader.hpp / .cpp            Leitura dos arquivos de entrada
├── Isolators.hpp / .cpp             Modelo bilinear dos isoladores sísmicos
├── StiffnessMatrix.hpp / .cpp       Montagem das matrizes globais
├── TimeHistory.hpp / .cpp           Armazenamento da resposta no tempo
├── NewmarkSolver.hpp / .cpp         Integrador temporal (Newmark-Beta)
├── OutputExporter.hpp / .cpp        Exportação dos resultados
├── r8lib.hpp / .cpp                 Biblioteca de suporte numérico
├── InputStructures/                 Arquivos de entrada de exemplo
└── OutputStructures/                Pasta de destino dos resultados
```

---

## Solver Estático — StructRun

O solver estático implementa o método da rigidez direta para pórticos planos 2D. A estrutura pode ser definida manualmente (modo automático a partir de número de vãos e pisos) ou carregada de um arquivo de texto com geometria arbitrária.

### O que o solver estático calcula

- Montagem automática dos graus de liberdade (3 DOFs por nó: translação-x, translação-y, rotação-z)
- Matriz de rigidez global por superposição das matrizes locais dos elementos
- Transformação de coordenadas locais para globais
- Vetor de cargas por cargas nodais concentradas e cargas distribuídas nos elementos
- Resolução do sistema linear `K · u = f` para obter deslocamentos
- Esforços internos em cada elemento: força normal, força cortante e momento fletor
- Localização dos valores máximos e mínimos dos esforços ao longo de cada barra
- Deformada da estrutura com fator de zoom configurável

### Saídas do solver estático

Para cada análise são gerados os seguintes arquivos de texto:

| Arquivo | Conteúdo |
|---|---|
| `outNome.txt` | Relatório geral com deslocamentos e esforços |
| `pythonOutDeformationNome.txt` | Deformada em formato legível por Python |
| `latexMPOutDeformationNome.txt` | Deformada em formato LaTeX (MetaPost) |
| `latexMPOutMomentNome.txt` | Diagrama de momentos para LaTeX |
| `latexMPOutShearNome.txt` | Diagrama de cortante para LaTeX |
| `latexMPOutNormalNome.txt` | Diagrama de normal para LaTeX |

---

## Solver Dinâmico — StructRunDynamic

O solver dinâmico realiza análise de resposta no tempo (time-history analysis) de pórticos planos 2D sujeitos a excitação sísmica de base. Ele suporta comportamento não-linear por meio de isoladores sísmicos com modelo bilinear e resolve a equação de movimento pelo método de Newmark-Beta com iteração interna pelo método de Newton-Raphson modificado.

### Equação de movimento resolvida

A cada passo de tempo o solver resolve:

```
M · ü(t) + C · u̇(t) + K_tangente · u(t) = -M · ι · ag(t)
```

onde `ι` é o vetor de participação sísmica, `ag(t)` é a aceleração do terreno no instante `t`, e `K_tangente` inclui a contribuição não-linear dos isoladores.

### O que o solver dinâmico calcula

- Leitura da estrutura e do acelerograma a partir de arquivos de texto
- Mapeamento automático de graus de liberdade com imposição das condições de contorno
- Montagem da matriz de massa concentrada nodal
- Montagem da matriz de rigidez linear pelos elementos de viga 2D
- Amortecimento de Rayleigh: `C = alpha * M + beta * K`, calibrado a partir de duas frequências e uma razão de amortecimento
- Atualização da rigidez tangente a cada iteração mediante o estado dos isoladores
- Integração temporal pelo esquema incondicional de Newmark-Beta (gamma = 0.5, beta = 0.25)
- Iteração interna Newton-Raphson modificado por passo até convergência dos resíduos de força
- Resposta completa: deslocamentos, velocidades e acelerações nodais ao longo de todo o histórico de excitação
- Forças desenvolvidas em cada isolador sísmico a cada instante

### Modelo dos Isoladores Sísmicos

O modelo bilinear implementado representa um dispositivo de isolamento com dois ramos de rigidez:

- **Ramo elástico:** rigidez `k1` até o deslocamento de cedência `uy = Fy / k1`
- **Ramo pós-cedência:** rigidez `k2` (endurecimento) para deslocamentos superiores a `uy`

O módulo mantém o histórico completo de deslocamento e força para o cálculo da energia dissipada por histerese. A rigidez tangente é atualizada a cada iteração interna e incorporada à matriz global `K_tangente`.

---

## Módulos de Software

### DataStructures.hpp

Define todas as estruturas de dados do projeto. As principais são:

- `Node` — coordenadas, condições de apoio e massa nodal
- `Element` — conectividade, material, seção transversal e comprimento
- `Material` — módulo de elasticidade `E`, módulo de cisalhamento `G` e densidade `rho`
- `Section` — área `A`, momento de inércia `Iz` e `Iy`
- `BilinearIsolator` — propriedades do modelo bilinear, estado atual e histórico de histerese
- `GlobalData` — agregador central com topologia, matrizes globais, série temporal e parâmetros de análise
- `TimeHistoryData` — armazenamento matricial de toda a resposta temporal

Todas as matrizes globais são instâncias de `Eigen::MatrixXd`, da biblioteca Eigen 3.4.

### FileReader.hpp / .cpp

Responsável pela leitura dos arquivos de entrada. Suporta dois formatos de arquivo de estrutura:

- **Formato por seções numeradas** com cabeçalhos entre colchetes (ex.: `[4] NÓS`)
- **Formato por listas** com cabeçalhos descritivos (ex.: `List of nodes: ID X Y`)

O parser ignora linhas em branco e comentários, e detecta automaticamente o formato utilizado. O acelerograma é lido como uma série de pares `tempo  aceleração`, um por linha, com suporte a linhas de comentário iniciadas por `#`.

### StiffnessMatrix.hpp / .cpp

Implementa a montagem das matrizes globais:

- `setupDOFs` — cria o mapeamento `gdl_map[node_id] = {gdl_x, gdl_y, gdl_z}`, atribuindo índices sequenciais apenas aos DOFs livres e `-1` aos apoiados
- `assembleMassMatrix` — monta a matriz de massa concentrada a partir das massas nodais definidas no arquivo de estrutura
- `assembleStiffnessMatrix` — monta a matriz de rigidez global pela soma das contribuições de cada elemento de viga-coluna 2D, após transformação de coordenadas
- `assembleRayleighDamping` — calcula os coeficientes alpha e beta de Rayleigh e monta a matriz `C`
- `updateTangentStiffnessMatrix` — atualiza a rigidez tangente incluindo as contribuições dos isoladores no estado atual

A matriz local de cada elemento é uma matriz 6×6 de rigidez de viga-coluna no referencial local, transformada para o referencial global pela matriz de rotação.

### NewmarkSolver.hpp / .cpp

Implementa o integrador temporal com três etapas por passo:

1. **Predição** — estima `u`, `v`, `a` no novo instante com as fórmulas de Newmark
2. **Iteração Newton-Raphson** — corrige o estado até que o resíduo de força caia abaixo da tolerância configurada (padrão: `1e-6`), com limite de 50 iterações por passo
3. **Atualização dos isoladores** — ao final de cada passo, o estado histerético de cada isolador é atualizado com o deslocamento convergido

A matriz de rigidez efetiva é montada uma vez por passo e fatorada para resolver os sistemas lineares internos.

### TimeHistory.hpp / .cpp

Gerencia o armazenamento e as estatísticas da resposta temporal. As matrizes de deslocamentos, velocidades, acelerações e forças nos isoladores têm dimensão `(n_passos × n_gdl)`. O módulo fornece estatísticas automáticas de pico de resposta por grau de liberdade.

### OutputExporter.hpp / .cpp

Exporta os resultados em formato texto separado por vírgulas, compatível com CSV. Cada arquivo tem uma linha de cabeçalho seguida de uma linha por instante de tempo. Os arquivos gerados em `OutputStructures/` são:

| Arquivo | Colunas |
|---|---|
| `displacements.txt` | `Time[s], GDL_0[m], GDL_1[m], ...` |
| `velocities.txt` | `Time[s], GDL_0[m/s], GDL_1[m/s], ...` |
| `accelerations.txt` | `Time[s], GDL_0[m/s2], GDL_1[m/s2], ...` |
| `isolator_forces.txt` | `Time[s], Isolator_0[kN], Isolator_1[kN], ...` |
| `node_displacements.txt` | `Time[s], N1_Ux[m], N1_Uy[m], N1_Rz[rad], ...` |
| `dof_map.txt` | `NodeId, GDL_Ux, GDL_Uy, GDL_Rz` |
| `stiffness_diagnostics.txt` | `key, value` (acoplamentos de rigidez) |

---

## Compilação

O projeto usa CMake 3.20 ou superior. A dependência externa Eigen 3.4 é baixada automaticamente pelo mecanismo `FetchContent` durante a configuração do build, sem necessidade de instalação manual.

```powershell
cd "c:\Users\luan-\Desktop\Solver\StructRun-master"
cmake -B build
cmake --build build --config Release
```

Após a compilação, dois executáveis estarão disponíveis em `build\Release\`:

- `StructRun.exe` — solver estático
- `StructRunDynamic.exe` — solver dinâmico com isoladores

---

## Execução

### Solver estático

O solver estático é interativo e solicita os nomes dos arquivos via terminal:

```powershell
.\build\Release\StructRun.exe
```

Ao executar, o programa pede o nome do arquivo de entrada localizado em `InputStructures/` e cria automaticamente os arquivos de saída em `OutputStructures/`.

### Solver dinâmico

O solver dinâmico recebe os argumentos diretamente via linha de comando:

```powershell
.\build\Release\StructRunDynamic.exe <arquivo_estrutura> <arquivo_acelerograma> [diretorio_saida] [--dir x|y|xy]
```

Exemplo:

```powershell
.\build\Release\StructRunDynamic.exe `
    "InputStructures\portico_4x2_com_isoladores_cpp.txt" `
    "InputStructures\accel_ec8.txt" `
    "OutputStructures" `
    --dir xy
```

O terceiro argumento é opcional; se omitido, os resultados são salvos em `OutputStructures`.
O parametro `--dir` aceita `x`, `y` ou `xy` para selecionar a direcao de excitacao.

---

## Formatos de Entrada

### Arquivo de estrutura (solver dinâmico)

O arquivo de estrutura pode seguir dois formatos. O formato por seções é o principal:

```
[1] PARÂMETROS_GERAIS
[2] MATERIAIS
    1  200000.0  0.3
[3] SEÇÕES_TRANSVERSAIS
    1  0.01  8.333e-06
[4] NÓS
    1  0.0  0.0
    2  5.0  0.0
[5] BARRAS
    1  1  2  1  1
[6] APOIOS
    1  1  1  1
[7.1] ISOLADORES SÍSMICOS
    1  1  8000  800  250  BIL  0  0
[7.2] MASSAS NODAIS
    1  630
```

Os campos do isolador são: `ID  no_base  k1  k2  Fy  tipo  c_iso  carga_vertical`.

O formato alternativo com `List of nodes: ID X Y` também é reconhecido automaticamente pelo parser.

### Arquivo de acelerograma

Serie temporal com duas ou tres colunas. A primeira e o tempo em segundos, a segunda a aceleracao em X (m/s2) e a terceira, quando presente, a aceleracao em Y (m/s2). Linhas iniciadas por `#` sao tratadas como comentarios.

```
# t[s]   ax[m/s2]   ay[m/s2]
0.0000   0.000162   0.000162
0.0100  -0.002526  -0.002526
0.0200  -0.020374  -0.020374
```

---

## Pós-processamento dos Resultados

Os arquivos de saída são compatíveis com qualquer ferramenta que leia CSV. Exemplos de leitura:

**Python:**
```python
import pandas as pd

df = pd.read_csv('OutputStructures/displacements.txt')
tempos = df.iloc[:, 0].values
deslocamentos = df.iloc[:, 1:].values  # shape: (n_passos, n_gdl)
```

**MATLAB:**
```matlab
dados = readtable('OutputStructures/displacements.txt');
t = dados.Time_s_;
u = table2array(dados(:, 2:end));
```

---

## Parâmetros de Análise e Notas Técnicas

| Parâmetro | Valor padrão | Descrição |
|---|---|---|
| `gamma_newmark` | 0.5 | Coeficiente gamma de Newmark |
| `beta_newmark` | 0.25 | Coeficiente beta de Newmark (aceleração média constante) |
| `tolerance` | 1e-6 | Tolerância para convergência do resíduo de força |
| `max_iterations` | 50 | Número máximo de iterações Newton-Raphson por passo |
| `freq1` / `freq2` | 0.5 Hz / 2.0 Hz | Frequências de referência para Rayleigh |
| `damp_ratio` | 0.05 | Razão de amortecimento crítico (5%) |

O sistema de unidades adotado é SI com as seguintes convenções:

- Comprimentos em metros `[m]`
- Módulos de elasticidade em kiloPascal `[kPa]`
- Forças e cargas em kilonewton `[kN]`
- Massas em quilograma `[kg]`
- Acelerações em metros por segundo ao quadrado `[m/s²]`
- Tempo em segundos `[s]`

É responsabilidade do utilizador garantir a consistência de unidades nos arquivos de entrada. Inconsistências entre `E`, `A` e as cargas aplicadas são a causa mais comum de resultados inesperados.

---

## Dependências

- **C++17** ou superior
- **CMake 3.20** ou superior
- **Eigen 3.4** (baixado automaticamente pelo CMake via FetchContent)
- Compilador compatível: MSVC (Visual Studio), GCC ou Clang
