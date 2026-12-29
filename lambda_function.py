"""
Função Lambda acionada por eventos do Amazon S3.

Sempre que um objeto é criado no bucket de origem, esta função:
1. Lê os metadados do objeto (tamanho, tipo de conteúdo);
2. Registra as informações nos logs (CloudWatch Logs);
3. Grava um relatório em JSON no bucket de destino, na pasta relatorios/.

Variáveis de ambiente:
    BUCKET_DESTINO: nome do bucket onde os relatórios serão gravados.
"""

import json
import os
import urllib.parse
from datetime import datetime, timezone

import boto3

s3 = boto3.client("s3")
BUCKET_DESTINO = os.environ["BUCKET_DESTINO"]


def lambda_handler(event, context):
    resultados = []

    for registro in event.get("Records", []):
        bucket_origem = registro["s3"]["bucket"]["name"]
        chave = urllib.parse.unquote_plus(registro["s3"]["object"]["key"])
        tamanho = registro["s3"]["object"].get("size", 0)
        evento = registro.get("eventName", "desconhecido")

        print(f"Evento {evento}: s3://{bucket_origem}/{chave} ({tamanho} bytes)")

        # Busca metadados adicionais do objeto
        cabecalho = s3.head_object(Bucket=bucket_origem, Key=chave)

        relatorio = {
            "bucket_origem": bucket_origem,
            "objeto": chave,
            "tamanho_bytes": tamanho,
            "tipo_conteudo": cabecalho.get("ContentType"),
            "ultima_modificacao": cabecalho["LastModified"].isoformat(),
            "evento": evento,
            "processado_em": datetime.now(timezone.utc).isoformat(),
        }

        chave_relatorio = f"relatorios/{chave}.json"
        s3.put_object(
            Bucket=BUCKET_DESTINO,
            Key=chave_relatorio,
            Body=json.dumps(relatorio, ensure_ascii=False, indent=2),
            ContentType="application/json",
        )

        print(f"Relatório gravado em s3://{BUCKET_DESTINO}/{chave_relatorio}")
        resultados.append(relatorio)

    return {
        "statusCode": 200,
        "body": json.dumps(
            {"objetos_processados": len(resultados), "relatorios": resultados},
            ensure_ascii=False,
        ),
    }
