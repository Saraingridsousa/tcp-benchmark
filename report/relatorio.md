# Tempo de resposta de um servidor TCP em Python

**Aluno(s):** [preencher]  
**Disciplina:** Redes de Computadores  
**Professor(a):** [preencher]  
**Instituição:** Universidade Federal de Juiz de Fora (UFJF)  
**Data:** 13/12/2026

## Resumo

Este trabalho avalia o comportamento de um servidor TCP implementado em Python
quando acessado por diferentes quantidades de clientes simultaneos. Foi criado
um servidor concorrente do tipo echo e um programa de benchmark capaz de medir
o tempo de ida e volta de cada requisicao. Os experimentos consideram os
cenarios de 1, 2, 5, 10, 20 e 50 clientes. Sao analisadas a mediana, a media, o
percentil 95, o percentil 99 e o throughput. Nas medicoes realizadas, a mediana
passou de 0,0545 ms com um cliente para 1,7353 ms com 50 clientes. O maior
throughput, aproximadamente 31.132 requisicoes por segundo, foi observado com
cinco clientes. As 132.000 requisicoes medidas foram concluidas sem erros.

**Palavras-chave:** TCP; Python; latencia; concorrencia; cliente-servidor.

## 1. Introducao

O protocolo TCP oferece comunicacao confiavel e orientada a conexao entre
aplicacoes. Entretanto, o tempo necessario para atender uma requisicao pode
variar conforme a quantidade de clientes, o processamento realizado pelo
servidor e os recursos disponiveis na maquina. Por isso, medir somente uma
requisicao isolada nao descreve completamente o comportamento de um servidor.

Este trabalho apresenta um experimento controlado para observar como o aumento
da concorrencia afeta a latencia e a vazao de um servidor TCP escrito em Python.

## 2. Objetivo

O objetivo geral e comparar o tempo de resposta de um servidor TCP com um
cliente e com varios clientes simultaneos.

Os objetivos especificos sao:

- implementar um protocolo simples de requisicao e resposta;
- sincronizar a execucao de multiplos clientes;
- registrar individualmente a latencia das requisicoes;
- calcular medidas estatisticas e throughput;
- representar os resultados graficamente.

## 3. Hipotese

Espera-se que a latencia seja baixa e estavel com um unico cliente. Com o
aumento do numero de clientes simultaneos, espera-se crescimento principalmente
nos percentis mais altos. O throughput deve aumentar enquanto houver capacidade
disponivel e estabilizar quando o servidor ou o sistema operacional se tornar o
gargalo do experimento.

## 4. Metodologia

### 4.1 Ambiente

Configuração registrada na rodada inicial; atualizar após uma nova rodada definitiva:

| Item | Configuracao |
|---|---|
| Processador | AMD Ryzen 7 4800HS with Radeon Graphics |
| Memoria RAM | 15,4 GB |
| Sistema operacional | Microsoft Windows 64 bits, versao 10.0.26300.0 |
| Versao do Python | 3.12.10 |
| Endereco do servidor | 127.0.0.1 |
| Porta TCP | 5000 |

O cliente e o servidor foram executados na mesma maquina. Essa escolha reduz a
variabilidade causada por uma rede externa, mas faz com que os resultados
representem principalmente o desempenho do Python, do sistema operacional e do
mecanismo de concorrencia local.

### 4.2 Servidor

O servidor foi implementado com a biblioteca socketserver. Uma nova thread e
usada para cada conexao de cliente. As conexoes permanecem abertas durante cada
cenario, permitindo que a metrica principal exclua o custo de estabelecimento
da conexao TCP.

Cada mensagem possui um cabecalho de quatro bytes, em ordem de bytes de rede,
contendo o tamanho do corpo. Esse enquadramento e necessario porque o TCP e um
fluxo de bytes e nao preserva, por si so, os limites entre mensagens.

### 4.3 Clientes e medicao

Cada cliente executa 20 requisicoes de aquecimento e 300 requisicoes medidas. O
corpo enviado possui 1.024 bytes. Uma barreira de sincronizacao garante que
todos os clientes estejam conectados e aquecidos antes do inicio simultaneo da
fase medida.

