# 🗺️ MapeIA - Mapeamento Inteligente de Projetos SAS

> **Ferramenta para extração e análise automatizada de código SAS/SQL usando Inteligência Artificial**

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 📋 O que é?

O **MapeIA** é uma solução que automatiza o mapeamento de projetos SAS Enterprise Guide (`.egp`), extraindo código SQL e gerando documentação inteligente através de IA.

### ✨ Funcionalidades

- 📦 **Extração automática** de scripts SAS/SQL de arquivos `.egp`
- 🤖 **Análise com IA** para identificar tabelas, dependências e resumos
- 🔗 **Mapeamento de dependências** entre scripts e projetos
- 📊 **Exportação para CSV** formatado para Excel
- 🚀 **Processamento em batch** para otimizar chamadas à API
- 💾 **Cache inteligente** para não reprocessar arquivos já extraídos

---

## 🏗️ Arquitetura

```
┌─────────────────┐     ┌─────────────────┐      ┌─────────────────┐
│  📁 Arquivos    │     │  📄 JSON       │      │  📊 CSV         │
│  .egp (SAS)     │────▶│  Intermediário │────▶ │  Mapeamento     │
│                 │     │                 │      │                 │
└─────────────────┘     └─────────────────┘      └─────────────────┘
        │                       │                       │
   extraisas.py           output_projetos.json     mapeia.py
   (Extração)                                    (Análise IA)
```

---

## 📁 Estrutura do Projeto

```
📁 MapeIA/
├── 📄 main.py               # Menu/entrada principal (extrair e mapear)
├── 📄 extraisas.py           # Script de extração de arquivos EGP
├── 📄 mapeia.py              # Script de análise com IA
├── 📄 output_projetos.json   # JSON intermediário (gerado)
├── 📄 mapeamento_projetos.csv # CSV final (gerado)
├── 📄 requirements.txt       # Dependências Python
├── 📄 .env                   # API Key (criar manualmente)
├── 📄 README.md              # Este arquivo
└── 📁 ArquivosSAS/           # Pasta com arquivos .egp
    ├── Projeto1.egp
    ├── Projeto2.egp
    └── ...
```

---

## 🚀 Como Usar

### 1. Configuração Inicial

```bash
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente (Windows)
.\venv\Scripts\Activate

# Instalar dependências
pip install -r requirements.txt
```

### 2. Configurar API Key

Crie um arquivo `.env` na raiz do projeto:

```env
OPENAI_API_KEY=sk-sua-chave-aqui
```

> 🔑 Obtenha sua API key em: https://platform.openai.com/api-keys

### 3. Adicionar Arquivos EGP

Coloque seus arquivos `.egp` na pasta `ArquivosSAS/`

### 4. Executar (recomendado): via `main.py`

```bash
python main.py
```

Você verá um menu:

- `1` - Extrair dependências de projetos SAS (gera/atualiza `output_projetos.json`)
- `2` - Mapa de dependências de projetos SAS (gera `mapeamento_projetos.csv` a partir do JSON)
- `3` - Sair

> Dica: normalmente a ordem é `1` (extrair) e depois `2` (mapear).

### 5. (Opcional) Executar scripts separadamente

Se preferir rodar cada etapa direto:

```bash
python extraisas.py
```

**Output:** `output_projetos.json`

```bash
python mapeia.py
```

**Output:** `mapeamento_projetos.csv`

---

## 📊 Estrutura do CSV de Saída

| Coluna | Descrição |
|--------|-----------|
| `Projeto` | Nome do arquivo .egp de origem |
| `Script ID` | Identificador amigável (ex: `01_BASE_CLIENTES`) |
| `Tabelas Saida` | Tabelas criadas pelo script (CREATE TABLE) |
| `Tabelas Entrada` | Tabelas utilizadas (FROM/JOIN) |
| `Depende de Scripts` | Scripts que precisam rodar antes |
| `Depende de Projetos` | Projetos externos que são dependência |
| `Alimenta Scripts` | Scripts que dependem deste |
| `Alimenta Projetos` | Projetos que usam dados deste |
| `Origem Variaveis` | Mapeamento coluna → origem (JSON) |
| `Resumo` | Descrição do que o script faz |
| `Tipo Operacao` | ETL, Relatório, Limpeza, Agregação |
| `Complexidade` | Baixa, Média, Alta |

---

## 🔧 Configurações

### extraisas.py

```python
DIRETORIO_EGP = "./ArquivosSAS"  # Pasta com arquivos .egp
ARQUIVO_SAIDA = "output_projetos.json"  # JSON de saída
```

### mapeia.py

```python
MODELO = "gpt-4o-mini"  # Modelo da OpenAI
BATCH_SIZE = 5  # Scripts por chamada à API
ARQUIVO_JSON = "output_projetos.json"  # Input
ARQUIVO_CSV = "mapeamento_projetos.csv"  # Output
```

---

## 💡 Funcionalidades Avançadas

### Cache Inteligente (extraisas.py)

O script de extração verifica se um arquivo já foi processado:

- ✅ **Arquivo novo** → Processa
- ✅ **Arquivo modificado** → Reprocessa
- ⏭️ **Arquivo não modificado** → Usa cache

```
🆕 Processando (novo): Projeto_A.egp
⏭️  Pulando (não modificado): Projeto_B.egp
🔄 Atualizando (modificado): Projeto_C.egp
```

## 📈 Estimativa de Custos (OpenAI)

| Projetos | Scripts (est.) | Modelo | Custo Estimado |
|----------|----------------|--------|----------------|
| 10 | ~30 | gpt-4o-mini | ~$0.05 |
| 50 | ~150 | gpt-4o-mini | ~$0.25 |
| 200 | ~600 | gpt-4o-mini | ~$1.00 |

> 💡 Use `gpt-4o` para maior qualidade (custo ~10x maior)

---

## 📝 Exemplo de Uso Completo

```bash
# 1. Ativar ambiente
.\venv\Scripts\Activate

# 2. Extrair scripts dos EGP
python extraisas.py
# Output: Encontrados 200 projetos EGP. 847 scripts extraídos.

# 3. Analisar com IA
python mapeia.py
# Output: 
# 📊 Encontrados 200 projetos com 847 scripts
# 🤖 Usando modelo: gpt-4o-mini
# 📦 Tamanho do batch: 5 scripts por chamada
# ...
# 🎉 Concluído!
#    📄 CSV salvo em: mapeamento_projetos.csv
#    📊 Total de scripts analisados: 847
#    🔗 Total de dependências mapeadas: 234
```

---

## 📄 Licença

MIT License - Use como quiser! 🚀

---
