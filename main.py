from extraisas import processar_arquivos_egp, salvar_json
from mapeia import processar_projetos

if __name__ == "__main__":

    DIRETORIO_EGP = "./ArquivosSAS"
    ARQUIVO_JSON = "output_projetos.json"
    ARQUIVO_CSV = "mapeamento_projetos.csv"

    dados = {
    "total_projetos": 0,
    "total_scripts": 0,
    "data_geracao": None,
    "projetos": []
    }

    print("Bem vindo ao sistema de mapeamento de dependências de projetos SAS")
    print("Para começar escolha qual opção quer:")
    while True:
        print("1 - Extrair dependências de projetos SAS")
        print("2 - Mapa de dependências de projetos SAS")
        print("3 - Sair")
        opcao = input("Digite a opção desejada: ")
        if opcao == "1":
            print("Extraindo dependências de projetos SAS")
            dados = processar_arquivos_egp(DIRETORIO_EGP, ARQUIVO_JSON)
            salvar_json(dados, ARQUIVO_JSON)
        elif opcao == "2":
            print("Mapa de dependências de projetos SAS")
            processar_projetos(ARQUIVO_JSON, ARQUIVO_CSV)
        elif opcao == "3":
            print("Saindo...")
            break
        else:
            print("Opção inválida")