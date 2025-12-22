import zipfile
import os
import re
import json
from datetime import datetime

def carregar_cache(caminho_json: str) -> dict:
    """Carrega o JSON existente para verificar o que já foi processado"""
    if os.path.exists(caminho_json):
        try:
            with open(caminho_json, 'r', encoding='utf-8') as f:
                dados = json.load(f)
                # Cria um mapa de projeto -> data de modificação do arquivo
                cache = {}
                for projeto in dados.get('projetos', []):
                    cache[projeto['nome_projeto']] = {
                        'data_modificacao': projeto.get('data_modificacao', ''),
                        'dados': projeto
                    }
                return cache
        except:
            return {}
    return {}


def obter_data_modificacao(caminho_arquivo: str) -> str:
    """Retorna a data de modificação do arquivo em formato ISO"""
    timestamp = os.path.getmtime(caminho_arquivo)
    return datetime.fromtimestamp(timestamp).isoformat()


def processar_arquivos_egp(diretorio_origem: str, caminho_saida: str = "output_projetos.json"):
    arquivos_egp = [f for f in os.listdir(diretorio_origem) if f.endswith('.egp')]
    
    # Carrega cache de projetos já processados
    cache = carregar_cache(caminho_saida)
    
    resultado = {
        "total_projetos": 0,
        "total_scripts": 0,
        "data_geracao": datetime.now().isoformat(),
        "projetos": []
    }

    print(f"Encontrados {len(arquivos_egp)} arquivos EGP na pasta.")
    print(f"Cache existente: {len(cache)} projetos já processados.")
    print("=" * 60)
    
    novos = 0
    atualizados = 0
    mantidos = 0

    for egp_file in arquivos_egp:
        caminho_completo = os.path.join(diretorio_origem, egp_file)
        data_mod_atual = obter_data_modificacao(caminho_completo)
        
        # Verifica se já foi processado e não foi modificado
        if egp_file in cache:
            data_mod_cache = cache[egp_file]['data_modificacao']
            if data_mod_atual == data_mod_cache:
                # Arquivo não modificado - usa dados do cache
                print(f"⏭️  Pulando (não modificado): {egp_file}")
                resultado["projetos"].append(cache[egp_file]['dados'])
                resultado["total_scripts"] += cache[egp_file]['dados']['total_scripts']
                mantidos += 1
                continue
            else:
                print(f"🔄 Atualizando (modificado): {egp_file}")
                atualizados += 1
        else:
            print(f"🆕 Processando (novo): {egp_file}")
            novos += 1
        
        # Processa o arquivo EGP
        projeto = {
            "nome_projeto": egp_file,
            "data_modificacao": data_mod_atual,
            "total_scripts": 0,
            "scripts": []
        }
        
        scripts_vistos = set()
        
        try:
            with zipfile.ZipFile(caminho_completo, 'r') as z:
                for file_info in z.infolist():
                    if file_info.filename.lower().endswith('.sas') or file_info.filename.lower().endswith('.sql'):
                        
                        path_parts = file_info.filename.split('/')
                        if len(path_parts) != 2:
                            continue
                        
                        code_task_id = path_parts[0]
                        if code_task_id in scripts_vistos:
                            continue
                        scripts_vistos.add(code_task_id)
                        
                        with z.open(file_info) as f:
                            try:
                                conteudo = f.read().decode('latin-1')
                                conteudo = conteudo.replace('ï»¿', '').replace('\ufeff', '')
                            except:
                                continue
                        
                        if len(conteudo.strip()) < 10:
                            continue
                        
                        projeto["scripts"].append({
                            "id": code_task_id,
                            "conteudo": conteudo.strip()
                        })
                        
        except zipfile.BadZipFile:
            print(f"   ❌ ERRO: Arquivo {egp_file} corrompido.")
            continue
        
        projeto["total_scripts"] = len(projeto["scripts"])
        
        if projeto["total_scripts"] > 0:
            resultado["projetos"].append(projeto)
            resultado["total_scripts"] += projeto["total_scripts"]
            print(f"   ✅ {projeto['total_scripts']} scripts extraídos")
    
    resultado["total_projetos"] = len(resultado["projetos"])
    
    print("\n" + "=" * 60)
    print(f"📊 Resumo:")
    print(f"   🆕 Novos: {novos}")
    print(f"   🔄 Atualizados: {atualizados}")
    print(f"   ⏭️  Mantidos do cache: {mantidos}")
    print(f"   📁 Total de projetos: {resultado['total_projetos']}")
    print(f"   📄 Total de scripts: {resultado['total_scripts']}")
    
    return resultado


def salvar_json(dados: dict, caminho_saida: str):
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    print(f"\n💾 JSON salvo em: {caminho_saida}")


if __name__ == "__main__":
    DIRETORIO_EGP = "./ArquivosSAS"
    ARQUIVO_SAIDA = "output_projetos.json"
    
    dados = processar_arquivos_egp(DIRETORIO_EGP, ARQUIVO_SAIDA)
    salvar_json(dados, ARQUIVO_SAIDA)
