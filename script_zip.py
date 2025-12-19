import zipfile
import os
import re
import json

def processar_arquivos_egp(diretorio_origem):
    arquivos_egp = [f for f in os.listdir(diretorio_origem) if f.endswith('.egp')]
    
    resultado = {
        "total_projetos": 0,
        "total_scripts": 0,
        "projetos": []
    }

    print(f"Encontrados {len(arquivos_egp)} projetos EGP. Iniciando mineração...")

    for egp_file in arquivos_egp:
        caminho_completo = os.path.join(diretorio_origem, egp_file)
        print(f"--> Abrindo: {egp_file}")
        
        projeto = {
            "nome_projeto": egp_file,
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
            print(f"ERRO: Arquivo {egp_file} corrompido.")
            continue
        
        projeto["total_scripts"] = len(projeto["scripts"])
        
        if projeto["total_scripts"] > 0:
            resultado["projetos"].append(projeto)
            resultado["total_scripts"] += projeto["total_scripts"]
    
    resultado["total_projetos"] = len(resultado["projetos"])
    
    print(f"\nMineração concluída!")
    print(f"Total: {resultado['total_projetos']} projetos, {resultado['total_scripts']} scripts")
    
    return resultado


def salvar_json(dados, caminho_saida):
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    print(f"JSON salvo em: {caminho_saida}")


if __name__ == "__main__":
    dados = processar_arquivos_egp("./ArquivosSAS")
    salvar_json(dados, "output_projetos.json")
