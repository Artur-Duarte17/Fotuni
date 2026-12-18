# Documentação do produto Fotuni

Atualizado em 4 de novembro de 2026. **Marco atual: I Concepção.** Artur é o único desenvolvedor. Duas pessoas participarão de um teste futuro quando o MVP estiver pronto. Até lá, cenários com dois usuários representam contas de teste operadas por Artur.

A [Especificação completa do produto Fotuni](Fotuni_Especificacao_Completa.docx) reúne as decisões de produto, os detalhes da galeria, a validação e a evolução prevista. O [Marco I](01-concepcao/README.md) é o resumo para aprovação. Os documentos do Marco II mantêm os contratos, modelos e diagramas.

## Ordem de leitura e trabalho

| Marco | Estado | Entregas e critério de encerramento |
|---|---|---|
| **I Concepção** | Em revisão | Visão, problema, público, escopo, evidências, premissas, riscos e estimativa inicial. Fecha quando Artur aprovar o escopo e a forma de validar o MVP. [Marco I](01-concepcao/README.md) |
| **II Elaboração** | Rascunhos alinhados ao Marco I | Primeiro análise, depois projeto técnico. Fecha com requisitos rastreáveis, modelo de domínio, fluxos, contrato, plano de testes e riscos críticos tratados ou registrados com decisão. [Marco II](02-elaboracao/README.md) |
| **III Construção** | Futuro | Implementação em incrementos após o fechamento documental. Fecha com o MVP executado e evidências de aceite técnico. [Marco III](03-construcao/README.md) |
| **IV Transição** | Futuro | Preparação do teste com duas pessoas, suporte e registro de resultados. Fecha com avaliação do uso, correções prioritárias e decisão sobre a próxima versão. [Marco IV](04-transicao/README.md) |

Os documentos técnicos já escritos são insumos de elaboração. A ordem para revisá-los é visão e escopo → requisitos e casos de uso → modelo conceitual → arquitetura e contratos → critérios de teste. Uma regra pode voltar à análise quando o desenho técnico revelar um conflito. O status de aprovação muda no índice e no documento correspondente.

## Referências de método

- **Processo Unificado e RUP, ID 167, p. 21 e 23–26.** Fundamenta as quatro fases e seus resultados. A divisão em marcos é uma adaptação ao projeto individual. [Construção de Sistema](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Construção de sistema/167-3---puerup.md>)
- **Análise e Projeto Orientado a Objetos, ID 034, p. 10.** Casos de uso dirigem os incrementos. Os fluxos mais relevantes orientam o desenho arquitetural. [Materiais de APOO](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/temas/Analise e projeto orientado a objetos.md>)
- **Adendo de APOO, ID 036, p. 2–3 e 5–9.** Separa entregáveis de análise e projeto. Orienta atribuir responsabilidades à classe que possui a informação necessária e modelar interações críticas. [Adendo 036](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/conversoes/Analise e projeto orientado a objetos/036-adendo.md>)
- **Elaboração de Projeto, Aula 02, p. 24–25, e Aula 03, p. 4–7.** Orienta distinguir relato, levantamento de fontes, observação e experimento. As hipóteses do Fotuni ficam vinculadas às evidências que poderão confirmá-las. [Materiais de Elaboração de Projeto](<C:/OneDriePessoal/OneDrive/Documentos/Biblioteca de Software/temas/Eleboração de projeto.md>)

O método acadêmico serve como orientação. Artur definiu uma condição específica para este projeto: revisar e fechar a documentação antes de implementar. As verificações executáveis de carga, plataforma e IA entram nos marcos futuros.

## Histórico

A [especificação anterior](historico/Fotuni_Especificacao_Completa.docx) registra a fase em que o produto previa acesso direto para clientes. A [documentação da aplicação local de pesquisa](../README.md#aplicação-local-de-pesquisa) fica em uma trilha separada.
