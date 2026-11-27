
from mysql.connector import IntegrityError, Error
from conexao import conectar


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def ler_int(mensagem):
    while True:
        try:
            return int(input(mensagem))
        except ValueError:
            print("Digite um número inteiro válido.")


def ler_float(mensagem):
    while True:
        try:
            return float(input(mensagem).replace(",", "."))
        except ValueError:
            print("Digite um número válido. Exemplo: 199.90")


def formatar_valor(valor):
    if valor is None:
        return "-"
    return str(valor)


def listar_resultados(cursor, sql, colunas, parametros=()):
    cursor.execute(sql, parametros)
    resultados = cursor.fetchall()

    if not resultados:
        print("\nNenhum registro encontrado.")
        return

    # Calcula a largura de cada coluna
    larguras = []

    for i, coluna in enumerate(colunas):
        maior_valor = max(
            len(formatar_valor(linha[i]))
            for linha in resultados
        )
        larguras.append(min(max(len(coluna), maior_valor), 35))

    print("\n" + "=" * (sum(larguras) + len(larguras) * 3 + 1))

    # Cabeçalho
    cabecalho = " | ".join(
        coluna[:larguras[i]].ljust(larguras[i])
        for i, coluna in enumerate(colunas)
    )
    print(cabecalho)

    print("-" * (sum(larguras) + len(larguras) * 3 + 1))

    # Registros
    for linha in resultados:
        valores = []

        for i, valor in enumerate(linha):
            texto = formatar_valor(valor)

            if len(texto) > larguras[i]:
                texto = texto[:larguras[i] - 3] + "..."

            valores.append(texto.ljust(larguras[i]))

        print(" | ".join(valores))

    print("=" * (sum(larguras) + len(larguras) * 3 + 1))
    print(f"Total de registros: {len(resultados)}")


def atualizar_registro(
    cursor,
    conn,
    tabela,
    coluna_id,
    id_registro,
    campo,
    novo_valor,
    nome,
    descricao_campo
):
    try:
        cursor.execute(
            f"SELECT {campo} FROM {tabela} WHERE {coluna_id} = %s",
            (id_registro,)
        )

        resultado = cursor.fetchone()

        if resultado is None:
            print(f"\n{nome} com ID {id_registro} não encontrado.")
            print("Nenhuma alteração realizada.")
            return

        valor_antigo = resultado[0]

        print(f"\n{nome} encontrado!")
        print(f"{descricao_campo} atual: {valor_antigo}")
        print(f"{descricao_campo} novo: {novo_valor}")

        if str(valor_antigo) == str(novo_valor):
            print("Nenhuma alteração necessária. O valor já é esse.")
            return

        cursor.execute(
            f"UPDATE {tabela} SET {campo} = %s WHERE {coluna_id} = %s",
            (novo_valor, id_registro)
        )

        conn.commit()

        print(f"\n{nome} atualizado com sucesso!")
        print(f"{descricao_campo}: {valor_antigo} -> {novo_valor}")

    except IntegrityError:
        conn.rollback()
        print("Não foi possível atualizar: existe uma restrição de integridade.")

    except Error as erro:
        conn.rollback()
        print(f"Erro ao atualizar registro: {erro}")


