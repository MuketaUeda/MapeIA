import json
import csv
import os
import time
from dotenv import load_dotenv
from openai import OpenAI

# Carrega variáveis do arquivo .env
load_dotenv()

# ============================================================
# CONFIGURAÇÃO
# ============================================================
API_KEY = os.getenv("OPENAI_API_KEY")
MODELO = "gpt-4o-mini"
ARQUIVO_JSON = "output_projetos.json"
ARQUIVO_CSV = "mapeamento_projetos.csv"
BATCH_SIZE = 5  # Quantidade de scripts por chamada à API

# ============================================================
# CLIENTE DA API
# ============================================================
client = OpenAI(api_key=API_KEY)

# ============================================================
# PROMPT PARA A IA (BATCH)
# ============================================================
PROMPT_SISTEMA = """Você é um especialista em SAS e SQL. 
Você receberá MÚLTIPLOS scripts SAS/SQL para analisar de uma vez.

Para CADA script, extraia as seguintes informações e retorne um JSON com array de resultados:

{
  "resultados": [
    {
      "script_id": "ID_DO_SCRIPT",
      "tabelas_criadas": ["lista de tabelas criadas com CREATE TABLE - incluir schema ex: WORK.TABELA"],
      "tabelas_utilizadas": ["lista de tabelas lidas com FROM/JOIN - incluir schema"],
      "origem_variaveis": {
        "NOME_COLUNA_DESTINO": "TABELA_ORIGEM.COLUNA_ORIGEM ou 'Calculado via CASE/função'"
      },
      "resumo": "descrição curta do que o script faz (máximo 100 palavras)",
      "tipo_operacao": "ETL | Relatório | Limpeza | Agregação | Outro",
      "complexidade": "Baixa | Média | Alta"
    }
  ]
}

Regras importantes:
- Analise CADA script separadamente e retorne um objeto para cada um no array "resultados"
- O campo "script_id" deve corresponder EXATAMENTE ao ID fornecido para cada script
- Para tabelas_criadas e tabelas_utilizadas, SEMPRE inclua o schema (ex: WORK.TABELA, CRM02.TABELA)
- Substitua variáveis SAS como &MES. ou &VARIAVEL. por [VARIAVEL] no nome da tabela
- Para origem_variaveis, mapeie cada coluna do SELECT final para sua origem real
- Se a coluna é calculada (CASE, funções matemáticas, concatenação), indique "Calculado via [método]"
- Se a coluna vem de um alias (t1, t2), identifique a tabela real
- Retorne APENAS o JSON válido, sem explicações ou markdown"""


def analisar_batch(scripts_batch: list, tentativas: int = 3) -> list:
    """Envia um batch de scripts para a IA e retorna as análises"""
    
    # Monta o prompt com todos os scripts do batch
    prompt_usuario = "Analise os seguintes scripts SAS/SQL:\n\n"
    for script in scripts_batch:
        prompt_usuario += f"=== SCRIPT ID: {script['id']} ===\n"
        prompt_usuario += f"{script['conteudo']}\n\n"
    
    for tentativa in range(tentativas):
        try:
            response = client.chat.completions.create(
                model=MODELO,
                messages=[
                    {"role": "system", "content": PROMPT_SISTEMA},
                    {"role": "user", "content": prompt_usuario}
                ],
                temperature=0.1,
                max_tokens=4000  # Maior para batches
            )
            resultado = response.choices[0].message.content
            
            # Remove possíveis marcadores de código markdown
            resultado = resultado.strip()
            if resultado.startswith("```json"):
                resultado = resultado[7:]
            if resultado.startswith("```"):
                resultado = resultado[3:]
            if resultado.endswith("```"):
                resultado = resultado[:-3]
            resultado = resultado.strip()
            
            parsed = json.loads(resultado)
            
            # Retorna a lista de resultados
            if "resultados" in parsed:
                return parsed["resultados"]
            elif isinstance(parsed, list):
                return parsed
            else:
                return [parsed]
            
        except json.JSONDecodeError as e:
            print(f"      ⚠️ Erro ao parsear JSON (tentativa {tentativa + 1}): {e}")
            if tentativa == tentativas - 1:
                # Retorna erro para cada script do batch
                return [
                    {
                        "script_id": s['id'],
                        "tabelas_criadas": ["ERRO_PARSE"],
                        "tabelas_utilizadas": ["ERRO_PARSE"],
                        "origem_variaveis": {"erro": "Falha ao parsear resposta"},
                        "resumo": "Erro ao processar resposta da IA",
                        "tipo_operacao": "Erro",
                        "complexidade": "Erro"
                    }
                    for s in scripts_batch
                ]
        except Exception as e:
            print(f"      ⚠️ Erro na API (tentativa {tentativa + 1}): {e}")
            if tentativa < tentativas - 1:
                time.sleep(2)
            else:
                return [
                    {
                        "script_id": s['id'],
                        "tabelas_criadas": ["ERRO_API"],
                        "tabelas_utilizadas": ["ERRO_API"],
                        "origem_variaveis": {"erro": str(e)},
                        "resumo": f"Erro na API: {str(e)}",
                        "tipo_operacao": "Erro",
                        "complexidade": "Erro"
                    }
                    for s in scripts_batch
                ]


