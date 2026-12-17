# Tempo de resposta de um servidor TCP em Python

Projeto desenvolvido para a disciplina de **Redes de Computadores (DCC042)** da Universidade Federal de Juiz de Fora (UFJF).

## Integrantes

- Sara Ingrid Sousa Oliveira Afonso
- Angélica Mendes Coutinho
- Gabriel dos Reis Cunha

## Sobre o projeto

O projeto implementa um servidor TCP concorrente em Python. O servidor recebe mensagens dos clientes e devolve o mesmo conteúdo recebido.

O propósito do trabalho é avaliar como o aumento da quantidade de clientes simultâneos afeta o tempo de resposta e o número de requisições processadas por segundo.

## Como executar

É necessário ter o **Python 3.10 ou superior** instalado.

No PowerShell, abra a pasta do projeto e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_experiment.py --quick
```

O comando acima executa uma versão rápida do experimento. Para executar o experimento completo, use:

```powershell
.\.venv\Scripts\python.exe run_experiment.py
```