def deletar_registro(cursor, conn, tipo, id_registro):
    """
    Exclusão com verificação de dependências.
    Não apaga registros relacionados automaticamente,
    exceto os perfis específicos de uma Pessoa.
    """

    configuracoes = {
        "estudio": {
            "tabela": "Estudio",
            "coluna_id": "idEstudio",
            "coluna_nome": "nomeEstudio",
            "nome": "Estúdio",
            "dependencias": [
                (
                    "Jogos vinculados a este estúdio",
                    """
                    SELECT titulo
                    FROM Jogo
                    WHERE Estudio_idEstudio = %s
                    """
                )
            ]
        },

        "plataforma": {
            "tabela": "Plataforma",
            "coluna_id": "idPlataforma",
            "coluna_nome": "nomePlataforma",
            "nome": "Plataforma",
            "dependencias": [
                (
                    "Jogos disponíveis nesta plataforma",
                    """
                    SELECT j.titulo
                    FROM Jogo j
                    INNER JOIN Jogo_Plataforma jp
                        ON j.idJogo = jp.Jogo_idJogo
                    WHERE jp.Plataforma_idPlataforma = %s
                    """
                )
            ]
        },

        "jogo": {
            "tabela": "Jogo",
            "coluna_id": "idJogo",
            "coluna_nome": "titulo",
            "nome": "Jogo",
            "dependencias": [
                (
                    "Avaliações cadastradas para este jogo",
                    """
                    SELECT CONCAT('Avaliação ', idAvaliacao)
                    FROM Avaliacao
                    WHERE Jogo_idJogo = %s
                    """
                ),
                (
                    "Plataformas vinculadas a este jogo",
                    """
                    SELECT p.nomePlataforma
                    FROM Plataforma p
                    INNER JOIN Jogo_Plataforma jp
                        ON p.idPlataforma = jp.Plataforma_idPlataforma
                    WHERE jp.Jogo_idJogo = %s
                    """
                )
            ]
        },

        "pessoa": {
            "tabela": "Pessoa",
            "coluna_id": "idPessoa",
            "coluna_nome": "nickname",
            "nome": "Pessoa",
            "dependencias": [
                (
                    "Avaliações feitas por esta pessoa",
                    """
                    SELECT CONCAT('Avaliação ', idAvaliacao)
                    FROM Avaliacao
                    WHERE Pessoa_idPessoa = %s
                    """
                ),
                (
                    "Pessoas que possuem esta pessoa como mentor",
                    """
                    SELECT nickname
                    FROM Pessoa
                    WHERE idPessoa_Mentor = %s
                    """
                )
            ]
        },

        "avaliacao": {
            "tabela": "Avaliacao",
            "coluna_id": "idAvaliacao",
            "coluna_nome": "comentario",
            "nome": "Avaliação",
            "dependencias": []
        }
    }

    config = configuracoes[tipo]

    try:
        # Verifica se o registro existe
        cursor.execute(
            f"""
            SELECT {config['coluna_nome']}
            FROM {config['tabela']}
            WHERE {config['coluna_id']} = %s
            """,
            (id_registro,)
        )

        registro = cursor.fetchone()

        if registro is None:
            print(
                f"\n{config['nome']} com ID {id_registro} "
                "não encontrado."
            )
            print("Nenhum registro removido.")
            return

        nome_registro = registro[0]

        print(f"\nRegistro encontrado: {nome_registro}")

        # Verifica os relacionamentos
        encontrou_dependencia = False

        for descricao, consulta in config["dependencias"]:
            cursor.execute(consulta, (id_registro,))
            relacionados = cursor.fetchall()

            if relacionados:
                encontrou_dependencia = True

                print(f"\n{descricao}:")

                for relacionado in relacionados:
                    print(f"- {relacionado[0]}")

        if encontrou_dependencia:
            print(
                "\nA exclusão não pode ser realizada enquanto "
                "existirem esses relacionamentos."
            )
            print("Nenhum registro foi removido.")
            return

        confirmacao = input(
            f"\nTem certeza que deseja excluir "
            f"'{nome_registro}'? (S/N): "
        )

        if confirmacao.strip().upper() != "S":
            print("Exclusão cancelada. Nenhum registro removido.")
            return

        # Ao excluir uma Pessoa, remove primeiro seu perfil
        # específico, pois ele depende da tabela Pessoa.
        if tipo == "pessoa":
            cursor.execute(
                "DELETE FROM JogadorComum WHERE Pessoa_idPessoa = %s",
                (id_registro,)
            )

            cursor.execute(
                "DELETE FROM CriadorConteudo WHERE Pessoa_idPessoa = %s",
                (id_registro,)
            )

        cursor.execute(
            f"""
            DELETE FROM {config['tabela']}
            WHERE {config['coluna_id']} = %s
            """,
            (id_registro,)
        )

        if cursor.rowcount > 0:
            conn.commit()
            print(f"\n{config['nome']} removido com sucesso!")
        else:
            conn.rollback()
            print("Nenhum registro foi removido.")

    except IntegrityError:
        conn.rollback()
        print("\nNão foi possível excluir o registro.")
        print("Existem relacionamentos que impedem a exclusão.")
        print("Nenhum dado foi removido.")

    except Error as erro:
        conn.rollback()
        print(f"\nErro ao excluir registro: {erro}")