def calcular_dependencias(resultados: list) -> list:
    """Cruza tabelas criadas x utilizadas para achar dependências entre scripts"""
    
    # Mapa: tabela (normalizada) → script que criou
    criadores = {}
    for r in resultados:
        for tabela in r.get('Tabelas Saida', []):
            tabela_norm = tabela.upper().replace('[VARIAVEL]', '%')
            criadores[tabela_norm] = {
                'Script ID': r['Script ID'],
                'Projeto': r['Projeto']
            }
    
    # Para cada script, verifica se usa tabela criada por outro
    for r in resultados:
        r['Depende de Scripts'] = []
        r['Depende de Projetos'] = []
        
        for tabela in r.get('Tabelas Entrada', []):
            tabela_norm = tabela.upper().replace('[VARIAVEL]', '%')
            
            for tabela_criada, info in criadores.items():
                if tabela_norm == tabela_criada or \
                   (('%' in tabela_criada or '%' in tabela_norm) and 
                    tabela_norm.split('.')[0] == tabela_criada.split('.')[0] and
                    tabela_norm.split('.')[-1].replace('%', '') in tabela_criada.split('.')[-1].replace('%', '')):
                    
                    script_origem = info['Script ID']
                    projeto_origem = info['Projeto']
                    
                    if script_origem != r['Script ID']:
                        if script_origem not in r['Depende de Scripts']:
                            r['Depende de Scripts'].append(script_origem)
                        if projeto_origem not in r['Depende de Projetos'] and projeto_origem != r['Projeto']:
                            r['Depende de Projetos'].append(projeto_origem)
    
    # Calcula quem alimenta quem (inverso de depende_de)
    for r in resultados:
        r['Alimenta Scripts'] = []
        r['Alimenta Projetos'] = []
    
    for r in resultados:
        for dep_script in r['Depende de Scripts']:
            for r2 in resultados:
                if r2['Script ID'] == dep_script:
                    if r['Script ID'] not in r2['Alimenta Scripts']:
                        r2['Alimenta Scripts'].append(r['Script ID'])
                    if r['Projeto'] not in r2['Alimenta Projetos'] and r['Projeto'] != r2['Projeto']:
                        r2['Alimenta Projetos'].append(r['Projeto'])
    
    return resultados


def gerar_nome_script(numero: int, tabelas_saida: list, projeto: str) -> str:
    """Gera um nome amigável para o script baseado no número e tabela de saída"""
    # Pega a primeira tabela de saída, se existir
    if tabelas_saida and len(tabelas_saida) > 0 and tabelas_saida[0] not in ['ERRO_PARSE', 'ERRO_API']:
        tabela = tabelas_saida[0]
        # Remove o schema WORK. se existir para ficar mais curto
        if '.' in tabela:
            tabela = tabela.split('.')[-1]
        # Remove caracteres especiais e limita tamanho
        tabela = tabela.replace('[VARIAVEL]', '').replace('&', '').strip('_')
        if len(tabela) > 40:
            tabela = tabela[:40]
        return f"{numero:02d}_{tabela}"
    else:
        return f"{numero:02d}_Script"


