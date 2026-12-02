"""Converte a telemetria de uma safra simulada em etapas da colheita."""

from .modelo import ARMAZEM, CARRETA, COLHEDORA, simular


def montar_monitoramento(semente=42):
    safra = simular(semente)
    colhido = armazenado = viagens = 0
    espera_min = 0.0
    etapas = []

    def registrar(dia, hora, tipo, maquina, descricao):
        etapas.append({
            "dia": dia, "hora_h": hora, "tipo": tipo, "maquina": maquina,
            "descricao": descricao, "colhido_kg": colhido,
            "armazenado_kg": armazenado, "espera_min": round(espera_min, 1),
            "viagens": viagens,
        })

    eventos = [
        evento for evento in safra["eventos"]
        if evento["maquina"] in (COLHEDORA.nome, CARRETA, ARMAZEM)
    ]
    dia_colheita = eventos[0]["dia"]
    registrar(dia_colheita, None, "inicio", COLHEDORA.nome, "Aguardando o início da colheita.")

    for evento in eventos:
        tipo = evento["evento"]
        maquina = evento["maquina"]
        dados = evento["detalhes"]
        hora = dados.get("hora_h")
        if tipo == "telemetria" and maquina == COLHEDORA.nome:
            peso = dados["tanque_kg"]
            colhido += peso
            descricao = f"Lote de {peso} kg colhido."
        elif tipo == "espera":
            minutos = dados["duracao_min"]
            espera_min += minutos
            duracao = f"{minutos:.1f}".replace(".", ",")
            descricao = f"Colhedora aguardou a carreta por {duracao} min."
            hora = etapas[-1]["hora_h"]
        elif tipo == "descarga":
            descricao = f"Colhedora transferiu {dados['kg']} kg para a carreta."
        elif tipo == "telemetria" and maquina == CARRETA:
            tipo = "transporte"
            descricao = f"Carreta saiu para o armazém com {dados['carga_kg']} kg."
        elif tipo == "entrega":
            peso = dados["kg"]
            armazenado += peso
            viagens += 1
            descricao = f"Armazém recebeu {peso} kg na viagem {viagens}."
        else:
            continue
        registrar(evento["dia"], hora, tipo, maquina, descricao)

    registrar(dia_colheita, etapas[-1]["hora_h"], "fim", ARMAZEM, "Colheita e entregas concluídas.")
    return {"talhao": safra["resumo"]["talhao"], "semente": semente, "etapas": etapas}
