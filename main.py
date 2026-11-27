from crud_basico import (
    menu_estudio, menu_plataforma, menu_pessoa, 
    menu_jogo, menu_avaliacao, menu_consultas
)

def menu_principal():
    while True:
        print("\n===============================")
        print("   CATÁLOGO DE JOGOS - MENU")
        print("===============================")
        print("1. Gerenciar Estúdios")
        print("2. Gerenciar Plataformas")
        print("3. Gerenciar Pessoas")
        print("4. Gerenciar Jogos")
        print("5. Gerenciar Avaliações")
        print("6. Relatórios e Consultas JOIN")
        print("0. Sair")

        opcao = input("Escolha uma opção: ")

        if opcao == "1":
            menu_estudio()
        elif opcao == "2":
            menu_plataforma()
        elif opcao == "3":
            menu_pessoa()
        elif opcao == "4":
            menu_jogo()
        elif opcao == "5":
            menu_avaliacao()
        elif opcao == "6":
            menu_consultas()
        elif opcao == "0":
            print("Encerrando o sistema...")
            break
        else:
            print("Opção inválida!")

if __name__ == "__main__":
    menu_principal()