def processar_projetos(arquivo_json: str, arquivo_csv: str):
    """Processa todos os projetos em batches e salva em CSV"""
    
    # Lê o JSON
    print(f"📂 Lendo {arquivo_json}...")
    with open(arquivo_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    
    print(f"📊 Encontrados {dados['total_projetos']} projetos com {dados['total_scripts']} scripts")
    print(f"🤖 Usando modelo: {MODELO}")
    print(f"📦 Tamanho do batch: {BATCH_SIZE} scripts por chamada")
    print("=" * 60)
    
    # Coleta todos os scripts com metadados do projeto
    todos_scripts = []
    contador_por_projeto = {}  # Contador para numerar scripts por projeto
    
    for projeto in dados['projetos']:
        nome_projeto = projeto['nome_projeto']
        if nome_projeto not in contador_por_projeto:
            contador_por_projeto[nome_projeto] = 0
        
        for script in projeto['scripts']:
            contador_por_projeto[nome_projeto] += 1
            todos_scripts.append({
                'projeto': nome_projeto,
                'id': script['id'],
                'numero': contador_por_projeto[nome_projeto],
                'conteudo': script['conteudo']
            })
    
    resultados = []
    total_scripts = len(todos_scripts)
    total_batches = (total_scripts + BATCH_SIZE - 1) // BATCH_SIZE
    
    print(f"📋 Total: {total_scripts} scripts em {total_batches} batches")
    print("=" * 60)
    
    # Processa em batches
    for i in range(0, total_scripts, BATCH_SIZE):
        batch_num = (i // BATCH_SIZE) + 1
        batch = todos_scripts[i:i + BATCH_SIZE]
        
        print(f"\n🔄 Batch {batch_num}/{total_batches} ({len(batch)} scripts)")
        for s in batch:
            print(f"   - {s['id'][:30]}... ({s['projeto'][:25]}...)")
        
        # Chama a IA para o batch
        analises = analisar_batch(batch)
        
        # Mapeia as análises aos scripts originais
        analise_map = {a.get('script_id', ''): a for a in analises}
        
        for script in batch:
            script_id_original = script['id']
            analise = analise_map.get(script_id_original, {})
            
            # Gera nome amigável para o script
            tabelas_saida = analise.get('tabelas_criadas', [])
            nome_script = gerar_nome_script(script['numero'], tabelas_saida, script['projeto'])
            
            resultado = {
                'Projeto': script['projeto'],
                'Script ID': nome_script,
                'Script ID Original': script_id_original,  # Mantém o ID original para referência
                'Tabelas Saida': tabelas_saida,
                'Tabelas Entrada': analise.get('tabelas_utilizadas', []),
                'Origem Variaveis': analise.get('origem_variaveis', {}),
                'Resumo': analise.get('resumo', ''),
                'Tipo Operacao': analise.get('tipo_operacao', ''),
                'Complexidade': analise.get('complexidade', '')
            }
            resultados.append(resultado)
            
            print(f"   ✅ {nome_script}: {analise.get('resumo', 'N/A')[:40]}...")
        
        # Pequena pausa entre batches para não sobrecarregar a API
        if i + BATCH_SIZE < total_scripts:
            time.sleep(1)
    
    # Calcula dependências entre scripts
    print("\n" + "=" * 60)
    print("🔗 Calculando dependências entre scripts...")
    resultados = calcular_dependencias(resultados)
    
    total_deps = sum(len(r['Depende de Scripts']) for r in resultados)
    print(f"   Encontradas {total_deps} dependências entre scripts")
    
    # Salva no CSV
    print(f"\n💾 Salvando em {arquivo_csv}...")
    
    campos_csv = [
        'Projeto', 
        'Script ID', 
        'Tabelas Saida', 
        'Tabelas Entrada',
        'Depende de Scripts',
        'Depende de Projetos',
        'Alimenta Scripts',
        'Alimenta Projetos',
        'Origem Variaveis',
        'Resumo', 
        'Tipo Operacao', 
        'Complexidade'
    ]
    
    with open(arquivo_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=campos_csv, delimiter=';')
        writer.writeheader()
        
        for r in resultados:
            writer.writerow({
                'Projeto': r['Projeto'],
                'Script ID': r['Script ID'],
                'Tabelas Saida': ', '.join(r['Tabelas Saida']),
                'Tabelas Entrada': ', '.join(r['Tabelas Entrada']),
                'Depende de Scripts': ', '.join(r['Depende de Scripts']),
                'Depende de Projetos': ', '.join(r['Depende de Projetos']),
                'Alimenta Scripts': ', '.join(r['Alimenta Scripts']),
                'Alimenta Projetos': ', '.join(r['Alimenta Projetos']),
                'Origem Variaveis': json.dumps(r['Origem Variaveis'], ensure_ascii=False),
                'Resumo': r['Resumo'],
                'Tipo Operacao': r['Tipo Operacao'],
                'Complexidade': r['Complexidade']
            })
    
    print(f"\n🎉 Concluído!")
    print(f"   📄 CSV salvo em: {arquivo_csv}")
    print(f"   📊 Total de scripts analisados: {len(resultados)}")
    print(f"   🔗 Total de dependências mapeadas: {total_deps}")
    print(f"   📦 Batches processados: {total_batches}")
    
    return resultados


if __name__ == "__main__":
    if not API_KEY:
        print("❌ ERRO: API key não encontrada!")
        print("   Crie um arquivo .env na pasta do projeto com:")
        print("   OPENAI_API_KEY=sk-sua-chave-aqui")
        print("")
        print("   Você pode obter uma key em: https://platform.openai.com/api-keys")
    else:
        processar_projetos(ARQUIVO_JSON, ARQUIVO_CSV)
