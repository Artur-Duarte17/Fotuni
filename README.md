# Fotuni

**Momentos únicos, fáceis de encontrar.**

O Fotuni é uma aplicação local para organizar a recuperação de fotografias em álbuns. Permite buscar imagens por pessoa, usando características faciais, ou por semelhança visual da imagem inteira.

A interface é construída com Streamlit. A indexação, os descritores e as buscas são processados localmente; fotografias e índices não são enviados a um serviço externo pela aplicação.

## Funcionalidades

- Cadastro, preparação, atualização e remoção de álbuns de pastas locais ou do Google Drive.
- Busca facial para localizar fotografias de uma pessoa selecionada.
- Busca visual global para encontrar imagens parecidas com uma referência.
- Perfil de pesquisa com fusão experimental entre busca facial e visual.
- Resultados ordenados, paginação e visualização da localização do arquivo original.
- Exportação dos resultados da busca facial em ZIP, em partes de até 128 MiB.
- Acompanhamento da preparação dos índices, com estado e diagnóstico de falhas.

## Tecnologias e abordagem

- Python 3.10.
- Streamlit para a interface.
- InsightFace com SCRFD/ArcFace para detecção e representação facial.
- ResNet50 para descritores visuais globais.
- NumPy para cálculo de similaridade e ranking.
- CSV/JSON para metadados e arquivos NumPy para os índices.

O Fotuni utiliza modelos previamente treinados. Ele não treina uma nova rede durante a preparação dos álbuns.

## Como funciona

1. O usuário cadastra um álbum e informa a pasta local das fotografias ou um link do Google Drive que permita listar e baixar os arquivos sem login.
2. O Fotuni prepara os índices facial e visual.
3. Na busca, o usuário escolhe o álbum, o tipo de pesquisa e uma imagem de referência.
4. Na busca facial, seleciona o rosto detectado que deseja localizar.
5. A aplicação calcula a similaridade, ordena os resultados e permite percorrê-los por páginas.

Os índices de cada álbum ficam separados em `outputs/collections`. Os arquivos originais precisam continuar disponíveis na origem. Para álbuns do Drive, a preparação lê temporários descartados após o uso, e as prévias e o ZIP consultam os originais sob demanda. Se a cota de download interromper a preparação, o Fotuni mantém o inventário e os lotes de indexação já salvos para retomada.

## Executar localmente

O ambiente de referência foi validado em **Windows 64 bits com Python 3.10**. O arquivo `requirements/experiment-gpu.lock.txt` fixa as dependências para esse ambiente, incluindo PyTorch/CUDA 12.8 e ONNX Runtime GPU.

A instalação abaixo é um procedimento de referência. A documentação do ambiente informa que uma instalação limpa ainda não foi validada; GPU, driver CUDA e disponibilidade dos modelos podem exigir configuração adicional.

```powershell
git clone https://github.com/Artur-Duarte17/Fotuni.git
cd Fotuni

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements\experiment-gpu.lock.txt
& .\.venv\Scripts\python.exe -m streamlit run scripts\app\streamlit_app.py --server.address 127.0.0.1
```

Acesse **http://127.0.0.1:8501**. Para encerrar a aplicação, pressione `Ctrl+C` no terminal.

Para detalhes sobre CPU/CUDA, dependências e validação do ambiente, consulte [requirements/README.md](requirements/README.md).

## Estrutura do projeto

| Caminho | Responsabilidade |
|---|---|
| `scripts/app` | Interface Streamlit, navegação, estado e apresentação dos resultados |
| `scripts/retrieval` | Núcleo de recuperação, ranking, modelos, imagens e persistência |
| `scripts/face` | Indexação e busca facial |
| `scripts/global` | Indexação e busca visual global |
| `scripts/fusion` | Busca combinada experimental |
| `scripts` | Preparação de álbuns e validação do ambiente e da aplicação |
| `tests` | Testes automatizados |
| `requirements` | Definições e lock de dependências |
| `docs` | Arquitetura, ambiente, dados e privacidade |
| `outputs` | Índices e dados gerados localmente; não versionados |

## Testes e validação

Com o ambiente configurado, execute a partir da raiz do repositório:

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
& .\.venv\Scripts\python.exe scripts\validate_environment.py
```

A validação com CUDA pode ser solicitada com `--require-cuda`. O teste de aceitação `scripts/validate_app_acceptance.py` é separado da suíte automatizada e processa fotografias reais em um álbum exclusivo de teste. Consulte [docs/README.md](docs/README.md) antes de executá-lo.

Os testes funcionais verificam o comportamento da aplicação. Eles não medem, por si só, a acurácia científica da recuperação.

## Dados, privacidade e limitações

- Fotografias originais, recortes faciais, descritores e índices podem ser associados a pessoas e devem ser tratados como dados sensíveis.
- Utilize somente imagens para as quais exista autorização adequada.
- Não inclua fotografias de crianças em demonstrações ou documentos públicos.
- A pontuação representa similaridade, não uma certeza sobre a identidade de uma pessoa.
- A fusão facial e visual é experimental e não possui superioridade garantida sobre os modos individuais.
- Fotografias, índices, pesos de modelos e dados privados não devem ser enviados ao repositório.

**Licenciamento:** os registros técnicos do projeto apontam condições específicas para o uso dos pesos do InsightFace em pesquisa não comercial. Antes de distribuir ou comercializar o Fotuni, é necessário revisar as licenças aplicáveis aos modelos, pesos e demais componentes utilizados. O código do projeto não concede direitos adicionais sobre esses materiais.

## Documentação

- [Arquitetura da aplicação](docs/arquitetura_software.md)
- [Ambiente e dependências](requirements/README.md)
- [Documentação de uso e testes](docs/README.md)
- [Documentação do produto](docs/produto/README.md)
- [Fotografias, modelos e privacidade](docs/dados_modelos_privacidade.md)
- [Organização da aplicação e dos materiais de pesquisa](docs/organizacao_aplicacao_20261021.md)
