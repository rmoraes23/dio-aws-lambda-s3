# Tarefas automatizadas com AWS Lambda e Amazon S3

Laboratório prático da formação AWS da [DIO](https://www.dio.me), documentando a automação de tarefas com **AWS Lambda** acionada por eventos do **Amazon S3**: sempre que um arquivo é enviado para um bucket, uma função Lambda processa o evento automaticamente, sem nenhum servidor para gerenciar.

## Conceitos envolvidos

| Conceito | O que é |
| --- | --- |
| **AWS Lambda** | Serviço serverless que executa código em resposta a eventos, cobrando só pelo tempo de execução |
| **Amazon S3** | Armazenamento de objetos (arquivos) em buckets |
| **Evento do S3** | Notificação gerada quando algo acontece no bucket (ex.: `ObjectCreated`) |
| **Trigger (gatilho)** | Configuração que liga um evento a uma função Lambda |
| **IAM Role** | Permissões que a função assume para acessar outros serviços |
| **CloudWatch Logs** | Onde ficam os logs (`print`) da execução da função |
| **Variável de ambiente** | Configuração externa ao código, como o nome do bucket de destino |

## O que este laboratório faz

```
Upload no bucket de origem
        │
        ▼  (evento ObjectCreated)
Função Lambda (lambda_function.py)
        │
        ├──► Lê os metadados do objeto (tamanho, tipo, data)
        ├──► Registra tudo no CloudWatch Logs
        └──► Grava relatório JSON no bucket de destino (relatorios/)
```

O código está em [`lambda_function.py`](./lambda_function.py). Ele usa a biblioteca **boto3** (SDK da AWS para Python), que já vem instalada no ambiente do Lambda.

## Passo a passo

### 1. Criar os buckets no S3

- Bucket de **origem**: recebe os arquivos que disparam o evento (ex.: `dio-lambda-origem-<seu-nome>`)
- Bucket de **destino**: recebe os relatórios gerados (ex.: `dio-lambda-destino-<seu-nome>`)

> Nomes de bucket são únicos no mundo todo — inclua algo seu no nome para evitar colisão.

### 2. Criar a função Lambda

1. No console, acesse **Lambda → Create function → Author from scratch**
2. Nome: `dio-processa-upload-s3` | Runtime: **Python 3.12**
3. Em **Permissions**, crie uma role nova com a política básica de execução
4. Cole o conteúdo de `lambda_function.py` no editor de código e clique em **Deploy**

### 3. Dar permissão de acesso ao S3

Na role da função (IAM), adicione uma política permitindo ler o bucket de origem e gravar no de destino. Para laboratório, a política gerenciada `AmazonS3FullAccess` funciona; em produção, o correto é restringir aos buckets e ações necessários (princípio do menor privilégio):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:HeadObject"],
      "Resource": "arn:aws:s3:::dio-lambda-origem-*/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::dio-lambda-destino-*/relatorios/*"
    }
  ]
}
```

### 4. Configurar a variável de ambiente

Em **Configuration → Environment variables**, adicione:

| Chave | Valor |
| --- | --- |
| `BUCKET_DESTINO` | nome do bucket de destino |

### 5. Criar o gatilho do S3

1. Na função, clique em **Add trigger → S3**
2. Selecione o bucket de **origem**
3. Event type: **All object create events**
4. Confirme o aviso de invocação recursiva e adicione

> **Atenção:** nunca use o mesmo bucket como origem e destino gravando no mesmo prefixo — a função gravaria um arquivo que dispararia a função de novo, em loop infinito (e gerando custo). Por isso origem e destino são buckets separados.

### 6. Testar

1. Faça upload de qualquer arquivo no bucket de origem
2. Confira o relatório JSON gerado em `relatorios/` no bucket de destino
3. Veja os logs em **Lambda → Monitor → View CloudWatch logs**

## Aprendizados e insights

- **Serverless é orientado a eventos:** não existe servidor ligado esperando; a função só existe durante a execução, e o custo é por milissegundo de uso — para tarefas esporádicas, sai praticamente de graça (o nível gratuito do Lambda cobre 1 milhão de requisições/mês).
- **O evento carrega o contexto:** o JSON que o S3 envia já traz bucket, chave e tamanho do objeto; não é preciso "procurar" o que mudou.
- **Nomes de objeto vêm codificados:** espaços e caracteres especiais chegam em URL encoding — daí o `urllib.parse.unquote_plus` no código.
- **Permissão é metade do trabalho:** a maioria dos erros em Lambda é IAM. A função só faz o que a role permite, e o princípio do menor privilégio deve guiar a política.
- **Loop recursivo é o erro clássico:** gravar no mesmo bucket que dispara o gatilho gera invocações infinitas. Separar origem e destino (ou filtrar por prefixo/sufixo no gatilho) resolve.
- **Logs são a depuração:** sem servidor para acessar, o `print` no CloudWatch Logs é a principal ferramenta para entender o que a função fez.
- **Variáveis de ambiente separam código de configuração:** o mesmo código roda em qualquer conta/ambiente só trocando o valor da variável.

## Estrutura do repositório

```
.
├── README.md            # Esta documentação
├── lambda_function.py   # Código da função Lambda
└── images/              # Capturas de tela do laboratório (opcional)
```

## Referências

- [Documentação do AWS Lambda](https://docs.aws.amazon.com/pt_br/lambda/latest/dg/welcome.html)
- [Usar o Lambda com o Amazon S3](https://docs.aws.amazon.com/pt_br/lambda/latest/dg/with-s3.html)
- [Automatizar a configuração do S3 Object Lambda com CloudFormation](https://docs.aws.amazon.com/pt_br/AmazonS3/latest/userguide/olap-cloudformation.html)

---

Feito durante a **Formação AWS da DIO**.
