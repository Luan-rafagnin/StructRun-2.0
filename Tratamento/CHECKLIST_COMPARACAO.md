# ✅ CHECKLIST - Comparador de Estruturas

## Antes de Começar

### 📋 Pré-requisitos
- [ ] Python 3.7+ instalado
- [ ] Bibliotecas instaladas (ou use os arquivos .bat que instalam automaticamente)
  - pandas
  - numpy
  - matplotlib

### 📁 Arquivos Necessários
Para cada estrutura que você quer comparar, você precisa de:

- [ ] `displacements.txt` - Deslocamentos ao longo do tempo
- [ ] `velocities.txt` - Velocidades ao longo do tempo
- [ ] `accelerations.txt` - Acelerações ao longo do tempo
- [ ] `dof_map.txt` - Mapeamento de nós para GDLs (pode estar em apenas uma pasta)

---

## Método 1: Comparação Rápida

### 📝 Checklist

- [ ] **Passo 1:** Copiar outputs para as pastas padrão
  - [ ] Outputs da estrutura base → `sem_isoladores/`
  - [ ] Outputs da estrutura comparação → `com_isoladores/`

- [ ] **Passo 2:** Verificar arquivos
  - [ ] `sem_isoladores/displacements.txt` existe
  - [ ] `sem_isoladores/velocities.txt` existe
  - [ ] `sem_isoladores/accelerations.txt` existe
  - [ ] `sem_isoladores/dof_map.txt` existe
  - [ ] `com_isoladores/displacements.txt` existe
  - [ ] `com_isoladores/velocities.txt` existe
  - [ ] `com_isoladores/accelerations.txt` existe
  - [ ] `com_isoladores/dof_map.txt` existe (ou está na pasta baseline)

- [ ] **Passo 3:** Executar comparação
  - [ ] Clicar duas vezes em `quick_compare.bat`
  - [ ] Aguardar processamento (pode levar alguns minutos)

- [ ] **Passo 4:** Verificar resultados
  - [ ] Pasta `outputs/comparacao/` foi criada
  - [ ] Gráficos de comparação foram gerados
  - [ ] Subpastas `nodes/`, `reduction/`, `envelope/` existem
  - [ ] Arquivo `comparison_summary.txt` foi criado

✅ **Pronto!** Comparação concluída.

---

## Método 2: Comparação Personalizada

### 📝 Checklist

- [ ] **Passo 1:** Preparar diretórios
  - [ ] Pasta com outputs da estrutura baseline está pronta
  - [ ] Pasta com outputs da estrutura de comparação está pronta
  - [ ] Decidir onde salvar os resultados

- [ ] **Passo 2:** Abrir interface gráfica
  - [ ] Executar `launch_comparison.bat`
  - [ ] Interface gráfica abriu

- [ ] **Passo 3:** Selecionar diretórios
  - [ ] Clicar em "Procurar..." para BASELINE
  - [ ] Selecionar pasta da estrutura de referência
  - [ ] (Opcional) Alterar rótulo do baseline
  - [ ] Clicar em "Procurar..." para COMPARAÇÃO
  - [ ] Selecionar pasta da estrutura a comparar
  - [ ] (Opcional) Alterar rótulo da comparação
  - [ ] Clicar em "Procurar..." para SAÍDA
  - [ ] Selecionar ou criar pasta de destino

- [ ] **Passo 4:** Iniciar comparação
  - [ ] Clicar em "INICIAR COMPARAÇÃO"
  - [ ] Aguardar mensagem de sucesso

- [ ] **Passo 5:** Verificar resultados
  - [ ] Abrir pasta de saída
  - [ ] Verificar gráficos gerados

✅ **Pronto!** Comparação concluída.

---

## Validação dos Resultados

### 📊 Arquivos que DEVEM existir após comparação

#### Raiz da pasta de saída:
- [ ] `comparison_displacements.png`
- [ ] `comparison_velocities.png`
- [ ] `comparison_accelerations.png`
- [ ] `comparison_summary.txt`

#### Subpasta `nodes/`:
- [ ] `node_1_displacements.png`
- [ ] `node_1_velocities.png`
- [ ] `node_1_accelerations.png`
- [ ] (repetir para cada nó da estrutura)

#### Subpasta `reduction/`:
- [ ] `reduction_displacements.png`
- [ ] `reduction_velocities.png`
- [ ] `reduction_accelerations.png`

#### Subpasta `envelope/`:
- [ ] `envelope_displacements.png`
- [ ] `envelope_velocities.png`
- [ ] `envelope_accelerations.png`

---

## Interpretação dos Resultados

### ✅ O que verificar

