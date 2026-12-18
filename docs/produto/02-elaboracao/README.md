# Marco II Elaboração

**Estado: rascunhos alinhados ao Marco I, pendentes de revisão e aprovação.** O objetivo é detalhar o comportamento do MVP individual e a arquitetura que vai orientar a Construção.

A [especificação completa](../Fotuni_Especificacao_Completa.docx) detalha as decisões de produto e complementa o [resumo da Concepção](../01-concepcao/README.md). Os documentos deste marco detalham requisitos, modelo e contrato técnico.

## Análise

1. Revisar os [requisitos, casos de uso e regras](01-analise/requisitos_e_casos_de_uso.md) e o [modelo conceitual](01-analise/modelo_conceitual.md) com base na Concepção.
2. Confirmar fluxos alternativos, requisitos de qualidade e critérios de aceite. Preservar o vínculo entre regra, caso e teste.

## Projeto técnico

1. Revisar a [arquitetura](02-projeto-tecnico/arquitetura.md), os [diagramas](02-projeto-tecnico/diagramas.md) e as [fronteiras dos módulos](02-projeto-tecnico/modulos_e_api.md). Consolidar modelo lógico e dicionário de dados conforme as regras aprovadas.
2. Fechar o [OpenAPI](02-projeto-tecnico/fotuni_v1.openapi.yaml) com os contratos de sessão, envio, seleção, buscas, coleções e exportação. Confirmar parâmetros, erros e falhas antes da Construção.
3. Consolidar os cenários de teste, os critérios de desempenho, o plano de implantação e o procedimento de retorno à versão anterior. Registrar os pontos que dependem de benchmark ou do piloto.

**Condição de encerramento.** Artur revisa e aprova a versão que orientará a Construção. O fechamento documental precede a implementação.