def tratar_erro(conn, erro):
    conn.rollback()

    if isinstance(erro, IntegrityError):
        print("\nOperação não permitida.")
        print("Verifique as chaves estrangeiras e restrições do banco.")

    else:
        print(f"\nOcorreu um erro no banco de dados: {erro}")


# ============================================================
# ESTÚDIO
# ============================================================

def menu_estudio():
    while True:
        print("\n--- GERENCIAR ESTÚDIOS ---")
        print(
            "1. Cadastrar | 2. Listar Todos | 3. Buscar por nome | "
            "4. Atualizar nome | 5. Deletar | 0. Voltar"
        )

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                nome = input("Nome do Estúdio: ")
                pais = input("País de Origem: ")
                funcs = ler_int("Quantidade de Funcionários: ")

                cursor.execute(
                    """
                    INSERT INTO Estudio
                    (nomeEstudio, paisOrigem, qntFuncionarios)
                    VALUES (%s, %s, %s)
                    """,
                    (nome, pais, funcs)
                )

                conn.commit()
                print("Estúdio cadastrado com sucesso!")

            elif op == "2":
                listar_resultados(
                    cursor,
                    """
                    SELECT idEstudio, nomeEstudio,
                           paisOrigem, qntFuncionarios
                    FROM Estudio
                    ORDER BY idEstudio
                    """,
                    ["ID", "Estúdio", "País de Origem", "Funcionários"]
                )

            elif op == "3":
                filtro = input("Digite parte do nome do estúdio: ")

                listar_resultados(
                    cursor,
                    """
                    SELECT idEstudio, nomeEstudio,
                           paisOrigem, qntFuncionarios
                    FROM Estudio
                    WHERE nomeEstudio LIKE %s
                    ORDER BY nomeEstudio
                    """,
                    ["ID", "Estúdio", "País de Origem", "Funcionários"],
                    (f"%{filtro}%",)
                )

            elif op == "4":
                id_est = ler_int("ID do Estúdio para atualizar: ")
                novo_nome = input("Novo nome: ")

                atualizar_registro(
                    cursor, conn,
                    "Estudio", "idEstudio", id_est,
                    "nomeEstudio", novo_nome,
                    "Estúdio", "Nome"
                )

            elif op == "5":
                id_est = ler_int("ID do Estúdio para deletar: ")
                deletar_registro(cursor, conn, "estudio", id_est)

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()


# ============================================================
# PLATAFORMA
# ============================================================

def menu_plataforma():
    while True:
        print("\n--- GERENCIAR PLATAFORMAS ---")
        print(
            "1. Cadastrar | 2. Listar Todas | 3. Buscar por Fabricante | "
            "4. Atualizar nome | 5. Deletar | 0. Voltar"
        )

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                nome = input("Nome da Plataforma: ")
                fab = input("Fabricante: ")

                cursor.execute(
                    """
                    INSERT INTO Plataforma
                    (nomePlataforma, fabricante)
                    VALUES (%s, %s)
                    """,
                    (nome, fab)
                )

                conn.commit()
                print("Plataforma cadastrada com sucesso!")

            elif op == "2":
                listar_resultados(
                    cursor,
                    """
                    SELECT idPlataforma, nomePlataforma, fabricante
                    FROM Plataforma
                    ORDER BY idPlataforma
                    """,
                    ["ID", "Plataforma", "Fabricante"]
                )

            elif op == "3":
                fab = input("Digite o fabricante: ")

                listar_resultados(
                    cursor,
                    """
                    SELECT idPlataforma, nomePlataforma, fabricante
                    FROM Plataforma
                    WHERE fabricante LIKE %s
                    ORDER BY nomePlataforma
                    """,
                    ["ID", "Plataforma", "Fabricante"],
                    (f"%{fab}%",)
                )

            elif op == "4":
                id_plat = ler_int("ID da Plataforma para atualizar: ")
                novo_nome = input("Novo nome: ")

                atualizar_registro(
                    cursor, conn,
                    "Plataforma", "idPlataforma", id_plat,
                    "nomePlataforma", novo_nome,
                    "Plataforma", "Nome"
                )

            elif op == "5":
                id_plat = ler_int("ID da Plataforma para deletar: ")
                deletar_registro(cursor, conn, "plataforma", id_plat)

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()


