# GUIA RÁPIDO - Comparador de Estruturas

## 🚀 Início Rápido (30 segundos)

### Opção 1: Comparação Rápida (Pastas Padrão)

1. Coloque os outputs em:
   - `sem_isoladores/` → estrutura de referência
   - `com_isoladores/` → estrutura com isoladores

2. Execute: `quick_compare.bat`

3. Veja os resultados em: `outputs/comparacao/`

✅ **Pronto!**

---

### Opção 2: Comparação Personalizada

1. Execute: `launch_comparison.bat`

2. Na janela que abrir:
   - Selecione pasta BASELINE (referência)
   - Selecione pasta COMPARAÇÃO 
   - Selecione pasta de SAÍDA
   - Clique em "INICIAR COMPARAÇÃO"

3. Aguarde o processamento

✅ **Pronto!**

---

## 📊 O Que Você Vai Obter

### 1. Gráficos Comparativos Lado a Lado
- Deslocamentos ao longo do tempo
- Velocidades ao longo do tempo
- Acelerações ao longo do tempo

### 2. Análise Nó por Nó (pasta `nodes/`)
- Gráficos detalhados para cada nó
- Componentes Ux, Uy, Rz separados

### 3. Redução Percentual (pasta `reduction/`)
- **Barras verdes** = redução (bom!)
- **Barras vermelhas** = aumento (ruim!)
- Valores em % para cada nó

### 4. Envelope de Máximos (pasta `envelope/`)
- Comparação dos valores máximos
- Barras lado a lado

### 5. Resumo Estatístico
- Arquivo de texto: `comparison_summary.txt`
- Tabela completa com todos os valores

---

## 🎯 Exemplo Prático

```
Antes:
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

Depois de executar quick_compare.bat:
  Tratamento/
  └── outputs/
      └── comparacao/
          ├── comparison_displacements.png
          ├── comparison_velocities.png
          ├── comparison_accelerations.png
          ├── comparison_summary.txt
          ├── nodes/
          │   ├── node_1_displacements.png
          │   ├── node_1_velocities.png
          │   └── ...
          ├── reduction/
          │   ├── reduction_displacements.png
          │   └── ...
          └── envelope/
              ├── envelope_displacements.png
              └── ...
```

---

## 📝 Arquivos Necessários

Cada pasta deve ter:

✅ `displacements.txt` - Deslocamentos
✅ `velocities.txt` - Velocidades
✅ `accelerations.txt` - Acelerações
✅ `dof_map.txt` - Mapeamento de nós (pode estar em apenas uma pasta)

---

## 🔍 Como Interpretar os Resultados

### Redução Percentual

```
+65% = Isoladores REDUZIRAM acelerações em 65% ✅
-10% = Isoladores AUMENTARAM deslocamentos em 10% ⚠️
  0% = Sem mudança
```

### Gráficos de Envelope

```
Barra da comparação < Barra do baseline = Melhoria ✅
Barra da comparação > Barra do baseline = Piora ⚠️
```

---

## ⚙️ Requisitos

- ✅ Python 3.7+
- ✅ Bibliotecas: pandas, numpy, matplotlib
  - Instaladas automaticamente pelos arquivos `.bat`

---

## 🆘 Problemas Comuns

### "Python não foi encontrado"
→ Instale Python de: https://www.python.org/

### "Falha ao carregar os dados"
→ Verifique se os arquivos `.txt` existem nas pastas

### "DOF map não disponível"
→ Adicione o arquivo `dof_map.txt` em pelo menos uma pasta

### Gráficos não aparecem
→ Verifique a pasta de saída especificada

---

## 💡 Dicas

1. **Use pastas descritivas**:
   - `estrutura_base/` vs `estrutura_otimizada/`
   - `caso_1/` vs `caso_2/`

2. **Organize os outputs**:
   ```
   outputs/
   ├── comp_isoladores/
   ├── comp_materiais/
   └── comp_cargas/
   ```

3. **Compare múltiplos casos**:
   - Execute o comparador várias vezes
   - Salve em pastas diferentes

---

## 📚 Mais Informações

Veja o arquivo completo: `README_COMPARACAO.md`

---

**StructRun 3.0** - Sistema de Análise Estrutural