O tempo de resposta e medido no cliente com time.perf_counter_ns(), desde o
instante imediatamente anterior ao envio ate o recebimento completo e a
validacao da resposta.

Foram usados os seguintes niveis de concorrencia:

| Cenario | Clientes simultaneos |
|---|---:|
| A | 1 |
| B | 2 |
| C | 5 |
| D | 10 |
| E | 20 |
| F | 50 |

Cada cenario foi repetido cinco vezes. As requisicoes de aquecimento nao foram
incluidas nos calculos.

### 4.4 Metricas

Foram calculadas a media, a mediana, os percentis 95 e 99, o desvio-padrao, o
minimo, o maximo e o throughput em requisicoes por segundo. A mediana descreve
uma requisicao tipica, enquanto o percentil 95 ajuda a identificar a degradacao
percebida nas requisicoes mais lentas.

O [CSV consolidado](dados/summary.csv) registra a rodada original.

## 5. Resultados

Foram registradas 132.000 requisicoes validas e nenhum erro de comunicacao. A
tabela apresenta os resultados consolidados das cinco repeticoes de cada
cenario.

| Clientes | Mediana (ms) | P95 (ms) | Throughput medio (req/s) |
|---:|---:|---:|---:|
| 1 | 0,0545 | 0,1111 | 14.777,84 |
| 2 | 0,0657 | 0,1219 | 25.777,39 |
| 5 | 0,1437 | 0,2536 | 31.131,75 |
| 10 | 0,3229 | 0,6144 | 27.988,27 |
| 20 | 0,6567 | 1,3411 | 27.386,53 |
| 50 | 1,7353 | 3,6350 | 26.193,63 |

![Latencia e throughput por quantidade de clientes](dados/benchmark.png)

## 6. Discussao

A mediana aumentou aproximadamente 31,8 vezes entre os cenarios de um e 50
clientes. O percentil 95 apresentou comportamento semelhante, passando de
0,1111 ms para 3,6350 ms. A diferenca entre a mediana e o p95 cresceu com a
concorrencia, indicando maior variabilidade e espera nas requisicoes mais
lentas.

O throughput cresceu de aproximadamente 14.778 requisicoes por segundo com um
cliente para 31.132 com cinco clientes. A partir desse ponto, o throughput caiu
e ficou entre aproximadamente 26 mil e 28 mil requisicoes por segundo. Isso
indica que o servidor atingiu sua regiao de saturacao: adicionar clientes
continuou aumentando a latencia, mas nao aumentou a quantidade total de
requisicoes processadas por segundo.

Os resultados nao devem ser generalizados diretamente para uma rede real. O uso
do endereco de loopback elimina atrasos de roteadores, enlaces fisicos,
congestionamento externo e perda de pacotes. Alem disso, o servidor apenas
devolve o conteudo recebido e nao executa regras de negocio, consultas a banco
de dados ou processamento intensivo.

## 7. Conclusao

O experimento permitiu observar de forma controlada a relacao entre concorrencia,
latencia e throughput em um servidor TCP escrito em Python. A hipotese foi
confirmada: o aumento inicial da concorrencia elevou o throughput, mas, depois
do ponto de maior vazao com cinco clientes, novos clientes elevaram a latencia
sem produzir ganho de capacidade. O cenario de 50 clientes apresentou mediana
de 1,7353 ms e p95 de 3,6350 ms, sem erros de comunicacao.

Como trabalhos futuros, o mesmo benchmark pode ser executado entre duas
maquinas, com diferentes tamanhos de mensagem, com processamento adicional ou
com uma implementacao assincrona baseada em asyncio.

## Referencias

- PYTHON SOFTWARE FOUNDATION. Python documentation: socket. Disponivel em:
  https://docs.python.org/3/library/socket.html. Acesso em: 13 dez. 2026.
- PYTHON SOFTWARE FOUNDATION. Python documentation: socketserver. Disponivel em:
  https://docs.python.org/3/library/socketserver.html. Acesso em: 13 dez. 2026.
- PYTHON SOFTWARE FOUNDATION. Python documentation: time. Disponivel em:
  https://docs.python.org/3/library/time.html. Acesso em: 13 dez. 2026.