# ============================================================
# PESSOA
# ============================================================

def menu_pessoa():
    while True:
        print("\n--- GERENCIAR PESSOAS ---")
        print(
            "1. Cadastrar | 2. Listar Todas | 3. Buscar por Nickname | "
            "4. Atualizar Email | 5. Deletar | 0. Voltar"
        )

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                nick = input("Nickname: ")
                email = input("Email: ")
                nasc = input("Data de Nascimento (AAAA-MM-DD): ")

                mentor = input("ID do Mentor (ou Enter para nenhum): ")
                id_mentor = int(mentor) if mentor.strip() else None

                cursor.execute(
                    """
                    INSERT INTO Pessoa
                    (nickname, email, dataNascimento, idPessoa_Mentor)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (nick, email, nasc, id_mentor)
                )

                id_pessoa = cursor.lastrowid

                tipo = input(
                    "Perfil: (1) Jogador Comum | "
                    "(2) Criador de Conteúdo: "
                )

                if tipo == "1":
                    horas = ler_int("Horas jogadas totais: ")

                    cursor.execute(
                        """
                        INSERT INTO JogadorComum
                        (horasJogadasTotais, Pessoa_idPessoa)
                        VALUES (%s, %s)
                        """,
                        (horas, id_pessoa)
                    )

                elif tipo == "2":
                    canal = input("Link do Canal (Twitch/YouTube): ")
                    selo = ler_int("Possui selo analista? (1-Sim / 0-Não): ")

                    cursor.execute(
                        """
                        INSERT INTO CriadorConteudo
                        (canalTwitchYouTube, seloAnalista, Pessoa_idPessoa)
                        VALUES (%s, %s, %s)
                        """,
                        (canal, selo, id_pessoa)
                    )

                else:
                    conn.rollback()
                    print("Perfil inválido. Cadastro cancelado.")
                    continue

                conn.commit()
                print("Pessoa cadastrada com sucesso!")

            elif op == "2":
                listar_resultados(
                    cursor,
                    """
                    SELECT
                        p.idPessoa,
                        p.nickname,
                        p.email,
                        p.dataNascimento,
                        COALESCE(m.nickname, 'Sem mentor')
                    FROM Pessoa p
                    LEFT JOIN Pessoa m
                        ON p.idPessoa_Mentor = m.idPessoa
                    ORDER BY p.idPessoa
                    """,
                    ["ID", "Nickname", "Email", "Nascimento", "Mentor"]
                )

            elif op == "3":
                nick = input("Digite o nickname: ")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        p.idPessoa,
                        p.nickname,
                        p.email,
                        p.dataNascimento,
                        COALESCE(m.nickname, 'Sem mentor')
                    FROM Pessoa p
                    LEFT JOIN Pessoa m
                        ON p.idPessoa_Mentor = m.idPessoa
                    WHERE p.nickname LIKE %s
                    ORDER BY p.nickname
                    """,
                    ["ID", "Nickname", "Email", "Nascimento", "Mentor"],
                    (f"%{nick}%",)
                )

            elif op == "4":
                id_p = ler_int("ID da Pessoa para atualizar: ")
                novo_email = input("Novo e-mail: ")

                atualizar_registro(
                    cursor, conn,
                    "Pessoa", "idPessoa", id_p,
                    "email", novo_email,
                    "Pessoa", "E-mail"
                )

            elif op == "5":
                id_p = ler_int("ID da Pessoa para deletar: ")
                deletar_registro(cursor, conn, "pessoa", id_p)

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()


# ============================================================
# JOGO
# ============================================================

