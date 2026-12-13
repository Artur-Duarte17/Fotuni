# Ambiente de referência

`experiment-gpu.in` é a definição canônica e `experiment-gpu.lock.txt` fixa suas dependências. Os nomes históricos foram mantidos para conservar o vínculo com o ambiente já validado.

O lock é específico de **Python 3.10 no Windows de 64 bits**, com PyTorch/torchvision para CUDA 12.8 e ONNX Runtime GPU. O ambiente da aplicação também permite selecionar CPU na interface; o uso de CUDA depende de GPU e driver compatíveis.

O ambiente virtual, os pesos dos modelos e os dados gerados não integram o Git. As versões de referência estão registradas nos arquivos desta pasta. A definição mantém dependências científicas do ambiente compartilhado.

## Instalação de referência

Com Python 3.10 instalado e a partir da raiz do repositório:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements\experiment-gpu.lock.txt
& .\.venv\Scripts\python.exe scripts\validate_environment.py
```

Para exigir a disponibilidade de CUDA:

```powershell
& .\.venv\Scripts\python.exe scripts\validate_environment.py --require-cuda
```

Este procedimento é uma referência de instalação. A reorganização do projeto validou o ambiente existente, sem repetir uma instalação limpa. A execução em outro computador pode exigir ajustes de GPU, driver e disponibilidade dos modelos.
