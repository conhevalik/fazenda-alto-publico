"""Histórico documental e acompanhamento simulado do solo da Fazenda Alto."""

RELATORIOS = (
    (
        "ficha-solo-fazenda-alto.png",
        "Ficha de campo — avaliação visual da estrutura do solo (VESS)",
        "Data da coleta não registrada. Avaliação simulada quatro dias após a chuva, "
        "com solo úmido e friável e cinco pontos por talhão de 0–30 cm.",
    ),
    (
        "laudo-solo-simulado.png",
        "Laudo laboratorial — fertilidade de 0–20 cm",
        "Datas de coleta e emissão não registradas. Amostra composta simulada por talhão.",
    ),
    (
        "relatorio-manejo-solo.png",
        "Plano de manejo do solo por talhão",
        "Data de elaboração não registrada. Resume a ficha VESS e o laudo de fertilidade.",
    ),
    (
        "relatorio-safra-simulada-2026-2027.png",
        "Plano da safra simulada 2026/27",
        "Safra de referência 2026/27. Sem datas de coleta para a investigação do ponto 4 "
        "do talhão B ou para o laudo de 20–40 cm do talhão C.",
    ),
)

# As janelas acompanham as etapas da safra simulada. Aplicações no campo exigem
# amostragem real e validação agronômica para a cultura e as condições locais.
TALHOES_SOLO = {
    "A": {
        "diagnostico": "Boa estrutura (VESS 1,87), agregados porosos e raízes nas duas camadas. "
        "O laudo de 0–20 cm registra pH 5,6 e saturação por bases de 63,5%.",
        "melhorias": (
            (
                "Manter a cobertura e planejar a rotação após o milho.",
                "Preservar a palhada durante o ciclo e planejar a sucessão antes da colheita.",
            ),
            (
                "Revisar fósforo, potássio e saturação por bases para a próxima cultura.",
                "Durante o planejamento da próxima safra, antes de decidir sobre corretivos e fertilizantes.",
            ),
        ),
        "reanalise": "Repetir o VESS após a colheita simulada, nos mesmos cinco pontos e com umidade "
        "similar. Revisar o laudo químico antes de definir a adubação ou correção da próxima cultura.",
    },
    "B": {
        "diagnostico": "Estrutura regular (VESS 2,87) e compactação concentrada perto do ponto 4 "
        "entre 10 e 30 cm. O laudo de 0–20 cm registra pH 5,0 e saturação por bases de 44,9%.",
        "melhorias": (
            (
                "Conferir a faixa do ponto 4 com observações no entorno e fora dela.",
                "Antes de decidir o manejo da faixa, em condições de umidade comparáveis às da ficha.",
            ),
            (
                "Manter o solo coberto, avaliar a rotação e evitar tráfego em solo muito úmido.",
                "Durante o ciclo de cobertura e quando houver operação de máquinas.",
            ),
        ),
        "reanalise": "Ao fim do ciclo de cobertura, reavaliar o ponto 4, o entorno e as referências. "
        "Comparar a estrutura e as raízes abaixo de 10 cm. Rever a fertilidade antes de definir "
        "correções para uma nova cultura.",
    },
    "C": {
        "diagnostico": "Prioridade de recuperação. VESS 3,73, com sinais de compactação entre "
        "10 e 30 cm nos cinco pontos. O pH é 4,5 em 0–20 cm e 4,3 em 20–40 cm no cenário.",
        "melhorias": (
            (
                "Preservar a palhada e testar braquiária em faixa piloto, mantendo a área em recuperação.",
                "Nesta safra simulada, quando houver umidade suficiente para o estabelecimento.",
            ),
            (
                "Acompanhar a acidez do subsolo e verificar se a camada compactada é contínua.",
                "Antes de decidir sobre correção do solo, intervenção mecânica ou retorno ao cultivo comercial.",
            ),
        ),
        "reanalise": "Após um ciclo de recuperação, repetir o VESS nos cinco pontos e comparar "
        "cobertura e penetração das raízes. Antes de decidir uma intervenção, reavaliar "
        "a fertilidade com análise separada do subsolo de 20–40 cm.",
    },
}