def menu_jogo():
    while True:
        print("\n--- GERENCIAR JOGOS ---")
        print(
            "1. Cadastrar | 2. Listar Todos | 3. Buscar por Título | "
            "4. Atualizar Preço | 5. Deletar | 0. Voltar"
        )

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                titulo = input("Título do Jogo: ")
                ano = ler_int("Ano de Lançamento: ")
                preco = ler_float("Preço (ex: 199.90): ")
                classificacao = input("Classificação Etária (ex: 18+, Livre): ")
                id_estudio = ler_int("ID do Estúdio Desenvolvedor: ")

                cursor.execute(
                    """
                    INSERT INTO Jogo
                    (titulo, anoLancamento, preco,
                     classificacaoEtaria, Estudio_idEstudio)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (titulo, ano, preco, classificacao, id_estudio)
                )

                conn.commit()
                print("Jogo cadastrado com sucesso!")

            elif op == "2":
                listar_resultados(
                    cursor,
                    """
                    SELECT
                        j.idJogo,
                        j.titulo,
                        j.anoLancamento,
                        j.preco,
                        j.classificacaoEtaria,
                        e.nomeEstudio
                    FROM Jogo j
                    INNER JOIN Estudio e
                        ON j.Estudio_idEstudio = e.idEstudio
                    ORDER BY j.idJogo
                    """,
                    [
                        "ID", "Título", "Ano", "Preço",
                        "Classificação", "Estúdio"
                    ]
                )

            elif op == "3":
                filtro = input("Digite parte do título do jogo: ")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        j.idJogo,
                        j.titulo,
                        j.anoLancamento,
                        j.preco,
                        j.classificacaoEtaria,
                        e.nomeEstudio
                    FROM Jogo j
                    INNER JOIN Estudio e
                        ON j.Estudio_idEstudio = e.idEstudio
                    WHERE j.titulo LIKE %s
                    ORDER BY j.titulo
                    """,
                    [
                        "ID", "Título", "Ano", "Preço",
                        "Classificação", "Estúdio"
                    ],
                    (f"%{filtro}%",)
                )

            elif op == "4":
                id_j = ler_int("ID do Jogo para atualizar: ")
                novo_preco = ler_float("Novo preço: ")

                atualizar_registro(
                    cursor, conn,
                    "Jogo", "idJogo", id_j,
                    "preco", novo_preco,
                    "Jogo", "Preço"
                )

            elif op == "5":
                id_j = ler_int("ID do Jogo para deletar: ")
                deletar_registro(cursor, conn, "jogo", id_j)

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()


# ============================================================
# AVALIAÇÃO
# ============================================================

def menu_avaliacao():
    while True:
        print("\n--- GERENCIAR AVALIAÇÕES ---")
        print(
            "1. Cadastrar | 2. Listar Todas | 3. Buscar por Jogo (ID) | "
            "4. Atualizar Nota/Comentário | 5. Deletar | 0. Voltar"
        )

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                nota = ler_int("Nota (0 a 10): ")

                if nota < 0 or nota > 10:
                    print("A nota deve estar entre 0 e 10.")
                    continue

                comentario = input("Comentário: ")
                rec = ler_int("Recomendado? (1-Sim / 0-Não): ")

                if rec not in (0, 1):
                    print("Digite 1 para Sim ou 0 para Não.")
                    continue

                data_av = input("Data (AAAA-MM-DD): ")
                id_pessoa = ler_int("ID da Pessoa: ")
                id_jogo = ler_int("ID do Jogo: ")

                cursor.execute(
                    """
                    INSERT INTO Avaliacao
                    (nota, comentario, recomendado, dataAvaliacao,
                     Pessoa_idPessoa, Jogo_idJogo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (nota, comentario, rec, data_av, id_pessoa, id_jogo)
                )

                conn.commit()
                print("Avaliação cadastrada com sucesso!")

            elif op == "2":
                listar_resultados(
                    cursor,
                    """
                    SELECT
                        a.idAvaliacao,
                        p.nickname,
                        j.titulo,
                        a.nota,
                        a.comentario,
                        IF(a.recomendado = 1, 'Sim', 'Não'),
                        a.dataAvaliacao
                    FROM Avaliacao a
                    INNER JOIN Pessoa p
                        ON a.Pessoa_idPessoa = p.idPessoa
                    INNER JOIN Jogo j
                        ON a.Jogo_idJogo = j.idJogo
                    ORDER BY a.idAvaliacao
                    """,
                    [
                        "ID", "Pessoa", "Jogo", "Nota",
                        "Comentário", "Recomendado", "Data"
                    ]
                )

            elif op == "3":
                id_j = ler_int("Digite o ID do jogo: ")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        a.idAvaliacao,
                        p.nickname,
                        j.titulo,
                        a.nota,
                        a.comentario,
                        IF(a.recomendado = 1, 'Sim', 'Não'),
                        a.dataAvaliacao
                    FROM Avaliacao a
                    INNER JOIN Pessoa p
                        ON a.Pessoa_idPessoa = p.idPessoa
                    INNER JOIN Jogo j
                        ON a.Jogo_idJogo = j.idJogo
                    WHERE a.Jogo_idJogo = %s
                    ORDER BY a.idAvaliacao
                    """,
                    [
                        "ID", "Pessoa", "Jogo", "Nota",
                        "Comentário", "Recomendado", "Data"
                    ],
                    (id_j,)
                )

            elif op == "4":
                id_av = ler_int("ID da Avaliação para atualizar: ")

                cursor.execute(
                    "SELECT nota, comentario FROM Avaliacao WHERE idAvaliacao = %s",
                    (id_av,)
                )

                atual = cursor.fetchone()

                if atual is None:
                    print("Avaliação não encontrada. Nenhuma alteração realizada.")
                    continue

                print(f"Nota atual: {atual[0]}")
                print(f"Comentário atual: {atual[1]}")

                nova_nota = ler_int("Nova nota (0 a 10): ")

                if nova_nota < 0 or nova_nota > 10:
                    print("A nota deve estar entre 0 e 10.")
                    continue

                novo_coment = input("Novo comentário: ")

                if atual == (nova_nota, novo_coment):
                    print("Nenhuma alteração necessária.")
                    continue

                cursor.execute(
                    """
                    UPDATE Avaliacao
                    SET nota = %s, comentario = %s
                    WHERE idAvaliacao = %s
                    """,
                    (nova_nota, novo_coment, id_av)
                )

                conn.commit()
                print("Avaliação atualizada com sucesso!")

            elif op == "5":
                id_av = ler_int("ID da Avaliação para deletar: ")
                deletar_registro(cursor, conn, "avaliacao", id_av)

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()