#### 1. Resumo Estatístico (`comparison_summary.txt`)
- [ ] Abrir arquivo de texto
- [ ] Verificar valores máximos de cada nó
- [ ] Anotar reduções percentuais mais significativas
- [ ] Identificar nós críticos

#### 2. Gráficos de Redução (`reduction/`)
- [ ] Abrir gráficos de redução
- [ ] Identificar barras verdes (reduções)
- [ ] Identificar barras vermelhas (aumentos)
- [ ] Calcular redução média

**Interpretação:**
- Verde e positivo = Melhoria ✅
- Vermelho e negativo = Piora ⚠️

#### 3. Gráficos de Envelope (`envelope/`)
- [ ] Abrir gráficos de envelope
- [ ] Comparar alturas das barras
- [ ] Identificar nós com maiores diferenças

**Interpretação:**
- Barra comparação < barra baseline = Melhoria ✅
- Barra comparação > barra baseline = Piora ⚠️

#### 4. Gráficos Temporais (raiz)
- [ ] Abrir gráficos temporais
- [ ] Verificar se curvas estão claras
- [ ] Observar picos e diferenças

#### 5. Análise Nó por Nó (`nodes/`)
- [ ] Escolher nó crítico (geralmente topo da estrutura)
- [ ] Abrir gráficos desse nó
- [ ] Verificar cada componente (Ux, Uy, Rz)

---

## Troubleshooting Checklist

### ❌ Erro: "Python não foi encontrado"
- [ ] Verificar se Python está instalado: `python --version`
- [ ] Instalar Python de https://www.python.org/
- [ ] Reiniciar terminal/CMD

### ❌ Erro: "Falha ao instalar dependências"
- [ ] Verificar conexão com internet
- [ ] Executar manualmente: `pip install pandas numpy matplotlib`
- [ ] Verificar permissões de administrador

### ❌ Erro: "Nenhum arquivo foi carregado"
- [ ] Verificar se arquivos .txt existem nas pastas
- [ ] Verificar nomes dos arquivos (case-sensitive em alguns sistemas)
- [ ] Verificar permissões de leitura dos arquivos

### ❌ Erro: "DOF map não disponível"
- [ ] Verificar se `dof_map.txt` existe
- [ ] Copiar de outra pasta se necessário
- [ ] Verificar formato do arquivo (deve ser CSV)

### ❌ Gráficos aparecem vazios
- [ ] Abrir arquivo CSV em editor de texto
- [ ] Verificar se tem coluna `Time[s]`
- [ ] Verificar se tem colunas `GDL_X` ou `NX_Ux`
- [ ] Verificar se há dados (não apenas cabeçalho)

### ❌ Alguns gráficos não foram gerados
- [ ] Verificar mensagens de erro no terminal
- [ ] Verificar se todos os arquivos necessários existem
- [ ] Verificar se arquivos baseline e comparação são compatíveis

---

## Checklist Final

### 🎯 Antes de Analisar Resultados

- [ ] Todos os gráficos foram gerados
- [ ] Não há mensagens de erro no terminal
- [ ] Arquivo de resumo foi criado
- [ ] Gráficos abrem corretamente (não corrompidos)

### 📊 Durante Análise

- [ ] Identificar nós críticos
- [ ] Calcular reduções médias
- [ ] Documentar observações importantes
- [ ] Tirar screenshots se necessário

### 📝 Relatório

- [ ] Resumir principais conclusões
- [ ] Incluir gráficos mais relevantes
- [ ] Destacar reduções significativas
- [ ] Mencionar trade-offs (ex: aumento de deslocamentos)

---

## Dicas de Boas Práticas

### ✨ Organização

- [ ] Criar pasta para cada comparação com nome descritivo
- [ ] Incluir data no nome da pasta (ex: `2026-03-05_comparacao_inicial`)
- [ ] Manter backup dos outputs originais
- [ ] Documentar configurações usadas

### ✨ Validação

- [ ] Comparar com resultados esperados
- [ ] Verificar ordem de grandeza dos valores
- [ ] Confirmar que valores fazem sentido fisicamente
- [ ] Comparar com literatura/normas

### ✨ Documentação

- [ ] Anotar rótulos usados
- [ ] Documentar fontes dos dados
- [ ] Registrar data da análise
- [ ] Manter log de comparações realizadas

---

## Checklist de Entrega

### 📦 Ao Entregar Resultados

- [ ] Pasta de outputs organizada
- [ ] Gráficos em alta resolução
- [ ] Resumo estatístico incluído
- [ ] Interpretação documentada
- [ ] Conclusões claras
- [ ] Recomendações (se aplicável)

---

**StructRun 3.0** - Sistema de Análise Estrutural  
Checklist de Comparação de Estruturas
