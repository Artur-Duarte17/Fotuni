# Fotografias, modelos e dados locais

## Tratamento na aplicação

A preparação lê as fotografias e extrai descritores numéricos com modelos previamente treinados. A aplicação não treina uma nova rede durante esse processo. A busca compara os descritores e apresenta as imagens correspondentes.

Os índices são gravados em `outputs/collections`; as referências enviadas pela interface ficam em `outputs/app_uploads`. Fotografias, recortes e descritores faciais podem ser vinculados a pessoas e devem receber proteção adequada. Essas pastas e os pesos dos modelos são ignorados pelo Git.

Preparar um álbum não cria backup dos originais. Os arquivos de origem precisam continuar disponíveis no local indicado pelo usuário.

## Uso de acervos

Utilize somente fotografias para as quais exista autorização adequada para o tratamento pretendido. Antes de usar um conjunto de imagens em pesquisa, demonstrações ou documentos, confira a origem, a finalidade permitida e as restrições aplicáveis.

Não exiba fotografias de crianças em demonstrações ou documentos públicos. A seleção das imagens exibidas exige revisão humana; a aplicação não estima idade nem bloqueia automaticamente essas imagens. Vídeos não entram na indexação.

Os testes funcionais verificam preparação e recuperação. Um novo resultado científico exige consultas, relevância e protocolo documentados; o funcionamento da interface não mede acurácia.

## Modelos e licenciamento

O ambiente de referência utiliza InsightFace 0.2.1, o pacote de modelos `buffalo_l` e ResNet50. Os registros técnicos do projeto apontam condições específicas para o uso dos pesos do InsightFace em pesquisa não comercial.

O nome do perfil **Uso pessoal** não altera essas condições. A reorganização do repositório não concede novas licenças e não publica pesos. Antes de distribuir ou comercializar o Fotuni, confirme as licenças aplicáveis aos modelos, pesos, bibliotecas e demais componentes.

## Limitações

- A pontuação indica semelhança calculada, não certeza de identidade.
- A fusão facial e visual é experimental e não possui superioridade garantida.
- A aplicação não faz triagem automática de idade nem substitui revisão humana.
- A indexação não substitui o armazenamento seguro nem o backup das fotografias originais.