# ============================================================
# RELATÓRIOS E CONSULTAS (JOINs)
# ============================================================

def menu_consultas():
    while True:
        print("\n--- RELATÓRIOS E CONSULTAS (JOINs) ---")
        print("1. Relacionamento 1:1 (Pessoas e Perfil Jogador)")
        print("2. Relacionamento 1:N (Estúdios e seus Jogos)")
        print("3. Relacionamento N:M (Jogos e suas Plataformas)")
        print("0. Voltar")

        op = input("Escolha: ")

        if op == "0":
            break

        conn = conectar()
        cursor = conn.cursor()

        try:
            if op == "1":
                print("\n[JOIN 1:1] Pessoas com perfil de Jogador Comum:")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        p.idPessoa,
                        p.nickname,
                        p.email,
                        j.horasJogadasTotais
                    FROM Pessoa p
                    INNER JOIN JogadorComum j
                        ON p.idPessoa = j.Pessoa_idPessoa
                    ORDER BY p.idPessoa
                    """,
                    ["ID", "Nickname", "Email", "Horas Jogadas"]
                )

            elif op == "2":
                print("\n[JOIN 1:N] Jogos cadastrados por Estúdio:")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        e.nomeEstudio,
                        e.paisOrigem,
                        j.titulo,
                        j.preco
                    FROM Estudio e
                    INNER JOIN Jogo j
                        ON e.idEstudio = j.Estudio_idEstudio
                    ORDER BY e.nomeEstudio, j.titulo
                    """,
                    ["Estúdio", "País", "Jogo", "Preço"]
                )

            elif op == "3":
                print("\n[JOIN N:M] Jogos e suas Plataformas disponíveis:")

                listar_resultados(
                    cursor,
                    """
                    SELECT
                        j.titulo,
                        p.nomePlataforma,
                        p.fabricante
                    FROM Jogo j
                    INNER JOIN Jogo_Plataforma jp
                        ON j.idJogo = jp.Jogo_idJogo
                    INNER JOIN Plataforma p
                        ON jp.Plataforma_idPlataforma = p.idPlataforma
                    ORDER BY j.titulo
                    """,
                    ["Jogo", "Plataforma", "Fabricante"]
                )

            else:
                print("Opção inválida.")

        except Error as erro:
            tratar_erro(conn, erro)

        finally:
            cursor.close()
            conn.close()
